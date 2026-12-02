"""Local (no external call) screen for special-category health data and criminal-offence data (Emergent DPA cl. 4.6).
Runs BEFORE any AI or search provider sees the text. Flag app_flags `restricted_data_guard` (ON unless explicitly switched off)."""
import json
import re
import time
import unicodedata
from pathlib import Path
from typing import Optional

_CACHE = {"at": 0.0, "on": False}

HEALTH = re.compile(r"\b(?:diagnos\w*|cancer|tumou?r|chemo\w*|diabet\w*|epilep\w*|depress(?:ion|ed)|anxiety|ptsd|bipolar|"
                    r"schizophren\w*|autis\w*|adhd|dementia|stroke|hiv|multiple sclerosis|mental health|mental illness|"
                    r"nervous breakdown|sick note|fit note|off sick|sick leave|sickness absence|medication|prescri(?:bed|ption)|"
                    r"surgery|hospitali[sz]ed|in hospital|pregnan\w*|miscarr\w*|maternity|ivf|disabilit\w*|disabled|"
                    r"illness|medical condition|long[- ]term condition|chronic (?:illness|pain|condition)|long covid|terminal(?:ly)? ill|"
                    r"therap(?:y|ist)|counsell\w*|self[- ]harm|suicid\w*|addiction|alcoholi\w*|wheelchair|my gp\b|"
                    r"injur(?:y|ies|ed)|medical negligence|misdiagnos\w*)\b", re.I)
CRIMINAL = re.compile(r"\b(?:arrest\w*|charged with|convict\w*|criminal record|dbs check|prison|jail\w*|"
                      r"probation|on bail|sentenced|police (?:caution|interview|station|custody|investigation)|"
                      r"(?:accepted|given|received) a caution|pleaded (?:not )?guilty|plead (?:not )?guilty|crown court|"
                      r"spent conviction|fixed penalty|speeding (?:ticket|fine)|points on (?:my )?licence|drink[- ]driv\w*|"
                      r"assault\w*|theft|stole|shoplift\w*|burglary|fraud(?:ulent)? (?:charge|allegation)|harassment charge|"
                      r"restraining order|youth caution)\b", re.I)
HOLD_CATEGORIES = {"medical_negligence"}
TERMS = json.loads((Path(__file__).parent / "restricted_terms.json").read_text(encoding="utf-8"))
_alt = lambda xs: "|".join(re.escape(x) for x in sorted(xs, key=len, reverse=True))
F_HEALTH = re.compile(rf"(?<!\w)(?:{_alt(TERMS['health_latin'])})|{_alt(TERMS['health_other'])}", re.I)
F_CRIMINAL = re.compile(rf"(?<!\w)(?:{_alt(TERMS['criminal_latin'])})|{_alt(TERMS['criminal_other'])}", re.I)
_STOP = set(TERMS["stop"])
_LATIN_OK = set("abcdefghijklmnopqrstuvwxyzáéíóúñüàâæçèêëîïôœùûÿäößìòãõąćęłńśźż")
_KURDISH = set("ڵڕۆێټډړښږځڅڤڭ")  # Kurdish, Pashto, Sindhi-type letters: not screened
_PERSIAN = set("یکپژ")             # Persian keyboard letters (also Urdu)
_URDU = set("ٹڈڑںےہھۓ")
_ARABIC_ONLY = set("يكةى")
_STOP_BY_LANG = {k: set(v) for k, v in TERMS["stop_by_lang"].items()}
_MARKERS = set(TERMS["foreign_markers"]) - set().union(*_STOP_BY_LANG.values()) - _STOP
_EN_MORPH = re.compile(r"(?:ing|tion|tions|sion|ment|ments|ness|ly|ed|ies|ful|less|able|ible|ity|ous|ive|ship|ance|ence|ight|ght)$|th|wh|ck")


def _script(ch: str) -> str:
    cp = ord(ch)
    if cp < 0x250:
        return "latin"
    if 0x0600 <= cp <= 0x06FF or 0x0750 <= cp <= 0x077F or 0xFB50 <= cp <= 0xFEFF:
        return "arabic"
    if 0x0900 <= cp <= 0x097F:
        return "devanagari"
    if 0x4E00 <= cp <= 0x9FFF or 0x3400 <= cp <= 0x4DBF:
        return "cjk"
    return "other"


def coverage(text: str) -> str:
    """'covered' when the text is in English or one of the 10 other interface languages the screen has terms for;
    'uncovered' for other scripts/languages, where keyword screening can't be relied on (fails safe)."""
    t = unicodedata.normalize("NFC", text or "")
    letters = [c for c in t.lower() if c.isalpha()]
    if sum(1 for c in letters if _script(c) == "other") >= 3 or sum(1 for c in letters if c in _KURDISH) >= 2:
        return "uncovered"
    if sum(1 for c in letters if _script(c) == "latin" and c not in _LATIN_OK) >= 2:
        return "uncovered"
    ar = [c for c in letters if _script(c) == "arabic"]
    if len(ar) >= 6 and any(c in _PERSIAN for c in ar) and not any(c in _URDU or c in _ARABIC_ONLY for c in ar):
        return "uncovered"  # Persian (or similar) in Arabic script: neither the Arabic nor the Urdu terms apply
    words = [w.strip("'").lower() for w in re.findall(r"[A-Za-zÀ-ɏ']+", t) if not w.isupper()]  # acronyms (FCDO) don't count
    if len({w for w in words if w in _MARKERS}) >= 2:
        return "uncovered"  # common words of unscreened Latin-script languages (Romanian, Turkish, Vietnamese, Hinglish…)
    known = lambda w, lang, sw: w in sw or (lang == "en" and w.isascii() and bool(_EN_MORPH.search(w)))
    if len(words) >= 6 and max(sum(1 for w in words if known(w, lg, sw)) for lg, sw in _STOP_BY_LANG.items()) / len(words) < 0.2:
        return "uncovered"  # must read as ONE screened language, not a mix of shared short words
    return "covered"

# Owner-approved interim wording (approved in principle, 2026-11).
HOLD_MESSAGE = ("For your privacy, Lex cannot currently process certain sensitive personal information, including identifiable "
                "health information, criminal allegations, arrests or convictions, and other specially protected personal "
                "details.\n\nPlease rephrase your question without including those personal details. Lex can still help "
                "explain general legal rights, procedures and available options.")
# Uploads (documents, audio, video, images) cannot be screened before an AI reads them, so they fail closed.
UPLOAD_HOLD = ("For your privacy, Lex cannot currently read uploaded documents, recordings or images while its privacy "
               "safeguards are being finalised. You can still describe your situation in general terms, without personal "
               "health or criminal details, and Lex can explain your rights, procedures and options.")
AI_JSON_PATHS = re.compile(r"^/api/(?:lex/(?:chat|taster|practice|outcome-ladder|do-nothing-sim|devil-advocate|live-assist|"
                           r"translate|classify)$|letters/|legal-letter|contract/(?:draft)|wills/[^/]+/generate|outcome/predict|"
                           r"cases/[^/]+/(?:review|auto-name|timeline/summarise)|cost/estimate|legal-aid/|forms/et1/|reminders/|"
                           r"engagements/[^/]+/lex-assist|witness/[^/]+/auto-draft|conveyancing/|voice/tts)")
# Shown when a message is in a language the privacy screen can't check yet (fails safe; nothing is sent).
LANG_HOLD = ("For your privacy, Lex can't yet check messages in this language for sensitive personal details, so this "
             "message has not been sent and nothing was used.\n\nWhile this privacy safeguard is in place, please write to Lex "
             "in English or one of the app's languages, without personal health or criminal details. If you're in danger, "
             "contact your local emergency services now. Help & Support lists verified helplines.")
UPLOAD_PATHS = re.compile(r"^/api/(?:voice/transcribe|contracts?/analyze|contract/negotiate|record/analyze|evidence/analyze|"
                          r"video/analyze|document/analyze|lex/upload|hearing/transcribe|cases/[^/]+/upload-file|forms/ocr/detect|"
                          r"evidence/[^/]+/upload)$")
SKIP_KEYS = {"language", "lang", "country", "category", "session_id", "case_id", "doc_ids", "tier", "template_id", "voice", "sha256", "mime", "ref"}


def screen_json(obj, key: str = "") -> Optional[str]:
    """Screens every free-text value in a request body (the same rules as Ask Lex)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            hit = screen_json(v, k)
            if hit:
                return hit
    elif isinstance(obj, list):
        for v in obj:
            hit = screen_json(v, key)
            if hit:
                return hit
    elif isinstance(obj, str) and key not in SKIP_KEYS and len(obj) > 2:
        return screen(obj)
    return None


async def enabled(db) -> bool:
    if time.monotonic() - _CACHE["at"] > 5:
        doc = await db.app_flags.find_one({"_id": "restricted_data_guard"}, {"_id": 0, "enabled": 1})
        _CACHE.update(at=time.monotonic(), on=bool(doc.get("enabled")) if doc else True)  # on unless explicitly switched off
    return _CACHE["on"]


def screen(text: str, category: Optional[str] = None) -> Optional[str]:
    """'health' | 'criminal' | 'language' | None. Category-based hold covers flows that are special-category by nature."""
    if category in HOLD_CATEGORIES:
        return "health"
    t = unicodedata.normalize("NFC", text or "")
    if coverage(t) == "uncovered":
        return "language"
    if HEALTH.search(t) or F_HEALTH.search(t):
        return "health"
    if CRIMINAL.search(t) or F_CRIMINAL.search(t):
        return "criminal"
    return None


def message_for(hit: Optional[str]) -> str:
    return LANG_HOLD if hit == "language" else HOLD_MESSAGE


def generalise(text: str) -> str:
    """Specific health/criminal facts become generic legal terms, so the rest of the message can still be answered."""
    t = CRIMINAL.sub("[criminal-law matter]", HEALTH.sub("[health matter]", text or ""))
    return F_CRIMINAL.sub("[criminal-law matter]", F_HEALTH.sub("[health matter]", t))


# Shown with the answer when details were generalised (the conversation continues; nothing is blocked).
REDACT_NOTE = ("For your privacy, specific health or criminal-record details in your message were replaced with general "
               "terms before Lex read it. Lex has answered using everything else you shared.")


def redact_json(obj, key: str = ""):
    """-> (body with health/criminal details generalised, changed?, language_hold?)."""
    if isinstance(obj, dict):
        out, ch, lg = {}, False, False
        for k, v in obj.items():
            out[k], c, l = redact_json(v, k)
            ch, lg = ch or c, lg or l
        return out, ch, lg
    if isinstance(obj, list):
        res = [redact_json(v, key) for v in obj]
        return [r[0] for r in res], any(r[1] for r in res), any(r[2] for r in res)
    if isinstance(obj, str) and key not in SKIP_KEYS and len(obj) > 2:
        if coverage(obj) == "uncovered":
            return obj, False, True
        g = generalise(obj)
        return g, g != obj, False
    return obj, False, False
