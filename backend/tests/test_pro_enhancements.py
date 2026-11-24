"""Pro enhancements: One-Tap Case Review access, safeguards, caching, limits; Deep Think / complex-answer config. No AI.
Run: cd /app/backend && AIA_NO_PAID=1 python -m pytest tests/test_pro_enhancements.py -q"""
import asyncio
import os
import sys
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
import stage3  # noqa: E402
import legal_reasoning  # noqa: E402
import lex_output  # noqa: E402
from tests.test_stage3_limits import run, db, LOOP  # noqa: E402

TDB = db.client["aia_pro_enh_test"]
COLLS = ["users", "cases", "case_items", "conversations", "reminders", "lex_uploads", "usage", "s3_consumptions", "app_settings"]
PRO = {"id": "p-pro", "email": "p.pro@example.test", "tier": "pro", "subscription_status": "active", "country": "GB"}
PLUS = {"id": "p-plus", "email": "p.plus@example.test", "tier": "plus", "subscription_status": "active", "country": "GB"}
FREE = {"id": "p-free", "email": "p.free@example.test", "country": "GB", "email_verified": True}
OTHER = {"id": "p-other", "email": "p.other@example.test", "tier": "pro", "subscription_status": "active", "country": "GB"}
FACTS = ("I was dismissed on 3 November 2026 after raising a health and safety complaint about broken machine guards. "
         "My manager emailed me saying I was 'not a team player'. I had worked there 14 months.")
NO_RESEARCH = {"status": "unavailable", "citations": [], "sources": [], "block": ""}


@pytest.fixture(autouse=True)
def _iso(monkeypatch):
    asyncio.set_event_loop(LOOP)
    monkeypatch.setattr(server, "db", TDB)
    monkeypatch.setattr(stage3, "_db", TDB)
    stage3._cache["settings"] = None
    for c in COLLS:
        run(TDB[c].delete_many({}))
    for u in (PRO, PLUS, FREE, OTHER):
        run(TDB.users.insert_one(dict(u)))
    run(TDB.cases.insert_one({"id": "case1", "user_id": PRO["id"], "name": "Dismissal", "category": "employment",
                              "summary": server.encrypt_text(FACTS), "created_at": datetime.now(timezone.utc).isoformat()}))
    yield
    stage3._cache["settings"] = None
    for c in COLLS:
        run(TDB[c].delete_many({}))


def _stub(monkeypatch, immigration=False, reply='{"outlook": "stronger", "summary_for_professional": "Brief"}'):
    calls = {"llm": 0}

    async def research(q, c):
        return NO_RESEARCH, {"block": "", "deadline_jurisdiction": "england_wales"}, ""

    async def check(text, r, j, acc=None):
        return text

    async def imm(*a, **k):
        return immigration

    async def dls(*a, **k):
        return "", []

    class FakeChat:
        def __init__(self, *a, **k): pass
        def with_model(self, *a): return self
        def with_params(self, **k): return self

        async def send_message(self, m):
            calls["llm"] += 1
            return reply
    monkeypatch.setattr(server, "_tool_research", research)
    monkeypatch.setattr(server, "_tool_check", check)
    monkeypatch.setattr(server.immigration_scope, "check", imm)
    monkeypatch.setattr(server, "build_deadlines", dls)
    monkeypatch.setattr(server, "LlmChat", FakeChat)

    calls["tasks"] = []
    monkeypatch.setattr(server.asyncio, "create_task", lambda coro: calls["tasks"].append(coro))
    return calls


def test_case_review_is_pro_only_server_side(monkeypatch):
    calls = _stub(monkeypatch)
    for u in (FREE, PLUS):
        with pytest.raises(HTTPException) as e:
            run(server.case_review("case1", server.CaseReviewRequest(), user=dict(u)))
        assert e.value.status_code == 402
    assert calls["llm"] == 0


def test_case_review_owner_only(monkeypatch):
    _stub(monkeypatch)
    with pytest.raises(HTTPException) as e:
        run(server.case_review("case1", server.CaseReviewRequest(), user=dict(OTHER)))
    assert e.value.status_code == 404
    with pytest.raises(HTTPException) as e:
        run(server.case_review_latest("case1", user=dict(OTHER)))
    assert e.value.status_code == 404


def test_case_review_respects_uk_immigration_restriction(monkeypatch):
    calls = _stub(monkeypatch, immigration=True)
    with pytest.raises(HTTPException) as e:
        run(server.case_review("case1", server.CaseReviewRequest(), user=dict(PRO)))
    assert e.value.status_code == 403 and calls["llm"] == 0


def test_case_review_caches_and_counts_one_analysis(monkeypatch):
    calls = _stub(monkeypatch)
    charged = []

    async def charge(user, tier, feature, amount=1):
        charged.append(feature)
    monkeypatch.setattr(server.stage3, "charge", charge)
    r1 = run(server.case_review("case1", server.CaseReviewRequest(), user=dict(PRO)))
    assert run(server.case_review("case1", server.CaseReviewRequest(), user=dict(PRO)))["status"] == "running"  # no 2nd charge
    run(calls["tasks"].pop())
    r2 = run(server.case_review("case1", server.CaseReviewRequest(), user=dict(PRO)))
    assert r1["status"] == "running" and r2["cached"] is True and r2["outlook"] == "stronger"
    assert calls["llm"] == 1 and charged == ["doc_analyze"]
    run(server.case_review("case1", server.CaseReviewRequest(refresh=True), user=dict(PRO)))
    run(calls["tasks"].pop())
    assert calls["llm"] == 2 and charged == ["doc_analyze", "doc_analyze"]
    assert run(server.case_review_latest("case1", user=dict(PRO)))["outlook"] == "stronger"


def test_case_review_daily_cap(monkeypatch):
    _stub(monkeypatch)
    now = datetime.now(timezone.utc).isoformat()
    run(TDB.case_items.insert_many([{"id": f"r{i}", "case_id": "x", "user_id": PRO["id"], "kind": "case_review",
                                     "input_hash": str(i), "data": {}, "created_at": now} for i in range(5)]))
    with pytest.raises(HTTPException) as e:
        run(server.case_review("case1", server.CaseReviewRequest(), user=dict(PRO)))
    assert e.value.status_code == 429


def test_review_finish_safeguards(monkeypatch):
    _stub(monkeypatch)
    review = {"outlook": "75%", "strengths": ["You have a 70% chance of success"],
              "authorities": [{"name": "Employment Rights Act 1996 s.100", "point": "health and safety dismissal"},
                              {"name": "Imaginary Workers Act 2019 s.4", "point": "invented"}],
              "opposing_arguments": [{"argument": "Conduct", "response": "Emails show otherwise"}],
              "summary_for_professional": "Neutral summary"}
    research = {"citations": [], "sources": [{"title": "Employment Rights Act 1996 s.100", "content": "dismissal health and safety"}]}
    dl = [{"title": "ACAS early conciliation — estimate, check", "due": datetime(2027, 2, 2).date(), "note": "check"}]
    out = run(server._review_finish(review, research, {"block": ""}, FACTS, dl))
    assert out["outlook"] == "unclear" and "70%" not in out["strengths"][0]
    assert [a["name"] for a in out["authorities"]] == ["Employment Rights Act 1996 s.100"]
    assert out["deadlines"][0]["due_at"].startswith("2027-02-02") and out["deadlines"][0]["estimate"]
    assert "not a solicitor" in out["disclaimer"] and out["legal_verification"]["status"] in ("not_checked", "unavailable")


def test_pro_complex_settings_and_models_unchanged():
    assert lex_output.PRO_COMPLEX_MAX == 4000 and lex_output.SONNET_MAX == {False: 2600, True: 4000}
    assert lex_output.SONNET_BUDGET == {False: 1024, True: 1500}
    assert server.lex_model_for_tier("pro") == ("anthropic", "claude-sonnet-5-5", 1400)
    assert server.lex_model_for_tier("plus") == ("openai", "gpt-5.2", 1400)
    assert server.lex_model_for_tier("free") == ("anthropic", "claude-haiku-5-5", 1200)
    assert "statutory exceptions" in legal_reasoning.PRO_DETAIL and "%" not in legal_reasoning.PRO_DETAIL
    assert server.FEATURE_MIN_TIER["case_review"] == "pro" and server.FEATURE_MIN_TIER["outcome_predict"] == "pro"
    assert legal_reasoning.depth("What is a section 21 notice?") == "simple"


def test_failed_review_is_refunded_and_reported(monkeypatch):
    calls = _stub(monkeypatch, reply="not json at all")
    refunds = []

    async def charge(user, tier, feature, amount=1):
        pass

    async def refund(uid, feature):
        refunds.append(feature)
    monkeypatch.setattr(server.stage3, "charge", charge)
    monkeypatch.setattr(server.stage3, "refund", refund)
    run(server.case_review("case1", server.CaseReviewRequest(), user=dict(PRO)))
    run(calls["tasks"].pop())
    out = run(server.case_review_latest("case1", user=dict(PRO)))
    assert out["status"] == "failed" and refunds == ["doc_analyze"] and "Nothing was used" in out["detail"]


def test_case_facts_decrypt_summary():
    case, facts = run(server._case_review_facts("case1", dict(PRO)))
    assert "health and safety complaint" in facts and "enc:v1:" not in facts
