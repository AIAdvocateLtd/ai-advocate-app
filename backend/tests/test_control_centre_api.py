# Business Control Centre — live API regression (RBAC, overview, classification, expenses, reports, cron)
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = ("admin@aiadvocate.co.uk", "AdminLex2026!")
USER = ("test@advocate.app", "Test12345!")


def _login(email, pw):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}: {r.status_code}")
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def admin_h():
    return {"Authorization": f"Bearer {_login(*ADMIN)}"}


@pytest.fixture(scope="module")
def user_h():
    return {"Authorization": f"Bearer {_login(*USER)}"}


GETS = ["overview", "attention", "audit", "automation", "accounts", "expenses", "expenses.csv", "financials", "reports"]
POSTS = [("post", "classify/run", None), ("post", "accounts/classify", {"user_ids": ["x"], "account_class": "test"}),
         ("post", "expenses", {}), ("put", "reports/settings", {}), ("post", "reports/recipient", {"email": "a@b.co"}),
         ("post", "reports/recipient/verify", {"code": "123456"}), ("post", "reports/test", None),
         ("post", "alerts/nonexistent/ack", None)]


# RBAC
@pytest.mark.parametrize("path", GETS)
def test_get_rbac(path, user_h):
    assert requests.get(f"{API}/admin/control/{path}", timeout=30).status_code == 401
    assert requests.get(f"{API}/admin/control/{path}", headers=user_h, timeout=30).status_code == 403


@pytest.mark.parametrize("method,path,body", POSTS)
def test_write_rbac(method, path, body, user_h):
    fn = getattr(requests, method)
    assert fn(f"{API}/admin/control/{path}", json=body, timeout=30).status_code == 401
    assert fn(f"{API}/admin/control/{path}", json=body, headers=user_h, timeout=30).status_code == 403


def test_cron_requires_bearer():
    assert requests.post(f"{API}/cron/admin-hourly", json={}, timeout=30).status_code == 401
    assert requests.post(f"{API}/cron/admin-hourly", json={}, headers={"Authorization": "Bearer wrong"}, timeout=30).status_code == 401


# Overview
@pytest.mark.parametrize("period", ["today", "7d", "30d", "month", "year"])
def test_overview(period, admin_h):
    r = requests.get(f"{API}/admin/control/overview", params={"period": period}, headers=admin_h, timeout=90)
    assert r.status_code == 200, r.text
    d = r.json()
    for k in ("customers", "paying", "new_registrations", "mrr", "active_conversion_pct", "subscribed_rate_pct", "past_due", "complimentary"):
        assert k in d["metrics"]
    assert "estimated" in d["financials"]["profit_status"] or "not available" in d["financials"]["profit_status"]
    assert d["backups"]["status"] == "confirmed_by_provider"
    assert isinstance(d["attention"], list)
    assert "provisions" in d["law"] and "protections_on" in d["ai"]


def test_overview_bad_period(admin_h):
    assert requests.get(f"{API}/admin/control/overview", params={"period": "bogus"}, headers=admin_h, timeout=30).status_code == 422


def test_automation_and_audit(admin_h):
    a = requests.get(f"{API}/admin/control/automation", headers=admin_h, timeout=30).json()
    assert len(a["workflows"]) == 19
    r = requests.get(f"{API}/admin/control/audit", params={"q": "reports"}, headers=admin_h, timeout=30)
    assert r.status_code == 200 and isinstance(r.json()["items"], list)
    r = requests.get(f"{API}/admin/control/audit", params={"q": ".*("}, headers=admin_h, timeout=30)
    assert r.status_code == 200  # regex-escaped


# Classification
def test_classify_dry_run_counts(admin_h):
    d = requests.post(f"{API}/admin/control/classify/run", headers=admin_h, timeout=60).json()
    assert d["applied"] is False and set(d["counts"]) == {"customer", "test", "demo", "internal", "unverified"}


def test_manual_classify_survives_recheck(admin_h):
    lst = requests.get(f"{API}/admin/control/accounts", params={"account_class": "test"}, headers=admin_h, timeout=30).json()
    assert lst["total"] > 0
    row = lst["items"][0]
    uid, orig = row["id"], row["account_class"]
    try:
        r = requests.post(f"{API}/admin/control/accounts/classify", json={"user_ids": [uid], "account_class": "demo"}, headers=admin_h, timeout=30)
        assert r.status_code == 200 and r.json()["updated"] == 1
        requests.post(f"{API}/admin/control/classify/run", params={"apply": "true"}, headers=admin_h, timeout=90)
        demo = requests.get(f"{API}/admin/control/accounts", params={"account_class": "demo", "q": row["email"]}, headers=admin_h, timeout=30).json()
        assert any(x["id"] == uid and x["account_class_source"] == "admin" for x in demo["items"])
    finally:
        requests.post(f"{API}/admin/control/accounts/classify", json={"user_ids": [uid], "account_class": orig}, headers=admin_h, timeout=30)


def test_classify_validation(admin_h):
    assert requests.post(f"{API}/admin/control/accounts/classify", json={"user_ids": [], "account_class": "test"}, headers=admin_h, timeout=30).status_code == 422
    assert requests.post(f"{API}/admin/control/accounts/classify", json={"user_ids": ["x"], "account_class": "vip"}, headers=admin_h, timeout=30).status_code == 422


# Expenses CRUD
def test_expense_crud_and_csv(admin_h):
    body = {"category": "hosting", "description": f"TEST_cc_{uuid.uuid4().hex[:6]}", "amount_gbp": 12.5,
            "frequency": "monthly", "start_date": "2026-01-01", "kind": "actual"}
    r = requests.post(f"{API}/admin/control/expenses", json=body, headers=admin_h, timeout=30)
    assert r.status_code == 200, r.text
    eid = r.json()["id"]
    try:
        items = requests.get(f"{API}/admin/control/expenses", headers=admin_h, timeout=30).json()["items"]
        assert any(x["id"] == eid and x["amount_gbp"] == 12.5 for x in items)
        r = requests.put(f"{API}/admin/control/expenses/{eid}", json={**body, "amount_gbp": 20}, headers=admin_h, timeout=30)
        assert r.status_code == 200
        items = requests.get(f"{API}/admin/control/expenses", headers=admin_h, timeout=30).json()["items"]
        assert next(x for x in items if x["id"] == eid)["amount_gbp"] == 20
        csv = requests.get(f"{API}/admin/control/expenses.csv", headers=admin_h, timeout=30)
        assert csv.status_code == 200 and "text/csv" in csv.headers["content-type"] and body["description"] in csv.text
        fin = requests.get(f"{API}/admin/control/financials", headers=admin_h, timeout=120)
        assert fin.status_code == 200 and fin.json()["months"]
    finally:
        assert requests.delete(f"{API}/admin/control/expenses/{eid}", headers=admin_h, timeout=30).status_code == 200
    items = requests.get(f"{API}/admin/control/expenses", headers=admin_h, timeout=30).json()["items"]
    assert not any(x["id"] == eid for x in items)


def test_expense_validation(admin_h):
    bad = {"category": "nope", "description": "TEST_x", "amount_gbp": -1, "frequency": "weekly", "start_date": "01/01/2026"}
    assert requests.post(f"{API}/admin/control/expenses", json=bad, headers=admin_h, timeout=30).status_code == 422
    assert requests.put(f"{API}/admin/control/expenses/missing", json={"category": "hosting", "description": "x", "amount_gbp": 1,
                        "frequency": "one_off", "start_date": "2026-01-01"}, headers=admin_h, timeout=30).status_code == 404


# Reports
def test_reports_settings_and_recipient_guard(admin_h):
    d = requests.get(f"{API}/admin/control/reports", headers=admin_h, timeout=30).json()
    s = d["settings"]
    assert s["recipient"] == "admin@aiadvocate.co.uk" and s["recipient_verified"] is True
    orig = {k: s[k] for k in ("daily_enabled", "daily_hour", "weekly_enabled", "weekly_day", "weekly_hour")}
    r = requests.put(f"{API}/admin/control/reports/settings", json={**orig, "daily_hour": 9}, headers=admin_h, timeout=30)
    assert r.status_code == 200 and r.json()["settings"]["daily_hour"] == 9
    requests.put(f"{API}/admin/control/reports/settings", json=orig, headers=admin_h, timeout=30)
    assert requests.put(f"{API}/admin/control/reports/settings", json={**orig, "daily_hour": 25}, headers=admin_h, timeout=30).status_code == 422
    r = requests.post(f"{API}/admin/control/reports/recipient", json={"email": "someone@gmail.com"}, headers=admin_h, timeout=30)
    assert r.status_code == 403 and "authorised administrator address" in r.json()["detail"]
    r = requests.post(f"{API}/admin/control/reports/recipient/verify", json={"code": "000000"}, headers=admin_h, timeout=30)
    assert r.status_code == 400


def test_ack_unknown_alert(admin_h):
    assert requests.post(f"{API}/admin/control/alerts/nope/ack", headers=admin_h, timeout=30).status_code == 404
