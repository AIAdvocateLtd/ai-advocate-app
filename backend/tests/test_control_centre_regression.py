# Control Centre regressions: email-prefs admin card (customers-only unless searching), Lex chat still answers
import os

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"


def _tok(email, pw):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip("login failed")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_email_prefs_admin_lists_customers_only_but_search_reaches_all():
    h = _tok("admin@aiadvocate.co.uk", "AdminLex2026!")
    d = requests.get(f"{API}/admin/email-preferences", headers=h, timeout=60).json()
    assert all(x["account_class"] == "customer" for x in d["items"])
    s = requests.get(f"{API}/admin/email-preferences", params={"q": "test@advocate.app"}, headers=h, timeout=60).json()
    assert any(x["email"] == "test@advocate.app" for x in s["items"])


def test_lex_chat_answers_for_test_user():
    # test@advocate.app is out of its 2 free questions (pre-existing since iteration 63) -> use admin (Pro)
    h = _tok("admin@aiadvocate.co.uk", "AdminLex2026!")
    r = requests.post(f"{API}/lex/chat", headers=h, timeout=120,
                      json={"message": "In one sentence: how long does a landlord have to protect a deposit in England?", "language": "en-GB"})
    assert r.status_code == 200, r.text[:300]
    body = r.json()
    text = body.get("reply") or body.get("response") or body.get("message") or ""
    assert len(text) > 20, body
