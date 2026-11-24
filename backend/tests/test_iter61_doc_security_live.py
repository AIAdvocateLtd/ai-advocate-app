"""Iteration 61 live HTTP regression: doc security, Free lifetime allowance, Pro-only outcome, tiers highlights.
No paid AI calls (outcome 402 checks only; letter/record 429 before AI)."""
import json
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for ln in f:
            if ln.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = ln.split("=", 1)[1].strip().rstrip("/")
API = f"{BASE_URL}/api"
CREDS = {
    "pro": ("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro"),
    "plus": ("qa.plus.preview@aiadvocate.co.uk", "QaPreview2026!plus"),
    "free": ("qa.free.preview@aiadvocate.co.uk", "QaPreview2026!free"),
}
_TOK = {}


def tok(role):
    if role not in _TOK:
        e, p = CREDS[role]
        r = requests.post(f"{API}/auth/login", json={"email": e, "password": p}, timeout=30)
        if r.status_code != 200:
            pytest.skip(f"login {role} failed {r.status_code} {r.text[:200]}")
        _TOK[role] = r.json().get("token") or r.json().get("access_token")
    return {"Authorization": f"Bearer {_TOK[role]}"}


# Subscription tiers — updated Pro highlights
def test_tiers_highlights():
    r = requests.get(f"{API}/subscription/tiers", timeout=30)
    assert r.status_code == 200
    raw = json.dumps(r.json())
    for bad in ("King's Counsel", "King\\u2019s Counsel", "Priority AI processing", "Advanced document review"):
        assert bad not in raw, bad
    assert "up to 100 pages each" in raw
    assert "2 free Lex questions (lifetime" in raw


# Free lifetime 2-action policy: letters + record analysis
def test_free_used_up_legal_letter_429():
    r = requests.post(f"{API}/legal-letter", headers=tok("free"), json={
        "letter_type": "deposit", "your_name": "TEST_User", "recipient": "Landlord",
        "details": "My deposit was not returned after I moved out.", "tone": "firm", "language": "en-GB"}, timeout=60)
    assert r.status_code == 429, r.text[:300]
    assert "2 free Lex questions" in r.text


def test_free_used_up_record_analyze_429():
    r = requests.post(f"{API}/record/analyze", headers=tok("free"),
                      files={"audio": ("r.webm", b"x" * 200, "audio/webm")},
                      data={"language": "en-GB", "country": "GB"}, timeout=60)
    assert r.status_code == 429, r.text[:300]


# Outcome predictor Pro-only
@pytest.mark.parametrize("role", ["plus", "free"])
def test_outcome_predict_402(role):
    r = requests.post(f"{API}/outcome/predict", headers=tok(role),
                      json={"case_summary": "My landlord kept my deposit for six months without reason."}, timeout=60)
    assert r.status_code == 402, r.text[:300]


# Vault delete ownership + hard delete
def test_vault_delete_ownership():
    blob = "TEST_" + uuid.uuid4().hex
    r = requests.post(f"{API}/vault/items", headers=tok("pro"), json={
        "title": "TEST_vault_item", "file_b64": blob, "file_iv": "aabbcc", "file_size_bytes": 10}, timeout=30)
    assert r.status_code == 200, r.text[:300]
    iid = r.json()["id"]
    try:
        g = requests.get(f"{API}/vault/items/{iid}", headers=tok("pro"), timeout=30)
        assert g.status_code == 200 and g.json().get("file_b64") == blob
        assert requests.get(f"{API}/vault/items/{iid}", headers=tok("plus"), timeout=30).status_code == 404
        d = requests.delete(f"{API}/vault/items/{iid}", headers=tok("plus"), timeout=30)
        assert d.status_code == 404
        assert requests.get(f"{API}/vault/items/{iid}", headers=tok("pro"), timeout=30).status_code == 200
    finally:
        d = requests.delete(f"{API}/vault/items/{iid}", headers=tok("pro"), timeout=30)
    assert d.status_code == 200 and d.json().get("deleted") is True
    assert requests.get(f"{API}/vault/items/{iid}", headers=tok("pro"), timeout=30).status_code == 404
    assert requests.delete(f"{API}/vault/items/{iid}", headers=tok("pro"), timeout=30).status_code == 404


# Cloud backup export readable
@pytest.mark.parametrize("role", ["plus", "pro"])
def test_backup_export_readable(role):
    r = requests.get(f"{API}/backup/export", headers=tok(role), timeout=60)
    assert r.status_code == 200, r.text[:300]
    data = r.json()
    assert isinstance(data.get("conversations"), list)
    raw = r.text
    assert "enc:v1:" not in raw
    assert "password_hash" not in raw


def test_backup_export_free_402():
    assert requests.get(f"{API}/backup/export", headers=tok("free"), timeout=30).status_code == 402


# Lex upload owner-only readable text
def test_lex_upload_owner_only():
    text = b"TEST_ Notice seeking possession. You must leave by 1 March 2027."
    r = requests.post(f"{API}/lex/upload", headers=tok("pro"), files={"file": ("TEST_letter.txt", text, "text/plain")}, timeout=60)
    assert r.status_code == 200, r.text[:300]
    did = r.json()["doc_id"]
    g = requests.get(f"{API}/lex/upload/{did}", headers=tok("pro"), timeout=30)
    assert g.status_code == 200
    assert "possession" in g.json().get("text", "") and "enc:v1:" not in g.text
    assert requests.get(f"{API}/lex/upload/{did}", headers=tok("plus"), timeout=30).status_code == 404
