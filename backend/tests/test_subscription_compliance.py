"""Subscription compliance with simulated Stripe (no real Stripe calls, fictional accounts, no real emails)."""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")
import subscription_admin as sa  # noqa: E402

NOW = datetime.now(timezone.utc)
PLAN_PRICE = {"plus": 19.99, "pro": 34.99, "yearly": 319.99}
LABELS = {"plus": "Plus (£19.99/month)", "pro": "Pro (£34.99/month)", "yearly": "Pro Yearly (£319.99/year)"}


class Obj(dict):
    def to_dict(self):
        return dict(self)


class FakeStripe:
    def __init__(self, start, paid=19.99, interval="month", period_days=30, p_start=None):
        p_start = p_start or start
        self.sub = {"id": "sub_TEST_" + uuid.uuid4().hex[:8], "customer": "cus_TEST", "status": "active", "start_date": int(start.timestamp()),
                    "cancel_at_period_end": False,
                    "items": {"data": [{"price": {"id": "price_x", "unit_amount": int(round(paid * 100)), "recurring": {"interval": interval}},
                                        "current_period_start": int(p_start.timestamp()),
                                        "current_period_end": int((p_start + timedelta(days=period_days)).timestamp())}]}}
        self.charge = {"id": "ch_TEST", "amount": int(round(paid * 100)), "amount_refunded": 0, "paid": True, "status": "succeeded"}
        self.cancels = 0

    def install(self, mp):
        st = self
        mp.setattr(sa.stripe.Subscription, "retrieve", staticmethod(lambda sid: Obj(st.sub)))
        mp.setattr(sa.stripe.Subscription, "list", staticmethod(lambda **k: Obj(data=[st.sub])))
        mp.setattr(sa.stripe.Charge, "list", staticmethod(lambda **k: Obj(data=[st.charge])))
        mp.setattr(sa.stripe.Charge, "retrieve", staticmethod(lambda cid: Obj(st.charge)))
        mp.setattr(sa.stripe.Invoice, "list", staticmethod(lambda **k: Obj(data=[])))

        def cancel(sid, **k):
            st.cancels += 1
            st.sub = {**st.sub, "status": "canceled"}
            return Obj(st.sub)
        mp.setattr(sa.stripe.Subscription, "cancel", staticmethod(cancel))

        def modify(sid, **k):
            st.sub = {**st.sub, **k}
            return Obj(st.sub)
        mp.setattr(sa.stripe.Subscription, "modify", staticmethod(modify))


def harness(mail_ok=True):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    state = {"user": None, "mails": [], "alerts": []}

    async def get_user():
        return state["user"]

    async def require_admin():
        return {"email": "admin.test@example.com"}

    async def send_update(email, name, subject, body):
        state["mails"].append((email, subject, body))
        return mail_ok if not callable(mail_ok) else mail_ok()

    async def alert(kind, sev, title, detail="", key=None):
        state["alerts"].append(key)

    r, fns = sa.build(db, require_admin, get_user, send_update, alert, LABELS, {"price_x": "plus"}, PLAN_PRICE)
    app = FastAPI()
    app.include_router(r, prefix="/api")
    return db, app, state, fns


async def _user(db, sub_id, consent_version="v2", consent_at=None):
    uid = str(uuid.uuid4())
    u = {"id": uid, "email": f"sub.{uid[:8]}@example.com", "full_name": "TEST Sub", "account_class": "test", "tier": "plus",
         "subscription_status": "active", "stripe_subscription_id": sub_id, "stripe_customer_id": "cus_TEST"}
    await db.users.insert_one(dict(u))
    if consent_version:
        await db.consumer_consents.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "kind": "immediate_start", "plan": "plus",
                                               "version": consent_version, "at": (consent_at or NOW - timedelta(days=2)).isoformat()})
    return u


async def _cleanup(db, u, sub_id):
    await db.users.delete_one({"id": u["id"]})
    await db.consumer_consents.delete_many({"user_id": u["id"]})
    await db.statutory_cases.delete_many({"subscription_id": sub_id})
    await db.compliance_notices.delete_many({"subscription_id": sub_id})
    await db.subscription_audit.delete_many({"user_id": u["id"]})
    await db.cancellation_feedback.delete_many({"subscription_id": sub_id})


def _client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")


def test_key_info_every_plan_and_language():
    async def go():
        db, app, st, _ = harness()
        async with _client(app) as c:
            for plan, price in PLAN_PRICE.items():
                for lang in ["en-GB", "ar-IQ", "zh-CN", "de-DE"]:
                    d = (await c.get("/api/subscription/key-info", params={"plan": plan, "lang": lang})).json()
                    text = " ".join(d["lines"])
                    assert f"{price:.2f}" in text and d["terms_url"].endswith("/terms") and d["version"] == "v2"
                    assert (len(d["lines"]) == 6) == (plan == "yearly")
            assert (await c.get("/api/subscription/key-info", params={"plan": "bogus"})).status_code == 400
    asyncio.run(go())


def test_cooling_off_cancel_ends_now_and_records_refund_once(monkeypatch):
    async def go():
        db, app, st, fns = harness()
        fs = FakeStripe(NOW - timedelta(days=3))
        fs.install(monkeypatch)
        u = await _user(db, fs.sub["id"], consent_at=NOW - timedelta(days=3))
        st["user"] = u
        try:
            async with _client(app) as c:
                info = (await c.get("/api/subscription/cancel-info")).json()
                co = info["cooling_off"]
                assert co["window_ends"] and 17.0 < co["refund_gbp"] < 18.2 and "days used" in co["calculation"]
                r = (await c.post("/api/subscription/cancel", json={"mode": "cooling_off"})).json()
                assert r["mode"] == "cooling_off" and fs.cancels == 1
                assert abs(datetime.fromisoformat(r["refund_due_by"]) - (NOW + timedelta(days=14))) < timedelta(minutes=5)
                again = (await c.post("/api/subscription/cancel", json={"mode": "cooling_off"})).json()
                assert again.get("already") and fs.cancels == 1
            uu = await db.users.find_one({"id": u["id"]})
            assert uu["tier"] == "free" and uu["subscription_status"] == "canceled" and uu["suppress_cancel_email"]
            cases = await db.statutory_cases.find({"subscription_id": fs.sub["id"]}).to_list(5)
            assert len(cases) == 1 and cases[0]["status"] == "pending" and cases[0]["channel"] == "in_app"
            notes = await db.compliance_notices.find({"subscription_id": fs.sub["id"], "kind": "cooling_off_cancellation"}).to_list(5)
            assert len(notes) == 1 and notes[0]["sent"] and notes[0]["attempts"] == 1
            assert st["alerts"].count(f"statutory:{fs.sub['id']}") == 1
        finally:
            await _cleanup(db, u, fs.sub["id"])
    asyncio.run(go())


def test_period_end_choice_keeps_access_and_opens_no_case(monkeypatch):
    async def go():
        db, app, st, _ = harness()
        fs = FakeStripe(NOW - timedelta(days=2))
        fs.install(monkeypatch)
        u = await _user(db, fs.sub["id"])
        st["user"] = u
        try:
            async with _client(app) as c:
                r = (await c.post("/api/subscription/cancel", json={"mode": "period_end"})).json()
            assert r["mode"] == "period_end" and fs.cancels == 0 and fs.sub["cancel_at_period_end"]
            assert not await db.statutory_cases.find_one({"subscription_id": fs.sub["id"]})
        finally:
            await _cleanup(db, u, fs.sub["id"])
    asyncio.run(go())


def test_no_deduction_without_request_or_with_old_info_on_dmcc(monkeypatch):
    async def go():
        db, app, st, _ = harness()
        fs = FakeStripe(NOW - timedelta(days=5))
        fs.install(monkeypatch)
        monkeypatch.setattr(sa, "DMCC_START", NOW - timedelta(days=30))  # treat as a 2027-regime contract
        u = await _user(db, fs.sub["id"], consent_version="v1", consent_at=NOW - timedelta(days=5))
        st["user"] = u
        try:
            async with _client(app) as c:
                co = (await c.get("/api/subscription/cancel-info")).json()["cooling_off"]
            assert co["refund_gbp"] == 19.99 and co["calculation"].startswith("Full refund")
        finally:
            await _cleanup(db, u, fs.sub["id"])
    asyncio.run(go())


def test_outside_window_and_email_channel(monkeypatch):
    async def go():
        db, app, st, _ = harness()
        fs = FakeStripe(NOW - timedelta(days=20))
        fs.install(monkeypatch)
        u = await _user(db, fs.sub["id"], consent_at=NOW - timedelta(days=20))
        st["user"] = u
        try:
            async with _client(app) as c:
                assert (await c.post("/api/subscription/cancel", json={"mode": "cooling_off"})).status_code == 409
                fs2 = FakeStripe(NOW - timedelta(days=6))
                fs2.install(monkeypatch)
                await db.users.update_one({"id": u["id"]}, {"$set": {"stripe_subscription_id": fs2.sub["id"]}})
                recv = (NOW - timedelta(days=1)).date().isoformat()
                r = await c.post("/api/admin/statutory-cases/record-cancellation", json={"email": u["email"], "received_at": recv, "channel": "email"})
                assert r.status_code == 200, r.text
                case = await db.statutory_cases.find_one({"subscription_id": fs2.sub["id"]})
                assert case["channel"] == "email" and case["refund_due_by"][:10] == (NOW - timedelta(days=1) + timedelta(days=14)).date().isoformat()
                lst = (await c.get("/api/admin/statutory-cases")).json()["items"]
                mine = [x for x in lst if x["id"] == case["id"]][0]
                assert 12 < mine["days_remaining"] <= 13.1 and "stripe_refunded_gbp" in mine
                assert (await c.post(f"/api/admin/statutory-cases/{case['id']}", json={"decision": "decline", "note": "x"})).status_code == 400
                assert (await db.statutory_cases.find_one({"id": case["id"]}))["status"] == "pending"
                await _cleanup(db, u, fs2.sub["id"])
        finally:
            await _cleanup(db, u, fs.sub["id"])
    asyncio.run(go())


def test_failed_notice_retries_then_one_alert(monkeypatch):
    async def go():
        db, app, st, fns = harness(mail_ok=False)
        sub_id = "sub_TEST_" + uuid.uuid4().hex[:8]
        u = await _user(db, sub_id, consent_version=None)
        try:
            await fns["contract_confirmation"]({**u, "stripe_subscription_id": sub_id}, "yearly")
            await fns["contract_confirmation"]({**u, "stripe_subscription_id": sub_id}, "yearly")  # webhook retry: no duplicate
            nid = f"{sub_id}:contract_confirmation:1"
            n = await db.compliance_notices.find_one({"_id": nid})
            assert n["attempts"] == 1 and not n["sent"] and n["next_retry_at"]
            assert "319.99" in n["body"] and "Wenlock Road" in n["body"] and "14 days" in n["body"]
            assert await db.compliance_notices.count_documents({"subscription_id": sub_id}) == 1
            assert (await fns["retry_notices"]())["delivered"] == 0 and len(st["mails"]) == 1  # not due yet
            for _ in range(4):
                await db.compliance_notices.update_one({"_id": nid}, {"$set": {"next_retry_at": NOW.isoformat()}})
                await fns["retry_notices"]()
            n = await db.compliance_notices.find_one({"_id": nid})
            assert n["attempts"] == 5 and n["next_retry_at"] is None and len(n["log"]) == 5
            assert st["alerts"] == [f"notice-fail:{nid}"]
        finally:
            await _cleanup(db, u, sub_id)
    asyncio.run(go())


def test_refund_deadline_alerts(monkeypatch):
    async def go():
        db, app, st, fns = harness()
        sid = "sub_TEST_" + uuid.uuid4().hex[:8]
        cid = str(uuid.uuid4())
        await db.statutory_cases.insert_one({"id": cid, "subscription_id": sid, "user_id": "x", "email": "t@example.com", "status": "pending",
                                             "facts": {"statutory_refund_gbp": 5.0}, "at": NOW.isoformat(),
                                             "refund_due_by": (NOW + timedelta(days=2)).isoformat()})
        try:
            assert await fns["refund_deadline_check"]() >= 1 and f"refund-deadline:due-soon:{cid}" in st["alerts"]
        finally:
            await db.statutory_cases.delete_one({"id": cid})
    asyncio.run(go())
