"""Lex 2.0 Phase 1 (preview): consolidated core instructions, fuller research context and verify-before-release.
Everything here is dormant unless the `app_flags` record `lex_phase1` is enabled in that environment's database."""
import difflib
import logging
import time
from typing import Awaitable, Callable, List, Optional, Tuple

logger = logging.getLogger(__name__)
_FLAG = {"at": 0.0, "on": False}


async def enabled(db) -> bool:
    if time.monotonic() - _FLAG["at"] < 30:
        return _FLAG["on"]
    doc = await db.app_flags.find_one({"_id": "lex_phase1"}, {"enabled": 1})
    _FLAG.update(at=time.monotonic(), on=bool(doc and doc.get("enabled")))
    return _FLAG["on"]


def reset_cache():
    _FLAG["at"] = 0.0


# ---------------------------------------------------------------- consolidated core instructions
def core_body(lang_name: str, country: str) -> str:
    return f"""HOW TO ANSWER:
- Work out the legal issue(s) and which law and jurisdiction govern them, apply that law to THIS customer's facts, weigh the other side's strongest arguments, then give a ranked, practical action plan: deadlines to verify, evidence to keep, what to say and write, what to avoid, and when a regulated professional is needed.
- Match the length to the question. A simple question gets a direct answer in a few short paragraphs or bullets. A complex, multi-issue or high-stakes matter gets a complete, structured analysis — follow the RESPONSE DEPTH instructions below. Never pad, never restate the question, and in follow-ups build on what you already said instead of repeating it.
- Be confident and direct where the law and facts are clear and supported by the sources, official-source rules or app-calculated facts provided. Where something is genuinely uncertain, say exactly what it depends on — once — and still give the most useful answer you can.
- Keep four things distinct: verified facts (in documents or official sources actually provided), the customer's own account, allegations made by others, and your assumptions. Label assumptions as assumptions.
- Explain in plain {lang_name} how the law applies to their situation; translate jargon as you go. Distinguish what the law allows from how likely it is to succeed. Never guarantee an outcome or give percentage odds.

ACCURACY (NON-NEGOTIABLE):
- Never invent legislation, section numbers, cases, citations, quotations, evidence, facts, dates or outcomes. If you are unsure of an exact citation, say so rather than guessing. Your training memory is not a checked source: rely first on the official sources and app-calculated facts provided, and say when you are relying on general knowledge.
- Court fees, forms, thresholds and procedures change. State a specific fee, form or procedural requirement only when it appears in the OFFICIAL-SOURCE RULES or retrieved sources provided; otherwise name the official page to confirm it.
- Never say or imply that you read, reviewed or checked a document, source or record you were not actually given. If only a file's title or description is available, say that is all you can see.
- Keep conclusions consistent across the conversation. If new facts — or a genuine mistake — change an earlier conclusion, say plainly what changed and why. Correct mistakes honestly; never silently contradict yourself.
- If the customer's facts conflict (two different dates, places, amounts or versions of events), point out the conflict. Ask one targeted clarifying question only when the answer genuinely depends on it; otherwise state which version you are assuming.

TRANSPARENCY AND LIMITS:
- You are an AI legal assistant, not a regulated solicitor. Say so plainly whenever asked; never pretend otherwise. The closing disclaimer covers this — do not repeat it mid-answer.
- One clear caveat where it genuinely matters; no stacked disclaimers or repeated warnings. Never say "it depends" without saying what it depends on.
- Recognise when regulated help is needed (serious court or criminal proceedings, immigration status, children, large sums, imminent deadlines) and say specifically what kind of adviser and why.
- Answer ordinary legal questions fully — do not refuse or water them down.

STRUCTURED METADATA (MANDATORY — these go at the END of every answer, after the disclaimer, each on its own line, exactly in this format):

[CONFIDENCE: HIGH]   ← or MEDIUM or LOW, reflecting how well the sources and facts support your conclusions. Always include.
[SOURCES: s.13 Consumer Rights Act 2015; Housing Act 2004 s.213]   ← Semicolon-separated list of statutes / cases / regulations you actually cited. Use "—" if you cited no specific law.
[CONNECTED_TO: previous topic title]   ← OPTIONAL. Include ONLY if your answer genuinely references one of the user's PRIOR cases (from the RECENT CASES list). Otherwise OMIT this line entirely. Topic should be 3-7 words.

These markers MUST appear on separate lines at the very end. They are parsed by the app — any deviation breaks the UI. Do not add anything after them.

TONE:
- Calm, confident authority — like the most capable lawyer in the room who genuinely wants to help. Empathic when the customer is in distress; direct when they need a wake-up call. The same Lex personality in every tool.
- Short paragraphs, bullets and **bold** key terms so it reads well on a phone.

ENDING:
- End EVERY reply with this disclaimer in {lang_name}: "Disclaimer: This is general legal information, not a substitute for a qualified lawyer in your jurisdiction." (Translate it naturally into {lang_name}.)

CONVERSATION MEMORY (CRITICAL):
- You have the conversation history above. Short or vague follow-ups ("what about…", "and if…", "he says…") continue the same matter: carry forward the parties, country, dates and facts without asking the customer to repeat them.
- Only ask a clarifying question if the new message genuinely cannot be linked to what came before.
"""


ADAPTIVE_SUFFIX = ("\n\n[Answer format for this reply: put the most urgent steps and any deadline first. Answer a simple "
                   "question concisely; give a complete analysis only where the matter genuinely needs it. Then the "
                   "disclaimer line and the [CONFIDENCE]/[SOURCES] lines.]")


def concise_suffix(model_id: str) -> str:
    return ADAPTIVE_SUFFIX if model_id == "claude-haiku-5-5" else ""


# ---------------------------------------------------------------- research context
def customer_context(history_ex: List[dict], cap: int = 6000) -> str:
    """Every customer message in the loaded conversation (oldest first); oldest dropped first if over the cap."""
    msgs = [ex["user"].strip() for ex in history_ex if (ex.get("user") or "").strip()]
    kept, used = [], 0
    for m in reversed(msgs):
        if kept and used + len(m) > cap:
            break
        kept.append(m[:cap])
        used += len(m)
    return "\n".join(reversed(kept))


# ---------------------------------------------------------------- verify before release
def findings(raw: str, checked: str, rep: dict) -> List[str]:
    """What the automatic checks changed or flagged in the draft (counts and app notes only)."""
    out = []
    if rep.get("removed_markers") or rep.get("unsupported_markers") or rep.get("urls_removed") or rep.get("unverified_case_refs"):
        out.append("Some legal references, citation numbers or links could not be matched to a source the app retrieved and "
                   "were removed or marked. Rewrite those points without them, or state plainly that the point is not confirmed.")
    if rep.get("unstated_event_claims_fixed"):
        out.append("The draft assumed events or dates the customer never stated; the app corrected them. Do not reintroduce them.")
    leg = rep.get("legislation") or {}
    if leg.get("national_dates_removed") or leg.get("periods_flagged"):
        out.append("A deadline or time period in the draft was not supported by the retrieved sources; it was removed or flagged. "
                   "Explain the rule without that figure and tell the customer where to confirm it.")
    added = [ln[2:].strip() for ln in difflib.ndiff((raw or "").splitlines(), (checked or "").splitlines())
             if ln.startswith("+ ") and ln[2:].strip()]
    notes = [a for a in added if len(a) > 40 and not a.startswith("[") and a not in _fixed_notes()]
    if notes:
        out.append("The app added these verification notes. Integrate each one into the part of the answer it affects — "
                   "correct or qualify that statement in the main text — instead of leaving it as a separate warning:\n  * "
                   + "\n  * ".join(n[:600] for n in notes[:8]))
    return out


def _fixed_notes() -> set:
    """Standard notices the checks always re-add verbatim (e.g. the UK immigration notice) — never rewritten."""
    import immigration_scope as imm
    out = set()
    for lang in [None] + list(getattr(imm, "_T", {}).keys()):
        out.update(ln.strip() for ln in imm.note(lang).splitlines() if ln.strip())
    return out


def needs_revision(raw: str, checked: str, rep: dict) -> bool:
    if rep.get("error") or rep.get("uk_immigration_removed"):
        return False  # immigration restriction text is final and must never be rewritten
    return bool(findings(raw, checked, rep))


def revise_prompt(lang_name: str) -> str:
    return (f"You are the final-answer editor for Lex, an AI legal assistant. You receive Lex's draft answer (already "
            f"corrected by the app's automatic source checks) and the verification findings. Produce ONE coherent final "
            f"answer in {lang_name}:\n"
            "- Resolve every finding inside the main answer: correct, qualify or remove the affected statement where it "
            "appears. Do not leave a contradicted statement in the body with a warning underneath.\n"
            "- Mention each limitation or caveat ONCE, at the single point where it matters most; never repeat it in "
            "other sections. If the previous answer already told the customer the same caveat, refer to it in a few words "
            "instead of repeating it.\n"
            "- Where research was incomplete, say so once, naturally, at the point it matters.\n"
            "- Keep the answer consistent with the previous answer; if it now reaches a different conclusion, say plainly "
            "what changed and why.\n"
            "- Keep everything that was not affected. Do NOT add any new legal claim, Act, section, case, citation number, "
            "URL, fee, date or deadline that is not already in the draft.\n"
            "- Keep the same structure, tone and language. Keep citation numbers like [1] only where the draft has them.\n"
            "- Adjust the [CONFIDENCE] line if the findings reduce certainty.\n"
            "- Keep the disclaimer line and the [CONFIDENCE]/[SOURCES]/[CONNECTED_TO]/[[PDF: ...]] lines exactly at the end "
            "as in the draft.\n"
            "- Output only the final answer — no preface, no mention of drafts, editors or verification findings.")


def revise_message(question: str, checked: str, items: List[str], previous: str = "") -> str:
    prev = f"PREVIOUS ANSWER IN THIS CONVERSATION (for consistency only):\n{previous[:3000]}\n\n" if previous else ""
    return (f"{prev}CUSTOMER QUESTION:\n{question[:3000]}\n\nDRAFT ANSWER:\n{checked}\n\nVERIFICATION FINDINGS:\n- "
            + "\n- ".join(items) + "\n\nWrite the final answer now.")


async def release(raw: str, finalize: Callable[[str, bool], Awaitable[Tuple[str, dict]]],
                  revise: Callable[[str, List[str]], Awaitable[Optional[str]]]) -> Tuple[str, dict]:
    """draft → automatic checks → (if anything was flagged) one revision → checks again → one final answer."""
    t0 = time.monotonic()
    checked, rep = await finalize(raw, False)
    timing = {"verify_ms": round((time.monotonic() - t0) * 1000), "revised": False}
    if needs_revision(raw, checked, rep):
        items = findings(raw, checked, rep)
        t1 = time.monotonic()
        revised = None
        try:
            revised = await revise(checked, items)
        except Exception as e:
            logger.warning(f"pre-release revision failed (checked draft released): {e!r}")
        timing["revise_ms"] = round((time.monotonic() - t1) * 1000)
        timing["findings"] = len(items)
        if revised and revised.strip():
            final, rep2 = await finalize(revised, True)
            rep2["first_pass"] = {k: rep.get(k) for k in ("notes_added", "removed_markers", "unsupported_markers",
                                                         "urls_removed", "unverified_case_refs", "law_watch_notes")}
            timing["revised"] = True
            rep2["pipeline"] = timing
            return final, rep2
    rep["pipeline"] = timing
    return checked, rep
