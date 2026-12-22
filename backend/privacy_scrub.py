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
_CARD = re.compile(r"(?<![\w-])(?:\d[ -]?){12,18}\d(?![\w-])")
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


_B64ISH = re.compile(r"[A-Za-z0-9+/=_-]{200,}")


def mask_stored(text):
    """mask_cards for anything saved server-side; long unbroken tokens (file base64, ciphertext) are left intact."""
    if not isinstance(text, str) or _B64ISH.fullmatch(text):
        return text
    return mask_cards(text)


def _mask_obj(o):
    if isinstance(o, str):
        return mask_stored(o)
    if isinstance(o, dict):
        out = {k: _mask_obj(v) for k, v in o.items()}
        return out if any(out[k] is not o[k] for k in o) else o
    if isinstance(o, (list, tuple)):
        out = [_mask_obj(v) for v in o]
        return type(o)(out) if any(a is not b for a, b in zip(out, o)) else o
    return o


def install_storage_guard() -> None:
    """Every document/update written to MongoDB has complete card numbers masked and security codes removed."""
    from motor.motor_asyncio import AsyncIOMotorCollection as C
    if getattr(C, "_card_guard", False):
        return
    for name, pos in (("insert_one", 0), ("insert_many", 0), ("update_one", 1), ("update_many", 1),
                      ("replace_one", 1), ("find_one_and_update", 1), ("find_one_and_replace", 1)):
        orig = getattr(C, name)

        def wrapped(self, *a, _orig=orig, _pos=pos, **k):
            if len(a) > _pos:
                a = a[:_pos] + (_mask_obj(a[_pos]),) + a[_pos + 1:]
            return _orig(self, *a, **k)
        setattr(C, name, wrapped)
    C._card_guard = True


# ---- uploaded files: read locally (text layer or on-server OCR) before any AI provider or file store sees them ----
_OCR, _SCAN = None, {}
_OCR_PAGE_LIMIT = 10


def _ocr(data: bytes) -> str:
    global _OCR
    if _OCR is None:
        from rapidocr import RapidOCR
        _OCR = RapidOCR()
    return "\n".join(_OCR(data).txts or ())


def file_text(raw: bytes, mime: str = "", filename: str = "") -> str:
    import io
    mime, name = (mime or "").lower(), (filename or "").lower()
    if raw[:4] == b"%PDF" or "pdf" in mime or name.endswith(".pdf"):
        import fitz
        out, left = [], _OCR_PAGE_LIMIT
        with fitz.open(stream=raw, filetype="pdf") as d:
            for pg in d:
                t = pg.get_text("text") or ""
                if len(t.strip()) < 20 and left > 0:
                    left -= 1
                    t = _ocr(pg.get_pixmap(dpi=150).tobytes("png"))
                out.append(t)
        return "\n".join(out)
    if raw[:2] == b"PK" and (b"word/" in raw[:4000] or "wordprocessingml" in mime or name.endswith(".docx")):
        import docx2txt
        return docx2txt.process(io.BytesIO(raw)) or ""
    if mime.startswith(("audio/", "video/")):
        return ""
    try:
        from PIL import Image
        Image.open(io.BytesIO(raw)).verify()
        return _ocr(raw)
    except Exception:
        pass
    if mime.startswith("text/") or name.endswith((".txt", ".csv", ".md", ".eml", ".rtf", ".html")):
        return raw.decode("utf-8", "ignore")
    return ""


def card_text_in_file(raw: bytes, mime: str = "", filename: str = ""):
    """The file's text with card details masked when it contains a complete card number or labelled security code;
    None when it contains neither (or cannot be read)."""
    import hashlib
    if not raw:
        return None
    h = hashlib.sha256(raw).hexdigest()
    if h not in _SCAN:
        try:
            t = file_text(raw, mime, filename)
        except Exception:
            t = ""
        m = mask_cards(t)
        if len(_SCAN) > 256:
            _SCAN.clear()
        _SCAN[h] = m if m != t else None
    return _SCAN[h]


async def acard_text_in_file(raw: bytes, mime: str = "", filename: str = ""):
    import asyncio
    return await asyncio.to_thread(card_text_in_file, raw, mime, filename)


CARD_UPLOAD_MSG = ("This file shows a complete payment card number or security code. Please cover all but the last four "
                   "digits of the card number (and any security code), then upload it again. Your original stays on "
                   "your device.")


async def _screen_files(msg) -> None:
    import base64
    files = getattr(msg, "file_contents", None) or []
    keep, notes = [], []
    for fc in files:
        try:
            raw = base64.b64decode(fc.file_content_base64 or "")
        except Exception:
            raw = b""
        ct = fc.content_type or ""
        masked = await acard_text_in_file(raw, "image/" if ct == "image" else ct) if raw else None
        (keep if masked is None else notes).append(fc if masked is None else masked)
    if notes:
        msg.file_contents = keep
        msg.text = (msg.text or "") + "".join(
            "\n\n[An attached file contained a complete payment card number, so the file itself was not sent. "
            "Its text, read on our server with card details masked:]\n" + n[:60000] for n in notes)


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
    for meth in ("send_message", "send_message_multimodal_response"):
        orig_send = getattr(_chat.LlmChat, meth, None)
        if orig_send:
            async def _send(self, user_message, *a, _o=orig_send, **k):
                await _screen_files(user_message)
                return await _o(self, user_message, *a, **k)
            setattr(_chat.LlmChat, meth, _send)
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
