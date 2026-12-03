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
                    r"surgery|hospitali[sz]ed|in hospital|pregnan\w*|miscarr\w*|ivf|disabilit\w*|disabled|"
                    r"illness|medical condition|long[- ]term condition|chronic (?:illness|pain|condition)|long covid|terminal(?:ly)? ill|"
                    r"therap(?:y|ist)|counsell\w*|self[- ]harm|suicid\w*|addiction|alcoholi\w*|wheelchair|my gp\b|"
                    r"injur(?:y|ies|ed)|misdiagnos\w*)\b", re.I)
CRIMINAL = re.compile(r"\b(?:arrest\w*|charged with|convict\w*|criminal record|dbs check|prison|jail\w*|"
                      r"probation|on bail|sentenced|police (?:caution|interview|custody)|"
                      r"(?:accepted|given|received) a caution|pleaded (?:not )?guilty|plead (?:not )?guilty|crown court|"
                      r"spent conviction|fixed penalty|speeding (?:ticket|fine)|points on (?:my )?licence|drink[- ]driv\w*|"
                      r"fraud(?:ulent)? (?:charge|allegation)|harassment charge|"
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


_MEDIA = {"at": -1e9, "on": False}


async def device_media_enabled(db) -> bool:
    """Phase 2 on-device scans, photos and recordings (release switch, off until the director turns it on)."""
    if time.monotonic() - _MEDIA["at"] > 5:
        doc = await db.app_flags.find_one({"_id": "phase2_device_media"}, {"_id": 0, "enabled": 1})
        _MEDIA.update(at=time.monotonic(), on=bool(doc and doc.get("enabled")))
    return _MEDIA["on"]


async def enabled(db) -> bool:
    if time.monotonic() - _CACHE["at"] > 5:
        doc = await db.app_flags.find_one({"_id": "restricted_data_guard"}, {"_id": 0, "enabled": 1})
        _CACHE.update(at=time.monotonic(), on=bool(doc.get("enabled")) if doc else True)  # on unless explicitly switched off
    return _CACHE["on"]


# Only a person's own health or criminal-record details are restricted: generic legal wording, named legislation and
# clearly hypothetical or fictional scenarios are left exactly as written (director instruction, Dec 2026).
_PERSONAL = re.compile(r"\b(?:i|i'm|i’m|im|i've|i’ve|i'd|i’d|i'll|me|my|mine|myself|we|we're|our|ours|us|he|he's|she|she's|him|"
                       r"his|her|hers|they|them|their|son|daughter|husband|wife|partner|child|children|kids?|baby|mum|mom|"
                       r"mother|dad|father|brother|sister)\b", re.I)
_HYPO = re.compile(r"\b(?:hypothetical(?:ly)?|fictional|fictitious|imaginary|made[- ]up|invented|test scenario|example scenario|"
                   r"in theory|theoretically)\b|hipot[eé]tic|hypoth[eé]ti|ipotetic|hipotetycz|fictic|fictíci|fictif|fiktiv|"
                   r"fittizi|fikcyjn|افتراض|فرضی|काल्पनिक|मान लीजिए|假设|假如|虚构", re.I)
_LEGAL_REF = re.compile(r"\w*(?:(?:\s+[A-Z][\w’'-]*){0,3}\s+(?:Act|Acts|Regulations?|Order|Code|Bill)\b|(?:\s+[a-z]+){0,2}\s+(?:law|laws|legislation)\b)")
_WORD_END = re.compile(r"\w*")
_PHRASES = re.compile(r"personal injury|(?:doctor[’']?s?|gp|dental|dentist[’']?s?|vet[’']?s?)\s+surgery", re.I)  # names of claims/places
_SENT = re.compile(r"[^.!?\n。！？؟]+[.!?\n。！？؟]*")
_RULES = ((HEALTH, "health", True), (F_HEALTH, "health", False), (CRIMINAL, "criminal", True), (F_CRIMINAL, "criminal", False))


def spans(text: str, strict: bool = False) -> list:
    """[(start, end, kind)] of restricted personal details. strict=True (documents/evidence): every term counts."""
    t = text or ""
    if not strict and _HYPO.search(t):
        return []
    out = []
    for s in _SENT.finditer(t):
        sent, base = s.group(0), s.start()
        personal = strict or bool(_PERSONAL.search(sent))
        legal = [] if strict else [(x.start(), x.end()) for x in _PHRASES.finditer(sent)]
        for rx, kind, english in _RULES:
            for m in rx.finditer(sent):
                if not strict and ((english and not personal) or _LEGAL_REF.match(sent, m.end())
                                   or any(a <= m.start() < b for a, b in legal)):
                    continue
                out.append((base + m.start(), base + _WORD_END.match(sent, m.end()).end(), kind))  # whole word replaced
    return sorted(out)


def screen(text: str, category: Optional[str] = None, strict: bool = False) -> Optional[str]:
    """'health' | 'criminal' | 'language' | None. Category-based hold covers flows that are special-category by nature."""
    if category in HOLD_CATEGORIES:
        return "health"
    t = unicodedata.normalize("NFC", text or "")
    if coverage(t) == "uncovered":
        return "language"
    kinds = {k for _, _, k in spans(t, strict)}
    return "health" if "health" in kinds else ("criminal" if kinds else None)


def message_for(hit: Optional[str]) -> str:
    return LANG_HOLD if hit == "language" else HOLD_MESSAGE


def generalise(text: str) -> str:
    """A person's specific health/criminal details become generic terms; everything else is kept word for word."""
    t, out, last = text or "", [], 0
    for a, b, kind in spans(text or ""):
        if a < last:
            continue
        out += [t[last:a], "[health matter]" if kind == "health" else "[criminal-law matter]"]
        last = b
    return "".join(out) + t[last:]




PLACEHOLDER_PROMPT = ("\n\nPRIVACY GENERALISATION: the app replaced one or more of the customer's own health or criminal-record "
                      "details with a general term in square brackets ([health matter], [criminal-law matter]). Answer "
                      "naturally and fully around it: do not quote the bracketed term, do not ask the customer to reveal the "
                      "specific detail, and where it matters explain in general terms how different kinds of such matter "
                      "could affect their position.\n")


def unbracket(text: str) -> str:
    """The answer never shows the app's bracketed placeholders."""
    return (text or "").replace("[criminal-law matter]", "criminal-law matter").replace("[health matter]", "health matter")


def has_placeholder(text: str) -> bool:
    return "[health matter]" in (text or "") or "[criminal-law matter]" in (text or "")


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


DEVICE_MAGIC = b"[Text extracted on the customer's device]"


def device_text(raw: bytes) -> Optional[str]:
    """Body of a device-extracted text file (header line removed), or None if this is not one."""
    if not raw.startswith(DEVICE_MAGIC):
        return None
    return raw.decode("utf-8", "replace").split("\n", 1)[-1]


async def device_text_ok(request) -> bool:
    """Every file in the upload must be device-extracted text that passes the strict screen."""
    from starlette.datastructures import UploadFile as _UF
    try:
        await request.body()  # cached, so the endpoint still receives the same upload
        form = await request.form()
    except Exception:
        return False
    files = [v for _, v in form.multi_items() if isinstance(v, _UF)]
    if not files:
        return False
    for f in files:
        raw = await f.read()
        await f.seek(0)
        t = device_text(raw)
        if t is None or not (f.content_type or "").startswith("text/plain") or screen(t, strict=True) or screen(f.filename or "", strict=True):
            return False
    return True
