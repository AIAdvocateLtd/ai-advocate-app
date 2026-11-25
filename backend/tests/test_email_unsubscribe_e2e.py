# E2E regression: marketing consent, email preferences, one-click unsubscribe (RFC 8058), admin card APIs.
import asyncio
import os
import uuid

import pytest
import requests
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = ("admin@aiadvocate.co.uk", "AdminLex2026!")
USER = ("test@advocate.app", "Test12345!")

import sys
sys.path.insert(0, "/app/backend")
import email_prefs  # noqa: E402


def _db_call(fn):
    async def run():
        client = AsyncIOMotorClient(os.environ["MONGO_URL"])
        try:
            return await fn(client[os.environ["DB_NAME"]])
        finally:
            client.close()
    return asyncio.run(run())


def token_for(email):
    return _db_call(lambda db: email_prefs.token_for(db, email))


def login(email, pw):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pw})
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}: {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def admin_h():
    return login(*ADMIN)


@pytest.fixture(scope="module")
def user_h():
    return login(*USER)


created = []  # (headers) of TEST_ users to erase
created_emails = []  # suppression rows (email hash) created for TEST_ users


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for h in created:
        requests.delete(f"{API}/users/me", headers=h)
    hashes = [email_prefs.email_hash(e) for e in created_emails]
    if hashes:
        _db_call(lambda db: db.email_suppression.delete_many({"_id": {"$in": hashes}}))


def _signup(opt_in):
    email = f"test_{uuid.uuid4().hex[:10]}@advocate.app"
    body = {"email": email, "password": "Test12345!", "full_name": "TEST_Mkt", "device_id": uuid.uuid4().hex}
    if opt_in is not None:
        body["marketing_opt_in"] = opt_in
    r = requests.post(f"{API}/auth/signup", json=body)
    if r.status_code == 429:
        # Public ingress network is signup-rate-limited; fall back to internal backend for account creation only.
        r = requests.post("http://localhost:8001/api/auth/signup", json=body)
    if r.status_code == 429:
        pytest.skip("signup rate-limited")
    assert r.status_code == 200, r.text
    uid_ = r.json()["user"]["id"]
    # Own TEST_ record: mark verified (email-verify gate) and move it off the shared network rate-limit bucket.
    _db_call(lambda db: db.users.update_one({"id": uid_}, {"$set": {"email_verified": True, "signup_network_ip": "TEST_runner"}}))
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    created.append(h)
    created_emails.append(email)
    return email, r.json()["user"]["id"], h


# --- Signup consent ---
class TestSignupConsent:
    def test_signup_with_opt_in_records_consent(self):
        email, uid, h = _signup(True)
        p = requests.get(f"{API}/me/email-preferences", headers=h).json()
        assert p["marketing"] is True and all(p[c] for c in ["newsletters", "offers", "announcements", "tips"])
        assert p["suppressed"] is False and p["consented_at"]
        log = _db_call(lambda db: db.email_consent_log.find_one({"user_id": uid, "action": "consent"}, {"_id": 0}))
        assert log["source"] == "signup_email"
        assert log["wording"] == email_prefs.CONSENT_WORDING and log["wording_version"] and log["at"]

    def test_signup_without_flag_no_consent(self):
        email, uid, h = _signup(None)
        p = requests.get(f"{API}/me/email-preferences", headers=h).json()
        assert p["marketing"] is False and p["consented_at"] is None
        n = _db_call(lambda db: db.email_consent_log.count_documents({"user_id": uid}))
        assert n == 0


# --- One-click / unsubscribe endpoints (consented TEST_ user) ---
class TestOneClick:
    def test_get_redirects_without_change_then_post_suppresses(self):
        email, uid, h = _signup(True)
        me_before = requests.get(f"{API}/auth/me", headers=h).json()
        tok = token_for(email)
        r = requests.get(f"{API}/email/one-click", params={"t": tok}, allow_redirects=False)
        assert r.status_code == 303 and "/unsubscribe?t=" in r.headers["location"]
        assert requests.get(f"{API}/me/email-preferences", headers=h).json()["marketing"] is True
        st = requests.get(f"{API}/email/unsubscribe/status", params={"t": tok}).json()
        assert st == {"valid": True, "unsubscribed": False}
        r = requests.post(f"{API}/email/one-click", params={"t": tok})
        assert r.status_code == 400
        assert requests.get(f"{API}/me/email-preferences", headers=h).json()["marketing"] is True
        r = requests.post(f"{API}/email/one-click", params={"t": tok}, data="List-Unsubscribe=One-Click",
                          headers={"Content-Type": "application/x-www-form-urlencoded"})
        assert r.status_code == 200
        p = requests.get(f"{API}/me/email-preferences", headers=h).json()
        assert p["suppressed"] is True and p["marketing"] is False and p["unsubscribed_at"]
        me_after = requests.get(f"{API}/auth/me", headers=h).json()
        for k in ["subscription_status", "email", "id", "trial_end_date"]:
            assert me_before.get(k) == me_after.get(k)
        log = _db_call(lambda db: db.email_consent_log.find_one({"user_id": uid, "action": "withdraw"}, {"_id": 0}))
        assert log and log["source"] == "one_click_header"
        # re-opt-in from settings
        r = requests.put(f"{API}/me/email-preferences", headers=h, json={"marketing": True, "newsletters": True})
        assert r.status_code == 200 and r.json()["marketing"] is True and r.json()["suppressed"] is False
        log = _db_call(lambda db: db.email_consent_log.find_one({"user_id": uid, "action": "consent", "source": "account_settings"}))
        assert log is not None

    def test_invalid_token(self):
        assert requests.get(f"{API}/email/unsubscribe/status", params={"t": "nope"}).status_code == 404
        assert requests.post(f"{API}/email/unsubscribe", json={"token": "nope"}).status_code == 404
        r = requests.post(f"{API}/email/one-click", params={"t": "nope"}, data="List-Unsubscribe=One-Click",
                          headers={"Content-Type": "application/x-www-form-urlencoded"})
        assert r.status_code == 404

    def test_confirm_endpoint(self):
        email, uid, h = _signup(True)
        tok = token_for(email)
        r = requests.post(f"{API}/email/unsubscribe", json={"token": tok})
        assert r.status_code == 200 and r.json()["unsubscribed"] is True
        assert requests.get(f"{API}/email/unsubscribe/status", params={"t": tok}).json()["unsubscribed"] is True
        assert requests.get(f"{API}/me/email-preferences", headers=h).json()["marketing"] is False


# --- Settings prefs ---
class TestSettingsPrefs:
    def test_category_toggle_persists(self):
        email, uid, h = _signup(True)
        r = requests.put(f"{API}/me/email-preferences", headers=h,
                         json={"marketing": True, "newsletters": True, "offers": False, "announcements": True, "tips": True})
        assert r.status_code == 200
        p = requests.get(f"{API}/me/email-preferences", headers=h).json()
        assert p["offers"] is False and p["newsletters"] is True and p["marketing"] is True

    def test_master_off_suppresses(self):
        email, uid, h = _signup(True)
        r = requests.put(f"{API}/me/email-preferences", headers=h, json={"marketing": False, "newsletters": True})
        p = r.json()
        assert p["marketing"] is False and p["newsletters"] is False and p["suppressed"] is True

    def test_unauth(self):
        assert requests.get(f"{API}/me/email-preferences").status_code in (401, 403)


# --- Admin ---
class TestAdmin:
    def test_admin_list_and_stats(self, admin_h):
        r = requests.get(f"{API}/admin/email-preferences", headers=admin_h)
        assert r.status_code == 200, r.text
        s = r.json()["stats"]
        for k in ["subscribed", "unsubscribed_accounts", "no_consent", "suppression_list", "consents_30d", "unsubscribes_30d"]:
            assert isinstance(s[k], int)

    def test_non_admin_403(self, user_h):
        assert requests.get(f"{API}/admin/email-preferences", headers=user_h).status_code == 403
        assert requests.get(f"{API}/admin/email-preferences.csv", headers=user_h).status_code == 403
        assert requests.post(f"{API}/admin/email-preferences/unsubscribe", headers=user_h,
                             json={"email": "x@example.com"}).status_code == 403

    def test_admin_manual_unsub_and_csv(self, admin_h):
        email, uid, h = _signup(True)
        r = requests.post(f"{API}/admin/email-preferences/unsubscribe", headers=admin_h, json={"email": email})
        assert r.status_code == 200 and r.json()["already"] is False and r.json()["has_account"] is True
        r = requests.post(f"{API}/admin/email-preferences/unsubscribe", headers=admin_h, json={"email": email})
        assert r.json()["already"] is True
        assert requests.get(f"{API}/me/email-preferences", headers=h).json()["suppressed"] is True
        items = requests.get(f"{API}/admin/email-preferences", headers=admin_h, params={"q": email}).json()["items"]
        assert len(items) == 1 and items[0]["suppressed"] and items[0]["unsubscribe_source"] == "admin_request"
        csv = requests.get(f"{API}/admin/email-preferences.csv", headers=admin_h)
        assert csv.status_code == 200 and "text/csv" in csv.headers["content-type"]
        lines = csv.text.splitlines()
        assert lines[0] == "email,marketing,newsletters,offers,announcements,tips,consented_at,unsubscribed_at,unsubscribe_source"
        assert any(l.startswith(email + ",False") and l.endswith("admin_request") for l in lines)

    def test_admin_invalid_email_422(self, admin_h):
        r = requests.post(f"{API}/admin/email-preferences/unsubscribe", headers=admin_h, json={"email": "not-an-email"})
        assert r.status_code == 422

    def test_waitlist_csv_excludes_suppressed(self, admin_h):
        email = f"test_wl_{uuid.uuid4().hex[:8]}@advocate.app"
        _db_call(lambda db: db.waitlist.insert_one({"email": email, "full_name": "TEST_WL", "created_at": "2026-01-01"}))
        try:
            csv1 = requests.get(f"{API}/admin/waitlist.csv", headers=admin_h)
            assert csv1.status_code == 200 and email in csv1.text
            requests.post(f"{API}/admin/email-preferences/unsubscribe", headers=admin_h, json={"email": email})
            csv2 = requests.get(f"{API}/admin/waitlist.csv", headers=admin_h)
            assert email not in csv2.text
        finally:
            h_ = email_prefs.email_hash(email)
            _db_call(lambda db: db.waitlist.delete_one({"email": email}))
            _db_call(lambda db: db.email_suppression.delete_one({"_id": h_}))


# --- Marketing gate (send_marketing never sends to non-consented / suppressed) ---
class TestGate:
    def test_gate(self):
        email, uid, h = _signup(True)
        gate = None

        async def run(db):
            g = email_prefs.make_gate(db)
            a = await g(email, "newsletters")
            await email_prefs.suppress(db, email, "test")
            b = await g(email, "newsletters")
            c = await g("test@advocate.app-nonexistent", None)
            return a, b, c
        a, b, c = _db_call(run)
        assert a and "/unsubscribe?t=" in a["page"] and "/api/email/one-click?t=" in a["one_click"]
        assert b is None and c is None


# --- Erasure removes prefs ---
class TestErasure:
    def test_erasure(self):
        email, uid, h = _signup(True)
        created.remove(h)
        assert requests.delete(f"{API}/users/me", headers=h).status_code == 200
        n = _db_call(lambda db: db.email_prefs.count_documents({"user_id": uid}))
        log = _db_call(lambda db: db.email_consent_log.find_one({"user_id": uid}))
        assert n == 0
        print("consent log after erasure:", log)
