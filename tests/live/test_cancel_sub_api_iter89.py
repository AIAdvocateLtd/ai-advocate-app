# Iter89: self-service cancellation API (live-safe: no Stripe objects are created or modified)
import os, uuid, pytest, requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().strip('"').rstrip("/")


def _login(email, pw):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def free_user():
    # existing free per-run test account (signup is rate-limited per network)
    return _login(os.environ.get("AIA_FREE_TEST_EMAIL", "test@advocate.app"), "Test12345!")


@pytest.fixture(scope="module")
def admin():
    return _login("admin@aiadvocate.co.uk", "AdminLex2026!")


# Customer cancel endpoints
class TestCustomerCancel:
    def test_cancel_info_non_subscriber_404(self, free_user):
        r = free_user.get(f"{BASE_URL}/api/subscription/cancel-info")
        assert r.status_code == 404
        assert "No subscription" in r.json().get("detail", "")

    def test_cancel_non_subscriber_404(self, free_user):
        r = free_user.post(f"{BASE_URL}/api/subscription/cancel", json={})
        assert r.status_code == 404

    def test_cancel_bad_reason_422(self, free_user):
        r = free_user.post(f"{BASE_URL}/api/subscription/cancel", json={"reason": "discount_please"})
        assert r.status_code == 422

    def test_cancel_requires_auth(self):
        r = requests.get(f"{BASE_URL}/api/subscription/cancel-info", timeout=30)
        assert r.status_code in (401, 403)


# Admin insights + webhook check
class TestAdmin:
    def test_cancellation_feedback_shape(self, admin):
        r = admin.get(f"{BASE_URL}/api/admin/control/cancellation-feedback")
        assert r.status_code == 200
        d = r.json()
        for k in ("total_90d", "total_all", "by_reason", "months", "comments"):
            assert k in d
        for c in d["comments"]:
            assert "email" not in c and "user_id" not in c

    def test_cancellation_feedback_non_admin_forbidden(self, free_user):
        r = free_user.get(f"{BASE_URL}/api/admin/control/cancellation-feedback")
        assert r.status_code in (401, 403)

    def test_webhook_check(self, admin):
        r = admin.get(f"{BASE_URL}/api/admin/billing/webhook-check")
        assert r.status_code == 200, r.text
        d = r.json()
        assert isinstance(d["endpoints"], list) and isinstance(d["missing"], list)
        print("WEBHOOK CHECK:", [(e["url"], e["livemode"], e["events"]) for e in d["endpoints"]], "missing:", d["missing"])

    def test_webhook_check_non_admin_forbidden(self, free_user):
        r = free_user.get(f"{BASE_URL}/api/admin/billing/webhook-check")
        assert r.status_code in (401, 403)
