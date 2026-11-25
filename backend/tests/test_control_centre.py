"""Business Control Centre — classification, expenses, reports, alerts (throwaway Mongo DB, no real email/Stripe)."""
import asyncio
import os
import sys
from datetime import datetime, timezone

import httpx
import pytest
from dotenv import load_dotenv
from fastapi import FastAPI
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
import control_centre as CC  # noqa: E402

ADMINS = ["admin@aiadvocate.co.uk"]
ADMIN = {"id": "a1", "email": "admin@aiadvocate.co.uk"}


def test_classification_rules_need_reliable_evidence():
    c = lambda **u: CC.classify(u, ADMINS)[0]  # noqa: E731
    assert c(email="pytest_abc@x.com") == "test"
    assert c(email="someone@example.com") == "test"
    assert c(email="a1b2c3d4@advocate.app") == "test"
    assert c(email="admin@aiadvocate.co.uk") == "internal" and c(email="x@gmail.com", is_owner=True) == "internal"
    assert c(email="d@gmail.com", is_demo=True) == "demo"
    assert c(email="jane@gmail.com", stripe_customer_id="cus_Real1", stripe_subscription_id="sub_1") == "customer"
    assert c(email="jo@gmail.com", email_verified=True, signup_ip="1.2.3.4") == "customer"
    assert c(email="g@gmail.com", email_verified=True, auth_provider="google", created_at="2026-01-01") == "customer"
    assert c(email="unknown@gmail.com") == "unverified"
    assert c(email="unknown@gmail.com", email_verified=False, signup_ip="1.1.1.1") == "unverified"
    # a real paying customer on a test-looking domain is never hidden as test
    assert c(email="real@advocate.app", stripe_customer_id="cus_Live9") == "customer"
    assert CC.class_for_new("new.person@gmail.com", ADMINS)[0] == "customer"
    assert CC.class_for_new("ci_run@example.com", ADMINS)[0] == "test"


def test_recurring_expenses_carry_forward_until_ended():
    jan, dec = datetime(2026, 1, 1, tzinfo=timezone.utc), datetime(2027, 1, 1, tzinfo=timezone.utc)
    m = {"amount_gbp": 10, "frequency": "monthly", "start_date": "2026-01-15"}
    assert CC.expense_in_range(m, jan, dec) == 120
    assert CC.expense_in_range({**m, "end_date": "2026-03-20"}, jan, dec) == 30
    assert CC.expense_in_range({"amount_gbp": 99, "frequency": "annually", "start_date": "2025-06-01"}, jan, dec) == 99
    assert CC.expense_in_range({"amount_gbp": 30, "frequency": "quarterly", "start_date": "2026-01-31"}, jan, dec) == 120
    assert CC.expense_in_range({"amount_gbp": 5, "frequency": "one_off", "start_date": "2025-12-31"}, jan, dec) == 0


class FakeStage3:
    async def _sum_cost(self, match):
        return 12.5

    async def brake_status(self):
        return {"paused": False, "reason": "auto", "brake_at_gbp": 60, "alert_at_gbp": 30, "spent_today_gbp": 1}

    async def settings(self):
        return {"spend_guard_enabled": True, "site_brake_enabled": True, "abuse_guards_enabled": True}


class FakeLaw:
    async def overview(self, db):
        return {"monitoring_on": True, "emergency_stop": False, "records": 17, "last_successful_check": datetime.now(timezone.utc).isoformat(),
                "last_failures": 0, "last_run": {"result": "checked"}, "pending_amendments": 0}


@pytest.fixture()
def env(monkeypatch):
    monkeypatch.setattr(CC, "is_live", lambda: True)
    loop = asyncio.new_event_loop()
    db = AsyncIOMotorClient(os.environ["MONGO_URL"], io_loop=loop)["test_control_centre"]
    run = loop.run_until_complete
    sent = []

    async def send_email(to, subject, body_html, kind="user", attachments=None):
        sent.append((to, subject, body_html))
        return True

    async def clean():
        for c in await db.list_collection_names():
            await db[c].delete_many({})
        await db.users.insert_many([
            {"id": "c1", "email": "jane@gmail.com", "stripe_customer_id": "cus_R1", "stripe_subscription_id": "sub_R1", "subscription_status": "active",
             "tier": "pro", "created_at": datetime.now(timezone.utc).isoformat()},
            {"id": "t1", "email": "pytest_1@example.com", "stripe_subscription_id": "sub_test_1", "subscription_status": "active", "tier": "plus"},
            {"id": "u1", "email": "who@gmail.com"},
            {"id": "a1", "email": "admin@aiadvocate.co.uk", "is_owner": True},
        ])
    run(clean())
    app = FastAPI()
    router, state = CC.build(db, lambda: ADMIN, admin_emails=ADMINS, stripe_mod=None, stripe_key="", stage3=FakeStage3(),
                             law_watch=FakeLaw(), send_email=send_email, cron_secret_ok=lambda: True)
    app.include_router(router, prefix="/api")
    ac = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")

    class C:
        def __getattr__(self, m):
            return lambda *a, **k: run(getattr(ac, m)(*a, **k))
    yield db, run, C(), state, sent
    run(clean())
    loop.close()


def test_classify_run_and_customer_only_metrics(env):
    db, run, c, state, sent = env
    assert c.post("/api/admin/control/classify/run").json()["counts"] == {"customer": 1, "test": 1, "demo": 0, "internal": 1, "unverified": 1}
    assert run(db.users.count_documents({"account_class": {"$exists": True}})) == 0  # preview does not write
    c.post("/api/admin/control/classify/run", params={"apply": True})
    m = c.get("/api/admin/control/overview").json()["metrics"]
    assert m["customers"] == 1 and m["paying"] == 1 and m["mrr"] == 34.99 and m["unverified_accounts"] == 1
    # manual decision survives a re-run
    c.post("/api/admin/control/accounts/classify", json={"user_ids": ["u1"], "account_class": "customer"})
    c.post("/api/admin/control/classify/run", params={"apply": True})
    u = run(db.users.find_one({"id": "u1"}))
    assert u["account_class"] == "customer" and u["account_class_source"] == "admin"
    assert c.get("/api/admin/control/accounts", params={"account_class": "test"}).json()["total"] == 1
    assert run(db.users.count_documents({})) == 4  # nothing deleted


def test_expenses_crud_csv_and_no_double_counted_ai(env):
    db, run, c, state, sent = env
    today = datetime.now(timezone.utc).date().replace(day=1).isoformat()
    x = c.post("/api/admin/control/expenses", json={"category": "hosting", "description": "Hosting", "amount_gbp": 20, "frequency": "monthly", "start_date": today}).json()
    fin = c.get("/api/admin/control/overview", params={"period": "month"}).json()["financials"]
    assert fin["expenses"]["actual"] == 20 and fin["ai_cost_counted"] == 12.5 and "Stripe" in fin["profit_status"] or fin["profit_status"].startswith("not available")
    c.post("/api/admin/control/expenses", json={"category": "ai_api", "description": "Universal Key top-up", "amount_gbp": 40, "frequency": "one_off", "start_date": today})
    fin = c.get("/api/admin/control/overview", params={"period": "month"}).json()["financials"]
    assert fin["ai_cost_counted"] == 0 and fin["ai_cost_source"] == "recorded expense"
    assert c.put(f"/api/admin/control/expenses/{x['id']}", json={**{k: x[k] for k in ("category", "description", "frequency", "start_date")}, "amount_gbp": 25}).status_code == 200
    assert "Hosting,25.00,monthly" in c.get("/api/admin/control/expenses.csv").text
    assert c.delete(f"/api/admin/control/expenses/{x['id']}").status_code == 200
    assert run(db.business_expenses.count_documents({})) == 2  # soft-removed, kept for the audit trail
    assert c.post("/api/admin/control/expenses", json={"category": "nope", "description": "x", "amount_gbp": 1, "frequency": "monthly", "start_date": today}).status_code == 422


def test_reports_dedupe_authorised_recipient_and_no_case_details(env):
    db, run, c, state, sent = env
    run(state["hourly"]())
    run(state["hourly"]())
    daily = [s for s in sent if "daily business report" in s[1]]
    assert len(daily) <= 1 and all(s[0] == "admin@aiadvocate.co.uk" for s in sent)
    r = c.post("/api/admin/control/reports/test", params={"kind": "weekly"}).json()
    assert r["ok"] and r["report"]["test"] is True and "[TEST]" in sent[-1][1]
    assert "Test and internal accounts excluded" in sent[-1][2]
    assert c.post("/api/admin/control/reports/recipient", json={"email": "stranger@gmail.com"}).status_code == 403
    assert c.post("/api/admin/control/reports/recipient/verify", json={"code": "000000"}).status_code == 400
    hist = c.get("/api/admin/control/reports").json()["history"]
    assert hist and "html" not in hist[0]


def test_recipient_change_needs_code(env):
    db, run, c, state, sent = env
    run(db.users.insert_one({"id": "a2", "email": "ops@aiadvocate.co.uk", "is_admin": True}))
    assert c.post("/api/admin/control/reports/recipient", json={"email": "ops@aiadvocate.co.uk"}).json()["ok"]
    code = sent[-1][2].split("<strong style='font-size:20px'>")[1][:6]
    assert c.post("/api/admin/control/reports/recipient/verify", json={"code": "999999" if code != "999999" else "111111"}).status_code == 400
    assert c.post("/api/admin/control/reports/recipient/verify", json={"code": code}).json()["recipient"] == "ops@aiadvocate.co.uk"
    s = c.get("/api/admin/control/reports").json()["settings"]
    assert s["recipient"] == "ops@aiadvocate.co.uk" and "pending_recipient" not in s


def test_alerts_dedupe_urgent_email_and_ack(env):
    db, run, c, state, sent = env
    run(state["raise_alert"]("billing", "urgent", "Dispute opened", "x", key="d1"))
    run(state["raise_alert"]("billing", "urgent", "Dispute opened", "x", key="d1"))
    assert len([s for s in sent if "Dispute opened" in s[1]]) == 1
    run(state["raise_alert"]("billing", "warning", "Payment failed", key="p1"))
    assert len([s for s in sent if "Payment failed" in s[1]]) == 0
    items = c.get("/api/admin/control/attention").json()["items"]
    aid = next(i["alert_id"] for i in items if i["title"] == "Dispute opened")
    assert c.post(f"/api/admin/control/alerts/{aid}/ack").json()["ok"]
    assert not any(i.get("alert_id") == aid for i in c.get("/api/admin/control/attention").json()["items"])
    assert c.get("/api/admin/control/audit", params={"q": "acknowledged"}).json()["items"]


def test_signup_customer_kept_on_recheck_and_reset_to_auto(env):
    db, run, c, state, sent = env
    run(db.users.update_one({"id": "u1"}, {"$set": {"account_class": "customer", "account_class_reason": "normal registration", "account_class_source": "auto"}}))
    r = c.post("/api/admin/control/classify/run", params={"apply": True}).json()
    assert run(db.users.find_one({"id": "u1"}))["account_class"] == "customer" and r["stored"]["customer"] == 2
    c.post("/api/admin/control/accounts/classify", json={"user_ids": ["t1"], "account_class": "customer"})
    c.post("/api/admin/control/accounts/classify", json={"user_ids": ["t1"], "account_class": "auto"})
    t = run(db.users.find_one({"id": "t1"}))
    assert t["account_class"] == "test" and t["account_class_source"] == "auto"


def test_preview_never_sends_automatic_emails_but_allows_admin_test(env, monkeypatch):
    db, run, c, state, sent = env
    monkeypatch.setattr(CC, "is_live", lambda: False)
    run(state["raise_alert"]("billing", "urgent", "Preview dispute", key="pv1"))
    run(state["hourly"]())
    assert not sent and run(db.admin_alerts.count_documents({"key": "pv1"})) == 1  # still visible in the Attention Centre
    r = c.post("/api/admin/control/alerts/test").json()
    assert r["ok"] and len(sent) == 1 and sent[0][0] == "admin@aiadvocate.co.uk" and "TEST" in sent[0][1]
