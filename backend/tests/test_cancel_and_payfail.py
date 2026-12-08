"""Customer cancellation, failed-payment notices and cancellation feedback — fake Stripe, throwaway DB, no real email."""
import asyncio
import os
import time
import types

import httpx
import pytest
import stripe
from dotenv import load_dotenv
from fastapi import FastAPI
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
import subscription_admin as SA  # noqa: E402


class Obj(dict):
    def __getattr__(self, k):
        return self[k]

    def to_dict(self):
        return self


ADMIN = {"id": "admin", "email": "admin@aiadvocate.co.uk"}


@pytest.fixture()
def env(monkeypatch):
    now = int(time.time())
    subs, invoices, calls = {}, [], []

    def sub(sid, status="active", **extra):
        subs[sid] = Obj(id=sid, customer="cus_" + sid, status=status, cancel_at_period_end=False, current_period_end=now + 20 * 86400,
                        start_date=now - 40 * 86400, created=now - 40 * 86400, items=Obj(data=[Obj(price=Obj(id="price_pro"))]), **extra)
        return subs[sid]

    def modify(sid, **k):
        calls.append(("modify", sid, k)); subs[sid].update(k); return subs[sid]

    def cancel(sid, **k):
        calls.append(("cancel", sid, k)); subs[sid].update(status="canceled", **k); return subs[sid]

    monkeypatch.setattr(stripe, "Subscription", types.SimpleNamespace(retrieve=lambda sid: subs[sid], modify=modify, cancel=cancel))
    monkeypatch.setattr(stripe, "Invoice", types.SimpleNamespace(list=lambda subscription=None, status=None, **k: Obj(data=[
        i for i in invoices if i["subscription"] == subscription and i["status"] == status])))
    monkeypatch.setattr(stripe, "Charge", types.SimpleNamespace(list=lambda **k: Obj(data=[])))
    monkeypatch.setattr(stripe, "WebhookEndpoint", types.SimpleNamespace(list=lambda **k: Obj(data=[
        Obj(url="https://aiadvocate.co.uk/api/stripe/webhook", status="enabled", livemode=True,
            enabled_events=["checkout.session.completed", "customer.subscription.updated", "customer.subscription.deleted"])])))
    loop = asyncio.new_event_loop()
    db = AsyncIOMotorClient(os.environ["MONGO_URL"], io_loop=loop)["test_cancel_payfail"]
    run = loop.run_until_complete
    mails, alerts, who = [], [], {}

    async def send_update(email, name, subject, body):
        mails.append((email, subject, body)); return who.get("mail_ok", True)

    async def alert(kind, sev, title, detail="", key=None):
        alerts.append((sev, title, key))

    async def clean():
        for c in await db.list_collection_names():
            await db[c].delete_many({})
    run(clean())
    router, hooks = SA.build(db, lambda: ADMIN, lambda: who["user"], send_update, alert, {"pro": "Pro (£34.99/month)"}, {}, {})
    run(hooks["ensure_indexes"]())
    app = FastAPI()
    app.include_router(router, prefix="/api")
    ac = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")

    def user(uid, status="active", cls="customer", **extra):
        u = {"id": uid, "email": f"{uid}@gmail.com", "full_name": "Sam Test", "stripe_customer_id": "cus_" + uid, "stripe_subscription_id": uid,
             "subscription_status": status, "tier": "pro", "subscription_plan": "pro", "account_class": cls, **extra}
        run(db.users.insert_one(dict(u))); sub(uid, status); who["user"] = u
        return u

    class C:
        def __getattr__(self, m):
            return lambda *a, **k: run(getattr(ac, m)(*a, **k))
    yield types.SimpleNamespace(db=db, run=run, c=C(), user=user, subs=subs, invoices=invoices, calls=calls, mails=mails, alerts=alerts,
                                hooks=hooks, who=who)
    run(clean())
    loop.close()


def test_active_customer_cancels_at_period_end_without_giving_a_reason(env):
    env.user("sub_a1")
    info = env.c.get("/api/subscription/cancel-info").json()
    assert not info["overdue"] and info["final_access"] and len(info["reasons"]) == 8
    r = env.c.post("/api/subscription/cancel", json={}).json()
    assert r["mode"] == "period_end"
    assert env.calls == [("modify", "sub_a1", {"cancel_at_period_end": True})]  # no reason sent, nothing else changed
    subj = [m for m in env.mails if "has been cancelled" in m[1]]
    assert len(subj) == 1 and "you keep paid features until then" in subj[0][2] and "14-day right to cancel" in subj[0][2]
    assert "no outstanding payments" in subj[0][2]
    fb = env.run(env.db.cancellation_feedback.find_one({"subscription_id": "sub_a1"}))
    assert fb["reason"] is None and fb["source"] == "in_app"
    assert env.run(env.db.subscription_audit.find_one({"action": "cancel_requested"}))["detail"]["mode"] == "period_end"
    assert env.c.post("/api/subscription/cancel", json={}).json()["already"] is True
    assert len([m for m in env.mails if "has been cancelled" in m[1]]) == 1  # the webhook path will not email again


def test_reason_and_comment_go_to_stripe_and_feedback(env):
    env.user("sub_a2")
    env.c.post("/api/subscription/cancel", json={"reason": "too_expensive", "comment": "Great app, just tight this month"})
    k = env.calls[0][2]["cancellation_details"]
    assert k["feedback"] == "too_expensive" and "Subscription is too expensive" in k["comment"] and "tight this month" in k["comment"]
    assert env.c.post("/api/subscription/cancel", json={"reason": "discount_please"}).status_code == 422


def test_overdue_customer_cancel_ends_now_and_stops_retries(env):
    env.user("sub_o1", status="past_due", tier="free")
    env.invoices.append({"subscription": "sub_o1", "status": "open", "amount_remaining": 3499})
    info = env.c.get("/api/subscription/cancel-info").json()
    assert info["overdue"] and info["overdue_gbp"] == 34.99
    r = env.c.post("/api/subscription/cancel", json={"reason": "technical"}).json()
    assert r["mode"] == "ended_now" and env.calls[0][0] == "cancel"  # Stripe stops retrying invoices of a cancelled subscription
    u = env.run(env.db.users.find_one({"id": "sub_o1"}))
    assert u["tier"] == "free" and u["subscription_status"] == "canceled" and u["cancel_confirmed_sid"] == "sub_o1"
    body = [m for m in env.mails if "has been cancelled" in m[1]][0][2]
    assert "£34.99 will not be retried" in body and "ended today" in body


def test_overdue_portal_cancellation_is_ended_immediately(env):
    env.user("sub_o2", status="past_due")
    s = env.subs["sub_o2"]; s.update(cancel_at_period_end=True, cancellation_details={"feedback": "unused", "reason": "cancellation_requested"})
    env.run(env.hooks["on_customer_cancel"]("cus_sub_o2", s, False))
    assert env.calls[0][0] == "cancel"
    assert env.run(env.db.cancellation_feedback.find_one({"subscription_id": "sub_o2"}))["reason"] == "not_needed"


def test_involuntary_cancellation_is_not_recorded_as_feedback(env):
    env.user("sub_x1")
    s = env.subs["sub_x1"]; s.update(status="canceled", cancellation_details={"reason": "payment_failed"})
    env.run(env.hooks["on_customer_cancel"]("cus_sub_x1", s, True))
    assert env.run(env.db.cancellation_feedback.count_documents({})) == 0


def _inv(uid, n=1, nxt=True):
    return {"id": f"in_{uid}", "customer": "cus_" + uid, "amount_due": 3499, "attempt_count": n,
            "next_payment_attempt": int(time.time()) + 3 * 86400 if nxt else None, "hosted_invoice_url": "https://invoice.stripe.com/i/x"}


def test_failed_payment_emails_customer_once_and_records_history(env):
    env.user("sub_f1", status="past_due")
    env.run(env.hooks["on_payment_failed"](_inv("sub_f1")))
    env.run(env.hooks["on_payment_failed"](_inv("sub_f1", 2)))  # Stripe retry fails again: no second email
    m = [x for x in env.mails if "didn't go through" in x[1]]
    assert len(m) == 1 and "https://invoice.stripe.com/i/x" in m[0][2] and "open=cancel-subscription" in m[0][2] and "try again automatically" in m[0][2]
    assert env.run(env.db.subscription_audit.count_documents({"action": "payment_failed"})) == 2
    assert not env.alerts  # routine: no owner alert
    env.run(env.hooks["on_payment_recovered"]({"id": "in_sub_f1", "customer": "cus_sub_f1", "amount_paid": 3499}))
    env.run(env.hooks["on_payment_recovered"]({"id": "in_sub_f1", "customer": "cus_sub_f1", "amount_paid": 3499}))
    assert env.run(env.db.subscription_audit.count_documents({"action": "payment_recovered"})) == 1
    env.run(env.hooks["on_payment_recovered"]({"id": "in_never_failed", "customer": "cus_sub_f1", "amount_paid": 3499}))
    assert env.run(env.db.subscription_audit.count_documents({"action": "payment_recovered"})) == 1


def test_owner_alerted_only_when_customer_could_not_be_told(env):
    env.user("sub_f2", status="past_due")
    env.who["mail_ok"] = False
    env.run(env.hooks["on_payment_failed"](_inv("sub_f2", nxt=False)))
    assert [a for a in env.alerts if a[2] == "payfail-notify:in_sub_f2"]


def test_test_accounts_and_cancelled_customers_get_no_failed_payment_email(env):
    env.user("sub_t1", status="past_due", cls="test")
    env.run(env.hooks["on_payment_failed"](_inv("sub_t1")))
    env.user("sub_c1", status="canceled")
    env.run(env.hooks["on_payment_failed"](_inv("sub_c1")))
    assert not [x for x in env.mails if "didn't go through" in x[1]]


def test_growth_feedback_aggregates_genuine_customers_only(env):
    for uid, reason, cls in (("g1", "too_expensive", "customer"), ("g2", "too_expensive", "customer"), ("g3", "privacy", "customer"),
                             ("g4", None, "customer"), ("g5", "answers", "test")):
        env.user(uid, cls=cls)
        env.c.post("/api/subscription/cancel", json={"reason": reason, "comment": "note " + uid if uid == "g3" else None})
    d = env.c.get("/api/admin/control/cancellation-feedback").json()
    assert d["total_90d"] == 4
    assert d["by_reason"][0] == {"id": "too_expensive", "label": "Subscription is too expensive", "count": 2, "pct": 50}
    assert {r["id"] for r in d["by_reason"]} == {"too_expensive", "privacy", "none"}
    assert d["comments"] == [{"at": d["comments"][0]["at"], "plan": "pro", "reason": "Privacy restrictions or interruptions", "comment": "note g3"}]
    assert "user_id" not in str(d) and "@" not in str(d)


def test_webhook_check_reports_missing_payment_events(env):
    d = env.c.get("/api/admin/billing/webhook-check").json()
    assert d["missing"] == ["invoice.paid", "invoice.payment_failed"]


def test_stripe_failure_records_no_feedback_and_missing_sub_is_404(env, monkeypatch):
    env.user("sub_e1")

    def boom(sid, **k):
        raise stripe.error.APIConnectionError("down")
    monkeypatch.setattr(stripe.Subscription, "modify", boom)
    assert env.c.post("/api/subscription/cancel", json={"reason": "other"}).status_code == 400
    assert env.run(env.db.cancellation_feedback.count_documents({})) == 0

    def missing(sid):
        raise stripe.error.InvalidRequestError("No such subscription", "id")
    monkeypatch.setattr(stripe.Subscription, "retrieve", missing)
    assert env.c.get("/api/subscription/cancel-info").status_code == 404
