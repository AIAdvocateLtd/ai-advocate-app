# Customer AI spend endpoint (Control Centre Advanced) — auth + shape checks (no paid AI)
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().rstrip("/")
EP = f"{BASE_URL}/api/admin/control/customer-spend"


def _login(email, pw):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    d = r.json()
    return d.get("token") or d.get("access_token")


@pytest.fixture(scope="module")
def admin_token():
    return _login("admin@aiadvocate.co.uk", "AdminLex2026!")


@pytest.fixture(scope="module")
def pro_token():
    return _login("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")


def test_no_auth_rejected():
    r = requests.get(EP, timeout=30)
    assert r.status_code in (401, 403)


def test_non_admin_rejected(pro_token):
    r = requests.get(EP, headers={"Authorization": f"Bearer {pro_token}"}, timeout=30)
    assert r.status_code in (401, 403)


def test_admin_shape(admin_token):
    r = requests.get(EP, headers={"Authorization": f"Bearer {admin_token}"}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    for k in ("customers", "customer_total_30d_gbp", "testing_internal_30d_gbp", "background_30d_gbp", "note"):
        assert k in d
    assert isinstance(d["customers"], list)
    assert isinstance(d["customer_total_30d_gbp"], (int, float))
    assert "estimat" in d["note"].lower()
    for c in d["customers"]:
        for k in ("user_id", "email", "tier", "today_gbp", "d7_gbp", "d30_gbp", "period_gbp", "requests_30d",
                  "successful_30d", "avg_per_request_gbp", "by_model", "by_feature", "monthly_revenue_net_gbp",
                  "est_contribution_30d_gbp", "first_week", "account_class"):
            assert k in c, k
        assert "_id" not in c
        assert c["account_class"] not in ("test", "demo", "internal")
    assert abs(sum(c["d30_gbp"] for c in d["customers"]) - d["customer_total_30d_gbp"]) < 0.05 or len(d["customers"]) == 50
    print("customers", len(d["customers"]), d["customer_total_30d_gbp"], d["testing_internal_30d_gbp"], d["background_30d_gbp"])
    print([(c["email"], c["tier"], c["account_class"], c["d30_gbp"]) for c in d["customers"][:10]])
