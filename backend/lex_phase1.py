"""Lex 2.0 Phase 1 (preview): consolidated core instructions, fuller research context and verify-before-release.
Everything here is dormant unless the `app_flags` record `lex_phase1` is enabled in that environment's database."""
import difflib
import logging
import re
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
- Citation discipline: use [n] numbers only for the numbered sources provided, and give a case name, section number or link only when it appears in those sources or the OFFICIAL-SOURCE RULES (or you are certain it exists and applies in this jurisdiction). Otherwise name the Act without a section number or state the principle — an unverifiable reference is removed by the app's checks and weakens the answer.
- Before you name a provision, check it applies in the customer's jurisdiction (England & Wales, Scotland and Northern Ireland often differ).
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

[CONFIDENCE: HIGH]   ← or MEDIUM or LOW: how certain the main legal conclusion is. Long-established law you are sure of (e.g. a statute's core rule) can be HIGH or MEDIUM even if no live source was retrieved — say once that it wasn't checked live. Use LOW only when the conclusion itself is genuinely uncertain (unclear facts, unsettled law, missing key information). Always include.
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


def status_text(stage: str, sources: bool) -> str:
    """Typing-indicator wording. Only mentions legal sources when they are really being used or checked."""
    if stage == "draft":
        return "Reading the legal sources found and preparing your answer…" if sources else "Preparing your answer…"
    return "Checking legal sources and reviewing your answer…" if sources else "Reviewing your answer…"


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
INFO_KINDS = {"pending_changes"}  # informational source notes: kept as a short footnote, never trigger a rewrite


def _kind(line: str) -> Optional[str]:
    low = line.lower()
    if "open government licence" in low or re.fullmatch(r"\*\*[^*]+:\*\*", line.strip()):
        return None
    if "not yet shown in its text" in low or "not yet shown in the text" in low:
        return "pending_changes"
    if "for some purposes or places" in low:
        return "partial_change"
    if "legislation.gov.uk" in low and line.lstrip().startswith("- "):  # a legislation-check note line
        if "could not be found" in low or "as repealed" in low or re.search(r"\bnot (?:yet )?in force\b", low) \
                or "territorial extent" in low or "does not extend" in low:
            return "legislation_status"
        return "legislation_info"  # located / amended / in force: informational, kept as a note
    if "[⚠ see legislation check]" in line and "⚠ unverified" not in line:
        return "marker_echo"  # body marker pointing at a legislation note; that note decides materiality
    if "⚠ unverified" in line or "[⚠" in line:
        return "refs"
    if "law-change" in low or "repealed" in low or "not in force" in low:
        return "legislation_status"
    if "amended" in low or "in force" in low:
        return "legislation_info"
    if "territorial extent" in low or "could not be found on legislation.gov.uk" in low or "find case law" in low \
            or "treat it as unverified" in low:
        return "legislation_status"
    if "official sources" in low or "research" in low:
        return "research"
    if "acas" in low:
        return "guidance"
    return "note"


def classify(raw: str, checked: str, rep: dict) -> List[Tuple[str, str]]:
    """(kind, instruction) for everything the automatic checks changed or flagged in the draft."""
    out = []
    if rep.get("removed_markers") or rep.get("unsupported_markers") or rep.get("urls_removed") or rep.get("unverified_case_refs"):
        out.append(("refs", "Some legal references, citation numbers or links could not be matched to a source the app "
                    "retrieved and were removed or marked. Do not present them as verified: remove them, or keep the point "
                    "only as general guidance without the reference. Reconsider any conclusion that depended on them."))
    if rep.get("unstated_event_claims_fixed"):
        out.append(("events", "The draft assumed events or dates the customer never stated; the app corrected them. "
                    "Do not reintroduce them."))
    leg = rep.get("legislation") or {}
    if leg.get("national_dates_removed") or leg.get("periods_flagged"):
        out.append(("periods", "A deadline or time period in the draft was not supported by the retrieved sources; it was "
                    "removed or flagged. Explain the rule without that figure and say where to confirm it."))
    added = [ln[2:].strip() for ln in difflib.ndiff((raw or "").splitlines(), (checked or "").splitlines())
             if ln.startswith("+ ") and ln[2:].strip()]
    fixed = _fixed_notes()
    block = None
    for a in added:
        hdr = next((v for h, v in APP_BLOCKS.items() if a.startswith(h)), None)
        if hdr:
            block = hdr
        elif not a.startswith("- "):
            block = None
        if len(a) <= 40 or a.startswith("[") or a in fixed:
            continue
        k = block or _kind(a)
        if k:
            out.append((k, "App verification note — work it into the part of the answer it affects (correct or qualify "
                           "that statement in the main text) instead of leaving it as a separate warning: " + a[:600]))
    return out


# Deterministic sections the app appends (already correct; Phase 3 keeps them as they are instead of rewriting).
APP_BLOCKS = {"**Dates worked out by the app**": "app_dates", "**Time-limit points to check**": "app_dates",
              "**Your rights:**": "app_help", "**Official guidance check": "guidance", "**Law-change check": "law_watch",
              "**Date check:**": "datecheck"}
# Phase 3 targeted policy: only these trigger a full rewrite; everything else is kept as an app note.
MATERIAL = {"refs", "periods", "events", "legislation_status", "datecheck"}


_CONTRASTED = re.compile(r"\b(?:not|doesn't|does not|isn't)\b[^.\n]{0,60}\b(?:Northern Ireland|Scotland|Wales)\b|"
                         r"England and Wales(?: only)?,? (?:not|rather than)", re.I)


def _material(k: str, t: str, checked: str) -> bool:
    if k not in MATERIAL:
        return False
    # extent note where the answer itself already says the provision does not apply in the customer's nation
    return not (k == "legislation_status" and ("territorial extent" in t.lower() or "does not extend" in t.lower())
                and _CONTRASTED.search(checked or ""))


def _refs_only_stray_numbers(rep: dict) -> bool:
    """Only citation numbers pointing at no retrieved source were dropped — the claim text is unchanged and any Act or
    section it names is still checked separately, so no rewrite is needed for that alone."""
    return bool(rep.get("removed_markers")) and not (rep.get("unsupported_markers") or rep.get("urls_removed")
                                                     or rep.get("unverified_case_refs"))


def material_kinds(raw: str, checked: str, rep: dict) -> List[str]:
    out = set()
    for k, t in classify(raw, checked, rep):
        if k == "refs" and t.startswith("Some legal references") and _refs_only_stray_numbers(rep):
            continue
        if _material(k, t, checked):
            out.add(k)
    return sorted(out)


def dedupe_paragraphs(text: str) -> str:
    """Targeted correction: drop exact repeats of a paragraph (e.g. a disclaimer added twice)."""
    seen, out = set(), []
    for para in (text or "").split("\n\n"):
        key = re.sub(r"\s+", " ", para.strip().lower())
        if len(key) > 60 and key in seen:
            continue
        seen.add(key)
        out.append(para)
    return "\n\n".join(out)


def findings(raw: str, checked: str, rep: dict) -> List[str]:
    return [t for k, t in classify(raw, checked, rep) if k not in INFO_KINDS]


def _fixed_notes() -> set:
    """Standard notices the checks always re-add verbatim (e.g. the UK immigration notice) — never rewritten."""
    import immigration_scope as imm
    out = set()
    for lang in [None] + list(getattr(imm, "_T", {}).keys()):
        out.update(ln.strip() for ln in imm.note(lang).splitlines() if ln.strip())
    return out


def needs_revision(raw: str, checked: str, rep: dict, targeted: bool = False) -> bool:
    if rep.get("error") or rep.get("uk_immigration_removed"):
        return False  # immigration restriction text is final and must never be rewritten
    return bool(material_kinds(raw, checked, rep) if targeted else findings(raw, checked, rep))


def source_list(citations: List[dict]) -> str:
    return "\n".join(f"[{c.get('n')}] {(c.get('title') or '')[:160]} {c.get('url') or ''}".strip()
                     for c in (citations or [])[:15])


def revise_prompt(lang_name: str) -> str:
    return (f"You are the final-answer editor for Lex, an AI legal assistant. You receive Lex's draft answer (already "
            f"corrected by the app's automatic source checks) and the verification findings. Produce ONE coherent final "
            f"answer in the same language as the draft (normally {lang_name}; keep any language the customer asked for or wrote in):\n"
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
            "- A case name, section number or link may stay only if it is in the SOURCES list or the draft's official-source "
            "rules; otherwise state the principle without the reference (also remove it from the [SOURCES] line).\n"
            "- Keep the same structure, tone and language. Keep citation numbers like [1] only where the draft has them.\n"
            "- Stay confident and direct wherever the content is supported. A finding about one point affects only that "
            "point: do not add caveats elsewhere, do not repeat 'not confirmed' labels, and do not lower the overall "
            "confidence unless a central conclusion was affected.\n"
            "- Adjust the [CONFIDENCE] line only if a central conclusion became less certain.\n"
            "- Keep the disclaimer line and the [CONFIDENCE]/[SOURCES]/[CONNECTED_TO]/[[PDF: ...]] lines exactly at the end "
            "as in the draft.\n"
            "- Findings marked INDEPENDENT REVIEW come from a second legal reviewer: fix each one only if its basis (a "
            "listed source, the case evidence or a well-established principle) supports it; you MAY add the missing issue, "
            "argument or correction in that case (still citing only listed sources). Ignore findings without support.\n"
            "- Cite case documents exactly as their passages are labelled (p. N for pages, s. N only for Word/text "
            "sections; contract clauses as cl. N).\n"
            "- Output only the final answer — no preface, and never mention drafts, notes, an earlier note, editors, "
            "reviewers, revisions or verification findings.")


def revise_message(question: str, checked: str, items: List[str], previous: str = "", sources: str = "") -> str:
    prev = f"PREVIOUS ANSWER IN THIS CONVERSATION (for consistency only):\n{previous[:3000]}\n\n" if previous else ""
    src = (f"SOURCES THE APP RETRIEVED OR CHECKED (the only references that may be cited; [n] numbers refer to these):\n"
           f"{sources}\n\n") if sources else ""
    return (f"{prev}{src}CUSTOMER QUESTION:\n{question[:3000]}\n\nDRAFT ANSWER:\n{checked}\n\nVERIFICATION FINDINGS:\n- "
            + "\n- ".join(items) + "\n\nWrite the final answer now.")


_INTERNAL = re.compile(r"[^.\n]*\b(?:an? earlier note|the earlier note|previous draft|earlier draft|the draft answer|"
                       r"independent review(?:er)?|verification findings?|the reviewer)\b[^.\n]*\.?\s*", re.I)


def strip_internal(text: str) -> str:
    """Deterministic backstop: internal pipeline wording never reaches the customer."""
    return _INTERNAL.sub("", text or "")


async def release(raw: str, finalize: Callable[[str, bool], Awaitable[Tuple[str, dict]]],
                  revise: Callable[[str, List[str]], Awaitable[Optional[str]]],
                  critic: Optional[Callable[[str], Awaitable[List[str]]]] = None, targeted: bool = False,
                  on_stage: Optional[Callable[[str], None]] = None) -> Tuple[str, dict]:
    """draft → automatic checks (+ Phase 3 independent review) → (if anything was flagged) one revision → checks again
    → one final answer."""
    stage = on_stage or (lambda _s: None)
    t0 = time.monotonic()
    stage("verify")
    checked, rep = await finalize(raw, False)
    timing = {"verify_ms": round((time.monotonic() - t0) * 1000), "revised": False,
              "kinds": sorted({k for k, _ in classify(raw, checked, rep)}),
              "would_rewrite_v1": needs_revision(raw, checked, rep)}
    if targeted:
        timing["material"] = material_kinds(raw, checked, rep)
        # app-generated note text only (what triggered a rewrite), for the rewrite-cause analysis
        timing["material_lines"] = [t[-220:] for k, t in classify(raw, checked, rep) if _material(k, t, checked)
                                    and not (t.startswith("Some legal references") and _refs_only_stray_numbers(rep))][:6]
    review = []
    if critic:
        stage("review")
        t2 = time.monotonic()
        try:
            review = await critic(checked)
        except Exception as e:
            logger.warning(f"independent review failed (continuing): {type(e).__name__}")
        timing.update(critic_ms=round((time.monotonic() - t2) * 1000), critic_findings=len(review))
    need = needs_revision(raw, checked, rep, targeted)
    if need or review:
        items = (findings(raw, checked, rep) if need else []) + review
        stage("revise")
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
            left = [t for k, t in classify(revised, final, rep2)
                    if k in ("refs", "periods") or "source check" in t.lower()]
            if left and not rep2.get("uk_immigration_removed"):  # the rewrite kept an unmatched reference: one corrective pass
                try:
                    again = await revise(final, left)
                    if again and again.strip():
                        final, rep2 = await finalize(again, True)
                        timing["second_revision"] = True
                except Exception as e:
                    logger.warning(f"corrective revision failed (checked answer released): {e!r}")
            rep2["first_pass"] = {k: rep.get(k) for k in ("notes_added", "removed_markers", "unsupported_markers",
                                                         "urls_removed", "unverified_case_refs", "law_watch_notes")}
            timing["revised"] = True
            rep2["pipeline"] = timing
            return strip_internal(final), rep2
    rep["pipeline"] = timing
    return strip_internal(dedupe_paragraphs(checked) if targeted else checked), rep


PATCH_PROMPT = ("You are the final-answer editor for Lex, an AI legal assistant. You receive a checked draft and verification "
                "findings. Fix ONLY what the findings require, as targeted edits. Return ONLY JSON:\n"
                '{"edits": [{"find": "<exact text copied from the draft, 1-3 sentences>", "replace": "<corrected text>"}], '
                '"rewrite": false}\n'
                "- Copy each `find` exactly, character for character, from the DRAFT ANSWER; keep it as short as uniquely possible.\n"
                "- Also correct any dependent statement (summary, bottom line, next steps) that the same error affects.\n"
                "- Use an empty replace to delete. Keep unaffected text, citations, calculations and the final marker lines.\n"
                "- Do NOT add any new Act, section, case, citation number, URL, fee, date or deadline that is not in the draft "
                "or the SOURCES list. Ignore findings without support from a listed source or well-established principle.\n"
                "- Set \"rewrite\": true (and no edits) ONLY if an error changes the overall legal position, remedy, "
                "jurisdiction or reasoning so much that passage edits cannot fix it.\n"
                "- Never mention drafts, editors, reviewers or findings in the replacement text.")


def apply_patch(draft: str, raw: str) -> Optional[str]:
    """Applies targeted edits deterministically. None = fall back to the full editing pass (a rewrite was requested,
    the reply was not valid, or an edit's text is not found exactly once)."""
    import json as _j
    try:
        s, e = raw.index("{"), raw.rindex("}") + 1
        d = _j.loads(raw[s:e])
    except Exception:
        return None
    edits = d.get("edits") or []
    if d.get("rewrite") or not isinstance(edits, list) or not edits or len(edits) > 12:
        return None
    out = draft
    for ed in edits:
        f, r = (ed or {}).get("find") or "", (ed or {}).get("replace")
        if not f or r is None or out.count(f) != 1:
            return None
        out = out.replace(f, r, 1)
    return out
