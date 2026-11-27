"""Phase 3 routing/critic — mocked (no paid calls)."""
import asyncio
import lex_phase1
import lex_phase3


def test_levels_follow_task_not_tier():
    hs_high = {"level": "high"}
    assert lex_phase3.level("simple", None, {}, None, False, False, "What is a tenancy deposit?")[0] == "S"
    assert lex_phase3.level("complex", None, {}, None, False, False, "x")[0] == "C"
    assert lex_phase3.level("simple", None, {"conflict": True}, None, False, False, "x")[0] == "M"
    assert lex_phase3.level("moderate", None, {}, {"read": 4}, False, False, "x")[0] == "C"
    lvl, wanted = lex_phase3.level("complex", hs_high, {}, {"read": 9}, False, False, "x")
    assert (lvl, wanted) == ("C", "X")  # warrants Deep Think but no Deep Think access → honest note, not silent downgrade
    assert "fuller staged analysis" in lex_phase3.prompt_block(lvl, wanted)
    assert lex_phase3.level("simple", None, {}, None, True, False, "x") == ("X", "X")


def test_gen_params_per_provider():
    p, m, mx, ex = lex_phase3.gen(lex_phase3.LEVELS["C"])
    assert p == "anthropic" and ex["extra_body"]["thinking"]["budget_tokens"] == 10000 and mx > 10000
    p, m, mx, ex = lex_phase3.gen({"provider": "openai", "model": "gpt-6-sol", "out": 3000, "effort": "high"})
    assert ex["reasoning_effort"] == "high" and "reasoning_effort" in ex["allowed_openai_params"]
    assert lex_phase3.litellm_model("gemini", "gemini-4-argon") == "gemini/gemini-4-argon"


def test_critic_findings_trigger_one_revision_and_internal_wording_is_stripped():
    seen = {}

    async def fin(text, integrated):
        return text, {}

    async def rev(checked, items):
        seen["items"] = items
        return "Fixed answer. An earlier note about references is resolved. Next steps follow."

    async def critic(checked):
        return ["INDEPENDENT REVIEW (missed_issue): deposit penalty not mentioned — fix: add (basis: source [1])"]

    out, rep = asyncio.run(lex_phase1.release("Draft answer with no problems.", fin, rev, critic))
    assert seen["items"][0].startswith("INDEPENDENT REVIEW") and rep["pipeline"]["critic_findings"] == 1
    assert "earlier note" not in out and "Next steps follow." in out


def test_no_critic_means_unchanged_phase1_behaviour():
    async def fin(text, integrated):
        return text, {}

    async def rev(checked, items):
        raise AssertionError("no revision expected")
    out, rep = asyncio.run(lex_phase1.release("Clean answer.", fin, rev))
    assert out == "Clean answer." and "critic_ms" not in rep["pipeline"]
