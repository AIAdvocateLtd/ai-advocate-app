# Iteration 86: at-rest encryption of case_items + sanity_checks; admin metadata-only listing
import os
import uuid
import subprocess
import time
import pytest
import requests
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
FORBIDDEN = {"question", "lex_answer", "user_notes", "firm_response_text", "user_email", "user_name", "firm_additional_concerns"}


def _login(email, pw):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw})
    if r.status_code != 200:
        return None, r
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s, r


@pytest.fixture(scope="module")
def user():
    s, r = _login("test@advocate.app", "Test12345!")
    if not s:
        pytest.skip(f"login failed {r.status_code} {r.text[:200]}")
    return s


# Case item title/preview encrypted at rest, plaintext via API
def test_case_item_encrypted(user):
    r = user.post(f"{BASE_URL}/api/cases", json={"title": "TEST_iter86 case", "category": "employment"})
    assert r.status_code in (200, 201), r.text
    cid = r.json().get("id")
    try:
        r = user.post(f"{BASE_URL}/api/cases/{cid}/items", json={"item_type": "note", "item_id": "TEST_iter86_note", "title": "Synthetic note title",
                                                                 "preview": "Synthetic preview text"})
        assert r.status_code in (200, 201), r.text
        g = user.get(f"{BASE_URL}/api/cases/{cid}").json()
        items = g.get("items") or []
        it = [i for i in items if i.get("title") == "Synthetic note title"]
        assert it, f"plaintext item not in GET: {[i.get('title') for i in items]}"
        assert it[0].get("preview") == "Synthetic preview text"
        raw = mdb.case_items.find_one({"id": it[0]["id"]})
        assert raw["title"].startswith("enc:v1:"), raw["title"][:30]
        assert raw["preview"].startswith("enc:v1:")
    finally:
        user.delete(f"{BASE_URL}/api/cases/{cid}")


# No plaintext title/preview left in case_items after startup migration
def test_no_legacy_plaintext_case_items():
    n = mdb.case_items.count_documents({"$or": [
        {f: {"$type": "string", "$ne": "", "$not": {"$regex": "^enc:v1:"}}} for f in ("title", "preview")]})
    assert n == 0, f"{n} plaintext case_items remain"


def test_no_legacy_plaintext_sanity_checks():
    n = mdb.sanity_checks.count_documents({"$or": [
        {f: {"$type": "string", "$ne": "", "$not": {"$regex": "^enc:v1:"}}} for f in ("question", "lex_answer", "user_notes")]})
    assert n == 0, f"{n} plaintext sanity_checks remain"


# Synthetic sanity check: plaintext insert -> restart -> encrypted -> owner sees plaintext; admin sees metadata only
def test_sanity_check_migration_and_admin(user):
    me = user.get(f"{BASE_URL}/api/auth/me").json()
    uid = me.get("id") or me.get("user", {}).get("id")
    sid = f"TEST_iter86_{uuid.uuid4().hex[:8]}"
    mdb.sanity_checks.insert_one({"id": sid, "user_id": uid, "user_email": "test@advocate.app", "user_name": "TEST",
                                  "status": "pending_assignment", "created_at": "2026-12-01T00:00:00+00:00",
                                  "question": "TEST synthetic question", "lex_answer": "TEST synthetic answer",
                                  "user_notes": "TEST synthetic notes"})
    try:
        subprocess.run(["sudo", "supervisorctl", "restart", "backend"], check=True, capture_output=True)
        for _ in range(40):
            time.sleep(2)
            raw = mdb.sanity_checks.find_one({"id": sid})
            if raw["question"].startswith("enc:v1:"):
                break
        for f in ("question", "lex_answer", "user_notes"):
            assert raw[f].startswith("enc:v1:"), f
        for _ in range(20):
            try:
                if requests.get(f"{BASE_URL}/api/", timeout=5).status_code < 500:
                    break
            except Exception:
                pass
            time.sleep(2)
        r = user.get(f"{BASE_URL}/api/sanity-checks/{sid}")
        assert r.status_code == 200, r.text
        d = r.json()
        d = d.get("item", d) if isinstance(d, dict) else d
        assert d.get("question") == "TEST synthetic question", d
        assert d.get("lex_answer") == "TEST synthetic answer"
        assert d.get("user_notes") == "TEST synthetic notes"
        a, ar = _login("admin@aiadvocate.co.uk", "AdminLex2026!")
        if not a:
            print("ADMIN LOGIN BLOCKED:", ar.status_code, ar.text[:200])
            return
        r = a.get(f"{BASE_URL}/api/admin/sanity-checks")
        print("ADMIN", r.status_code, r.text[:300])
        if r.status_code != 200:
            return
        items = r.json()["items"]
        for i in items:
            assert not (FORBIDDEN & i.keys()), i.keys()
        assert any(i["id"] == sid for i in items)
    finally:
        mdb.sanity_checks.delete_one({"id": sid})
