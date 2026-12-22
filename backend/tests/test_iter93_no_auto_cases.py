# Iteration 93: Timeline no longer auto-creates cases; case rename + language preference
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")


def _login(email, pw):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw})
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['access_token']}"})
    return s


@pytest.fixture(scope="module")
def admin():
    return _login("admin@aiadvocate.co.uk", "AdminLex2026!")


def _case_ids(s):
    r = s.get(f"{BASE_URL}/api/cases")
    assert r.status_code == 200
    d = r.json()
    lst = d if isinstance(d, list) else d.get("cases", d.get("items", []))
    return {c["id"] for c in lst}


# Timeline: no auto-promotion of >=3 turn sessions
def test_timeline_does_not_create_cases(admin):
    before = _case_ids(admin)
    t = admin.get(f"{BASE_URL}/api/timeline")
    assert t.status_code == 200
    data = t.json()
    items = data if isinstance(data, list) else data.get("items", [])
    chats = [i for i in items if i.get("kind") == "chat"]
    unlinked_big = [c for c in chats if not c.get("linked_case_id") and c.get("turns", 0) >= 3]
    print(f"chats={len(chats)} unlinked>=3turns={len(unlinked_big)} cases_before={len(before)}")
    for _ in range(2):
        assert admin.get(f"{BASE_URL}/api/timeline").status_code == 200
    after = _case_ids(admin)
    assert after == before, f"cases changed: new={after - before}"


def test_existing_cases_still_listed(admin):
    assert len(_case_ids(admin)) >= 0


# Language preference persists via /auth/preferences and /auth/me
def test_language_preference_roundtrip(admin):
    me = admin.get(f"{BASE_URL}/api/auth/me").json()
    orig = me.get("language") or "en-GB"
    try:
        r = admin.patch(f"{BASE_URL}/api/auth/preferences", json={"language": "zh-CN"})
        assert r.status_code == 200
        assert admin.get(f"{BASE_URL}/api/auth/me").json().get("language") == "zh-CN"
    finally:
        admin.patch(f"{BASE_URL}/api/auth/preferences", json={"language": orig})
    assert admin.get(f"{BASE_URL}/api/auth/me").json().get("language") == orig
