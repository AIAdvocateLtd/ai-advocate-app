"""Focused: Clear My Data / Deactivate / Permanently delete (one disposable fictional preview account) + verified-rule hedges."""
import os
import uuid
from datetime import datetime, timezone

import bcrypt
import pytest
import requests
from pymongo import MongoClient

API = "http://localhost:8001/api"
_env = dict(l.split("=", 1) for l in open("/app/backend/.env").read().splitlines() if "=" in l and not l.startswith("#"))
DB = MongoClient(_env["MONGO_URL"].strip('"'))[_env["DB_NAME"].strip('"')]
PW = "QaAcct2026!x"


@pytest.fixture(scope="module")
def acct():
    uid, email = str(uuid.uuid4()), f"qa.acctopts.{uuid.uuid4().hex[:6]}@example.com"
    DB.users.insert_one({"id": uid, "email": email, "full_name": "QA Account Options", "password_hash": bcrypt.hashpw(PW.encode(), bcrypt.gensalt(4)).decode(),
                         "email_verified": True, "account_class": "test", "preview_qa": True, "language": "en-GB", "country": "GB",
                         "created_at": datetime.now(timezone.utc).isoformat()})
    yield uid, email
    DB.users.delete_one({"id": uid, "preview_qa": True, "deleted": {"$ne": True}})


def login(email):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def seed(uid):
    now = datetime.now(timezone.utc).isoformat()
    DB.conversations.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "session_id": "s-" + uid[:6], "created_at": now})
    DB.reminders.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "title": "QA", "due_at": "2027-06-14T23:59:00+01:00", "status": "pending", "created_at": now})


def test_options_clear_deactivate_reactivate_delete(acct):
    uid, email = acct
    h = login(email)
    o = requests.get(f"{API}/users/me/account-options", headers=h).json()
    assert o["has_password"] is True and o["paid_subscription"] is False
    seed(uid)
    # Clear: needs CLEAR + password
    assert requests.post(f"{API}/users/me/clear-data", json={"password": PW, "confirm": "nope"}, headers=h).status_code == 400
    assert requests.post(f"{API}/users/me/clear-data", json={"password": "wrong", "confirm": "CLEAR"}, headers=h).status_code == 400
    r = requests.post(f"{API}/users/me/clear-data", json={"password": PW, "confirm": "CLEAR"}, headers=h)
    assert r.status_code == 200 and r.json()["cleared"], r.text
    assert DB.conversations.count_documents({"user_id": uid}) == 0 and DB.reminders.count_documents({"user_id": uid}) == 0
    assert DB.users.find_one({"id": uid})["email"] == email  # account kept
    assert requests.get(f"{API}/auth/me", headers=h).status_code == 200  # still signed in
    # Deactivate: data kept, sessions ended
    seed(uid)
    r = requests.post(f"{API}/users/me/deactivate", json={"password": PW}, headers=h)
    assert r.status_code == 200 and r.json()["billing"] == "none", r.text
    assert DB.users.find_one({"id": uid}).get("deactivated_at")
    assert requests.get(f"{API}/auth/me", headers=h).status_code == 401
    assert DB.conversations.count_documents({"user_id": uid}) == 1
    # Sign in again -> reactivated
    h = login(email)
    assert requests.get(f"{API}/auth/me", headers=h).status_code == 200
    u = DB.users.find_one({"id": uid})
    assert not u.get("deactivated_at") and u.get("reactivated_at")
    # Permanent delete: needs DELETE + password, then irreversible
    assert requests.delete(f"{API}/users/me", json={"password": PW}, headers=h).status_code == 400
    assert requests.delete(f"{API}/users/me", json={"password": "wrong", "confirm": "DELETE"}, headers=h).status_code == 400
    r = requests.delete(f"{API}/users/me", json={"password": PW, "confirm": "DELETE"}, headers=h)
    assert r.status_code == 200 and r.json()["deleted"], r.text
    assert DB.deletion_ledger.find_one({"kind": "account", "id": uid})
    assert requests.post(f"{API}/auth/login", json={"email": email, "password": PW}).status_code == 401
    assert DB.conversations.count_documents({"user_id": uid}) == 0


def test_verified_rule_hedges():
    import sys
    sys.path.insert(0, "/app/backend")
    import deadline_calc as dc
    t = ("**Your deadline is 14 June 2027.** That is 6 months less one day. I worked out the date myself from the rule, so check it.\n"
         "- **Legislation:** the limit is 6 months less one day (Employment Rights Act 2025 s.152; SI 2026/954). "
         "I could not confirm the transitional provisions.\n"
         "- **Two-year rule:** I have not been able to confirm the current wording of s.108 of the Employment Rights Act 1996.\n"
         "- Please confirm your effective date of termination from your dismissal letter.")
    out, n = dc.drop_verified_hedges(t, ["gb_et_time_limits"])
    assert n == 2 and "myself" not in out and "transitional" not in out
    assert "s.108" in out and "effective date of termination" in out  # genuine uncertainty and fact checks kept
    assert dc.drop_verified_hedges(t, [])[1] == 0  # nothing removed when no rule was verified this turn
    assert dc.claim_rests_on_verified("Current law (checked): 6 months less one day (SI 2026/954).", ["gb_et_time_limits"])
    assert not dc.claim_rests_on_verified("Current law (checked): 12 months (Employment Rights Act 2025).", ["gb_et_time_limits"])


def test_rule_applies_to_dates_not_hardcoded():
    import sys
    sys.path.insert(0, "/app/backend")
    import date_guard
    c = [{"type": "employment_tribunal", "event_date": "2026-12-15"}]
    assert date_guard.validate(c, "I was unfairly dismissed. My employment ended on 15 December 2026.")[0]
    from datetime import date
    import deadline_calc as dc
    assert dc._months_less_day(date(2026, 9, 20), 3) == date(2026, 12, 19)
    assert dc._months_less_day(date(2026, 12, 15), 6) == date(2027, 6, 14)
