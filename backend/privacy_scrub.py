"""Removes personal identifiers from text that leaves the app for web search (legal research needs the legal issue, not
who or where the customer is)."""
import re

_PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), ""),                                   # emails
    (re.compile(r"(?:\+44\s?|0)(?:\d[\s-]?){9,10}\b"), ""),                         # UK phone numbers
    (re.compile(r"\b[A-CEGHJ-PR-TW-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b", re.I), ""),  # NI numbers
    (re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b", re.I), ""),                # postcodes
    (re.compile(r"\b\d{1,4}[a-z]?,?\s+(?:[A-Z][a-z]+\s){1,3}(?:Road|Rd|Street|St|Avenue|Ave|Lane|Ln|Close|Drive|Dr|"
                r"Court|Ct|Way|Place|Crescent|Gardens|Terrace|Grove|Square|Hill|Park|Row|Mews)\b\.?"), ""),  # street addresses
    (re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Mx|Dr)\.?\s+[A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)?"), ""),  # titled names
    (re.compile(r"\b(?:my name is|I am|I'm|called|named)\s+[A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)?", re.I), ""),
    (re.compile(r"\b(?:account|reference|ref|case|claim|policy|customer)\s*(?:no\.?|number|#)?\s*[:#]?\s*[A-Z0-9-]{6,}\b",
                re.I), ""),
    (re.compile(r"\b\d{2}[/-]\d{2}[/-]\d{2,4}\b(?=.*\b(?:born|dob|birth)\b)|\b(?:born|dob|date of birth)\b[^,.;]*", re.I), ""),
]


def scrub_query(q: str) -> str:
    out = q or ""
    for rx, rep in _PATTERNS:
        out = rx.sub(rep, out)
    return re.sub(r"\s{2,}", " ", re.sub(r"\s+([,.;:])", r"\1", out)).strip(" ,;")
