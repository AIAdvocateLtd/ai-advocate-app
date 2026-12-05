"""Iter 83: Control Centre attention/support, subscription admin (non-Stripe paths), consent, Phase 2 device-text gate.
NOTE: STRIPE_API_KEY in backend/.env is LIVE (sk_live) -> no Stripe subscriptions are created here."""
import os
import uuid
from datetime import datetime, timezone

import pytest
from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
import server  # noqa: E402

BASE_URL = ""  # in-process ASGI (repo conftest blocks HTTP to the preview app)
mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


class _Req:
    """Sync facade over an in-process ASGI client (each call runs in a fresh event loop)."""
    def _do(self, method, url, headers=None, json=None, files=None, data=None, params=None, timeout=None):
        import asyncio
        async def go():
            server.db.client.get_io_loop = asyncio.get_running_loop
            async with AsyncClient(transport=ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
                return await c.request(method, url, headers=headers, json=json, files=files, data=data, params=params)
        return asyncio.run(go())

    def get(self, url, **kw):
        return self._do("GET", url, **kw)

    def post(self, url, **kw):
        return self._do("POST", url, **kw)


requests = _Req()
DEV = "[Text extracted on the customer's device] audio recording.webm\n"


def _login(email, pw):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code} {r.text[:200]}")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def admin():
    return _login("admin@aiadvocate.co.uk", "AdminLex2026!")


@pytest.fixture(scope="module")
def user():
    return _login("test@advocate.app", "Test12345!")


# ---- privacy guard flag ----
def test_privacy_guard():
    d = requests.get(f"{BASE_URL}/api/privacy/guard", timeout=20).json()
    assert d["enabled"] is True and d["device_media"] is True and d["device_voice"] is False


# ---- attention: routine items hidden, failures/other alerts shown ----
def test_attention_hides_routine(admin):
    ids = [str(uuid.uuid4()) for _ in range(3)]
    now = datetime.now(timezone.utc).isoformat()
    docs = [{"id": ids[0], "key": f"payfail:TEST_{ids[0]}", "title": "TEST_payfail alert"},
            {"id": ids[1], "key": f"lawchange:TEST_{ids[1]}", "title": "TEST_lawchange alert"},
            {"id": ids[2], "key": f"TEST_other:{ids[2]}", "title": "TEST_other failure alert"}]
    for d in docs:
        d.update(kind="automation", severity="urgent", detail="", acknowledged=False, at=now)
    mdb.admin_alerts.insert_many(docs)
    try:
        r = requests.get(f"{BASE_URL}/api/admin/control/attention", headers=admin, timeout=60)
        assert r.status_code == 200, r.text
        body = r.json()
        items = body.get("items", body) if isinstance(body, dict) else body
        titles = " | ".join(i["title"] for i in items).lower()
        print("ATTENTION:", titles)
        for bad in ("awaiting professional review", "suspicious request", "need classifying", "past due"):
            assert bad not in titles, bad
        assert "test_payfail alert" not in titles and "test_lawchange alert" not in titles
        assert "test_other failure alert" in titles
    finally:
        mdb.admin_alerts.delete_many({"id": {"$in": ids}})


def test_attention_requires_admin(user):
    assert requests.get(f"{BASE_URL}/api/admin/control/attention", headers=user, timeout=30).status_code in (401, 403)


# ---- customer support ----
def test_support_overview_and_resolve(admin):
    fid = str(uuid.uuid4())
    mdb.feedback.insert_one({"id": fid, "user_id": "TEST_none", "rating": "down", "comment": "TEST_report",
                             "created_at": datetime.now(timezone.utc).isoformat(), "resolved_at": None})
    try:
        r = requests.get(f"{BASE_URL}/api/admin/control/support", headers=admin, timeout=30)
        assert r.status_code == 200, r.text
        d = r.json()
        for k in ("lex_reports", "open_lex_reports", "open_suggestions", "pending_refund_decisions"):
            assert k in d
        assert any(x["id"] == fid for x in d["lex_reports"])
        r1 = requests.post(f"{BASE_URL}/api/admin/control/support/reports/{fid}/resolve", headers=admin, timeout=30)
        assert r1.status_code == 200 and r1.json()["ok"] is True
        r2 = requests.post(f"{BASE_URL}/api/admin/control/support/reports/{fid}/resolve", headers=admin, timeout=30)
        assert r2.status_code == 409
    finally:
        mdb.feedback.delete_one({"id": fid})


def test_statutory_cases_and_audit(admin):
    r = requests.get(f"{BASE_URL}/api/admin/statutory-cases", headers=admin, timeout=30)
    assert r.status_code == 200 and isinstance(r.json()["items"], list)
    a = requests.get(f"{BASE_URL}/api/admin/subscription-audit", params={"user_id": "TEST_nobody"}, headers=admin, timeout=30)
    assert a.status_code == 200 and a.json()["items"] == []


# ---- consent ----
def test_immediate_start_consent(user):
    before = datetime.now(timezone.utc).isoformat()
    r = requests.post(f"{BASE_URL}/api/subscription/immediate-start-consent", json={"plan": "pro"}, headers=user, timeout=30)
    assert r.status_code == 200 and r.json()["ok"] is True
    doc = mdb.consumer_consents.find_one({"kind": "immediate_start", "at": {"$gte": before}}, sort=[("at", -1)])
    assert doc and doc["plan"] == "pro" and "start now" in doc["text"]
    mdb.consumer_consents.delete_one({"id": doc["id"]})  # remove only the record created here
    assert requests.post(f"{BASE_URL}/api/subscription/immediate-start-consent", json={"plan": "pro"}, timeout=30).status_code in (401, 403)


# ---- downgrade (non-Stripe paths only) ----
def test_downgrade_preview_non_subscriber_404(admin):
    r = requests.get(f"{BASE_URL}/api/admin/subscribers/TEST_{uuid.uuid4()}/downgrade-preview", headers=admin, timeout=30)
    assert r.status_code in (403, 404)  # admin downgrade stays deferred (403)


def test_downgrade_free_404_does_not_burn_request_id(admin):
    rid = f"TEST_{uuid.uuid4()}"
    url = f"{BASE_URL}/api/admin/subscribers/TEST_{uuid.uuid4()}/downgrade-free"
    r1 = requests.post(url, json={"mode": "period_end", "request_id": rid}, headers=admin, timeout=30)
    assert r1.status_code in (403, 404)
    r2 = requests.post(url, json={"mode": "period_end", "request_id": rid}, headers=admin, timeout=30)
    mdb.admin_action_locks.delete_one({"_id": f"downgrade:{rid}"})
    print("second call after 404:", r2.status_code, r2.text[:120])
    assert r2.status_code in (403, 404), "lock left behind after 404 -> retry returns 409"


def test_downgrade_validation_and_auth(admin, user):
    url = f"{BASE_URL}/api/admin/subscribers/x/downgrade-free"
    assert requests.post(url, json={"mode": "bogus", "request_id": "x"}, headers=admin, timeout=30).status_code == 422
    assert requests.post(url, json={"mode": "immediate", "request_id": "x"}, headers=user, timeout=30).status_code in (401, 403)


# ---- Phase 2 device-text gate ----
def _tx(headers, content, ctype="text/plain", name="recording.txt", dev=True):
    h = dict(headers)
    if dev:
        h["X-AA-Device-Text"] = "1"
    return requests.post(f"{BASE_URL}/api/voice/transcribe", headers=h, files={"audio": (name, content, ctype)},
                         data={"language": "en"}, timeout=60)


def test_transcribe_device_audio_text_held_until_voice_released(admin):
    assert _tx(admin, (DEV + "My landlord has not returned my deposit.").encode()).status_code == 422


def test_transcribe_device_text_ok(admin):
    r = _tx(admin, (DEV.replace("audio recording.webm", "image photo.jpg") + "My landlord has not returned my deposit.").encode())
    assert r.status_code == 200, r.text
    assert r.json()["text"] == "My landlord has not returned my deposit."


def test_transcribe_device_text_restricted_422(admin):
    assert _tx(admin, (DEV + "I was arrested last year and my landlord found out.").encode()).status_code == 422


def test_transcribe_without_header_422(admin):
    assert _tx(admin, (DEV + "My landlord kept my deposit.").encode(), dev=False).status_code == 422


def test_transcribe_real_audio_422(admin):
    assert _tx(admin, b"\x1aE\xdf\xa3" + b"\x00" * 200, ctype="audio/webm", name="a.webm").status_code == 422


def test_lex_upload_device_text(admin):
    h = dict(admin, **{"X-AA-Device-Text": "1"})
    body = ("[Text extracted on the customer's device] scan.png\nTENANCY AGREEMENT Rent 900 per month payable on the 1st.").encode()
    r = requests.post(f"{BASE_URL}/api/lex/upload", headers=h, files={"file": ("scan.txt", body, "text/plain")}, timeout=60)
    assert r.status_code == 200, r.text
    doc_id = r.json()["doc_id"]
    assert r.json()["char_count"] > 0
    mdb.lex_uploads.delete_one({"$or": [{"id": doc_id}, {"doc_id": doc_id}]})  # remove only the upload created here
