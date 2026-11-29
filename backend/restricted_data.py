"""Local (no external call) screen for special-category health data and criminal-offence data (Emergent DPA cl. 4.6).
Runs BEFORE any AI or search provider sees the text. Flag app_flags `restricted_data_guard` (ON unless explicitly switched off)."""
import re
import time
from typing import Optional

_CACHE = {"at": 0.0, "on": False}

HEALTH = re.compile(r"\b(?:diagnos\w*|cancer|tumou?r|chemo\w*|diabet\w*|epilep\w*|depress(?:ion|ed)|anxiety|ptsd|bipolar|"
                    r"schizophren\w*|autis\w*|adhd|dementia|stroke|hiv|multiple sclerosis|mental health|mental illness|"
                    r"breakdown|sick note|fit note|off sick|sick leave|sickness absence|medication|prescri(?:bed|ption)|"
                    r"surgery|hospitali[sz]ed|in hospital|pregnan\w*|miscarr\w*|maternity|ivf|disabilit\w*|disabled|"
                    r"illness|medical condition|health condition|long[- ]term condition|chronic|long covid|terminal(?:ly)? ill|"
                    r"therap(?:y|ist)|counsell\w*|self[- ]harm|suicid\w*|addiction|alcoholi\w*|wheelchair|my gp\b|"
                    r"injur(?:y|ies|ed)|medical negligence|misdiagnos\w*)\b", re.I)
CRIMINAL = re.compile(r"\b(?:arrest\w*|charged with|convict\w*|criminal record|dbs check|prison|jail\w*|offence|offender|"
                      r"probation|on bail|sentenced|police (?:caution|interview|station|custody|investigation)|"
                      r"(?:accepted|given|received) a caution|pleaded (?:not )?guilty|plead (?:not )?guilty|crown court|"
                      r"spent conviction|fixed penalty|speeding (?:ticket|fine)|points on (?:my )?licence|drink[- ]driv\w*|"
                      r"assault\w*|theft|stole|shoplift\w*|burglary|fraud(?:ulent)? (?:charge|allegation)|harassment charge|"
                      r"restraining order|youth caution)\b", re.I)
HOLD_CATEGORIES = {"medical_negligence"}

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
UPLOAD_PATHS = re.compile(r"^/api/(?:voice/transcribe|contracts?/analyze|contract/negotiate|record/analyze|evidence/analyze|"
                          r"video/analyze|document/analyze|lex/upload|hearing/transcribe|cases/[^/]+/upload-file|forms/ocr/detect|"
                          r"evidence/[^/]+/upload)$")
SKIP_KEYS = {"language", "lang", "country", "category", "session_id", "case_id", "doc_ids", "tier", "template_id", "voice"}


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
    """'health' | 'criminal' | None. Category-based hold covers flows that are special-category by nature."""
    if category in HOLD_CATEGORIES:
        return "health"
    t = text or ""
    if HEALTH.search(t):
        return "health"
    if CRIMINAL.search(t):
        return "criminal"
    return None


def generalise(text: str) -> str:
    """For outbound search queries: specific health/criminal facts become generic legal terms."""
    return CRIMINAL.sub("criminal matter", HEALTH.sub("health condition", text or ""))
