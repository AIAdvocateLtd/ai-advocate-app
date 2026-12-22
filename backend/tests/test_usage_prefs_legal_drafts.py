# Iteration 97: Usage preferences (onboarding + admin KPI card), Terms/Privacy v2.0 drafts (admin only), current Terms unchanged
import os
import pytest
import requests
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
TEST_EMAIL, TEST_PW = "test@advocate.app", "Test12345!"
ADMIN_EMAIL, ADMIN_PW = "admin@aiadvocate.co.uk", "AdminLex2026!"


def _login(email, pw):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code} {r.text[:200]}")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def user_h():
    return _login(TEST_EMAIL, TEST_PW)


@pytest.fixture(scope="module")
def admin_h():
    return _login(ADMIN_EMAIL, ADMIN_PW)


@pytest.fixture(scope="module")
def db():
    c = MongoClient(os.environ["MONGO_URL"])
    return c[os.environ["DB_NAME"]]


# --- PATCH /auth/preferences usage_preference ---
class TestUsagePreferencePatch:
    def test_set_each_value_persists_no_tier_change(self, user_h):
        before = requests.get(f"{BASE_URL}/api/auth/me", headers=user_h).json()
        for v in ("personal", "business", "skip", "both"):
            r = requests.patch(f"{BASE_URL}/api/auth/preferences", json={"usage_preference": v}, headers=user_h)
            assert r.status_code == 200
            me = requests.get(f"{BASE_URL}/api/auth/me", headers=user_h).json()
            assert me.get("usage_preference") == v
            assert me.get("tier") == before.get("tier")

    def test_invalid_value_ignored(self, user_h):
        r = requests.patch(f"{BASE_URL}/api/auth/preferences", json={"usage_preference": "enterprise"}, headers=user_h)
        assert r.status_code == 200
        me = requests.get(f"{BASE_URL}/api/auth/me", headers=user_h).json()
        assert me.get("usage_preference") == "both"

    def test_tier_not_patchable(self, user_h):
        requests.patch(f"{BASE_URL}/api/auth/preferences", json={"usage_preference": "both", "tier": "pro"}, headers=user_h)
        me = requests.get(f"{BASE_URL}/api/auth/me", headers=user_h).json()
        assert me.get("tier") != "pro"


# --- Admin usage-preferences KPI ---
class TestUsagePrefsAdmin:
    def test_unauth_401(self):
        assert requests.get(f"{BASE_URL}/api/admin/control/usage-preferences").status_code == 401

    def test_non_admin_403(self, user_h):
        assert requests.get(f"{BASE_URL}/api/admin/control/usage-preferences", headers=user_h).status_code in (401, 403)

    def test_shape_and_math(self, admin_h):
        r = requests.get(f"{BASE_URL}/api/admin/control/usage-preferences", headers=admin_h)
        assert r.status_code == 200, r.text
        d = r.json()
        c = d["counts"]
        resp = c["personal"] + c["business"] + c["both"]
        assert d["respondents"] == resp
        assert d["not_answered"] == d["total_customers"] - resp - c["skip"]
        assert d["business_or_both"] == c["business"] + c["both"]
        assert "denominator" in d and "Skip" in d["denominator"]
        assert d["not_answered"] >= 0

    def test_test_account_excluded_and_live_update(self, admin_h, user_h, db):
        u = db.users.find_one({"email": TEST_EMAIL})
        orig_cls, orig_pref = u.get("account_class"), u.get("usage_preference")
        base = requests.get(f"{BASE_URL}/api/admin/control/usage-preferences", headers=admin_h).json()
        # changing a test account preference must not affect counts
        requests.patch(f"{BASE_URL}/api/auth/preferences", json={"usage_preference": "business"}, headers=user_h)
        d1 = requests.get(f"{BASE_URL}/api/admin/control/usage-preferences", headers=admin_h).json()
        assert d1["counts"] == base["counts"] and d1["total_customers"] == base["total_customers"]
        try:
            db.users.update_one({"email": TEST_EMAIL}, {"$set": {"account_class": "customer"}})
            d2 = requests.get(f"{BASE_URL}/api/admin/control/usage-preferences", headers=admin_h).json()
            assert d2["total_customers"] == base["total_customers"] + 1
            assert d2["counts"]["business"] == base["counts"]["business"] + 1
            requests.patch(f"{BASE_URL}/api/auth/preferences", json={"usage_preference": "personal"}, headers=user_h)
            d3 = requests.get(f"{BASE_URL}/api/admin/control/usage-preferences", headers=admin_h).json()
            assert d3["counts"]["personal"] == base["counts"]["personal"] + 1
            assert d3["counts"]["business"] == base["counts"]["business"]
        finally:
            db.users.update_one({"email": TEST_EMAIL}, {"$set": {"account_class": orig_cls, "usage_preference": orig_pref or "both"}})
        assert db.users.find_one({"email": TEST_EMAIL})["account_class"] == orig_cls


# --- Legal drafts (admin only) ---
class TestLegalDrafts:
    def test_unauth_401(self):
        assert requests.get(f"{BASE_URL}/api/admin/control/legal-drafts").status_code == 401

    def test_non_admin_forbidden(self, user_h):
        assert requests.get(f"{BASE_URL}/api/admin/control/legal-drafts", headers=user_h).status_code in (401, 403)

    def test_list_six(self, admin_h):
        d = requests.get(f"{BASE_URL}/api/admin/control/legal-drafts", headers=admin_h).json()
        assert len(d["files"]) == 6
        assert "TERMS_v2.0_EN.md" in d["files"]

    def test_view_one(self, admin_h):
        d = requests.get(f"{BASE_URL}/api/admin/control/legal-drafts", params={"name": "TERMS_v2.0_EN.md"}, headers=admin_h).json()
        assert len(d["text"]) > 200

    @pytest.mark.parametrize("bad", ["../server.py", "..%2Fserver.py", "/etc/passwd", "TERMS_v2.0_EN", ".env"])
    def test_traversal_404(self, admin_h, bad):
        r = requests.get(f"{BASE_URL}/api/admin/control/legal-drafts", params={"name": bad}, headers=admin_h)
        assert r.status_code == 404


# --- Current customer Terms unchanged ---
class TestCurrentTerms:
    def test_terms_current(self):
        r = requests.get(f"{BASE_URL}/api/legal/terms", params={"language": "en-GB"})
        assert r.status_code == 200
        body = str(r.json())
        assert "Mandatory Arbitration" in body
        assert "2 lifetime Lex questions" in body
        assert "v2.0" not in body or "DRAFT" not in body.upper()
