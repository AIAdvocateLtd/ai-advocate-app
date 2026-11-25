"""Final corrections: Free ET1 / legal-aid drafting counts toward the 2 lifetime actions, immigration refusal,
encrypted saved letters readable by the owner, Gemini cost attribution. Isolated DB, no AI.
Run: cd /app/backend && AIA_NO_PAID=1 python -m pytest tests/test_final_corrections.py -q"""
import asyncio
import os
import sys

import pytest
from fastapi import HTTPException

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
import stage3  # noqa: E402
import ai_usage  # noqa: E402
from tests.test_stage3_limits import run, db, LOOP  # noqa: E402

TDB = db.client["aia_final_corr_test"]
COLLS = ["users", "legal_files", "usage", "s3_consumptions", "app_settings", "conversations", "et1_drafts"]
FREE = {"id": "fc-free", "email": "fc.free@example.test", "country": "GB", "email_verified": True}
PLUS = {"id": "fc-plus", "email": "fc.plus@example.test", "tier": "plus", "subscription_status": "active", "country": "GB"}
OTHER = {"id": "fc-other", "email": "fc.other@example.test", "tier": "plus", "subscription_status": "active", "country": "GB"}
LA = dict(case_type="civil", case_category="eviction", situation="My landlord is evicting me in Leeds and I have no savings.")


@pytest.fixture(autouse=True)
def _iso(monkeypatch):
    asyncio.set_event_loop(LOOP)
    monkeypatch.setattr(server, "db", TDB)
    monkeypatch.setattr(stage3, "_db", TDB)
    stage3._cache["settings"] = None
    for c in COLLS:
        run(TDB[c].delete_many({}))
    for u in (FREE, PLUS, OTHER):
        run(TDB.users.insert_one(dict(u)))
    yield
    stage3._cache["settings"] = None
    for c in COLLS:
        run(TDB[c].delete_many({}))


def _fake_llm(monkeypatch, reply):
    calls = {"n": 0}

    class FakeChat:
        def __init__(self, *a, **k): pass
        def with_model(self, *a): return self
        def with_params(self, **k): return self

        async def send_message(self, m):
            calls["n"] += 1
            return reply

    async def imm(*a, **k):
        return "immigration" in str(a).lower()
    monkeypatch.setattr(server, "LlmChat", FakeChat)
    monkeypatch.setattr(server.immigration_scope, "check", imm)
    return calls


def _used(u):
    return run(stage3.usage_view(u, "free"))["items"]["free_actions"]["used"]


def test_free_legal_aid_draft_counts_and_third_action_blocked(monkeypatch):
    calls = _fake_llm(monkeypatch, "# Statement in Support\nDraft text")
    run(server.legal_aid_draft_application(server.DraftApplicationRequest(**LA), user=dict(FREE)))
    assert _used(FREE) == 1
    run(server.legal_aid_draft_application(server.DraftApplicationRequest(**LA), user=dict(FREE)))
    with pytest.raises(HTTPException) as e:
        run(server.legal_aid_draft_application(server.DraftApplicationRequest(**LA), user=dict(FREE)))
    assert e.value.status_code == 429 and calls["n"] == 2


def test_free_et1_draft_blocked_after_two_actions(monkeypatch):
    calls = _fake_llm(monkeypatch, "{}")
    run(TDB.usage.insert_one({"user_id": stage3.email_key(FREE["email"]), "bucket": "s3-lifetime", "feature": "free_actions", "count": 2}))
    with pytest.raises(HTTPException) as e:
        run(server.forms_et1_draft(server.ET1DraftRequest(), user=dict(FREE)))
    assert e.value.status_code == 429 and calls["n"] == 0


def test_failed_or_empty_draft_is_refunded_via_middleware(monkeypatch):
    from starlette.requests import Request
    from starlette.responses import JSONResponse
    _fake_llm(monkeypatch, "   ")

    async def call_next(_req):
        try:
            await server.legal_aid_draft_application(server.DraftApplicationRequest(**LA), user=dict(FREE))
        except HTTPException as e:
            return JSONResponse({"detail": e.detail}, status_code=e.status_code)

    req = Request({"type": "http", "method": "POST", "path": "/api/legal-aid/draft-application", "headers": [], "query_string": b""})
    assert run(server._ai_usage_request_context(req, call_next)).status_code == 502
    assert _used(FREE) == 0


def test_plus_drafting_not_charged_against_free_counter(monkeypatch):
    _fake_llm(monkeypatch, "# Statement in Support\nDraft")
    seen = []

    async def charge(user, tier, feature, amount=1):
        seen.append((tier, feature))
    monkeypatch.setattr(server.stage3, "charge", charge)
    run(server.legal_aid_draft_application(server.DraftApplicationRequest(**LA), user=dict(PLUS)))
    assert seen == []


def test_legal_aid_immigration_drafting_refused(monkeypatch):
    calls = _fake_llm(monkeypatch, "x")
    req = server.DraftApplicationRequest(case_type="civil", case_category="immigration", situation="Home Office refused my visa")
    with pytest.raises(HTTPException) as e:
        run(server.legal_aid_draft_application(req, user=dict(PLUS)))
    assert e.value.status_code == 403 and calls["n"] == 0 and _used(FREE) == 0


def test_saved_letters_encrypted_at_rest_and_readable_by_owner_only(monkeypatch):
    _fake_llm(monkeypatch, "Dear Landlord,\nPlease return my deposit.\nYours, A")

    async def no_check(text, *a, **k):
        return text, {}
    monkeypatch.setattr(server.legal_sources, "check_answer", no_check)

    async def no_research(*a, **k):
        return {"status": "unavailable", "citations": [], "sources": [], "block": ""}
    monkeypatch.setattr(server, "rag_research", no_research)
    req = server.LegalLetterRequest(letter_type="deposit", your_name="A", recipient="Landlord", details="Deposit not returned", tone="firm")
    out = run(server.generate_letter(req, user=dict(PLUS)))
    assert "Please return my deposit" in out["letter"]
    stored = run(TDB.legal_files.find_one({"user_id": PLUS["id"]}))
    assert stored["content"].startswith("enc:v1:") and "deposit" not in stored["content"]
    mine = run(server.my_letters(user=dict(PLUS)))
    assert "Please return my deposit" in mine[0]["letter"]
    files = run(server.list_files(user=dict(PLUS)))
    assert "Please return my deposit" in files[0]["content"]
    assert run(server.my_letters(user=dict(OTHER))) == []
    with pytest.raises(HTTPException):
        run(server.pdf_for_file(stored["id"], user=dict(OTHER)))
    run(server.pdf_for_file(stored["id"], user=dict(PLUS)))
    run(server.delete_legal_file(stored["id"], user=dict(PLUS)))
    assert run(server.my_letters(user=dict(PLUS))) == []


def test_legacy_plaintext_letter_still_readable():
    run(TDB.legal_files.insert_one({"id": "old", "user_id": PLUS["id"], "type": "letter", "content": "Old plain letter", "filename": "x.txt"}))
    assert run(server.my_letters(user=dict(PLUS)))[0]["letter"] == "Old plain letter"


def test_gemini_letter_reader_cost_uses_gemini_rate():
    c = ai_usage._cost("gemini", "gemini/gemini-2.5-flash", 4562, 5894, "gemini-2.5-flash")
    assert 0.010 < c < 0.02  # was £0.082 at the default rate
    assert server.LLM_RATES_GBP_PER_1M[("gemini", "gemini-2.5-flash")] == (0.26, 2.20)
