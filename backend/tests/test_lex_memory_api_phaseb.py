# Phase B Lex memory API: forgotten_terms, isolation, delete-one -> noexcerpt, allow-again, delete-all wiped_at
# Run with: python3 -m pytest --noconftest -o addopts="" tests/test_lex_memory_api_phaseb.py  (no AI calls; conftest blocks live-app HTTP)
import os
import uuid
from datetime import datetime, timezone

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
A = ("qa.memA.preview@aiadvocate.co.uk", "QaPreview2026!pro")
B = ("qa.memB.preview@aiadvocate.co.uk", "QaPreview2026!pro")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _login(cred):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": cred[0], "password": cred[1]}, timeout=30)
    if r.status_code != 200 or "access_token" not in r.json():
        pytest.skip(f"login failed {cred[0]}: {r.status_code} {r.text[:200]}")
    s.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    s.uid = r.json()["user"]["id"]
    return s


@pytest.fixture(scope="module")
def a():
    return _login(A)


@pytest.fixture(scope="module")
def b():
    return _login(B)


def _insert_note(uid, sid, text="TEST_ note"):
    import sys
    sys.path.insert(0, "/app/backend")
    from app_crypto import encrypt_text  # same encryption the app uses
    rid = "TEST_" + str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    db.lex_memory.insert_one({"id": rid, "user_id": uid, "workspace": "personal", "kind": "other", "status": "customer_stated",
                              "subject_enc": encrypt_text("account holder"), "matter_enc": encrypt_text("TEST_ matter"),
                              "matter_key": "test_matter", "text_enc": encrypt_text(text), "topic": "other",
                              "source": {"type": "conversation", "session_id": sid, "case_id": None},
                              "created_at": now, "updated_at": now})
    return rid


def test_get_memory_has_forgotten_terms(a):
    r = a.get(f"{BASE_URL}/api/memory")
    assert r.status_code == 200
    d = r.json()
    assert "forgotten_terms" in d["settings"] and isinstance(d["settings"]["forgotten_terms"], list)
    assert isinstance(d["items"], list)
    assert d["settings"]["available"] is True


def test_isolation_patch_delete_other_users_note(a, b):
    rid = _insert_note(a.uid, "TEST_sess_iso")
    try:
        assert b.patch(f"{BASE_URL}/api/memory/{rid}", json={"text": "hijack"}).status_code == 404
        assert b.delete(f"{BASE_URL}/api/memory/{rid}").status_code == 404
        assert db.lex_memory.find_one({"id": rid, "user_id": a.uid}) is not None
        ids = [i["id"] for i in b.get(f"{BASE_URL}/api/memory").json()["items"]]
        assert rid not in ids
    finally:
        db.lex_memory.delete_one({"id": rid})


def test_delete_one_adds_noexcerpt(a):
    sid = "TEST_sess_" + uuid.uuid4().hex[:8]
    rid = _insert_note(a.uid, sid)
    try:
        r = a.delete(f"{BASE_URL}/api/memory/{rid}")
        assert r.status_code == 200 and r.json() == {"ok": True}
        assert a.delete(f"{BASE_URL}/api/memory/{rid}").status_code == 404
        ex = a.get(f"{BASE_URL}/api/memory/export")
        assert ex.status_code == 200
        assert sid in ex.json()["settings"]["noexcerpt_sessions"]
        assert rid not in [m["id"] for m in ex.json()["memories"]]
    finally:
        db.lex_memory.delete_one({"id": rid})
        db.users.update_one({"id": a.uid}, {"$pull": {"lex_memory.noexcerpt_sessions": sid}})
        db.deletion_ledger.delete_many({"id": {"$in": [rid, f"{a.uid}|noexcerpt_sessions|{sid}"]}})


def test_forgotten_allow_again_and_400(a):
    term = "test_zzq deposit"
    db.users.update_one({"id": a.uid}, {"$addToSet": {"lex_memory.forgotten_terms": term}})
    try:
        assert term in a.get(f"{BASE_URL}/api/memory").json()["settings"]["forgotten_terms"]
        bad = a.post(f"{BASE_URL}/api/memory/exclude", json={"forgotten": term, "excluded": True})
        assert bad.status_code == 400
        assert a.post(f"{BASE_URL}/api/memory/exclude", json={}).status_code == 400
        ok = a.post(f"{BASE_URL}/api/memory/exclude", json={"forgotten": term, "excluded": False})
        assert ok.status_code == 200 and ok.json() == {"excluded": False}
        assert term not in a.get(f"{BASE_URL}/api/memory").json()["settings"]["forgotten_terms"]
    finally:
        db.users.update_one({"id": a.uid}, {"$pull": {"lex_memory.forgotten_terms": term}})


def test_delete_all_sets_wiped_at_on_memB(b):
    rid = _insert_note(b.uid, "TEST_sess_wipe")
    try:
        r = b.delete(f"{BASE_URL}/api/memory")
        assert r.status_code == 200 and r.json()["deleted"] >= 1
        ex = b.get(f"{BASE_URL}/api/memory/export").json()
        assert ex["settings"].get("wiped_at")
        assert ex["memories"] == []
        assert db.lex_memory.find_one({"id": rid}) is None
    finally:
        db.lex_memory.delete_one({"id": rid})


def test_unauth_rejected():
    assert requests.get(f"{BASE_URL}/api/memory").status_code in (401, 403)
    assert requests.delete(f"{BASE_URL}/api/memory").status_code in (401, 403)
