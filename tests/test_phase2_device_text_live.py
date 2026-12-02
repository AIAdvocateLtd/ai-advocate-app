# Live (preview) tests: Phase 2 device-text documents endpoint, Control Centre backups, safety review xlsx, welcome page.
# Fictional text only. No paid AI (case_intel_phase2.ai_enabled is false in preview, so no FACTS call).
import os
import time
import uuid
import hashlib
import pytest
import requests
from pymongo import MongoClient
from dotenv import dotenv_values

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
_ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(_ENV["MONGO_URL"])[_ENV["DB_NAME"]]

CREATED = {"cases": [], "items": [], "docs": []}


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


@pytest.fixture(scope="module")
def plus_h():
    return _login("qa.plus.preview@aiadvocate.co.uk", "QaPreview2026!plus")


@pytest.fixture(scope="module")
def case_id(pro_h):
    r = requests.post(f"{BASE_URL}/api/cases", json={"name": "TEST_phase2 device text"}, headers=pro_h, timeout=30)
    assert r.status_code == 200, r.text
    cid = r.json()["id"]
    CREATED["cases"].append(cid)
    yield cid
    requests.delete(f"{BASE_URL}/api/cases/{cid}", headers=pro_h, timeout=30)
    for i in CREATED["items"]:
        DB.case_items.delete_one({"id": i})
    for d in CREATED["docs"]:
        DB.case_documents.delete_one({"id": d})
        DB.case_doc_pages.delete_many({"doc_id": d})
    DB.cases.delete_one({"id": cid, "name": "TEST_phase2 device text"})


def _body(text, sha=None):
    sha = sha or hashlib.sha256(f"{text}{uuid.uuid4()}".encode()).hexdigest()
    return {"filename": "TEST_fictional_tenancy.pdf", "mime": "application/pdf", "size_bytes": 1197, "sha256": sha,
            "ref": "page", "total": 2, "pages": [{"n": 1, "text": text}], "unreadable": [2]}


OK_TEXT = ("This fictional tenancy agreement starts on 1 March 2026 between Jane Example (landlord) and "
           "Sam Sample (tenant). Rent is £900 per month payable on the 1st.")


# Phase 2 device-text: accepted doc
def test_device_text_accepted(pro_h, case_id):
    body = _body(OK_TEXT)
    r = requests.post(f"{BASE_URL}/api/cases/{case_id}/documents/text", json=body, headers=pro_h, timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["source"] == "device_text" and d["item_type"] == "document" and "_id" not in d
    assert d["sha256"] == body["sha256"]
    CREATED["items"].append(d["id"])
    doc_id = d["document"]["id"]
    CREATED["docs"].append(doc_id)
    doc = None
    for _ in range(30):
        doc = DB.case_documents.find_one({"id": doc_id})
        if doc and doc["status"] != "processing":
            break
        time.sleep(0.5)
    assert doc is not None
    assert doc["source"] == "device_text"
    assert doc["original"]["retained"] is False
    assert doc["status"] == "partial" and doc["pages_read"] == [1] and doc["pages_unreadable"] == [2]
    pages = list(DB.case_doc_pages.find({"doc_id": doc_id}))
    assert pages and "Jane Example" not in str(pages[0].get("text_enc"))  # stored encrypted
    # Duplicate sha
    r2 = requests.post(f"{BASE_URL}/api/cases/{case_id}/documents/text", json=body, headers=pro_h, timeout=30)
    assert r2.status_code == 200 and r2.json().get("duplicate") is True
    # Listed via documents endpoint
    r3 = requests.get(f"{BASE_URL}/api/cases/{case_id}/documents", headers=pro_h, timeout=30)
    assert r3.status_code == 200
    assert any(x.get("id") == doc_id for x in r3.json()["documents"])


# Privacy hold: health/criminal text -> 422, nothing created
def test_device_text_privacy_hold(pro_h, case_id):
    before = DB.case_items.count_documents({"case_id": case_id})
    body = _body("The fictional tenant was arrested last year. His depression diagnosis letter is attached.")
    r = requests.post(f"{BASE_URL}/api/cases/{case_id}/documents/text", json=body, headers=pro_h, timeout=30)
    assert r.status_code == 422, r.text
    assert isinstance(r.json().get("detail"), str) and len(r.json()["detail"]) > 10
    print("hold message:", r.json()["detail"])
    assert DB.case_items.count_documents({"case_id": case_id}) == before
    assert DB.case_items.count_documents({"sha256": body["sha256"]}) == 0


# Ownership: other user -> 404
def test_device_text_other_user_404(plus_h, case_id):
    r = requests.post(f"{BASE_URL}/api/cases/{case_id}/documents/text", json=_body(OK_TEXT), headers=plus_h, timeout=30)
    assert r.status_code == 404


# Validation
def test_device_text_validation(pro_h, case_id):
    b = _body(OK_TEXT)
    b["sha256"] = "XYZ"
    assert requests.post(f"{BASE_URL}/api/cases/{case_id}/documents/text", json=b, headers=pro_h, timeout=30).status_code == 422
    b = _body(OK_TEXT)
    b["ref"] = "chapter"
    assert requests.post(f"{BASE_URL}/api/cases/{case_id}/documents/text", json=b, headers=pro_h, timeout=30).status_code == 422
    b = _body(OK_TEXT)
    b["pages"] = []
    assert requests.post(f"{BASE_URL}/api/cases/{case_id}/documents/text", json=b, headers=pro_h, timeout=30).status_code == 422


def test_device_text_no_auth(case_id):
    r = requests.post(f"{BASE_URL}/api/cases/{case_id}/documents/text", json=_body(OK_TEXT), timeout=30)
    assert r.status_code in (401, 403)


# Control Centre backups + attention
def test_control_overview_backups(admin_h):
    r = requests.get(f"{BASE_URL}/api/admin/control/overview", headers=admin_h, timeout=60)
    assert r.status_code == 200
    d = r.json()
    b = d["backups"]
    assert b["status"] == "confirmed_by_provider"
    facts = dict(b["facts"])
    assert facts["Additional restoration test"] == "Deferred by director (not performed)"
    assert facts["Exact recovery point"] == "Not independently verified"
    assert "Point-in-time recovery" in facts and "Snapshots" in facts
    assert not any("Backup status not verified" in a["title"] for a in d["attention"])


def test_control_overview_non_admin(pro_h):
    assert requests.get(f"{BASE_URL}/api/admin/control/overview", headers=pro_h, timeout=30).status_code == 403


# Safety translation review spreadsheet
def test_safety_review_xlsx(admin_h, pro_h):
    r = requests.get(f"{BASE_URL}/api/admin/safety-translation-review.xlsx", headers=admin_h, timeout=30)
    assert r.status_code == 200
    assert r.content[:2] == b"PK" and len(r.content) > 1000
    assert requests.get(f"{BASE_URL}/api/admin/safety-translation-review.xlsx", headers=pro_h, timeout=30).status_code == 403


# Public welcome page regression
def test_welcome_html():
    r = requests.get(f"{BASE_URL}/welcome.html", timeout=30)
    assert r.status_code == 200
    t = r.text
    assert "30 usage units" in t or "30 usage" in t
    assert "Deep Think" not in t and "2 free Lex questions" not in t
