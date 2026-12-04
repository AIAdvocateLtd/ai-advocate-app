import asyncio
import json

import lex_phase1
import lex_phase3
import privacy_scrub
import restricted_data


def test_restricted_screen_health_and_criminal():
    assert restricted_data.screen("I was dismissed after my cancer diagnosis") == "health"
    assert restricted_data.screen("I was arrested last week and charged with theft") == "criminal"
    assert restricted_data.screen("Can my landlord keep my deposit?") is None
    # Option A: a medical-negligence question is no longer held by topic; only a disclosed detail is generalised for review
    assert restricted_data.screen("What is the time limit for a clinical negligence claim?", "medical_negligence") is None
    assert restricted_data.screen("I had surgery and the surgeon made a mistake", "medical_negligence") == "health"


def test_redact_keeps_meaning_and_case():
    out = privacy_scrub.redact_text("My name is Jane Doe, email jane@x.com, 07700 900123, 12 Hill Road, SY1 1AA. "
                                    "I'm worried about eviction.")
    assert "Jane" not in out and "jane@x.com" not in out and "07700" not in out and "SY1 1AA" not in out
    assert "[email]" in out and "[phone]" in out and "I'm worried about eviction" in out


def test_search_query_generalises_sensitive_facts():
    q = privacy_scrub.scrub_query("dismissed after cancer diagnosis Mr John Smith disability discrimination")
    assert "cancer" not in q and "John" not in q and "discrimination" in q


def _cls(added):
    raw = "Answer body line one that is long enough to count here."
    return raw, raw + "\n\n" + "\n".join(added)


def test_targeted_policy_keeps_app_blocks_as_notes():
    raw, checked = _cls(["**Dates worked out by the app** (from the dates you gave — not legally checked):",
                         "- Employment tribunal claim (ACAS first): **14 December 2026**",
                         "**Legislation check (legislation.gov.uk):**",
                         "- legislation.gov.uk lists changes to “Children Act 1989, section 8” that are not yet shown in its text — check."])
    assert lex_phase1.needs_revision(raw, checked, {}) is True           # Phase 1 policy: rewrite
    assert lex_phase1.needs_revision(raw, checked, {}, targeted=True) is False


def test_targeted_policy_still_rewrites_material():
    raw, checked = _cls(["- “Courts and Legal Services Act 1990, section 58” appears on legislation.gov.uk as repealed, so it may no longer apply."])
    assert lex_phase1.needs_revision(raw, checked, {}, targeted=True) is True
    raw, checked = _cls(["**Date check:** 3 March 2027 was not given by you or calculated by the app, so treat it as unconfirmed."])
    assert lex_phase1.needs_revision(raw, checked, {}, targeted=True) is True
    assert lex_phase1.needs_revision("x", "x", {"unsupported_markers": 1}, targeted=True) is True


def test_dedupe_paragraphs():
    d = "Lex is an AI legal assistant, not a solicitor, and this is general legal information only."
    assert lex_phase1.dedupe_paragraphs(f"A\n\n{d}\n\nB\n\n{d}").count(d) == 1


def test_release_targeted_skips_rewrite_and_reports_old_policy():
    async def fin(text, integrated):
        return text + "\n\n**Dates worked out by the app** (from the dates you gave):\n- Deadline: **1 May 2027**", {}

    async def rev(checked, items):
        raise AssertionError("must not rewrite")
    out, rep = asyncio.run(lex_phase1.release("Draft answer that is long enough to be a real answer.", fin, rev,
                                              targeted=True, on_stage=lambda s: None))
    assert rep["pipeline"]["revised"] is False and rep["pipeline"]["would_rewrite_v1"] is True


def test_critic_keeps_only_material_with_basis(monkeypatch):
    items = [{"type": "wrong_law", "severity": "material", "problem": "p1", "fix": "f", "basis": "source [1]"},
             {"type": "style", "severity": "minor", "problem": "p2", "fix": "f", "basis": "source [2]"},
             {"type": "missed_issue", "severity": "material", "problem": "p3", "fix": "f", "basis": "n/a"}]

    class R:
        model = "gpt-6-sol"
        usage = None
        choices = [type("C", (), {"message": type("M", (), {"content": json.dumps(items)})()})()]

    async def fake(**k):
        return R()
    import litellm
    import ai_usage
    monkeypatch.setattr(litellm, "acompletion", fake)
    monkeypatch.setattr(ai_usage, "record", lambda **k: None)
    out = asyncio.run(lex_phase3.critique({"provider": "openai", "model": "gpt-6-sol", "effort": "medium"},
                                          "q", "", "", "", "draft", "k"))
    assert len(out) == 1 and "p1" in out[0]


def test_critic_not_used_on_moderate_by_default():
    hs = {"level": "high", "domains": ["housing"]}
    assert lex_phase3.wants_critic("M", hs, {}) is False
    assert lex_phase3.wants_critic("C", None, {}) is True


def test_prompt_common_block_for_m_and_above():
    assert "conditional calculation" in lex_phase3.prompt_block("M", "M")
    assert lex_phase3.prompt_block("S", "S") == ""


def test_stray_citation_numbers_alone_do_not_force_rewrite():
    assert lex_phase1.needs_revision("x", "x", {"removed_markers": 2}, targeted=True) is False
    assert lex_phase1.needs_revision("x", "x", {"removed_markers": 2, "unsupported_markers": 1}, targeted=True) is True
    assert lex_phase1.needs_revision("x", "x", {"removed_markers": 2}) is True  # Phase 1 policy unchanged


def test_extent_note_not_material_when_answer_already_contrasts():
    raw = "In Northern Ireland the Matrimonial Causes Act 1973 does not apply in Northern Ireland; the 1978 Order does."
    checked = raw + "\n\n- legislation.gov.uk records the territorial extent of “Matrimonial Causes Act 1973, section 1” as England and Wales (not Scotland or Northern Ireland), so it does not extend to Northern Ireland."
    assert lex_phase1.needs_revision(raw, checked, {}, targeted=True) is False


def test_located_and_amended_notes_are_informational():
    raw = "Body text that is long enough to be counted as a real answer line."
    checked = raw + "\n\n- legislation.gov.uk confirms the provision exists and is in force — it does not confirm this answer's interpretation."
    assert lex_phase1.needs_revision(raw, checked, {}, targeted=True) is False
