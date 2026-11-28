"""Local (no external call) screen for special-category health data and criminal-offence data (Emergent DPA cl. 4.6).
Runs BEFORE any AI or search provider sees the text. Preview flag app_flags `restricted_data_guard` (off by default)."""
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

# DRAFT wording — needs owner approval before any production use.
HOLD_MESSAGE = ("For your privacy, Lex can't currently process health details or information about criminal offences, "
                "arrests or convictions. Please ask again without those personal details, and Lex will help with the "
                "general legal position.")


async def enabled(db) -> bool:
    if time.monotonic() - _CACHE["at"] > 5:
        doc = await db.app_flags.find_one({"_id": "restricted_data_guard"}, {"_id": 0, "enabled": 1})
        _CACHE.update(at=time.monotonic(), on=bool(doc and doc.get("enabled")))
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
