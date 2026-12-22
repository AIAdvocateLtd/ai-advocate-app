"""Recent conversation memory for Lex chat (shared by regular and live-typed chat)."""
import re
import time
from typing import Callable, List, Tuple

MAX_EXCHANGES = 12          # most recent question+answer exchanges loaded
CHAR_BUDGET = 24000         # soft cap on history size sent to the AI
ALWAYS_KEEP = 4             # newest exchanges are never dropped for size
KEEP_FULL = 2               # the newest Lex answers are always sent word for word
CONDENSE_OVER = 1500        # older Lex answers longer than this are sent as their key points
CONDENSED_MAX = 3000
CONDENSED_NOTE = ("[Earlier Lex answer shortened for memory: its opening and the lines with figures, dates, deadlines, law "
                  "references, admissions, disputed points, witnesses, agreements, contract terms, arguments, instructions and next "
                  "steps were kept, most important first. The customer's own messages are always complete.]")
_FACT = re.compile(r"£|\$|€|%|\b\d{1,2}(?:st|nd|rd|th)?\s(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*|"
                   r"\b(?:19|20)\d\d\b|\b\d+\s?(?:working\s)?(?:days?|weeks?|months?|years?|hours?)\b|"
                   r"\b(?:s|section|reg|regulation|rule|article|para|paragraph|schedule|part|CPR|PD)\.?\s?\d|"
                   r"\b(?:Act|Regulations|Order|deadline|limitation|time limit|tribunal|court|ACAS|claim form|ET1|notice|"
                   r"evidence|appeal|hearing)\b", re.I)
_LEGAL = re.compile(r"\b(?:admit\w*|accept(?:s|ed)?|agree(?:d|s|ment)?|promis\w*|verbal\w*|oral(?:ly)?|den(?:y|ies|ied)|disput\w*|"
                    r"alleg\w*|witness\w*|statement|said that|told (?:you|them|him|her)|contract\w*|clause|terms?|obligation\w*|"
                    r"duty|liab\w*|breach\w*|argu\w*|counter\w*|position|instruct\w*|asked (?:you|me|us) to|(?:does|do) not want|"
                    r"confidential|without prejudice|offer\w*|settle\w*|apolog\w*|recording|photo\w*|emails?|texts?|letter)\b", re.I)
_STEP = re.compile(r"\b(?:must|should|need to|do not|don't|never|always|next step|first|then|contact|keep|send|apply)\b", re.I)
_BACKREF = re.compile(r"\b(?:earlier|before|previous(?:ly)?|you (?:said|mentioned|told|gave|wrote|suggested)|that (?:deadline|date|"
                      r"letter|figure|amount|section|step)|remind me|go back|first answer|last answer)\b", re.I)
CUSTOMER_BUDGET = 8000      # extra room for the customer's own earlier messages once Lex's old answers no longer fit
OMITTED_ANSWER = "[Lex's answer to this earlier message is not included for length; the customer's message above is complete.]"
_flag = {"at": -1e9, "on": True}


async def optimise_on(db) -> bool:
    """Memory optimisation switch (app_flags lex_efficiency.memory); on unless explicitly switched off."""
    if time.monotonic() - _flag["at"] > 30:
        doc = await db.app_flags.find_one({"_id": "lex_efficiency"}, {"_id": 0, "memory": 1})
        _flag.update(at=time.monotonic(), on=(doc or {}).get("memory", True) is not False)
    return _flag["on"]


def condense(text: str) -> str:
    """Deterministic shortening (no AI, nothing added): opening paragraph + lines carrying facts, then steps."""
    if len(text) <= CONDENSE_OVER:
        return text
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    head = paras[0][:700]
    lines = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n", "\n".join(paras[1:])) if x.strip()]
    score = [(len(_FACT.findall(x)) * 2 + len(_LEGAL.findall(x)) * 2 + (1 if _STEP.search(x) else 0), i) for i, x in enumerate(lines)]
    keep, used = set(), len(head)
    for sc, i in sorted(score, key=lambda t: (-t[0], t[1])):
        if sc and used + len(lines[i]) < CONDENSED_MAX:
            keep.add(i)
            used += len(lines[i]) + 1
    if used > 0.8 * len(text):
        return text
    return "\n".join([head] + [lines[i] for i in sorted(keep)] + [CONDENSED_NOTE])


def _words(t: str) -> set:
    return {w for w in re.findall(r"[a-z0-9£]{5,}", t.lower())}


def _referred(message: str, newest_first: List[dict]) -> set:
    """Earlier answers the new message needs word for word: the one it points back to, and any whose dropped
    wording it overlaps strongly (so shortened context never hides what the customer is asking about)."""
    if not message:
        return set()
    mw = _words(message)
    out, best, idx = set(), 1, -1  # at most two earlier answers restored in full
    for i, ex in enumerate(newest_first):
        full = _words(ex["assistant"])
        if _BACKREF.search(message) and len(mw & full) > best:
            best, idx = len(mw & full), i
        if i >= KEEP_FULL and len(mw & (full - _words(condense(ex["assistant"])))) >= 3:
            out.add(i)
    ordered = ([idx] if idx >= 0 else []) + sorted(out - {idx})
    return set(ordered[:2])


async def load_recent_history(db, user_id: str, session_id: str, decrypt: Callable[[str], str],
                              message: str = "") -> Tuple[List[dict], int]:
    """Returns (chronological list of {user, assistant} exchanges, number of earlier exchanges omitted).
    Filtered by BOTH user_id and session_id so history can never cross users or conversations."""
    q = {"user_id": user_id, "session_id": session_id}
    total = await db.conversations.count_documents(q)
    docs = await db.conversations.find(
        q, {"_id": 0, "user_message": 1, "assistant_response": 1, "created_at": 1},
    ).sort("created_at", -1).to_list(length=MAX_EXCHANGES)
    newest_first = []
    for d in docs:
        try:
            um, ar = decrypt(d.get("user_message")) or "", decrypt(d.get("assistant_response")) or ""
        except Exception:
            continue
        if um or ar:
            newest_first.append({"user": um, "assistant": ar})
    optimise = await optimise_on(db)
    if optimise:
        ref = _referred(message, newest_first)
        newest_first = [ex if i < KEEP_FULL or i in ref else {**ex, "assistant": condense(ex["assistant"])}
                        for i, ex in enumerate(newest_first)]
    kept, used, facts = [], 0, 0
    for i, ex in enumerate(newest_first):
        size = len(ex["user"]) + len(ex["assistant"])
        if i >= ALWAYS_KEEP and used + size > CHAR_BUDGET:
            # the customer's own earlier facts outrank old Lex wording: keep their message, drop only Lex's old answer
            if optimise and ex["user"] and facts + len(ex["user"]) <= CUSTOMER_BUDGET:
                kept.append({**ex, "assistant": OMITTED_ANSWER})
                facts += len(ex["user"])
                continue
            break
        kept.append(ex)
        used += size
    kept.reverse()
    return kept, max(0, total - len(kept))


def history_note(omitted: int) -> str:
    if not omitted:
        return ""
    return (f"\n\nCONVERSATION MEMORY NOTE: {omitted} earlier exchange(s) in this conversation are not included above. "
            "If the user refers to something you cannot see, say plainly that you can't see that earlier part and ask "
            "them to repeat the key details. Never pretend to remember it.")


def to_messages(exchanges: List[dict]) -> List[dict]:
    out = []
    for ex in exchanges:
        if ex["user"]:
            out.append({"role": "user", "content": ex["user"]})
        if ex["assistant"]:
            out.append({"role": "assistant", "content": ex["assistant"]})
    return out
