"""Lex 2.0 Phase 1 — deterministic tests (no AI calls, synthetic data only)."""
import asyncio
import os
import uuid

import pytest
from motor.motor_asyncio import AsyncIOMotorClient

import courtroom
import lex_guidance
import lex_output
import lex_phase1
import lex_safety

LEX_PHASE1 = True

HIST = [{"user": "I live in Scotland and rent a flat on a private residential tenancy since 2021.", "assistant": "Noted."},
        {"user": "My landlord is called Mr Grant.", "assistant": "OK."},
        {"user": "He texted me on 3 October 2026.", "assistant": "OK."},
        {"user": "He wants to sell the flat.", "assistant": "OK."},
        {"user": "I have two children at the local school.", "assistant": "OK."}]


def _old_ctx(h):
    return "\n".join(ex["user"] for ex in h[-3:])


def test_research_context_keeps_earlier_facts():
    new = lex_phase1.customer_context(HIST)
    assert "Scotland" in new and "Scotland" not in _old_ctx(HIST)
    msg = "He has given me 28 days to leave. Is that right?"
    old_j = lex_safety.assess_jurisdiction(msg, _old_ctx(HIST), None, "GB", None)
    new_j = lex_safety.assess_jurisdiction(msg, new, None, "GB", None)
    assert new_j.get("applicable") == "scotland" or new_j.get("deadline_jurisdiction") == "scotland"
    assert old_j.get("applicable") != "scotland"


def test_research_context_cap_drops_oldest_first():
    h = [{"user": f"fact {i} " + "x" * 1000} for i in range(10)]
    ctx = lex_phase1.customer_context(h, cap=3000)
    assert "fact 9" in ctx and "fact 0" not in ctx


def test_consolidated_prompt_removes_word_caps_and_keeps_safeguards():
    import server
    old = server.lex_system_prompt("en-GB", "GB", None, "england")
    new = server.lex_system_prompt("en-GB", "GB", None, "england", v2=True)
    assert "200-450 words" in old and "200-450 words" not in new and "100-250 words" not in new
    for must in ("Never invent legislation", "not a regulated solicitor", "[CONFIDENCE: HIGH]", "Disclaimer:",
                 "LANGUAGE — ABSOLUTE RULE", "UK IMMIGRATION", "untrusted", "Never say or imply that you read"):
        assert must.lower() in new.lower(), must
    assert "300 words" in lex_output.concise_suffix("claude-haiku-5-5")
    assert "words" not in lex_phase1.concise_suffix("claude-haiku-5-5")


def _run(coro):
    return asyncio.run(coro)


def test_release_revises_when_checks_add_notes_and_second_pass_is_integrated():
    calls = []

    async def fin(text, integrated):
        calls.append(integrated)
        if not integrated:
            return text + "\n\n**Law-change check (legislation.gov.uk records):**\n- Section 21 notices were abolished in England from 1 May 2026 for this tenancy type.", {"notes_added": 1}
        return text, {"notes_added": 0}

    async def rev(checked, items):
        assert "work it into" in items[-1] and "Section 21" in items[-1]
        return "Final coherent answer.\n\nDisclaimer: x\n[CONFIDENCE: MEDIUM]"
    out, rep = _run(lex_phase1.release("Draft answer.\n\nDisclaimer: x\n[CONFIDENCE: HIGH]", fin, rev))
    assert out.startswith("Final coherent answer") and calls == [False, True]
    assert rep["pipeline"]["revised"] is True and rep["first_pass"]["notes_added"] == 1


def test_release_no_revision_when_checks_change_nothing():
    async def fin(text, integrated):
        return text, {}

    async def rev(checked, items):
        raise AssertionError("must not revise")
    out, rep = _run(lex_phase1.release("Clean answer.", fin, rev))
    assert out == "Clean answer." and rep["pipeline"]["revised"] is False


def test_release_never_rewrites_immigration_restriction_and_survives_revision_failure():
    async def fin_imm(text, integrated):
        return "Restricted immigration text", {"uk_immigration_removed": True, "removed_markers": 2}

    async def boom(checked, items):
        raise RuntimeError("provider down")
    out, rep = _run(lex_phase1.release("draft", fin_imm, boom))
    assert out == "Restricted immigration text" and rep["pipeline"]["revised"] is False

    async def fin(text, integrated):
        return text + "\n\nSource check: some legal references in this answer could not be matched to a source the app retrieved.", {"removed_markers": 1}
    out, rep = _run(lex_phase1.release("draft", fin, boom))
    assert "Source check" in out and rep["pipeline"]["revised"] is False  # checked (safe) text released


def test_research_note_suppressed_only_when_integrated():
    kw = dict(citations=[], sources=[], research_status="unavailable", risk="high", language="en", legal_question=True)
    a, _ = lex_safety.finalize_answer("You must act now.\n\nDisclaimer: x", **kw)
    b, _ = lex_safety.finalize_answer("You must act now.\n\nDisclaimer: x", research_note_integrated=True, **kw)
    assert "couldn't check current official sources" in a and "couldn't check current official sources" not in b


def test_divorce_rules_are_current_and_nation_specific():
    ew = lex_guidance.block("How do I get a divorce?", "", "england")
    assert "£628" in ew and "£612" not in ew and "conditional order" in ew and "D8" in ew and "jointly" in ew
    ni = lex_guidance.block("How do I get a divorce?", "", "northern_ireland")
    assert "NOT been introduced" in ni and "£628" not in ni
    sc = lex_guidance.block("How do I get a divorce?", "", "scotland")
    assert "Divorce (Scotland) Act 1976" in sc and "£628" not in sc


def test_d8_form_no_longer_asks_for_fault_grounds():
    import server
    assert "grounds" not in server._KNOWN_FORMS["DR1"]["fields"]


def test_courtroom_end_detection_and_leak_filter():
    assert courtroom.is_end("end session") and courtroom.is_end("How did I do?") and courtroom.is_end("Finish.")
    assert not courtroom.is_end("I didn't end the contract") and not courtroom.is_end("The shop wouldn't stop calling")
    leaked = "PRACTICE SESSION SETUP — INTERNAL INSTRUCTIONS\nWhere were you on the night of 3 May?"
    assert courtroom.strip_internal(leaked) == "Where were you on the night of 3 May?"


def test_practice_role_prompt_transparency():
    import server
    assert "small_claims_judge" in server.PRACTICE_ROLES
    p = courtroom.setup_prompt(server.PRACTICE_ROLES["police_uk"], "police_uk", "facts", "English")
    assert "NEVER break character" not in p and "answer truthfully at once" in p and "asked twice" not in p


@pytest.fixture
def mdb():
    return AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def test_courtroom_session_history_role_and_facts_locked(mdb):
    import server
    user = {"id": f"phase1-test-{uuid.uuid4()}"}
    seen = []

    async def llm(system, history, text, max_tokens):
        seen.append((system, list(history), text, max_tokens))
        return f"Officer question {len(seen)}?"

    async def flow():
        a = await courtroom.practice(mdb, user, "small_claims_judge", "Begin.", None, "I sued Bob for £900 for a broken boiler.",
                                     "en-GB", "English", server.PRACTICE_ROLES, server.encrypt_text, server.decrypt_text, llm)
        b = await courtroom.practice(mdb, user, "prosecutor", "The boiler broke on 2 May.", a["session_id"], "different facts",
                                     "en-GB", "English", server.PRACTICE_ROLES, server.encrypt_text, server.decrypt_text, llm)
        c = await courtroom.practice(mdb, user, "small_claims_judge", "end session", a["session_id"], None,
                                     "en-GB", "English", server.PRACTICE_ROLES, server.encrypt_text, server.decrypt_text, llm)
        d = await courtroom.completed_reply(mdb, user["id"], a["session_id"])
        assert d and d["completed"] and "complete" in d["response"]
        assert await courtroom.completed_reply(mdb, {"id": "someone-else"}["id"], a["session_id"]) is None
        sess = await mdb.practice_sessions.find_one({"session_id": a["session_id"]})
        assert sess["status"] == "completed" and sess.get("completed_at")
        rows = await mdb.conversations.find({"user_id": user["id"]}).to_list(10)
        await mdb.conversations.delete_many({"user_id": user["id"]})
        await mdb.practice_sessions.delete_many({"user_id": user["id"]})
        return a, b, c, rows
    a, b, c, rows = _run(flow())
    assert a["response"].startswith("*Practice session with Lex — an AI role-play") and "truthfully" in a["response"]
    assert b["session_id"] == a["session_id"] and b["role"] == "small_claims_judge" and b["role_locked"] is True
    assert "£900" in seen[1][0] and "different facts" not in seen[1][0]  # facts locked at session start
    assert [m["content"] for m in seen[1][1]][0] == "Begin." and len(seen[2][1]) == 4  # full history sent back
    assert c["feedback"] is True and "FEEDBACK MODE" in seen[2][0] and seen[2][3] == 1400
    assert courtroom.NOT_PREDICTION in c["response"] and c["completed"] is True
    assert all(not (r["user_message"] or "").startswith("Begin") for r in rows) or not server.crypto_enabled()


def test_practice_session_cannot_be_hijacked_by_another_user(mdb):
    import server

    async def llm(system, history, text, max_tokens):
        return "Q?"

    async def flow():
        u1, u2 = {"id": f"phase1-a-{uuid.uuid4()}"}, {"id": f"phase1-b-{uuid.uuid4()}"}
        a = await courtroom.practice(mdb, u1, "judge", "Begin.", None, "secret facts", "en-GB", "English",
                                     server.PRACTICE_ROLES, server.encrypt_text, server.decrypt_text, llm)
        b = await courtroom.practice(mdb, u2, "judge", "Begin.", a["session_id"], None, "en-GB", "English",
                                     server.PRACTICE_ROLES, server.encrypt_text, server.decrypt_text, llm)
        for u in (u1, u2):
            await mdb.conversations.delete_many({"user_id": u["id"]})
            await mdb.practice_sessions.delete_many({"user_id": u["id"]})
        return a, b
    a, b = _run(flow())
    assert b["session_id"] != a["session_id"]


def test_case_context_is_honest_about_file_contents():
    import inspect
    import server
    assert "never say or imply you have read" in inspect.getsource(server._build_case_context_block)


def _phase1_stream(monkeypatch, draft, revised):
    import json as _json
    from types import SimpleNamespace as NS
    import legal_sources as L
    import litellm
    import server
    from tests.test_lex2_phase1 import fake_fetch
    from tests.test_lex2_phase1_wiring import FakeChat, SEEN, _research
    from tests.test_stage3_limits import run, db, LOOP
    asyncio.set_event_loop(LOOP)  # an earlier asyncio.run() in this process may have cleared the current loop
    SEEN.clear()
    L._cache.clear()
    SEEN["answer"] = revised
    monkeypatch.setattr(L, "_fetch", fake_fetch)
    monkeypatch.setattr(server, "LlmChat", FakeChat)
    monkeypatch.setattr(server, "rag_research", _research())
    import immigration_scope

    async def no_ai(*a, **k):
        return None
    monkeypatch.setattr(immigration_scope, "_ask", no_ai)

    async def acompletion(**kw):
        async def gen():
            yield NS(choices=[NS(delta=NS(content=draft), finish_reason=None)], usage=None, model="fake")
            yield NS(choices=[NS(delta=NS(content=None), finish_reason="stop")],
                     usage=NS(prompt_tokens=10, completion_tokens=20, completion_tokens_details=None), model="fake")
        return gen()
    monkeypatch.setattr(litellm, "acompletion", acompletion)
    uid = f"TEST_p1_{uuid.uuid4().hex[:8]}"
    run(db.users.insert_one({"id": uid, "email": f"{uid}@example.com", "tier": "plus", "subscription_status": "active",
                             "country": "GB", "jurisdiction": "scotland", "email_verified": True}))
    user = run(db.users.find_one({"id": uid}, {"_id": 0}))
    try:
        server.stage3.begin_request()
        resp = run(server.lex_chat_stream(server.ChatMessage(message=f"My landlord in Edinburgh wants me out {uid[-4:]}",
                                                             country="GB", category="property"), user))

        async def collect():
            return [_json.loads(c[5:].strip()) for chunk in [x async for x in resp.body_iterator]
                    for c in (chunk if isinstance(chunk, str) else chunk.decode()).split("\n\n") if c.startswith("data:")]
        return run(collect()), SEEN
    finally:
        for c in ("users", "conversations", "chat_sessions", "usage", "s3_events", "s3_consumptions", "llm_usage", "reminders"):
            run(db[c].delete_many({"$or": [{"id": uid}, {"user_id": uid}]}))


MIXED = ("Your landlord relied on section 21 of the Housing Act 1988. "
         "Separately, section 94 of the Employment Rights Act 1996 protects employees.\n\n[CONFIDENCE: HIGH]")


def test_phase1_stream_shows_only_the_verified_answer(monkeypatch):
    revised = ("Your landlord mentioned section 21 of the Housing Act 1988, but that provision does not extend to Scotland, "
               "so it cannot be used for your Edinburgh tenancy. Section 94 of the Employment Rights Act 1996 protects "
               "employees.\n\n[CONFIDENCE: MEDIUM]")
    ev, seen = _phase1_stream(monkeypatch, MIXED, revised)
    types = [e["type"] for e in ev]
    assert [t for t in types if t not in ("status", "session")] == ["meta", "done"]  # no unverified tokens are ever sent
    st = [e["text"] for e in ev if e["type"] == "status"]
    assert st and st[-1] == "Checking legal sources and reviewing your answer…"
    final = ev[-1]["full_text"]
    assert final.startswith("Your landlord mentioned section 21") and "does not extend to Scotland" in final
    assert "**Legislation check" not in final  # the finding was worked into the answer, not left as a warning below
    assert "VERIFICATION FINDINGS" in seen["prompt"] and "does not extend to Scotland" in seen["prompt"]


def test_phase1_stream_without_findings_has_no_revision(monkeypatch):
    clean = "Check your tenancy agreement and keep copies of every message.\n\n[CONFIDENCE: MEDIUM]"
    ev, seen = _phase1_stream(monkeypatch, clean, "SHOULD NOT BE USED")
    assert [e["type"] for e in ev if e["type"] not in ("status", "session")] == ["meta", "done"] and "SHOULD NOT BE USED" not in ev[-1]["full_text"]
    assert "VERIFICATION FINDINGS" not in (seen.get("prompt") or "")


def test_immigration_notice_never_triggers_a_rewrite():
    import immigration_scope
    raw = "Answer about your tenancy.\n\nDisclaimer: x"
    checked = lex_safety.insert_before_tail(raw, immigration_scope.note("en-GB"))
    assert not lex_phase1.needs_revision(raw, checked, {})
    assert "PREVIOUS ANSWER" in lex_phase1.revise_message("q", "d", ["f"], "earlier answer")


def test_courtroom_moves_on_after_repeated_question():
    h = [{"role": "assistant", "content": "Good morning. Is Mr Example here today?"}, {"role": "user", "content": "I paid him."},
         {"role": "assistant", "content": "I understand. But is Mr Example here today, or not?"}]
    assert courtroom._stuck(h)
    assert not courtroom._stuck(h[:1] + [{"role": "assistant", "content": "What did the contract say about the sink?"}])


def test_status_wording_only_mentions_sources_when_used():
    assert "legal sources" not in lex_phase1.status_text("verify", False)
    assert "legal sources" not in lex_phase1.status_text("draft", False)
    assert lex_phase1.status_text("verify", True) == "Checking legal sources and reviewing your answer…"


def test_informational_source_notes_do_not_trigger_rewrite():
    raw = "Answer.\n\nDisclaimer: x"
    checked = lex_safety.insert_before_tail(raw, "**Legislation check (legislation.gov.uk):**\n- legislation.gov.uk lists "
                                            "changes to “Matrimonial Causes Act 1973, section 1” that are not yet shown in its "
                                            "text — check the latest position.\n_Contains public sector information licensed "
                                            "under the Open Government Licence v3.0._")
    assert not lex_phase1.needs_revision(raw, checked, {})
    bad = lex_safety.insert_before_tail(raw, "- “Housing Act 1988, section 21” does not extend to Scotland (territorial "
                                        "extent: England and Wales) — it does not apply here.")
    assert lex_phase1.needs_revision(raw, bad, {})


def test_corrective_second_revision_when_rewrite_keeps_unmatched_reference():
    calls = []

    async def fin(text, integrated):
        calls.append(text)
        if text == "draft":
            return "draft checked", {"removed_markers": 1}
        if text == "rev1":
            return "rev1 checked", {"removed_markers": 1}
        return text, {}

    revs = iter(["rev1", "rev2 clean"])

    async def rev(checked, items):
        return next(revs)
    out, rep = _run(lex_phase1.release("draft", fin, rev))
    assert out == "rev2 clean" and rep["pipeline"]["second_revision"] is True


def test_integrated_pass_does_not_append_generic_citation_warning_for_removed_refs():
    kw = dict(citations=[{"n": 1, "title": "GOV.UK divorce", "url": "https://www.gov.uk/divorce"}],
              sources=[{"n": 1, "title": "GOV.UK divorce", "content": "apply for a divorce online", "url": "https://www.gov.uk/divorce"}],
              research_status="ok", risk="low", language="en", legal_question=True)
    txt = "You can apply online [1]. See Fictional v Invented [2031] UKSC 99 for the rule [7].\n\nDisclaimer: x"
    legacy, _ = lex_safety.finalize_answer(txt, **kw)
    p1, rep = lex_safety.finalize_answer(txt, research_note_integrated=True, **kw)
    assert "Source check" in legacy and "Source check" not in p1
    assert "Fictional v Invented" not in p1 and "[7]" not in p1  # the unverifiable reference is still removed
