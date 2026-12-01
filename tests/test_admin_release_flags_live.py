# Release switches (Control Centre card) — admin/non-admin gating + validation of /api/admin/release-flags.
# Non-destructive: only reads flags, and posts invalid/unknown flags (no real flag changes here).
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
ELIGIBLE = ["lex_phase1", "lex_phase3", "phase4", "family_law", "safeguarding"]
RESTRICTED = ["restricted_data_guard", "case_intel_phase2", "multilingual_lex", "safety_translations"]


def _login(email, pw):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}: {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def admin_h():
    return _login("admin@aiadvocate.co.uk", "AdminLex2026!")


@pytest.fixture(scope="module")
def pro_h():
    return _login("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")


# Admin read
def test_admin_get_flags(admin_h):
    r = requests.get(f"{BASE_URL}/api/admin/release-flags", headers=admin_h, timeout=30)
    assert r.status_code == 200
    d = r.json()
    for f in ELIGIBLE + RESTRICTED:
        assert f in d
    assert "_id" not in str(d)


# Non-admin gating
def test_non_admin_get_403(pro_h):
    r = requests.get(f"{BASE_URL}/api/admin/release-flags", headers=pro_h, timeout=30)
    assert r.status_code == 403


def test_non_admin_post_403(pro_h):
    r = requests.post(f"{BASE_URL}/api/admin/release-flags", headers=pro_h,
                      json={"flag": "safeguarding", "enabled": False}, timeout=30)
    assert r.status_code == 403


def test_unauth_get_401():
    r = requests.get(f"{BASE_URL}/api/admin/release-flags", timeout=30)
    assert r.status_code in (401, 403)


# Validation
def test_unknown_flag_400(admin_h):
    r = requests.post(f"{BASE_URL}/api/admin/release-flags", headers=admin_h,
                      json={"flag": "TEST_bogus", "enabled": True}, timeout=30)
    assert r.status_code == 400


def test_paid_flag_not_switchable(admin_h):
    r = requests.post(f"{BASE_URL}/api/admin/release-flags", headers=admin_h,
                      json={"flag": "apply_paid", "enabled": True}, timeout=30)
    assert r.status_code == 400


def test_missing_enabled_422(admin_h):
    r = requests.post(f"{BASE_URL}/api/admin/release-flags", headers=admin_h,
                      json={"flag": "safeguarding"}, timeout=30)
    assert r.status_code == 422
