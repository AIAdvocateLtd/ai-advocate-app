"""Phase 2A-1 — confidence instructions; retired Lex's Brain records never reach Lex. Run with AIA_NO_PAID=1 (no paid calls)."""
import asyncio
import os

import pytest

import rag
import server

PROMPT = server.lex_system_prompt("en", "GB", "employment", "england")


def test_paid_calls_blocked_in_this_run():
    assert os.environ.get("AIA_NO_PAID") == "1"
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    with pytest.raises(RuntimeError, match="AIA_NO_PAID"):
        asyncio.run(LlmChat(api_key="x", session_id="t", system_message="s").send_message(UserMessage(text="hi")))
    results, status = asyncio.run(rag._tavily_search_ex("test", include_domains=None, max_results=1, search_depth="basic"))
    assert results == [] and status != "ok"  # Tavily request was blocked before leaving the machine


def test_overconfidence_instructions_removed():
    for bad in ("perfect recall", "sharper than the top barristers", "could possibly", "ONLY acceptable hedge",
                "Vague hedge-words"):
        assert bad not in PROMPT


def test_direct_answers_and_uncertainty_both_allowed():
    assert "Be direct and confident where the law and the facts are clear and supported" in PROMPT
    assert "say exactly what is uncertain and what the answer depends on" in PROMPT
    assert "Never guarantee an outcome" in PROMPT and "Never invent legislation, cases" in PROMPT
    assert "Answer ordinary legal questions fully" in PROMPT and "Avoid stacked disclaimers" in PROMPT
    assert "REASONING DISCIPLINE" in PROMPT and "[CONFIDENCE: HIGH]" in PROMPT and "Disclaimer:" in PROMPT


def test_retired_lessons_never_reach_lex():
    assert "CONFIRMED LESSONS" not in PROMPT and "UK FACTS SIGNED OFF" not in PROMPT
    src = open(server.__file__).read()
    for gone in ("lex_lessons", "_lessons_block", "_fact_pack_block", "/cron/lex-learning", "_seed_fact_packs"):
        assert gone not in src
    assert not any(getattr(r, "path", "").startswith(("/api/admin/lex-lessons", "/api/cron/lex-learning", "/api/lex/feedback"))
                   for r in server.app.routes)


def test_official_research_still_used_and_labelled():
    src = open(rag.__file__).read()
    assert "fetched from Acas just now" in src
    assert "may add context but never override them" in src
