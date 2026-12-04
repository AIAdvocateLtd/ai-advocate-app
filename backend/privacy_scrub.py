"""Removes personal identifiers from text that leaves the app (legal research needs the legal issue, not who or where
the customer is). scrub_query: web-search queries. redact_text: AI-bound text when the restricted-data guard is on."""
import re

_PATTERNS = [
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("phone", re.compile(r"(?:\+44\s?|\b0)(?:\d[\s-]?){9,10}\b")),
    ("NI number", re.compile(r"\b[A-CEGHJ-PR-TW-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b", re.I)),
    ("postcode", re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}\b")),
    ("address", re.compile(r"\b\d{1,4}[a-z]?,?\s+(?:[A-Z][a-z]+\s){1,3}(?:Road|Rd|Street|St|Avenue|Ave|Lane|Ln|Close|"
                           r"Drive|Dr|Court|Ct|Way|Place|Crescent|Gardens|Terrace|Grove|Square|Hill|Park|Row|Mews)\b\.?")),
    ("name", re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Mx|Dr)\.?\s+[A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)?")),
    ("name", re.compile(r"\b(?i:my name is|called|named)\s+[A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)?")),
    ("reference", re.compile(r"\b(?:account|reference|ref|case|claim|policy|customer)\s*(?:no\.?|number|#)?\s*[:#]?\s*"
                             r"(?=[A-Z0-9-]*\d)[A-Z0-9-]{6,}\b", re.I)),
    ("date of birth", re.compile(r"\b(?:born on|dob|date of birth)\b[^,.;\n]*", re.I)),
]


def _apply(text: str, placeholder: bool) -> str:
    out = text or ""
    for label, rx in _PATTERNS:
        out = rx.sub(f"[{label}]" if placeholder else "", out)
    return out


def scrub_query(q: str) -> str:
    import restricted_data
    out = restricted_data.generalise(_apply(q, False), strict=True)  # keyword queries have no grammar to read
    return re.sub(r"\s{2,}", " ", re.sub(r"\s+([,.;:])", r"\1", out)).strip(" ,;")


def redact_text(text: str) -> str:
    return _apply(text, True)
