# Live preview regression: Phase 2 case document intelligence (upload/read/versions/ACL/shred) + daily tips withholding.
# Lives outside backend/tests because that conftest blocks HTTP to the preview app. No /api/lex/* calls, no flag changes.
import io
import os
import time
import uuid

import fitz
import pytest
import requests
from pymongo import MongoClient


def _env(path, key):
    for line in open(path):
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"')


BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or _env("/app/frontend/.env", "REACT_APP_BACKEND_URL")).rstrip("/")
API = BASE_URL + "/api"
DB = MongoClient(_env("/app/backend/.env", "MONGO_URL"))[_env("/app/backend/.env", "DB_NAME")]
USER = ("test@advocate.app", "Test12345!")
ADMIN = ("admin@aiadvocate.co.uk", "AdminLex2026!")
CREATED_CASES = {}  # case_id -> session


def _login(email, pw):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code} {r.text[:200]}")
    s.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return s


@pytest.fixture(scope="module")
def user():
    return _login(*USER)


@pytest.fixture(scope="module")
def admin():
    return _login(*ADMIN)


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for cid, s in CREATED_CASES.items():
        s.delete(f"{API}/cases/{cid}", timeout=30)


def _pdf(texts, password=None):
    d = fitz.open()
    for t in texts:
        p = d.new_page()
        p.insert_text((72, 72), t, fontsize=11)
    kw = {}
    if password:
        kw = dict(encryption=fitz.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password)
    return d.tobytes(**kw)


def _new_case(s):
    r = s.post(f"{API}/cases", json={"name": f"TEST_phase2_{uuid.uuid4().hex[:6]}", "category": "employment"}, timeout=30)
    assert r.status_code in (200, 201), r.text
    cid = r.json()["id"]
    CREATED_CASES[cid] = s
    return cid


def _upload(s, cid, name, data, mime, title=None):
    files = {"file": (name, io.BytesIO(data), mime)}
    return s.post(f"{API}/cases/{cid}/upload-file", files=files, data={"title": title} if title else None, timeout=60)


def _wait_doc(s, cid, doc_id, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        r = s.get(f"{API}/cases/{cid}/documents", timeout=30)
        assert r.status_code == 200, r.text
        for d in r.json()["documents"]:
            if d["id"] == doc_id and d["status"] != "processing":
                return d
        time.sleep(0.7)
    pytest.fail(f"doc {doc_id} not processed in {timeout}s")


TEXT = "This is the employment contract between ACME Ltd and Jane Doe dated 1 March 2024. Salary GBP 30,000. "


class TestCaseDocuments:
    def test_pdf_ready_and_duplicate(self, user):
        cid = _new_case(user)
        data = _pdf([TEXT + "page one", TEXT + "page two"])
        r = _upload(user, cid, "TEST_contract.pdf", data, "application/pdf", title="TEST contract")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["document"]["status"] == "processing" and body["case_id"] == cid
        assert body["title"] == "TEST contract"
        d = _wait_doc(user, cid, body["document"]["id"], 5)
        assert d["status"] == "ready" and d["pages_read"] == [1, 2] and d["version"] == 1
        assert d["original_retained"] is False and len(d["sha256"]) == 64 and d["item_id"] == body["id"]
        # identical again -> duplicate
        r2 = _upload(user, cid, "TEST_contract.pdf", data, "application/pdf")
        assert r2.status_code == 200 and r2.json().get("duplicate") is True and r2.json()["id"] == body["id"]
        items = user.get(f"{API}/cases/{cid}", timeout=30).json()["items"]
        assert len([i for i in items if i["sha256"] == d["sha256"]]) == 1
        assert len(items) == 1
        # same name, different content -> v2
        r3 = _upload(user, cid, "TEST_contract.pdf", _pdf([TEXT + "amended version"]), "application/pdf")
        assert r3.status_code == 200 and not r3.json().get("duplicate")
        d3 = _wait_doc(user, cid, r3.json()["document"]["id"])
        assert d3["version"] == 2 and d3["status"] == "ready"
        assert "version 2" in d3["title"]

    def test_password_unsupported_image(self, user):
        cid = _new_case(user)
        r = _upload(user, cid, "TEST_locked.pdf", _pdf([TEXT], password="secret1"), "application/pdf")
        d = _wait_doc(user, cid, r.json()["document"]["id"])
        assert d["status"] == "unreadable" and d["error"] == "password_protected"
        r = _upload(user, cid, "TEST_tool.exe", b"MZ\x90\x00" + os.urandom(200), "application/x-msdownload")
        assert r.status_code == 200
        d = _wait_doc(user, cid, r.json()["document"]["id"])
        assert d["status"] == "unreadable" and d["error"] == "unsupported_type"
        png = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 20, 20), False).tobytes("png")
        r = _upload(user, cid, "TEST_photo.png", png, "image/png")
        assert r.json()["item_type"] == "photo"
        d = _wait_doc(user, cid, r.json()["document"]["id"])
        assert d["status"] == "unreadable" and d["pages_unreadable"] == [1]
        items = user.get(f"{API}/cases/{cid}", timeout=30).json()["items"]
        assert {"TEST_locked.pdf", "TEST_tool.exe", "TEST_photo.png"} <= {i["filename"] for i in items}

    def test_video_audio_metadata_only(self, user):
        cid = _new_case(user)
        for name, mime in (("TEST_clip.mp4", "video/mp4"), ("TEST_voice.mp3", "audio/mpeg")):
            r = _upload(user, cid, name, os.urandom(500), mime)
            assert r.status_code == 200 and "document" not in r.json() and "document_id" not in r.json()
        time.sleep(1.5)
        assert user.get(f"{API}/cases/{cid}/documents", timeout=30).json()["documents"] == []

    def test_access_control(self, user, admin):
        cid = _new_case(user)
        assert admin.get(f"{API}/cases/{cid}/documents", timeout=30).status_code == 404
        r = _upload(admin, cid, "TEST_x.txt", b"hello world from someone else, long enough text", "text/plain")
        assert r.status_code == 404
        assert requests.get(f"{API}/cases/{cid}/documents", timeout=30).status_code in (401, 403)

    def test_delete_and_purge_shreds(self, user):
        cid = _new_case(user)
        r = _upload(user, cid, "TEST_notes.txt", (TEXT * 3).encode(), "text/plain")
        doc_id, item_id = r.json()["document"]["id"], r.json()["id"]
        d = _wait_doc(user, cid, doc_id)
        assert d["status"] == "ready" and d["ref"] == "section"
        assert DB.case_doc_pages.count_documents({"doc_id": doc_id}) >= 1
        assert user.delete(f"{API}/case-items/{item_id}", timeout=30).status_code == 200
        docs = user.get(f"{API}/cases/{cid}/documents", timeout=30).json()["documents"]
        assert doc_id not in [x["id"] for x in docs]
        rp = user.delete(f"{API}/recycle-bin/case_item/{item_id}", timeout=30)
        assert rp.status_code == 200, rp.text
        rec = DB.case_documents.find_one({"id": doc_id})
        assert rec["shredded"] is True and "wrapped_key" not in rec and "filename_enc" not in rec
        assert DB.case_doc_pages.count_documents({"doc_id": doc_id}) == 0


class TestDailyTips:
    def test_matrix(self, user):
        r = user.get(f"{API}/tips/daily", params={"language": "en-GB", "country": "GB"}, timeout=30).json()
        assert r["source"] == "curated_pool" and isinstance(r["tip"], str) and r["tip"]
        for lang in ("es", "fr", "de"):
            r = user.get(f"{API}/tips/daily", params={"language": lang, "country": "GB"}, timeout=30).json()
            assert r["source"] != "llm"
            if r["source"] == "withheld":
                assert r["tip"] is None and r["reason"] == "no_reviewed_translation"
        for c in ("US", "FR"):
            r = user.get(f"{API}/tips/daily", params={"language": "en-GB", "country": c}, timeout=30).json()
            assert r["tip"] is None and r["reason"] == "no_checked_tips_for_country"

    def test_admin_translation_flow(self, user, admin):
        payload = {"original": "Not a real tip", "language": "es", "text": "x"}
        assert user.post(f"{API}/admin/tips/translations", json=payload, timeout=30).status_code == 403
        assert admin.post(f"{API}/admin/tips/translations", json=payload, timeout=30).status_code == 400
        tip = admin.get(f"{API}/tips/daily", params={"language": "en-GB", "country": "GB"}, timeout=30).json()["tip"]
        assert admin.post(f"{API}/admin/tips/translations",
                          json={"original": tip, "language": "en-US", "text": "x"}, timeout=30).status_code == 400
        assert admin.post(f"{API}/admin/tips/translations",
                          json={"original": tip, "language": "es", "text": "   "}, timeout=30).status_code == 400
        lang = "es"
        import hashlib
        sha = hashlib.sha256(tip.encode()).hexdigest()
        if DB.tip_translations.find_one({"tip_sha": sha, "language": lang}):
            lang = "zz-test"  # never overwrite a real translation
        try:
            r = admin.post(f"{API}/admin/tips/translations",
                           json={"original": tip, "language": lang, "text": "TEST_ traducción revisada"}, timeout=30)
            assert r.status_code == 200 and r.json()["saved"] is True
            g = admin.get(f"{API}/tips/daily", params={"language": lang, "country": "GB"}, timeout=30).json()
            assert g["source"] == "approved_translation" and g["tip"] == "TEST_ traducción revisada"
        finally:
            DB.tip_translations.delete_one({"tip_sha": sha, "language": lang, "text": "TEST_ traducción revisada"})

    def test_review_endpoint(self, user, admin):
        r = admin.get(f"{API}/admin/tips/review", timeout=30)
        assert r.status_code == 200 and isinstance(r.json()["counts"], dict) and r.json()["tips"]
        assert user.get(f"{API}/admin/tips/review", timeout=30).status_code == 403
