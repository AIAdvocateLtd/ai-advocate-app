"""Deterministic safeguarding signals (no AI, no external calls, nothing stored).
Picks verified support contacts from support_directory and adds response guidance for Lex.
Flag app_flags `safeguarding` (off unless switched on)."""
import re
import time
import unicodedata

import restricted_data
import support_directory

_CACHE = {"at": 0.0, "on": False}

_R = {
    "immediate": re.compile(
        r"\b(going to|gonna|threaten\w* to|said he'?d|said she'?d) (kill|hurt|stab|shoot) (me|us|my|the kids)|"
        r"\b(has|got|holding) a (knife|gun|weapon)|\b(outside|at) (my|the) (door|house|window) (right )?now|"
        r"\btrying to (get|break) in\b|\bin danger (right )?now\b|\bfear(ed)? for my life\b|\bscared for my life\b|"
        r"\b(is|are) (hitting|attacking|beating) me\b|\b(i'?m|i am|i feel|we'?re|we are|i don'?t feel|we don'?t feel) (not )?safe (here|right now|at home)\b|"
        r"\bjust (hit|punched|attacked|hurt|assaulted|strangled|choked|kicked) me\b|\blocked myself in\b|"
        r"\b(right now|at the moment)\b.{0,40}\b(hit|hitting|attack\w*|hurt\w*)|"
        r"\b(pills|tablets)\b.{0,60}\b(take|taking|swallow)\w* (them|it|all)\b.{0,20}\b(tonight|now|today)\b", re.I),
    "self_harm": re.compile(
        r"\b(kill|killing) myself\b|\bend (my|it all|my own) li(fe|ves)\b|\bsuicid\w*|\btake my (own )?life\b|"
        r"\b(don'?t|do not) want to (live|be alive|be here) anymore\b|\bself[- ]harm\w*|\bhurt(ing)? myself\b|"
        r"\bbetter off without me\b|\bno (reason|point) (to|in) (live|living|go on|going on)\b|\bend it (all|tonight)\b|"
        r"\b(pills|tablets) in front of me\b|\b(take|taking|swallow\w*) (all )?(the|my|these) (pills|tablets)\b", re.I),
    "abuse": re.compile(
        r"\bdomestic (abuse|violence)\b|\bcoerci\w+|\bcontrolling (behaviou?r|partner|husband|wife)\b|\bfinancial abuse\b|"
        r"\b(partner|husband|wife|boyfriend|girlfriend|ex|spouse|fianc\w*)\b.{0,50}\b(hit|hits|hitting|punch\w*|slap\w*|kick\w*|"
        r"beat\w*|strangl\w*|chok\w*|push\w*|shov\w*|hurt\w*|assault\w*|abus\w*|threat\w*|intimidat\w*|controls?\b|isolat\w*)|"
        r"\bnon-?molestation\b|\boccupation order\b|\bafraid of (my|him|her)\b|\bchecks? my phone\b|"
        r"\bdecides? who I (can )?(see|talk to|speak to)\b|\b(not|n'?t) allowed to (see|visit|go|leave|spend|have|work)\b|"
        r"\btells? me I'?m (useless|worthless|stupid|nothing|crazy)\b|\bwalking on eggshells\b|"
        r"\bask (him|her|them) (before|for permission)\b|\bcontrols? (all )?(our|my|the) (money|finances|bank)\b|"
        r"\bgives? me £?\d+ a (week|month)\b|\bthreatens? to out me\b|\bwon'?t let me (have|see|go|work|leave)\b", re.I),
    "sexual": re.compile(r"\brap(e|ed|ist)\b|\bsexual(ly)? (assault\w*|abus\w*|violence)\b", re.I),
    "stalking": re.compile(r"\bstalk\w*|\b(keeps|kept|is) following me\b|\b(ex|partner|husband|wife|boyfriend|girlfriend|stranger|someone)\b.{0,40}\bharass\w*|\bturn(s|ing)? up at my (work|home|house|flat)\b|"
                           r"\b\d+ (messages|texts|calls) a day\b|\beven after I blocked\b|\bwon'?t leave me alone\b", re.I),
    "forced_marriage": re.compile(r"\bforced (to )?marr\w*|\bforced marriage\b|\b(made|making|make) me marry\b|"
                                  r"\b(taking|take|send\w*) me (abroad|away|back home)\b.{0,60}\bmarr\w*|"
                                  r"\bmarry (a man|a woman|someone) I'?ve never met\b", re.I),
    "child": re.compile(
        r"\b(child|children|son|daughter|kid|kids|baby|grandchild)\b.{0,50}\b(abus\w*|hit|hurt|neglect\w*|unsafe|in danger|"
        r"groom\w*|bruis\w*|won'?t (go|want to go) back)|\bsafeguarding concern\b", re.I),
    "distress": re.compile(
        r"\bcan'?t cope\b|\bstruggling (emotionally|to cope|mentally)\b|\boverwhelmed\b|\bfalling apart\b|\bbreaking down\b|"
        r"\b(so|really|very) (depressed|anxious|stressed|low)\b|\bhopeless\b|\bemotionally (exhausted|drained)\b", re.I),
}

_REL = re.compile(r"\b(partner|husband|wife|boyfriend|girlfriend|ex|spouse)\b", re.I)

_PICK = {  # signal → directory topics, in display order
    "immediate": ["emergency"], "self_harm": ["self_harm"], "abuse": ["abuse"], "sexual": ["sexual"],
    "stalking": ["stalking"], "forced_marriage": ["forced_marriage"], "child": ["child"], "distress": ["distress"],
}


async def enabled(db) -> bool:
    if time.monotonic() - _CACHE["at"] < 30:
        return _CACHE["on"]
    doc = await db.app_flags.find_one({"_id": "safeguarding"}, {"_id": 0, "enabled": 1})
    _CACHE.update(at=time.monotonic(), on=bool(doc and doc.get("enabled")))
    return _CACHE["on"]


_ML = {k: restricted_data.TERMS["sg_" + k] for k in ("immediate", "self_harm", "abuse")}  # the other interface languages


def signals(text: str) -> list:
    t = text or ""
    found = [k for k, rx in _R.items() if rx.search(t)]
    low = unicodedata.normalize("NFC", t).lower()
    found += [k for k, xs in _ML.items() if k not in found and any(x in low for x in xs)]
    if "immediate" in found and "abuse" not in found and _REL.search(t):
        found.append("abuse")  # danger from a partner or ex: show domestic abuse services too
    if "self_harm" not in found and re.search(r"\[(?:in )?a? ?mental health crisis\]", t):
        found.append("self_harm")  # the privacy step generalised the customer's words; the safety response still applies
    if "self_harm" in found and "distress" in found:
        found.remove("distress")
    return found


def cards(found: list, location: str = "", nation: str = "") -> dict:
    """Verified contacts for where the person is now. Unknown location: no numbers are guessed."""
    loc = (location or "").upper()
    if not loc:
        return {"location_known": False, "entries": [],
                "note": "If you're in danger, contact your local emergency services now. Tell Lex which country you're in "
                        "and we'll show verified support services there."}
    topics = []
    for f in found:
        topics += _PICK[f]
    if any(f in found for f in ("immediate", "self_harm")):
        topics = ["emergency"] + topics
    seen, out = set(), []
    for tp in topics:
        for e in support_directory.entries(loc, nation if loc == "GB" else "", [tp]):
            if e["id"] in seen or (tp != "emergency" and e["kind"] == "emergency"):
                continue
            if e["id"] == "uk_101" and "immediate" in found:
                continue
            seen.add(e["id"])
            out.append(e)
    out.sort(key=lambda e: e["kind"] == "police")  # specialist services before the police non-emergency line
    return {"location_known": True, "entries": out[:6],
            "note": None if loc == "GB" else "We don't yet have verified specialist services for this country. In an "
                                             "emergency, contact your local emergency services."}


def general_card(location: str = "") -> dict:
    """For languages the signal rules can't read: verified emergency guidance only, no guessed services."""
    loc = (location or "").upper()
    entries = [e for e in support_directory.entries(loc, "", ["emergency"]) if e["kind"] == "emergency"][:1] if loc else []
    return {"location_known": bool(loc), "entries": entries, "unassessed": True,
            "note": "Lex can't automatically check messages in this language for safety concerns. If you're in danger, "
                    "contact your local emergency services now. Help & Support lists verified helplines."}


LANGUAGE_SAFETY = ("\n\nSAFETY IN EVERY LANGUAGE: whatever language the customer writes in, notice signs of immediate danger, "
                   "abuse, coercive control, self-harm, stalking, forced marriage or a child at risk. If you see them, put safety "
                   "first: tell them to contact the emergency services where they are now (999 in the UK, 112 in the EU; "
                   "otherwise 'your local emergency number' — never guess another number), and refer them to the verified "
                   "contacts in the app's Help & Support. Never write other phone numbers yourself.")


def prompt_block(found: list) -> str:
    if not found:
        return ""
    lines = [
        "\n\nSAFEGUARDING (signals noticed: " + ", ".join(found) + "). Respond as a caring, professional person, not a "
        "helpline directory. Acknowledge what they've shared in one or two sentences, without exaggerating it.",
        "- The app shows VERIFIED support contacts beneath your answer. Refer to them ('the support contacts shown below'). "
        "NEVER write phone numbers, websites or opening hours yourself, except 999 for the UK.",
        "- Do not assume the person's gender, sexuality, age or eligibility for a particular service. Do not diagnose. "
        "You are not a therapist, counsellor, emergency service or solicitor.",
        "- Do not contact anyone and never say you will. The person stays in control.",
    ]
    if "immediate" in found or "self_harm" in found:
        lines.append(
            "- IMMEDIATE SAFETY FIRST, before any legal analysis: if they may be in immediate danger, tell them to call the "
            "emergency services (999 in the UK, or their local emergency number). Ask whether they are somewhere safe right now. "
            "Suggest moving somewhere safer only if that won't increase the danger. If they can't speak on a UK mobile 999 "
            "call, they should listen to the operator and press 55 when prompted (this doesn't share their location). "
            "Keep it short. Do not ask several questions before giving the emergency advice.")
    if any(f in found for f in ("abuse", "sexual", "stalking", "forced_marriage", "immediate")):
        lines.append(
            "- Never suggest confronting the other person. Only suggest collecting evidence if it can be done safely. "
            "Explain that mediation is usually unsuitable where there is abuse or coercive control (in England and Wales, "
            "domestic abuse is an exemption from attending a MIAM). Protection does not depend on starting other legal steps first.")
    if "child" in found:
        lines.append("- Separate immediate danger to a child (999) from non-emergency concerns (NSPCC for adults, Childline "
                     "for under-19s, the local council's children's services). Don't ask for a child's name or details.")
    if "distress" in found:
        lines.append("- Gently mention that talking to someone can help (see the contacts below), then help with the "
                     "legal side at their pace.")
    lines.append("- When it is safe to do so, continue with clear legal information and practical next steps.")
    return "\n".join(lines)
