"""Lex 2.0 Phase 1: official-source grounding and status checks (legislation.gov.uk, OGL v3).
No AI calls. Case-law lookups (Find Case Law) stay OFF unless CASELAW_VERIFY_ENABLED=1 (licence required)."""
import asyncio, logging, os, re, time
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote
import httpx

logger = logging.getLogger(__name__)
LEG = "https://www.legislation.gov.uk"
TNA = "https://caselaw.nationalarchives.gov.uk"
UA = {"User-Agent": "AIAdvocate/1.0 (+https://aiadvocate.co.uk; support@aiadvocate.co.uk)"}
ACT_TTL, STATUS_TTL, FAIL_TTL = 3 * 86400, 6 * 3600, 300
MAX_REFS, MAX_SIS, TIMEOUT, TEXT_CAP = 6, 4, 6.0, 4000
EXTENT = {"england": "E", "wales": "W", "scotland": "S", "northern_ireland": "N"}
NATION_LABEL = {"england": "England", "wales": "Wales", "scotland": "Scotland", "northern_ireland": "Northern Ireland"}
OGL = "Contains public sector information licensed under the Open Government Licence v3.0."
BAD = {"not_found", "repealed", "partly_repealed", "not_in_force", "wrong_jurisdiction"}
_cache: Dict[str, Tuple[float, object]] = {}

_WORD = r"(?:[A-Z][A-Za-z'’\-]+|\([A-Z][A-Za-z ]+\))"
_ACT_RE = re.compile(rf"\b({_WORD}(?:,?\s+(?:{_WORD}|of|and|the|for|to|in|on|from|with))*\s+Act)\s+((?:18|19|20)\d{{2}})\b")
_SEC_RE = re.compile(r"\b(?i:sections?|ss?\.|s)\s?(\d{1,4}[A-Z]{0,2}(?:(?:\s*,\s*|\s+(?i:and|or|&)\s+)\d{1,4}[A-Z]{0,2}\b"
                     r"(?!\s*(?i:months?|days?|weeks?|years?|%)))*)\b")
_SEC_NUM = re.compile(r"\d{1,4}[A-Z]{0,2}")
NAMES = {"E": "England", "W": "Wales", "S": "Scotland", "N": "Northern Ireland"}
_LEAD = {"Under", "The", "See", "Section", "Sections", "Part", "Schedule", "In", "By", "And", "Per", "S", "Ss", "Your",
         "This", "That", "Their", "Its", "Our", "If", "As", "Both", "Also"}
_PLACE_LEAD = {"England", "Wales", "Scotland", "Ireland", "Northern", "UK", "Britain", "Great"}
_SENT = re.compile(r"(?<=[.!?])\s+|\n")
_SIW = r"(?:[A-Z][A-Za-z'’\-]+|\([A-Z][A-Za-z0-9 .,'’\-]+\)|No\.\s?\d+|(?:18|19|20)\d{2}(?=\s+\())"
_SI_RE = re.compile(rf"\b({_SIW}(?:\s+(?:{_SIW}|of|and|the|for|to|in|on|from|with))*\s+(?:Regulations|Order|Rules))\s+((?:19|20)\d{{2}})\b")
_SI_NUM = re.compile(r"(?<![A-Za-z.])S\.?\s?I\.?\s?((?:19|20)\d{2})/(\d{1,4})\b")
_COURT_ORDERS = re.compile(r"\b(?:Arrangements|Molestation|Possession|Occupation|Protection|Prohibited Steps|Specific Issue|"
                           r"Restraining|Charging|Attachment|Freezing|Care|Supervision|Adoption|Parental|Financial|Consent|"
                           r"Placement|Emergency|Banning|Closure|Behaviour|Deprivation|Confiscation|Removal|Search)\s+Order$")


def _get(key):
    hit = _cache.get(key)
    return hit[1] if hit and hit[0] > time.monotonic() else None


def _put(key, val, ttl):
    _cache[key] = (time.monotonic() + ttl, val)
    return val


STORE_DB = None  # set by the server: shared store of verified PUBLIC legislation only (never customer data)
FRESH_HOURS = {"volatile": 6, "stable": 48}  # re-confirm recently amended / changing / not-in-force provisions sooner


def freshness(info: dict) -> str:
    from datetime import date, timedelta
    vd = (info.get("version_date") or "")[:10]
    recent = bool(vd) and vd >= (date.today() - timedelta(days=180)).isoformat()
    return "volatile" if info.get("pending_changes") or info.get("status") != "in_force" or recent else "stable"


async def store_get(key: str) -> Optional[dict]:
    """A provision verified on legislation.gov.uk within its freshness window (stored copy = same official result)."""
    if STORE_DB is None:
        return None
    from datetime import datetime, timezone, timedelta
    d = await STORE_DB.legislation_store.find_one({"_id": key}, {"_id": 0})
    if not d or not d.get("verified_at"):
        return None
    age = datetime.now(timezone.utc) - datetime.fromisoformat(d["verified_at"])
    if age > timedelta(hours=FRESH_HOURS[d.get("freshness", "volatile")]):
        return None
    STORE_STATS["hits"] += 1
    return _put(key, d["info"], STATUS_TTL)


async def store_put(key: str, url: str, title: str, info: dict, effects: Optional[list] = None) -> None:
    if STORE_DB is None or info.get("status") not in ("in_force", "not_in_force", "repealed", "partly_repealed"):
        return
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    f = freshness(info)
    prev = await STORE_DB.legislation_store.find_one({"_id": key}, {"_id": 0, "info": 1, "versions": 1}) or {}
    keep = ("status", "extent", "text", "version_date", "pending_changes", "detail")
    changed = bool(prev) and any((prev.get("info") or {}).get(k) != info.get(k) for k in keep)
    doc = {"url": url, "title": title, "info": {k: info.get(k) for k in (*keep, "truncated")}, "freshness": f,
           "verified_at": now, "last_attempt": {"at": now, "outcome": "verified"}, "source": "legislation.gov.uk"}
    if effects is not None:
        doc["effects"] = effects
    upd = {"$set": doc, "$setOnInsert": {"first_verified_at": now}}
    if changed:  # version history: the previously verified record is kept, never silently replaced
        upd["$push"] = {"versions": {"$each": [{**prev["info"], "superseded_at": now}], "$slice": -10}}
    await STORE_DB.legislation_store.update_one({"_id": key}, upd, upsert=True)
    STORE_STATS["writes"] += 1


STORE_STATS = {"hits": 0, "writes": 0}


def _is_fresh(d: Optional[dict]) -> bool:
    from datetime import datetime, timezone, timedelta
    if not d or not d.get("verified_at"):
        return False
    age = datetime.now(timezone.utc) - datetime.fromisoformat(d["verified_at"])
    return age <= timedelta(hours=FRESH_HOURS[d.get("freshness", "volatile")])


async def provision(act_id: str, section: str) -> Optional[dict]:
    """Official record of one provision for the customer's lookup panel (no AI). Re-confirmed on legislation.gov.uk
    when the stored copy is outside its freshness window; a failed attempt never replaces the stored record."""
    if STORE_DB is None:
        return None
    key = f"sec:{act_id}:{section}"
    d = await STORE_DB.legislation_store.find_one({"_id": key}, {"_id": 0})
    checked_now = False
    if not (_is_fresh(d) and "effects" in d):
        url = f"{LEG}/{act_id}/section/{section}"
        try:
            code, body = await _fetch(url + "/data.xml")
            if code == 200 and "</Legislation>" in body:
                info = parse_section(body, section)
                if info["status"] == "not_found":  # the official site answered but no longer shows it here: say so
                    return d and {**d, "checked_now": False, "fresh": False, "not_found_now": True}
                import law_watch
                t = re.search(r"<dc:title>(.*?)</dc:title>", body, re.S)
                await store_put(key, url, " ".join(t.group(1).split()) if t else (d or {}).get("title", ""), info,
                                effects=law_watch._effects(body, "section", section))
                d, checked_now = await STORE_DB.legislation_store.find_one({"_id": key}, {"_id": 0}), True
            elif d:
                await STORE_DB.legislation_store.update_one({"_id": key}, {"$set": {"last_attempt": {
                    "at": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()), "outcome": f"HTTP {code}"}}})
        except Exception as e:
            logger.info(f"provision lookup failed for {key}: {e!r}")
            if d:
                await STORE_DB.legislation_store.update_one({"_id": key}, {"$set": {"last_attempt": {
                    "at": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()), "outcome": "unreachable"}}})
    if not d:  # the law tracker's last verified record of exactly this provision, labelled with its date
        rec = await STORE_DB.law_watch_records.find_one({"key": f"{act_id}/section/{section}"}, {"_id": 0})
        if rec and rec.get("last_checked") and not rec.get("conflicts") and not rec.get("anomalies") and \
                ((rec.get("verification") or {}).get("A_metadata") or {}).get("verified"):
            return {"title": rec.get("title") or "", "url": rec.get("url") or f"{LEG}/{act_id}/section/{section}",
                    "info": {"status": rec.get("status"), "extent": rec.get("extent"), "text": rec.get("wording_excerpt") or "",
                             "truncated": True, "version_date": rec.get("version_date") or "",
                             "pending_changes": bool(rec.get("pending_effects"))},
                    "effects": rec.get("pending_effects") or [], "verified_at": rec["last_checked"],
                    "last_attempt": rec.get("last_attempt"), "source": "law_tracker", "checked_now": False, "fresh": False}
    return d and {**d, "checked_now": checked_now, "fresh": _is_fresh(d)}

STORED_LOOKUP = None  # set by the server: async (act, year, section) -> last verified law-tracker record, or None
STORED_MAX_AGE_DAYS = 7  # older is not offered as "last verified" (2 days for changing / not-in-force provisions)
_OUTAGE = {"until": 0.0, "reason": ""}  # brief pause after the official site fails, so answers don't each wait on it


async def _fetch(url: str) -> Tuple[int, str]:
    leg = url.startswith(LEG)
    if leg and _OUTAGE["until"] > time.monotonic():
        raise RuntimeError(f"legislation.gov.uk unavailable ({_OUTAGE['reason']})")
    try:
        async with httpx.AsyncClient(timeout=4.0, headers=UA, follow_redirects=True) as c:
            r = await c.get(url)
    except (httpx.TimeoutException, httpx.TransportError) as e:
        if leg:
            _OUTAGE.update(until=time.monotonic() + 60, reason=type(e).__name__)
        raise
    if leg and (r.status_code == 429 or r.status_code >= 500):
        _OUTAGE.update(until=time.monotonic() + 60, reason=f"HTTP {r.status_code}")
    return r.status_code, (r.text if r.status_code == 200 else "")


async def _stored(ref: dict, nation: Optional[str]) -> Optional[dict]:
    """When the official site can't be reached: the law tracker's last VERIFIED record of this exact provision, clearly
    labelled with its verification date. Never presented as checked today."""
    if not STORED_LOOKUP or not ref.get("section"):
        return None
    try:
        rec = await STORED_LOOKUP(ref["act"], ref["year"], ref["section"])
    except Exception:
        return None
    if not rec or not rec.get("last_checked") or rec.get("conflicts") or rec.get("anomalies") or \
            not ((rec.get("verification") or {}).get("A_metadata") or {}).get("verified"):
        return None
    from datetime import datetime, timezone
    limit = 2 if rec.get("pending_effects") or rec.get("status") != "in_force" else STORED_MAX_AGE_DAYS
    if (datetime.now(timezone.utc) - datetime.fromisoformat(rec["last_checked"])).days > limit:
        return None
    letter, ext = EXTENT.get(nation or ""), (rec.get("extent") or "").replace("N.I.", "N").split("+")
    return {**ref, "verdict": "wrong_jurisdiction" if letter and rec.get("extent") and letter not in ext else "last_verified",
            "url": rec["url"], "official_title": rec.get("title"), "extent": rec.get("extent", ""), "detail": "",
            "stored_status": rec.get("status"), "verified_at": rec["last_checked"][:10], "from_store": True,
            "pending_changes": bool(rec.get("pending_effects"))}


def _norm_title(t: str) -> str:
    return re.sub(r"^the ", "", re.sub(r"\s+", " ", (t or "").replace("’", "'")).strip().lower())


def _loose(t: str) -> str:
    t = re.sub(r"[\u2010-\u2015]", "-", (t or "").replace("’", "'")).lower()
    return re.sub(r"\s+", " ", re.sub(r"^the ", "", re.sub(r"[(),]", " ", t).strip())).strip()


def _title_match(cited: str, official: str) -> Optional[str]:
    """'exact' when titles agree (ignoring case, 'The', brackets and commas); 'short' when the cited name is a contiguous
    part of the official title (e.g. 'First-tier Tribunal (…) Rules 2014' for 'The Tribunal Procedure (First-tier …) Rules 2014')."""
    a, b = _loose(cited), _loose(official)
    if a == b:
        return "exact"
    return "short" if len(a.split()) >= 3 and re.search(rf"(?:^| ){re.escape(a)}$", b) else None


def _entry_title(e: str) -> Optional[str]:
    """Plain or bilingual (xhtml) feed title — Welsh legislation uses <span xml:lang="en">."""
    en = re.search(r'<span xml:lang="en">([^<]*)</span>', e)
    t = en or re.search(r"<title>([^<]*)", e)
    return re.sub(r"\s+", " ", t.group(1)).strip() if t else None


def extract_sis(text: str) -> List[dict]:
    """Statutory instrument references ('… Regulations 2021', 'SI 2026/954'). Capped at MAX_SIS."""
    out, seen = [], set()
    text = re.sub(r"[\u2010-\u2015]", "-", text or "")
    for m in _SI_RE.finditer(text):
        words = re.sub(r"^(?:Explanatory (?:Memorandum|Notes?)|Explanatory|Memorandum)\s+to\s+(?:the\s+)?", "", m.group(1)).split()
        while len(words) > 2 and (words[0] in _LEAD or words[0].lower() in ("of", "and", "the")):
            words = words[1:]
        title = " ".join(words)
        if title.split()[0] in ("Immigration", "Civil", "Criminal", "Family") and len(words) <= 3 and title.endswith("Rules"):
            continue
        if len(words) <= 4 and _COURT_ORDERS.search(title):
            continue  # court orders ('Child Arrangements Order'), not statutory instruments  # 'Immigration Rules', 'Civil Procedure Rules' — rule books, not looked up by title
        key = (title.lower(), m.group(2))
        if key not in seen:
            seen.add(key)
            out.append({"si": title, "year": m.group(2), "label": f"{title} {m.group(2)}", "anchor": m.group(0)})
    for m in _SI_NUM.finditer(text):
        key = ("#", m.group(1), m.group(2))
        if key not in seen:
            seen.add(key)
            out.append({"si_num": f"{m.group(1)}/{m.group(2)}", "year": m.group(1), "label": f"SI {m.group(1)}/{m.group(2)}",
                        "anchor": m.group(0)})
    return out[:MAX_SIS]


# Common short names → official titles (a short name is not an invented instrument).
SI_ALIASES = {
    "consumer contracts regulations 2013": "Consumer Contracts (Information, Cancellation and Additional Charges) Regulations 2013",
    "tupe regulations 2006": "Transfer of Undertakings (Protection of Employment) Regulations 2006",
    "tupe 2006": "Transfer of Undertakings (Protection of Employment) Regulations 2006",
    "deposit protection regulations 2007": "Housing (Tenancy Deposits) (Prescribed Information) Order 2007",
    "acas early conciliation regulations 2014": "Employment Tribunals (Early Conciliation: Exemptions and Rules of Procedure) Regulations 2014",
}


async def check_si(ref: dict) -> dict:
    """Existence only: legislation.gov.uk lists an instrument with this exact title (or number)."""
    alias = SI_ALIASES.get(re.sub(r"\s+", " ", ref.get("label", "").lower().replace("the ", "", 1)).strip())
    if alias and not ref.get("si_num"):
        ref = {**ref, "si": alias.rsplit(" ", 1)[0], "label": alias}
    res = {**ref, "verdict": "lookup_failed", "url": ""}
    key = f"si:{_norm_title(ref['label'])}"
    hit = _get(key)
    if hit is not None:
        return {**res, **hit}
    try:
        if ref.get("si_num"):
            y, n = ref["si_num"].split("/")
            code, body = await _fetch(f"{LEG}/uksi/{y}/{n}/introduction/made/data.xml")
            if code not in (200, 404):
                raise RuntimeError(f"si {code}")
            t = re.search(r"<dc:title>([^<]*)", body or "")
            found = {"verdict": "si_exists", "url": f"{LEG}/uksi/{y}/{n}",
                     "official_title": t.group(1).strip() if t else ref["label"]} if code == 200 else {"verdict": "not_found"}
            return {**res, **_put(key, found, ACT_TTL)}
        code, body = await _fetch(f"{LEG}/secondary/{ref['year']}/data.feed?title={quote(ref['si'])}")
        if code != 200:
            raise RuntimeError(f"secondary feed {code}")
        for how_wanted in ("exact", "short"):
            for e in re.findall(r"<entry>(.*?)</entry>", body, re.S):
                t = _entry_title(e)
                i_d = re.search(r"<id>https?://www\.legislation\.gov\.uk/id/([^<]+)</id>", e)
                if t and i_d and _title_match(ref["label"], t) == how_wanted:
                    return {**res, **_put(key, {"verdict": "si_exists", "url": f"{LEG}/{i_d.group(1)}", "official_title": t},
                                          ACT_TTL)}
        return {**res, **_put(key, {"verdict": "not_found"}, ACT_TTL)}
    except Exception as e:
        logger.info(f"SI check failed for {ref.get('label')}: {e!r}")
        return res


def _owner(sec, acts, sent):
    """'section 214 of the Housing Act 2004' belongs to the Act that follows; 'Housing Act 2004 s.214' to the one before."""
    if re.match(r"\s*(?:\([^)]*\)\s*)?(?:of|under|in)\s+(?:the\s+)?", sent[sec.end():]):
        after = [a for a in acts if a.start() >= sec.end()]
        if after:
            return after[0]
    before = [a for a in acts if a.end() <= sec.start()]
    return before[-1] if before else min(acts, key=lambda x: abs(x.start() - sec.start()))


def extract_refs(text: str) -> List[dict]:
    """Act + section references, paired within a sentence. Capped at MAX_REFS."""
    out, seen = [], set()
    for sent in _SENT.split(text or ""):
        spans = [m.span() for m in _SI_RE.finditer(sent)]
        acts = [a for a in _ACT_RE.finditer(sent) if not any(s0 <= a.start() < s1 for s0, s1 in spans)]
        if not acts:
            continue
        secs = list(_SEC_RE.finditer(sent))
        for a in acts:
            words = a.group(1).split()
            while len(words) > 2 and (words[0] in _LEAD or words[0].lower() in ("of", "and", "the")):
                words = words[1:]
            a_title, year = " ".join(words), a.group(2)
            w2 = a_title.split()
            while len(w2) > 2 and (w2[0].strip(",") in _PLACE_LEAD or w2[0] in _LEAD or w2[0].lower() in ("of", "and", "the")):
                w2 = w2[1:]
            a_title = " ".join(w2)
            mine = [s for s in secs if _owner(s, acts, sent) is a]
            for sec in ([n for s in mine for n in _SEC_NUM.findall(s.group(1))] or [None]):
                key = (a_title.lower(), year, sec)
                if key not in seen:
                    seen.add(key)
                    out.append({"act": a_title, "year": year, "section": sec,
                                "label": f"{a_title} {year}" + (f", section {sec}" if sec else ""),
                                "anchor": a.group(0)})
    return out[:MAX_REFS]


async def resolve_act(title: str, year: str) -> Optional[dict]:
    """legislation.gov.uk id for an exact Act title + year. None if not found; raises on network failure."""
    key = f"act:{_norm_title(title)}:{year}"
    cached = _get(key)
    if cached is not None:
        return cached or None
    words = title.split()
    for i in range(len(words) - 1):
        cand = " ".join(words[i:])
        if i and not cand[0].isupper():
            continue
        code, body = await _fetch(f"{LEG}/primary/{year}/data.feed?title={quote(cand)}")
        if code != 200:
            raise RuntimeError(f"legislation feed {code}")
        short = None
        for e in re.findall(r"<entry>(.*?)</entry>", body, re.S):
            t = _entry_title(e)
            i_d = re.search(r"<id>https?://www\.legislation\.gov\.uk/id/([^<]+)</id>", e)
            how = _title_match(f"{cand} {year}", t) if t and i_d else None
            if how == "exact":
                return _put(key, {"id": i_d.group(1), "title": t}, ACT_TTL)
            if how == "short" and not short:
                short = {"id": i_d.group(1), "title": t}
        if short:
            return _put(key, short, ACT_TTL)
    _put(key, {}, ACT_TTL)
    return None


def _strip(xml: str) -> str:
    xml = re.sub(r"<(CommentaryRef|Citation)[^>]*/>", "", xml)
    return re.sub(r"\s+([,.;:)])", r"\1", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", xml))).replace("( ", "(").strip()


def _ancestor_extent(xml: str, idx: int) -> str:
    """Innermost still-open element (Chapter/Part/Body…) carrying RestrictExtent — never a sibling or the whole Act."""
    end, ext = xml.find(">", idx) + 1, ""
    for m in re.finditer(r'<(\w+)\b[^>]*RestrictExtent="([^"]+)"', xml[:end]):
        if f"</{m.group(1)}>" not in xml[m.end():end]:
            ext = m.group(2)
    return ext


def extent_words(ext: str) -> str:
    """'E+W+S' -> 'England, Wales and Scotland (not Northern Ireland)'."""
    got = [k for k in "EWSN" if k in (ext or "").replace("N.I.", "N").split("+")]
    if not got:
        return ""
    names = [NAMES[k] for k in got]
    s = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    missing = [NAMES[k] for k in "EWSN" if k not in got]
    return s + (f" (not {' or '.join(missing)})" if missing else " (all four UK nations)")


_STATUS_WORDS = {"in_force": "in force", "changes_pending": "in force — changes pending", "repealed": "repealed",
                 "partly_repealed": "repealed/changed for some purposes", "not_in_force": "not yet in force",
                 "wrong_jurisdiction": "does not extend to the nation in question"}
_NOT_RETRIEVED = re.compile(r"\b(?:(?:was|were|is|has|have)(?:\s*n['’]t|\s+not)\s+(?:been\s+)?(?:retrieved|included|available|provided|"
                            r"fetched|checked|among)|(?:could|can|did)(?:\s*n['’]t|\s*not)\s+(?:be\s+)?(?:retriev|fetch|access|check|"
                            r"verif|see|find|locat)\w*|unable to (?:retriev|fetch|access|check|verif|find)\w*|not (?:in|among|part of) "
                            r"(?:the )?(?:retrieved |research |live )?(?:sources|research|material))", re.I)
_PARTIAL = re.compile(r"\b(?:incomplete|partial(?:ly)?|truncated|cut off|only (?:the )?(?:first|part|opening)|my own "
                      r"(?:knowledge|understanding)|from memory|general knowledge|training)\b", re.I)
_UK_WIDE = re.compile(r"\b(?:extends?|extending|extent|appl(?:y|ies|ying))\b[^.\n]{0,70}\b(?:Northern Ireland|whole (?:of the )?(?:UK|United "
                      r"Kingdom)|all (?:four|UK) nations|throughout the UK|across the (?:whole )?UK)|\bUK[- ]wide\b", re.I)
_SPLIT = re.compile(r"((?<=[.!?])\s+|\n)")


def _mentions_section(sent: str, sec: str) -> bool:
    return bool(re.search(r"\b(?:sections?|ss?\.?)\s?", sent, re.I) and re.search(rf"(?<![\w.]){re.escape(sec)}\b", sent))


def reconcile(text: str, results: List[dict], document: bool = False) -> Tuple[str, List[str]]:
    """Aligns the drafted answer with the completed checks: no 'not retrieved' claims for sections that were
    retrieved, and no UK-wide / Northern Ireland extent claims the official record contradicts."""
    lines, parts = [], _SPLIT.split(text or "")
    for r in results:
        sec, v = r.get("section"), r.get("verdict")
        if not sec or v in ("not_found", "lookup_failed"):
            continue
        letters = (r.get("extent") or "").replace("N.I.", "N").split("+")
        flagged = False
        for i, sent in enumerate(parts):
            if i % 2 or not _mentions_section(sent, sec) or r["act"].split()[0].lower() not in (text or "").lower():
                continue
            if (_NOT_RETRIEVED.search(sent) or (_PARTIAL.search(sent) and not r.get("truncated"))) and not document:
                lead = re.match(r"^\s*(?:[-*•]\s+|\d+\.\s+)?", sent).group(0)
                parts[i] = (f"{lead}{r['label']} was checked on legislation.gov.uk once this answer was drafted (status: "
                            f"{_STATUS_WORDS.get(v, v)}) and its full wording is linked below. That check confirms the "
                            "provision exists and is in force — it does not confirm this answer's interpretation, so read "
                            "the wording before relying on it.")
            elif r.get("extent") and "N" not in letters and _UK_WIDE.search(sent) and not flagged:
                flagged = True
                lines.append(f"legislation.gov.uk records the territorial extent of “{r['label']}” as {extent_words(r['extent'])}, "
                             "so it does not extend to Northern Ireland. Extent shows where a provision is law; whether it "
                             "applies to your situation is a separate question.")
                if not document:
                    parts[i] = sent.rstrip() + " [⚠ see legislation check]"
    return "".join(parts), lines


def parse_section(xml: str, section: str) -> dict:
    """Extent, status and text of one section from legislation.gov.uk CLML (current revised version)."""
    idx = xml.find(f'id="section-{section}"')
    if idx < 0:
        return {"status": "not_found"}
    g0 = xml.rfind("<P1group", 0, idx)
    g0 = g0 if g0 >= 0 else idx
    g1 = xml.find("</P1group>", idx)
    seg = xml[g0:(g1 if g1 > 0 else idx + 20000)]
    head = seg[:seg.find(">") + 1]
    ext = re.search(r'RestrictExtent="([^"]+)"', head)
    ext = ext.group(1) if ext else _ancestor_extent(xml, idx)
    text = _strip(xml[idx - 4 if xml[idx - 4:idx].startswith("<") else idx:(g1 if g1 > 0 else idx + 8000)])
    text = re.sub(r'^id="section-[^"]+"[^>]*>\s*', "", text)
    detail = ""
    if 'Status="Prospective"' in head or 'Status="Prospective"' in seg[:600]:
        status = "not_in_force"
    elif re.fullmatch(r"[\d\w]{0,5}\s*(?:\.\s?){3,}|[\d\w]{0,5}\s*…", text.strip()) or len(re.sub(r"[.\s…]", "", text)) < 6:
        status = "repealed"
    elif "<Repeal" in seg:
        status = "partly_repealed"
    else:
        status = "in_force"
    if status in ("repealed", "partly_repealed"):
        ref = re.search(r'<Repeal[^>]*CommentaryRef="([^"]+)"', seg) or re.search(r'CommentaryRef Ref="([^"]+)"', seg)
        m = ref and re.search(rf'<Commentary id="{re.escape(ref.group(1))}"[^>]*>(.*?)</Commentary>', xml, re.S)
        detail = _strip(m.group(1))[:220] if m else ""
        if status == "partly_repealed" and re.match(r"(?i)words?\b.*\b(substituted|inserted)\b", detail) \
                and "repeal" not in detail.lower() and "omitted" not in detail.lower():
            status = "in_force"  # wording amended, section still in force — not a reason to mark the Act unverified
    pending = bool(re.search(rf'AffectedProvisions="[^"]*\bss?\. (?:[\w(), ]*\b)?{re.escape(section)}\b', xml))
    valid = re.search(r"<dct:valid>([^<]+)", xml)
    return {"status": status, "extent": ext, "text": text[:TEXT_CAP], "truncated": len(text) > TEXT_CAP, "detail": detail,
            "pending_changes": pending, "version_date": valid.group(1) if valid else "",
            "retrieved": time.strftime("%d %B %Y", time.gmtime())}


async def check_ref(ref: dict, nation: Optional[str]) -> dict:
    res = {**ref, "verdict": "lookup_failed", "url": "", "extent": "", "detail": ""}
    try:
        act = await resolve_act(ref["act"], ref["year"])
        if not act:
            return {**res, "verdict": "not_found"}
        res.update(url=f"{LEG}/{act['id']}", official_title=act["title"])
        if not ref["section"]:
            return {**res, "verdict": "act_exists"}
        key = f"sec:{act['id']}:{ref['section']}"
        info = _get(key) or await store_get(key)
        if info is None:
            code, body = await _fetch(f"{LEG}/{act['id']}/section/{ref['section']}/data.xml")
            if code == 404:
                info = _put(key, {"status": "not_found"}, STATUS_TTL)
            elif code != 200 or "</Legislation>" not in (body or ""):  # error page or cut-off document: never stored
                raise RuntimeError(f"section {code}")
            else:
                info = _put(key, parse_section(body, ref["section"]), STATUS_TTL)
                await store_put(key, f"{LEG}/{act['id']}/section/{ref['section']}", act["title"], info)
        res.update(url=f"{LEG}/{act['id']}/section/{ref['section']}", extent=info.get("extent", ""),
                   detail=info.get("detail", ""), text=info.get("text", ""), version_date=info.get("version_date", ""),
                   pending_changes=info.get("pending_changes", False), truncated=info.get("truncated", False))
        verdict, letter = info["status"], EXTENT.get(nation or "")
        extent = info.get("extent", "").replace("N.I.", "N").split("+")
        if verdict != "not_found" and letter and info.get("extent") and letter not in extent:
            verdict = "wrong_jurisdiction"
        elif verdict == "in_force" and info.get("pending_changes"):
            verdict = "changes_pending"
        return {**res, "verdict": verdict}
    except Exception as e:
        logger.info(f"legislation check failed for {ref.get('label')}: {e!r}")
        return await _stored(ref, nation) or res


async def check_refs(refs: List[dict], nation: Optional[str]) -> List[dict]:
    if not refs:
        return []
    try:
        return list(await asyncio.wait_for(asyncio.gather(*[check_ref(r, nation) for r in refs]), timeout=TIMEOUT))
    except asyncio.TimeoutError:
        return [{**r, "verdict": "lookup_failed", "url": ""} for r in refs]


def _note_line(r: dict, nation: Optional[str]) -> Optional[str]:
    lab, v = f"“{r['label']}”", r["verdict"]
    return {
        "not_found": f"{lab} could not be found on legislation.gov.uk — treat this reference as unverified.",
        "repealed": f"{lab} appears on legislation.gov.uk as repealed, so it may no longer apply"
                    + (f" ({r['detail']})" if r.get("detail") else "") + ". Check the current law before relying on it.",
        "partly_repealed": f"{lab} has been repealed or changed for some purposes or places"
                           + (f" ({r['detail']})" if r.get("detail") else "") + ". Check whether it still applies to your situation.",
        "not_in_force": f"{lab} is not yet in force according to legislation.gov.uk.",
        "wrong_jurisdiction": f"{lab} does not extend to {NATION_LABEL.get(nation, 'your nation')} "
                              f"(legislation.gov.uk extent: {r.get('extent')}).",
        "changes_pending": f"legislation.gov.uk lists changes to {lab} that are not yet shown in its text — check the latest position.",
        "lookup_failed": f"{lab} could not be checked against legislation.gov.uk just now — treat it as unverified.",
        "last_verified": f"legislation.gov.uk could not be reached just now, so {lab} is shown from AI Advocate's record of the "
                         f"official source as last verified on {r.get('verified_at')} (then: {_STATUS_WORDS.get(r.get('stored_status'), r.get('stored_status'))}"
                         + (f"; extent: {extent_words(r.get('extent'))}" if extent_words(r.get("extent")) else "")
                         + (", with recorded changes not yet in its text" if r.get("pending_changes") else "")
                         + "). Its current status has not been re-confirmed today — treat it as unconfirmed.",
    }.get(v)


async def check_answer(text: str, nation: Optional[str], citations: List[dict], document: bool = False,
                       skip_lines: Optional[set] = None) -> Tuple[str, dict]:
    """Status-checks every Act/section Lex cites. Problems are qualified inline (chat) and explained in a note;
    in-force sections become 'status checked' citations. Never marks the *claim* as verified."""
    t0 = time.monotonic()
    refs, si_refs = extract_refs(text), extract_sis(text)
    results = await check_refs(refs, nation)
    try:
        si_results = list(await asyncio.wait_for(asyncio.gather(*[check_si(r) for r in si_refs]), timeout=TIMEOUT))
    except asyncio.TimeoutError:
        si_results = [{**r, "verdict": "lookup_failed", "url": ""} for r in si_refs]
    out, lines = reconcile(text, results, document)
    next_n = max([int(c.get("n", 0)) for c in citations or []] + [0]) + 1
    for r in results:
        line = _note_line(r, nation)
        if line:
            lines.append(line)
            if not document and r["verdict"] in BAD and r["anchor"] in out and \
                    f"{r['anchor']} [⚠ see legislation check]" not in out:
                out = out.replace(r["anchor"], f"{r['anchor']} [⚠ see legislation check]", 1)
        if r["verdict"] == "last_verified" and r.get("url") and not any((c.get("url") or "").rstrip("/") == r["url"] for c in citations):
            citations.append({"n": next_n, "title": f"{r['label']} — legislation.gov.uk (official record as last verified "
                              f"{r['verified_at']} — not re-confirmed today; does not confirm Lex's interpretation)",
                              "url": r["url"], "source": "legislation", "claim_check": "last_verified"})
            next_n += 1
        if r["verdict"] in ("in_force", "changes_pending") and r.get("url") and \
                not any((c.get("url") or "").rstrip("/") == r["url"] for c in citations):
            citations.append({"n": next_n, "title": f"{r['label']} — legislation.gov.uk (status checked only: exists and in force"
                              + (f", version {r['version_date']}" if r.get("version_date") else "")
                              + (f"; extent: {extent_words(r['extent'])}" if extent_words(r.get("extent")) else "")
                              + " — does not confirm Lex's interpretation)",
                              "url": r["url"], "source": "legislation", "claim_check": "status_checked"})
            next_n += 1
    for r in si_results:
        if r["verdict"] == "not_found":
            lines.append(f"“{r['label']}” could not be found on legislation.gov.uk under that title, so it was removed from "
                         "the sources list — treat it as unverified.")
            if not document and r["anchor"] in out:
                out = out.replace(r["anchor"], f"{r['anchor']} [⚠ see legislation check]", 1)
        elif r["verdict"] == "lookup_failed":
            lines.append(f"“{r['label']}” could not be checked against legislation.gov.uk just now — treat it as unverified.")
        elif r.get("url") and not any((c.get("url") or "").rstrip("/") == r["url"] for c in citations):
            citations.append({"n": next_n, "title": f"{r.get('official_title') or r['label']} — legislation.gov.uk (existence "
                              "checked only — not whether it is in force, amended or applies to your situation)",
                              "url": r["url"], "source": "legislation", "claim_check": "status_checked"})
            next_n += 1
    gone = [f"{r['act']} {r['year']}".lower() for r in results if r["verdict"] == "not_found"] + \
        [r["label"].lower() for r in si_results if r["verdict"] == "not_found"]
    if gone:
        import lex_safety
        out, _ = lex_safety.prune_sources_line(out, lambda i: any(g in i.lower() for g in gone))
    case_results = await check_case_citations(out)
    for c in case_results:
        if c["verdict"] in ("not_found", "lookup_failed"):
            lines.append(f"The case citation “{c['citation']}” could not be confirmed on Find Case Law — treat it as unverified.")
            if not document and c["citation"] in out:
                out = out.replace(c["citation"], f"{c['citation']} [⚠ unverified]", 1)
    note_lines, lines = list(lines), [ln for ln in lines if ln not in (skip_lines or set())]
    if skip_lines is not None and not lines and not document:  # notes already worked into the answer (Lex 2.0 Phase 1)
        out = out.replace(" [⚠ see legislation check]", " [⚠ unverified]")
    if lines:
        head = "Notes for you — not part of the letter" if document else "Legislation check (legislation.gov.uk)"
        block = f"\n\n**{head}:**\n" + "\n".join(f"- {ln}" for ln in lines) + f"\n_{OGL}_"
        if any(r["verdict"] in BAD | {"lookup_failed", "last_verified"} for r in results + si_results) or "Find Case Law" in block:
            out = re.sub(r"\[CONFIDENCE:\s*HIGH\]", "[CONFIDENCE: MEDIUM]", out)
        if document:
            out = out.rstrip() + "\n\n-----" + block
        else:
            import lex_safety
            out = lex_safety.insert_before_tail(out, block.strip())
    rep = {"note_lines": note_lines, "refs": len(refs), "verdicts": [r["verdict"] for r in results], "urls": [r["url"] for r in results if r.get("url")],
           "results": [{"act": r.get("act"), "year": r.get("year"), "section": r.get("section"), "verdict": r["verdict"],
                        "url": r.get("url")}
                       for r in results], "cases": case_results,
           "statutory_instruments": [{"label": r["label"], "verdict": r["verdict"], "url": r.get("url")} for r in si_results], "ms": int((time.monotonic() - t0) * 1000)}
    return out, rep


async def issue_notes(text: str, nation: Optional[str]) -> List[str]:
    """Plain-English problems with cited legislation, for structured (JSON) outputs."""
    return [ln for ln in (_note_line(r, nation) for r in await check_refs(extract_refs(text), nation)) if ln]


async def grounding_sources(text: str, nation: Optional[str], max_sections: int = 2) -> List[dict]:
    """Actual section text for Acts/sections the user names — added to research as official sources."""
    refs = [r for r in extract_refs(text) if r["section"]][:max_sections]
    items = []
    for r in await check_refs(refs, nation):
        if r.get("text") and r["verdict"] not in ("not_found", "lookup_failed"):
            status = {"in_force": "in force", "changes_pending": "in force — changes pending", "repealed": "REPEALED",
                      "partly_repealed": "repealed/changed for some purposes", "not_in_force": "NOT YET IN FORCE",
                      "wrong_jurisdiction": f"does NOT extend to {NATION_LABEL.get(nation, 'this nation')}"}.get(r["verdict"], "")
            wording = "wording retrieved: first part only" if r.get("truncated") else "full wording retrieved"
            items.append({"title": f"{r['label']} (legislation.gov.uk — status: {status}; {wording}; territorial extent: "
                                   f"{extent_words(r.get('extent')) or 'not stated'})",
                          "url": r["url"], "content": f"{r.get('detail', '')} {r['text']}".strip()})
    return items


# ---------------- Case law (Find Case Law) — OFF until licence confirmed ----------------
_NEUTRAL = re.compile(r"\[((?:19|20)\d{2})\]\s+(UKSC|UKPC|UKHL|EWCA\s+(?:Civ|Crim)|EWHC|EWFC|UKUT|UKFTT|EAT)\s+(\d{1,5})"
                      r"(?:\s+\((\w+)\))?")


def caselaw_enabled() -> bool:
    return os.environ.get("CASELAW_VERIFY_ENABLED") == "1"


def neutral_to_url(m: re.Match) -> Optional[str]:
    year, court, num, div = m.group(1), m.group(2).lower().replace("  ", " "), m.group(3), (m.group(4) or "").lower()
    path = {"uksc": "uksc", "ukpc": "ukpc", "ewfc": "ewfc", "eat": "eat", "ewca civ": "ewca/civ", "ewca crim": "ewca/crim"}.get(
        re.sub(r"\s+", " ", court))
    if court == "ewhc" and div:
        path = f"ewhc/{div}"
    return f"{TNA}/{path}/{year}/{num}" if path else None


async def check_case_citations(text: str) -> List[dict]:
    """Existence check of neutral citations on Find Case Law. Returns [] when disabled."""
    if not caselaw_enabled():
        return []
    out = []
    for m in list(_NEUTRAL.finditer(text or ""))[:4]:
        url = neutral_to_url(m)
        if not url:
            out.append({"citation": m.group(0), "verdict": "unsupported_court"})
            continue
        try:
            code, _ = await _fetch(url + "/data.xml")
            out.append({"citation": m.group(0), "url": url, "verdict": "found" if code == 200 else "not_found"})
        except Exception:
            out.append({"citation": m.group(0), "url": url, "verdict": "lookup_failed"})
    return out
