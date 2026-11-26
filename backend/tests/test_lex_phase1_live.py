# Lex 2.0 Phase 1 (preview) live API checks: logins, practice session ownership, empty-timeline summarise guard.
import os
import asyncio
import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")

ACCOUNTS = {
    "free": ("qa.free.preview@aiadvocate.co.uk", "QaPreview2026!free"),
    "plus": ("qa.plus.preview@aiadvocate.co.uk", "QaPreview2026!plus"),
    "pro": ("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro"),
    "admin": ("admin@aiadvocate.co.uk", "AdminLex2026!"),
}
_TOK = {}


def token(kind):
    if kind not in _TOK:
        e, p = ACCOUNTS[kind]
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": e, "password": p}, timeout=30)
        if r.status_code != 200:
            pytest.skip(f"login failed for {kind}: {r.status_code}")
        _TOK[kind] = (r.json()["access_token"], r.json()["user"])
    return _TOK[kind]


def H(kind):
    return {"Authorization": f"Bearer {token(kind)[0]}"}


# --- Regression: login + core list endpoints
@pytest.mark.parametrize("kind", ["free", "plus", "pro", "admin"])
def test_login_and_me(kind):
    tok, user = token(kind)
    assert isinstance(tok, str) and len(tok) > 20
    assert user["email"] == ACCOUNTS[kind][0]
    r = requests.get(f"{BASE_URL}/api/auth/me", headers=H(kind), timeout=30)
    assert r.status_code == 200 and r.json().get("email") == ACCOUNTS[kind][0]


def test_cases_list_loads():
    r = requests.get(f"{BASE_URL}/api/cases", headers=H("pro"), timeout=30)
    assert r.status_code == 200


# --- Timeline summarise on empty case: 400, no AI call
def test_timeline_summarise_empty_case_400():
    r = requests.post(f"{BASE_URL}/api/cases", headers=H("pro"), json={"name": "TEST_empty_case_p1"}, timeout=30)
    assert r.status_code == 200
    cid = r.json()["id"]
    try:
        s = requests.post(f"{BASE_URL}/api/cases/{cid}/timeline/summarise", headers=H("pro"), timeout=60)
        assert s.status_code == 400, s.text
        assert "No events" in s.json().get("detail", "")
    finally:
        requests.delete(f"{BASE_URL}/api/cases/{cid}", headers=H("pro"), timeout=30)


def test_timeline_summarise_other_users_case_blocked():
    r = requests.post(f"{BASE_URL}/api/cases", headers=H("pro"), json={"name": "TEST_owner_case_p1"}, timeout=30)
    cid = r.json()["id"]
    try:
        s = requests.post(f"{BASE_URL}/api/cases/{cid}/timeline/summarise", headers=H("plus"), timeout=60)
        assert s.status_code in (403, 404), s.text
    finally:
        requests.delete(f"{BASE_URL}/api/cases/{cid}", headers=H("pro"), timeout=30)


# --- Practice: invalid role rejected; free tier blocked (no AI call)
def test_practice_unknown_role_400():
    r = requests.post(f"{BASE_URL}/api/lex/practice", headers=H("plus"), json={"role": "nope", "message": "Begin."}, timeout=30)
    assert r.status_code == 400


def test_practice_free_tier_402():
    r = requests.post(f"{BASE_URL}/api/lex/practice", headers=H("free"),
                      json={"role": "small_claims_judge", "message": "Begin."}, timeout=30)
    assert r.status_code == 402


def _latest_practice_session(email):
    from motor.motor_asyncio import AsyncIOMotorClient

    async def go():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        u = await db.users.find_one({"email": email}, {"id": 1})
        s = await db.practice_sessions.find({"user_id": u["id"]}, {"_id": 0}).sort("created_at", -1).to_list(1)
        return s[0] if s else None
    return asyncio.run(go())


# --- Practice: another user's session_id must not be reused (1 AI call)
def test_practice_foreign_session_not_reused():
    other = _latest_practice_session(ACCOUNTS["plus"][0])
    if not other:
        pytest.skip("no plus practice session to borrow")
    r = requests.post(f"{BASE_URL}/api/lex/practice", headers=H("pro"),
                      json={"role": "police_uk", "message": "Begin.", "session_id": other["session_id"],
                            "facts": "TEST_ fictional: questioned about a minor shoplifting allegation"}, timeout=120)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["session_id"] != other["session_id"]
    assert d["role"] == "police_uk"
    assert "450" not in d["response"] and "Smith" not in d["response"]  # nothing from the other user's facts
    assert d["response"].startswith("*Practice session with Lex")
