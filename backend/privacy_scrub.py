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
    out = restricted_data.generalise(_apply(mask_cards(q), False), strict=True)  # keyword queries have no grammar to read
    return re.sub(r"\s{2,}", " ", re.sub(r"\s+([,.;:])", r"\1", out)).strip(" ,;")


def redact_text(text: str) -> str:
    return _apply(text, True)


# ---- payment cards: always on (not only with the restricted-data guard) -----------------------------------------
_CARD = re.compile(r"(?<![\d-])(?:\d[ -]?){12,18}\d(?![\d-])")
_CARD_EXTRAS = re.compile(r"\b(?:cvv2?|cvc2?|csc|cv2|security code)\s*(?:number|no\.?|code)?\s*[:#=-]?\s*\d{3,4}\b", re.I)


def _luhn(d: str) -> bool:
    s, alt = 0, False
    for ch in reversed(d):
        n = int(ch)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        s, alt = s + n, not alt
    return s % 10 == 0


def _card_sub(m: re.Match) -> str:
    d = re.sub(r"\D", "", m.group(0))
    if 13 <= len(d) <= 19 and d[0] in "23456" and len(set(d)) > 1 and _luhn(d):
        return f"[card ending {d[-4:]}]"
    return m.group(0)


def mask_cards(text):
    """Complete card numbers become '[card ending 1234]' (the last four digits keep their value as evidence);
    labelled security codes are removed. Bank accounts, sort codes, amounts and case numbers are left alone."""
    if not text or not isinstance(text, str) or not any(c.isdigit() for c in text):
        return text
    return _CARD_EXTRAS.sub("[card security code]", _CARD.sub(_card_sub, text))


class _CardLogFilter:
    def filter(self, record):
        try:
            msg = record.getMessage()
            masked = mask_cards(msg)
            if masked != msg:
                record.msg, record.args = masked, None
        except Exception:
            pass
        return True


def install_card_guard() -> None:
    """Applies mask_cards to every AI-bound message and system prompt, and to every log line."""
    import logging
    from emergentintegrations.llm import chat as _chat
    if getattr(_chat.UserMessage, "_card_guard", False):
        return
    um_init, lc_init = _chat.UserMessage.__init__, _chat.LlmChat.__init__

    def _um(self, text=None, file_contents=None):
        um_init(self, text=mask_cards(text), file_contents=file_contents)

    def _lc(self, api_key, session_id, system_message, initial_messages=None, custom_headers=None):
        msgs = [{**m, "content": mask_cards(m.get("content"))} if isinstance(m, dict) else m for m in (initial_messages or [])] or initial_messages
        lc_init(self, api_key, session_id, mask_cards(system_message), msgs, custom_headers)

    _chat.UserMessage.__init__, _chat.LlmChat.__init__ = _um, _lc
    _chat.UserMessage._card_guard = True
    import litellm

    def _mask_msgs(msgs):
        out = []
        for m in msgs or []:
            c = m.get("content") if isinstance(m, dict) else None
            if isinstance(c, str):
                m = {**m, "content": mask_cards(c)}
            elif isinstance(c, list):
                m = {**m, "content": [{**p, "text": mask_cards(p.get("text"))} if isinstance(p, dict) and "text" in p else p for p in c]}
            out.append(m)
        return out
    for name in ("acompletion", "completion"):
        orig = getattr(litellm, name)

        def wrapped(*a, _orig=orig, **k):
            if "messages" in k:
                k["messages"] = _mask_msgs(k["messages"])
            return _orig(*a, **k)
        setattr(litellm, name, wrapped)
    f = _CardLogFilter()
    for h in logging.getLogger().handlers:
        h.addFilter(f)
    logging.getLogger().addFilter(f)
