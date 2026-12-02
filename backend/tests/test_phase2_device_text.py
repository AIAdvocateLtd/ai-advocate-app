"""Phase 2 device-text path: screened text only, no file bytes, granular gating (no paid AI: FACTS/SYNTH mocked)."""
import asyncio
import os
import uuid

import pytest
from dotenv import load_dotenv
from httpx import ASGITransport, AsyncClient

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
import server  # noqa: E402
import case_intel  # noqa: E402

SHA = "a" * 64


@pytest.fixture
def anyio_backend():
    return "asyncio"


async def _setup(flag_on: bool):
    db = server.db
    uid, cid = str(uuid.uuid4()), str(uuid.uuid4())
    await db.cases.insert_one({"id": cid, "user_id": uid, "title": "TEST case"})
    await db.app_flags.update_one({"_id": "phase2_text_docs"}, {"$set": {"enabled": flag_on}}, upsert=True)
    case_intel.reset_cache()
    server.app.dependency_overrides[server.get_user] = lambda: {"id": uid, "email": "t@example.com", "tier": "pro"}
    return db, uid, cid


async def _cleanup(db, uid, prev):
    server.app.dependency_overrides.clear()
    for col in ("cases", "case_items", "case_documents", "case_doc_pages"):
        await db[col].delete_many({"user_id": uid})
    if prev is None:
        await db.app_flags.delete_one({"_id": "phase2_text_docs"})
    else:
        await db.app_flags.replace_one({"_id": "phase2_text_docs"}, prev, upsert=True)
    case_intel.reset_cache()


def _body(text):
    return {"filename": "tenancy.pdf", "mime": "application/pdf", "size_bytes": 1234, "sha256": SHA, "ref": "page",
            "total": 2, "pages": [{"n": 1, "text": text}], "unreadable": [2]}


@pytest.mark.anyio
async def test_device_text_flow(monkeypatch):
    calls = []

    async def fake_facts(title, text):
        calls.append(text)
        return {"doc_type": "tenancy agreement", "events": [], "embedded_instructions": False}

    async def fake_synth(js):
        return {"chronology": []}
    monkeypatch.setattr(case_intel, "FACTS", fake_facts)
    monkeypatch.setattr(case_intel, "SYNTH", fake_synth)
    monkeypatch.setattr(case_intel, "OCR", lambda *a: (_ for _ in ()).throw(AssertionError("OCR must not run")))
    prev = await server.db.app_flags.find_one({"_id": "phase2_text_docs"})
    db, uid, cid = await _setup(True)
    try:
        async with AsyncClient(transport=ASGITransport(app=server.app), base_url="http://t") as c:
            ok = "This fictional tenancy agreement starts on 1 March 2026. The landlord is Jane Example and rent is £900 per month."
            r = await c.post(f"/api/cases/{cid}/documents/text", json=_body(ok))
            assert r.status_code == 200, r.text
            doc_id = r.json()["document"]["id"]
            for _ in range(40):
                d = await db.case_documents.find_one({"id": doc_id})
                if d and d["status"] != "processing":
                    break
                await asyncio.sleep(0.1)
            assert d["status"] == "partial" and d["pages_read"] == [1] and d["pages_unreadable"] == [2]
            assert d["original"]["retained"] is False and d["source"] == "device_text"
            assert calls and "Jane Example" in calls[0]
            r2 = await c.post(f"/api/cases/{cid}/documents/text", json=_body(ok))
            assert r2.json().get("duplicate") is True
            bad = _body("The tenant was arrested and has a criminal record. His depression diagnosis is attached.")
            bad["sha256"] = "b" * 64
            r3 = await c.post(f"/api/cases/{cid}/documents/text", json=bad)
            assert r3.status_code == 422 and "this document was not read" in r3.json()["detail"]
            assert await db.case_items.count_documents({"user_id": uid}) == 1
    finally:
        await _cleanup(db, uid, prev)
    await _off_and_ocr_gate()


async def _off_and_ocr_gate():
    prev = await server.db.app_flags.find_one({"_id": "phase2_text_docs"})
    db, uid, cid = await _setup(False)
    try:
        phase2 = await db.app_flags.find_one({"_id": "case_intel_phase2"}) or {}
        async with AsyncClient(transport=ASGITransport(app=server.app), base_url="http://t") as c:
            r = await c.post(f"/api/cases/{cid}/documents/text", json=_body("Fictional blank form text for testing only."))
            if not (phase2.get("enabled") and phase2.get("ai_enabled")):
                assert r.status_code == 404
        await db.app_flags.update_one({"_id": "phase2_text_docs"}, {"$set": {"enabled": True}})
        case_intel.reset_cache()
        assert await case_intel.text_docs_enabled(db)
        if not phase2.get("ai_enabled"):
            assert case_intel._FLAG["ocr"] is False
    finally:
        await _cleanup(db, uid, prev)
