"""Local (no external call) screen for special-category health data and criminal-offence data (Emergent DPA cl. 4.6).
Runs BEFORE any AI or search provider sees the text. Flag app_flags `restricted_data_guard` (ON unless explicitly switched off)."""
import json
import functools
import re
import time
import unicodedata
from pathlib import Path
from typing import Optional

_CACHE = {"at": 0.0, "on": False}

HOLD_CATEGORIES = set()  # Option A: every category uses the same review-before-sending step; nothing is held by topic
TERMS = json.loads((Path(__file__).parent / "restricted_terms.json").read_text(encoding="utf-8"))
_alt = lambda xs: "|".join(re.escape(x) for x in sorted(xs, key=len, reverse=True))
_CTX = TERMS["context"]
_GENERIC = set(_CTX["generic_terms"])  # references that never count by themselves (GP, hospital, sick leave, prison…)
_spec = lambda xs: [x for x in xs if x not in _GENERIC]
F_HEALTH = re.compile(rf"(?<!\w)(?:{_alt(_spec(TERMS['health_latin']))})|{_alt(_spec(TERMS['health_other']))}", re.I)
F_CRIMINAL = re.compile(rf"(?<!\w)(?:{_alt(_spec(TERMS['criminal_latin']))})|{_alt(_spec(TERMS['criminal_other']))}", re.I)
EN_RULES = [(re.compile(rf"\b(?:{rx})\b", re.I), kind, label)
            for kind in ("health", "criminal") for rx, label in _CTX["en_" + kind]]
LABELS = [label for _, _, label in EN_RULES] + ["health matter", "criminal-law matter"]
_STOP = set(TERMS["stop"])
_LATIN_OK = set("abcdefghijklmnopqrstuvwxyzáéíóúñüàâæçèêëîïôœùûÿäößìòãõąćęłńśźż" + TERMS["latin_extra"])
_KURDISH = set("ڵڕۆێټډړښږځڅڤڭ")  # Kurdish, Pashto, Sindhi-type letters: not screened
_PERSIAN = set("یکپژ")             # Persian keyboard letters (also Urdu)
_URDU = set("ٹڈڑںےہھۓ")
_ARABIC_ONLY = set("يكةى")
_STOP_BY_LANG = {k: set(v) for k, v in TERMS["stop_by_lang"].items()}
_MARKERS = set(TERMS["foreign_markers"]) - set().union(*_STOP_BY_LANG.values()) - _STOP
# Romanian, Turkish, Lithuanian (+ Bengali, Punjabi, Gujarati scripts) stay held until the director's release switch is on.
_PENDING = set(TERMS["pending_languages"])  # screened since Dec 2026
_VALIDATED = set(TERMS["validated_languages"])  # passed the hold-out validation; the rest stay held
_INDIC = {"bn": (0x0980, 0x09FF), "pa": (0x0A00, 0x0A7F), "gu": (0x0A80, 0x0AFF)}


def _held() -> set:
    return _PENDING - (_VALIDATED if _EXTRA["on"] else set())


@functools.lru_cache(maxsize=4)
def _markers_for(held: frozenset) -> set:
    return ((set(TERMS["foreign_markers"]) | set().union(*(_STOP_BY_LANG[k] for k in held if k in _STOP_BY_LANG)))
            - set().union(*(v for k, v in _STOP_BY_LANG.items() if k not in held)) - _STOP)
_EXTRA = {"at": 0.0, "on": False}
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
    if 0x0980 <= cp <= 0x0AFF:
        return "indic"  # Bengali, Gurmukhi (Punjabi), Gujarati
    return "other"


def coverage(text: str) -> str:
    """'covered' when the text is in English, one of the 10 other interface languages or Romanian, Turkish, Lithuanian,
    Bengali, Punjabi (Gurmukhi) or Gujarati (all have screening terms);
    'uncovered' for other scripts/languages, where keyword screening can't be relied on (fails safe)."""
    t = unicodedata.normalize("NFC", text or "")
    letters = [c for c in t.lower() if c.isalpha()]
    if sum(1 for c in letters if _script(c) == "other") >= 3 or sum(1 for c in letters if c in _KURDISH) >= 2:
        return "uncovered"
    if sum(1 for c in letters if _script(c) == "latin" and c not in _LATIN_OK) >= 2:
        return "uncovered"
    held = frozenset(_held())
    for lg in held & _INDIC.keys():
        lo, hi = _INDIC[lg]
        if sum(1 for c in letters if lo <= ord(c) <= hi) >= 3:
            return "uncovered"
    ar = [c for c in letters if _script(c) == "arabic"]
    if len(ar) >= 6 and any(c in _PERSIAN for c in ar) and not any(c in _URDU or c in _ARABIC_ONLY for c in ar):
        return "uncovered"  # Persian (or similar) in Arabic script: neither the Arabic nor the Urdu terms apply
    words = [w.strip("'").lower() for w in re.findall(r"[A-Za-zÀ-ɏ']+", t) if not w.isupper()]  # acronyms (FCDO) don't count
    if len({w for w in words if w in _markers_for(held)}) >= 2:
        return "uncovered"  # common words of unscreened Latin-script languages (Romanian, Turkish, Vietnamese, Hinglish…)
    known = lambda w, lang, sw: w in sw or (lang == "en" and w.isascii() and bool(_EN_MORPH.search(w)))
    langs = [(lg, sw) for lg, sw in _STOP_BY_LANG.items() if lg not in held]
    if len(words) >= 6 and max(sum(1 for w in words if known(w, lg, sw)) for lg, sw in langs) / len(words) < 0.2:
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
_VOICE = {"at": -1e9, "on": False}


async def device_media_enabled(db) -> bool:
    """Phase 2 on-device scans, photos and recordings (release switch, off until the director turns it on)."""
    if time.monotonic() - _MEDIA["at"] > 5:
        doc = await db.app_flags.find_one({"_id": "phase2_device_media"}, {"_id": 0, "enabled": 1})
        _MEDIA.update(at=time.monotonic(), on=bool(doc and doc.get("enabled")))
    return _MEDIA["on"]


async def device_voice_enabled(db) -> bool:
    """Phase 2 on-device voice input, recordings and transcription (separate switch: held until real-phone testing)."""
    if time.monotonic() - _VOICE["at"] > 5:
        doc = await db.app_flags.find_one({"_id": "phase2_device_voice"}, {"_id": 0, "enabled": 1})
        _VOICE.update(at=time.monotonic(), on=bool(doc and doc.get("enabled")))
    return _VOICE["on"]


async def extra_languages_enabled(db) -> bool:
    """Release switch for the six newly screened languages (off until native-speaker validation)."""
    if time.monotonic() - _EXTRA["at"] > 5:
        doc = await db.app_flags.find_one({"_id": "privacy_extra_languages"}, {"_id": 0, "enabled": 1})
        _EXTRA.update(at=time.monotonic(), on=bool(doc and doc.get("enabled")))
    return _EXTRA["on"]


async def enabled(db) -> bool:
    await extra_languages_enabled(db)
    if time.monotonic() - _CACHE["at"] > 5:
        doc = await db.app_flags.find_one({"_id": "restricted_data_guard"}, {"_id": 0, "enabled": 1})
        _CACHE.update(at=time.monotonic(), on=bool(doc.get("enabled")) if doc else True)  # on unless explicitly switched off
    return _CACHE["on"]


# Context-aware (director-approved Option A, Dec 2026): a term counts only when a specific condition, treatment or
# criminal-justice event is disclosed about a real person. General questions, hypotheticals, negations, named legislation
# and generic references (GP, occupational health, hospital, medical records, disability, police, courts) pass unchanged.
_HYPO = re.compile(r"\b(?:hypothetical(?:ly)?|fictional|fictitious|imaginary|made[- ]up|invented|test scenario|example scenario|"
                   r"in theory|theoretically)\b|hipot[eé]tic|hypoth[eé]ti|ipotetic|hipotetycz|fictic|fictíci|fictif|fiktiv|"
                   r"fittizi|fikcyjn|افتراض|فرضی|काल्पनिक|मान लीजिए|假设|假如|虚构", re.I)
_LEGAL_REF = re.compile(r"\w*(?:(?:\s+[A-Z][\w’'-]*){0,3}\s+(?:Act|Acts|Regulations?|Order|Code|Bill)\b|(?:\s+[a-z]+){0,2}\s+(?:law|laws|legislation)\b)")
_WORD_END = re.compile(r"\w*")
_PHRASES = re.compile(r"personal injury|(?:doctor[’']?s?|gp|dental|dentist[’']?s?|vet[’']?s?)\s+surgery", re.I)  # names of claims/places
_PH = re.compile(r"\[(?:an? )?(?:" + "|".join(re.escape(re.sub(r"^an? ", "", x)) for x in LABELS) + r")\]")
_SENT = re.compile(r"[^.!?\n。！？؟]+[.!?\n。！？؟]*")
_COND = rf"\b(?:{_CTX['conditional_en']})\s+$"
_POSS = re.compile(rf"\b(?:my|his|her|their|our|(?:son|daughter|husband|wife|partner|child|mum|mom|dad|mother|father|brother|sister)[’']s)"
                   rf"\s+(?:(?:{_CTX['en_mod']})\s+){{0,2}}$", re.I)
_SUBJ = re.compile(rf"\b(?:{_CTX['en_subject']})\s+((?:(?:{_CTX['en_gap']})\s+){{0,6}})$", re.I)
_OBJ = re.compile(r"\b(?:me|him|her|them|us)\s+(?:with\s+|for\s+)?$", re.I)
_CAUSE = re.compile(rf"\b(?:for|because of|due to|over|from|after|following|caused by)\s+(?:having\s+|being\s+|a\s+|an\s+|the\s+)?"
                    rf"(?:(?:{_CTX['en_mod']})\s+){{0,2}}$", re.I)
_POST = re.compile(r"\s+(?:me|him|her|them|us|my\s+\w+|our\s+\w+)\b", re.I)
_POSS_END = re.compile(r"\b(?:my|his|her|their|our|a|an|the|\w+[’']s)\s+$", re.I)
_SUBJ_ANY = re.compile(rf"\b(?:{_CTX['en_subject']})\b", re.I)
_FIRST = re.compile(rf"\b(?:{_CTX['en_first']})\b", re.I)
_ELIDED = re.compile(rf"\b(?:and|but|then|also)\s+((?:(?:{_CTX['en_gap']})\s+){{1,6}})$", re.I)  # "I have X and was arrested"
_NEG = re.compile(r"\b(?:not|never|no)\b|n[’']t\b", re.I)
_P_LATIN = set(_CTX["personal"]["latin"])
_PREG = tuple(_CTX["pregnancy_terms"])
_SELF = tuple(TERMS["sg_self_harm"])  # keeps the safety response working after generalisation
_QUESTION = re.compile(r"^\s*(?:can|could|is|are|am|do|does|would|will|may|might|should|must|what|how|when|where|why|who|which)\b.*\?\s*$", re.I | re.S)
_P_OTHER = _CTX["personal"]["other"]
_C_F = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(x) for x in _CTX["conditional_f"]) + r")(?!\w)", re.I)


def _disclosed_en(sent: str, a: int, b: int) -> bool:
    pre = sent[:a]
    if _POST.match(sent, b) and not _NEG.search(pre[-12:]):
        return True  # "police arrested me", "they diagnosed my son"
    clause = re.split(r"[,;:]", pre)[-1]
    if _POSS.search(pre) or _OBJ.search(pre):
        return True
    m = _SUBJ.search(pre)
    if m and not _NEG.search(m.group(1)) and not re.search(_COND, pre[:m.start()], re.I):
        return True
    e = _ELIDED.search(pre)
    if e and not _NEG.search(e.group(1)):
        f = _SUBJ_ANY.search(pre[:e.start()])
        if f and not re.search(_COND, pre[:f.start()], re.I):
            return True
    if _CAUSE.search(pre) and not _QUESTION.match(sent):  # "Can I be dismissed for being pregnant?" is a general question
        f = _FIRST.search(clause)
        return bool(f) and not re.search(_COND, clause[:f.start()], re.I) and not _NEG.search(clause)
    return False


_SCRIPT_LANG = {"bn": (0x0980, 0x09FF), "pa": (0x0A00, 0x0A7F), "gu": (0x0A80, 0x0AFF)}
_SUFFIX = _CTX.get("suffixes", {})
_P_BY_LANG = _CTX.get("personal_by_lang", {})  # e.g. Romanian "am" (I have): only counts in a Romanian sentence
_TAIL = re.compile(r"[^\s.,;:!?،。！？؟()\"'“”«»-]*")


def _first_person_word(sent: str, a: int, b: int, words: set) -> bool:
    """Agglutinative languages mark "my"/"I" with an ending on the word itself (Turkish "kanserim" = my cancer)."""
    tail = _TAIL.match(sent, b)
    nxt = re.match(r"\s+([^\s.,;:!?،。！？؟]+)", sent[tail.end():])  # Turkish: "kemoterapi görüyorum"
    cands = [(sent[a:b] + tail.group(0)).lower()] + ([nxt.group(1).lower()] if nxt else [])
    for lg, sfx in _SUFFIX.items():
        rng = _SCRIPT_LANG.get(lg)
        active = any(rng[0] <= ord(ch) <= rng[1] for ch in cands[0]) if rng else bool(words & _STOP_BY_LANG.get(lg, set()))
        if active and any(w.endswith(x) and len(w) > len(x) + 2 for w in cands for x in sfx):
            return True
    return False


def _disclosed_f(sent: str, a: int, b: int, words: set) -> bool:
    if _C_F.search(sent[:a]):
        return False
    if _first_person_word(sent, a, b, words):
        return True
    span = 40 if sent[a:b].isascii() or all(ord(ch) < 0x0250 for ch in sent[a:b]) else 70  # Indic/Arabic words are longer
    win = sent[max(0, a - span):b] + " " + sent[b:b + 20]
    toks = {w.lower() for w in re.findall(r"[^\W\d_]+", win)}
    by_lang = set().union(*(set(v) for lg, v in _P_BY_LANG.items() if len(words & _STOP_BY_LANG.get(lg, set())) >= 2))
    return bool(toks & (_P_LATIN | by_lang)) or any(x in win.lower() for x in _P_OTHER)


def _is_en(sent: str) -> bool:
    words = [w.lower() for w in re.findall(r"[^\W\d_]+", sent)]
    n = {lg: sum(1 for w in words if w in sw) for lg, sw in _STOP_BY_LANG.items()}
    return n.get("en", 0) > 0 and n["en"] >= max(n.values())


def _spans(text: str, strict: bool = False) -> list:
    """[(start, end, kind, label)]. strict=True (documents/evidence): every specific term counts, wherever it appears."""
    t = text or ""
    if not strict and _HYPO.search(t):
        return []
    out = []
    words = {w.lower() for w in re.findall(r"[^\W\d_]+", t)}  # which languages the whole message is written in
    for s in _SENT.finditer(t):
        sent, base = s.group(0), s.start()
        skip = [(x.start(), x.end()) for x in _PHRASES.finditer(sent)] + [(x.start(), x.end()) for x in _PH.finditer(sent)]
        hits = [(m, kind, label) for rx, kind, label in EN_RULES for m in rx.finditer(sent)]
        if not _is_en(sent):  # other interface languages; English uses the grammar-aware rules above
            hits += [(m, "health", None) for m in F_HEALTH.finditer(sent)] + [(m, "criminal", None) for m in F_CRIMINAL.finditer(sent)]
        for m, kind, label in hits:
            if any(x <= m.start() < y for x, y in skip) or (not strict and _LEGAL_REF.match(sent, m.end())):
                continue
            if strict and (label == "a diagnosis" or m.group(0).lower() == "diagnos" and sent[m.start():m.start() + 9].lower() in ("diagnosis", "diagnoses")):
                continue  # a document's "Diagnosis:" heading is not a detail; the condition after it is screened itself
            if strict or (_disclosed_en(sent, m.start(), m.end()) if label else _disclosed_f(sent, m.start(), m.end(), words)):
                if not label:
                    w = m.group(0).lower()
                    label = ("a pregnancy or maternity matter" if w.startswith(_PREG) else
                             "a mental health crisis" if any(x in w or w in x for x in _SELF) else
                             "health matter" if kind == "health" else "criminal-law matter")
                out.append((base + m.start(), base + _WORD_END.match(sent, m.end()).end(), kind, label))
    out.sort(key=lambda x: (x[0], -x[1]))
    keep, last = [], -1
    for x in out:  # overlapping matches: the earliest, longest one wins
        if x[0] >= last:
            keep.append(x)
            last = x[1]
    return keep


def spans(text: str, strict: bool = False) -> list:
    """[(start, end, kind)] of restricted personal details actually disclosed."""
    return [(a, b, k) for a, b, k, _ in _spans(text, strict)]


def screen(text: str, category: Optional[str] = None, strict: bool = False) -> Optional[str]:
    """'health' | 'criminal' | 'language' | None. Category-based hold covers flows that are special-category by nature."""
    t = unicodedata.normalize("NFC", text or "")
    if coverage(t) == "uncovered":
        return "language"
    kinds = {k for _, _, k in spans(t, strict)}
    return "health" if "health" in kinds else ("criminal" if kinds else None)


def message_for(hit: Optional[str]) -> str:
    return LANG_HOLD if hit == "language" else HOLD_MESSAGE


def generalise(text: str, strict: bool = False) -> str:
    """A disclosed specific detail becomes its legal category (e.g. [a long-term health condition]); the rest is kept.
    strict=True (keyword search queries, which have no sentence context): every specific term is generalised."""
    t, out, last = text or "", [], 0
    for a, b, _, label in _spans(t, strict):
        if _POSS_END.search(t[:a]):  # "my [mental health condition]", "a [conviction]": no doubled article
            label = re.sub(r"^an? ", "", label)
        out += [t[last:a], f"[{label}]"]
        last = b
    return "".join(out) + t[last:]


def review(text: str) -> list:
    """[(customer's words, general term Lex will receive)] shown to the customer before sending."""
    t = text or ""
    return [(t[a:b], label) for a, b, _, label in _spans(t)]


PLACEHOLDER_PROMPT = ("\n\nPRIVACY GENERALISATION: with the customer's agreement, one or more personal health or criminal-record "
                      "details were replaced by their legal category in square brackets (for example [a long-term health "
                      "condition], [a condition the Equality Act treats as a disability from diagnosis], [a conviction]). Treat "
                      "each as a true fact of that category and reason about it fully: apply the legal tests that category "
                      "engages and explain how the specific detail could change the answer. Do not quote the brackets and do not "
                      "ask the customer to reveal the specific detail.\n")


def unbracket(text: str) -> str:
    """The answer never shows the app's bracketed placeholders."""
    return _PH.sub(lambda m: m.group(0)[1:-1], text or "")


def has_placeholder(text: str) -> bool:
    return bool(_PH.search(text or ""))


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


async def device_text_ok(request, media: bool = True, voice: bool = True) -> bool:
    """Every file in the upload must be device-extracted text that passes the strict screen, from a switched-on source."""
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
        audio = raw[len(DEVICE_MAGIC):].split(None, 1)[:1] == [b"audio"]
        if not (voice if audio else media):
            return False
        if t is None or not (f.content_type or "").startswith("text/plain") or screen(t, strict=True) or screen(f.filename or "", strict=True):
            return False
    return True
