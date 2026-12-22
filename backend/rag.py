"""
AI Advocate — Legal RAG (Retrieval-Augmented Grounding) for Lex.

Pulls live legal context from:
  • legislation.gov.uk + bailii.org + judiciary.uk + gov.uk (filtered Tavily search)
  • Broader web (general Tavily search) — only the top-2 hits.

The result is a compact, citation-tagged context string that gets injected into
Lex's system prompt BEFORE the LLM is called. Every fact Lex states should now be
traceable to a real URL.

Usage cap protection
--------------------
Tavily's free tier = 1000 search credits / month. To make sure we NEVER overshoot
that, we keep a per-month counter in MongoDB (`tavily_usage`) and refuse new calls
once the configured `TAVILY_MONTHLY_CAP` (default 900) is reached. When capped,
Lex still answers the user — just without live grounding for the rest of the month.

If TAVILY_API_KEY is unset OR the monthly cap is reached, this module gracefully
returns an empty context. Lex is never blocked.
"""
from __future__ import annotations

import os
import re
import time
import asyncio
import logging
from datetime import datetime, timezone
from typing import List, Dict, Optional

import httpx

import content_guard

logger = logging.getLogger("rag")

TAVILY_ENDPOINT = "https://api.tavily.com/search"
QUOTA_COOLDOWN = 1800  # after a plan-limit response, skip paid search for 30 minutes
_quota_until = [0.0]
QUOTA_STATUS_CODES = (402, 429, 432, 433)  # rate limit / plan or pay-as-you-go limit reached

# Official UK legal sources — Tavily is told to *prefer* these so case law /
# statutes outrank random blog spam.
AUTHORITY_DOMAINS = [
    "legislation.gov.uk",
    "bailii.org",
    "judiciary.uk",
    "supremecourt.uk",
    "gov.uk",
    "acas.org.uk",
    "caselaw.nationalarchives.gov.uk",
]


def _get_key() -> str:
    # Read at call-time so hot-rotating the key (without restart) just works.
    return os.environ.get("TAVILY_API_KEY", "").strip()


def _get_cap() -> int:
    try:
        return int(os.environ.get("TAVILY_MONTHLY_CAP", "900"))
    except ValueError:
        return 900


def is_enabled() -> bool:
    return bool(_get_key())


def _month_bucket() -> str:
    """e.g. '2026-02' — the bucket key for the usage counter."""
    now = datetime.now(timezone.utc)
    return f"{now.year:04d}-{now.month:02d}"


async def get_usage(db) -> Dict:
    """Return {'month': '2026-02', 'used': 42, 'cap': 900, 'remaining': 858}."""
    if db is None:
        return {"month": _month_bucket(), "used": 0, "cap": _get_cap(), "remaining": _get_cap()}
    bucket = _month_bucket()
    doc = await db.tavily_usage.find_one({"month": bucket}, {"_id": 0, "count": 1}) or {}
    used = int(doc.get("count") or 0)
    cap = _get_cap()
    return {"month": bucket, "used": used, "cap": cap, "remaining": max(0, cap - used)}


async def _under_cap(db) -> bool:
    if db is None:
        return True
    bucket = _month_bucket()
    doc = await db.tavily_usage.find_one({"month": bucket}, {"_id": 0, "count": 1}) or {}
    used = int(doc.get("count") or 0)
    return used < _get_cap()


async def _increment_usage(db, n: int = 1) -> None:
    if db is None or n <= 0:
        return
    bucket = _month_bucket()
    try:
        await db.tavily_usage.update_one(
            {"month": bucket},
            {"$inc": {"count": n}, "$set": {"last_used_at": datetime.now(timezone.utc).isoformat()}},
            upsert=True,
        )
    except Exception as e:
        logger.warning("Failed to increment Tavily usage counter: %s", e)


SEARCH_REUSE_SECONDS = 600  # identical public-law search within 10 minutes reuses the result (legal sources do not change that fast)
_SEARCH_CACHE: dict = {}


async def _tavily_search_ex(
    query: str,
    *,
    include_domains: Optional[List[str]] = None,
    max_results: int = 3,
    search_depth: str = "basic",
):
    """One Tavily API call. Returns (results, status) — status: ok | not_configured | quota_exhausted | unavailable."""
    import privacy_scrub
    query = privacy_scrub.scrub_query(query)
    key = _get_key()
    if not key:
        return [], "not_configured"
    ck = (query[:380], tuple(include_domains or ()), max_results, search_depth)
    hit = _SEARCH_CACHE.get(ck)
    if hit and time.time() - hit[0] < SEARCH_REUSE_SECONDS:
        return [dict(x) for x in hit[1]], "ok"  # same search moments ago (resend / retry): reuse, no new paid call

    payload = {
        "api_key": key,
        "query": query[:380],  # Tavily best-practice: keep < 400 chars
        "search_depth": search_depth,
        "max_results": max_results,
        "include_answer": False,
        "include_raw_content": False,
    }
    if include_domains:
        payload["include_domains"] = include_domains

    try:
        import ai_usage
        _t0 = time.monotonic()
        async with httpx.AsyncClient(timeout=8.0) as client:
            r = await client.post(TAVILY_ENDPOINT, json=payload)
            _ok = r.status_code == 200
            _credits = (2 if search_depth == "advanced" else 1) if _ok else 0
            ai_usage.record(provider="tavily", model_requested=f"search-{search_depth}", call_site="legal_research",
                            status="ok" if _ok else "error", latency_ms=(time.monotonic() - _t0) * 1000,
                            cost_gbp=round(_credits * ai_usage.TAVILY_GBP_PER_CREDIT, 6),
                            cost_source="estimated_tavily_credit_rate",
                            units={"credits": _credits, "scope": "official_sites" if include_domains else "general_web"})
            if r.status_code != 200:
                logger.warning("Tavily %s: %s", r.status_code, r.text[:200])
                return [], ("quota_exhausted" if r.status_code in QUOTA_STATUS_CODES else "unavailable")
            data = r.json()
            results = data.get("results", []) or []
            out = []
            for item in results[:max_results]:
                out.append({
                    "title": (item.get("title") or "").strip(),
                    "url": (item.get("url") or "").strip(),
                    "content": (item.get("content") or "").strip(),
                })
            if len(_SEARCH_CACHE) > 500:
                _SEARCH_CACHE.clear()
            _SEARCH_CACHE[ck] = (time.time(), [dict(x) for x in out])  # in memory only (public results), never stored
            return out, "ok"
    except Exception as e:
        logger.warning("Tavily call failed: %s", e)
        return [], "unavailable"


async def _tavily_search(query: str, **kw) -> List[Dict]:
    return (await _tavily_search_ex(query, **kw))[0]


def _looks_like_legal_question(text: str) -> bool:
    """Quick filter: don't burn Tavily credits on 'hi' / 'thanks' / smalltalk."""
    if not text:
        return False
    t = text.strip().lower()
    if len(t) < 12:
        return False
    if len(t.split()) < 3:
        return False
    return True


def _format_block(label: str, items: List[Dict], start_index: int = 1) -> str:
    if not items:
        return ""
    lines = [f"### {label}"]
    for i, it in enumerate(items, start_index):
        title = it.get("title") or "(untitled)"
        url = it.get("url") or ""
        cap = 4000 if "legislation.gov.uk/" in url and "/section/" in url else 1800 if it.get("acas_key") else \
            1600 if (it.get("national") or it.get("eu") or it.get("topic_found")) else 350
        snippet = (it.get("content") or "")[:cap].replace("\n", " ").strip()
        lines.append(f"[{i}] {title}\n    {url}\n    {snippet}")
    return "\n".join(lines)


async def build_rag_context(message: str, country: str = "GB", db=None):
    r = await research(message, country=country, db=db)
    return r["block"], r["citations"]


_PII = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), ""),
    (re.compile(r"https?://\S+"), ""),
    (re.compile(r"\b(?:\+44\s?|0)(?:\d[\s-]?){9,10}\b"), ""),
    (re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}\b", re.I), ""),
    (re.compile(r"\b[A-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b", re.I), ""),
    (re.compile(r"\b(?:my name is|i am called|i'm called|called|named)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?", re.I), ""),
    (re.compile(r"\b\d{6,}\b"), ""),
]
NATION_HINT = {"england": " England law", "wales": " Wales law", "scotland": " Scotland law",
               "northern_ireland": " Northern Ireland law"}


def scrub(text: str) -> str:
    """Remove contact details, postcodes, NI numbers, names and long numbers before sending to a search provider."""
    for rx, rep_ in _PII:
        text = rx.sub(rep_, text or "")
    return re.sub(r"\s+", " ", text).strip()


def build_query(message: str, context: str = "", nation: Optional[str] = None, country: str = "GB") -> str:
    q = scrub(message)
    follow_up = re.match(r"^(and|but|so|or|what about|what if|how about|they|he|she|it|then|also|ok|okay)\b", q, re.I)
    if context and (len(q.split()) < 8 or follow_up):
        last = scrub(context.strip().split("\n")[-1])[:160]
        q = f"{last} {q}".strip()
    cc = (country or "GB").upper()
    hint = NATION_HINT.get(nation or "") or (" Scotland law" if cc == "SCT" else " Northern Ireland law" if cc == "NIR"
                                             else " Wales law" if cc == "WAL" else " UK law")
    return f"{q[:300]}{hint}"


_STOP = set("this that with from have what your about under does would could should which when where will their there been "
             "into them they than then also only just very more most some such like make made were want need know tell "
             "england wales scotland northern ireland britain united kingdom please help".split())
_OFF_TOPIC = re.compile(r"\b(constitution|standing orders|minutes of|agenda|committee meeting|council meeting|scheme of delegation|"
                        r"annual report|press release)\b", re.I)


def _relevant(it: dict, query: str) -> bool:
    """Drops search results that don't match the question (e.g. a council constitution for a dismissal query)."""
    title = it.get("title") or ""
    if _OFF_TOPIC.search(title) and not _OFF_TOPIC.search(query):
        return False
    blob = f"{title} {it.get('url') or ''} {it.get('content') or ''}".lower()
    terms = {w[:5] for w in re.findall(r"[a-z]{4,}", (query or "").lower()) if w not in _STOP}
    return sum(1 for t in terms if t in blob) >= min(2, len(terms))


PARTLY_REMOVED = " (partly removed: text aimed at AI systems was left out)"


def _guard_items(items: List[Dict], keep_suspicious: bool):
    """Cleans each retrieved item and removes sentences aimed at AI systems. A web page whose instructions can't be
    cleanly separated (or whose title carries them) is left out; official records are kept without those sentences."""
    kept, dropped, kinds = [], 0, set()
    for it in items:
        content, k1 = content_guard.inspect(it.get("content") or "")
        title, k2 = content_guard.inspect(it.get("title") or "")
        found = set(k1) | set(k2)
        kinds |= found
        if content_guard.suspicious(list(found)):
            clean_text, removed, safe = content_guard.separate(content)
            if not keep_suspicious and (content_guard.suspicious(k2) or not safe):
                dropped += 1
                continue
            content = clean_text
            title = title + (PARTLY_REMOVED if removed else "")
        kept.append({**it, "content": content, "title": title})
    return kept, dropped, kinds


async def research(message: str, country: str = "GB", db=None, context: str = "", nation: Optional[str] = None) -> Dict:
    """Returns {status, block, citations, sources}. status: ok | not_needed | not_configured |
    quota_exhausted | unavailable | no_results. `sources` keeps snippets for server-side citation checks."""
    res = {"status": "not_needed", "block": "", "citations": [], "sources": []}
    if not _looks_like_legal_question(message):
        return res
    # Paid web search is gated by its key and the monthly cap; the free official lookups below run regardless.
    paid = "ok"
    if not is_enabled():
        paid = "not_configured"
    elif time.time() < _quota_until[0]:
        paid = "quota_exhausted"
    elif db is not None and not await _under_cap(db):
        logger.info("Tavily monthly cap reached — paid search skipped; free official lookups still run.")
        paid = "quota_exhausted"

    base_q = build_query(message, context, nation, country)
    import legal_sources

    async def _statute():
        try:
            return await legal_sources.grounding_sources(f"{message}\n{context}", nation)
        except Exception as e:
            logger.info("legislation grounding skipped: %s", e)
            return []

    import official_guidance

    async def _guidance():
        try:
            return await official_guidance.guidance_sources(message, context, country)
        except Exception as e:
            logger.info("acas guidance skipped: %s", e)
            return [], []

    import legal_research
    import eu_law
    import global_law
    t_start = time.monotonic()
    plan = global_law.plan_for(message, context, country)
    foreign = plan["primary"] != "GB"
    uk_c = "GB" if "GB" in plan["all"] else country
    eu_c = plan["primary"] if plan["primary"] in eu_law.EU_COUNTRIES else country
    keep_web = foreign and global_law.coverage(plan["primary"], plan.get("us_state")) == "general_only"
    if foreign:  # search in the governing country's terms, not 'UK law'
        base_q = f"{scrub(message)[:300]} {global_law.NAMES.get(plan['primary'], plan['primary'])} law"
    uk_gap = not foreign and (country or "GB").upper() == "GB" and not legal_research.match_topics(f"{message}\n{context}")

    async def _global():
        try:
            return await asyncio.wait_for(global_law.research(message, context, country, db=db, paid_ok=paid == "ok",
                                                              nation=nation, uk_gap=uk_gap), timeout=9.0)
        except asyncio.TimeoutError:
            logger.warning("global research timed out — continuing with the other sources")
            return {"sources": [], "tavily_calls": 0, "national_ok": {}, "meta": {"all": plan["all"], "error": "timeout"},
                    "notes": ["SOURCE LIMITS: the national-law research for this question did not finish in time. Give "
                              "clearly labelled general information only for non-UK law; no article numbers or deadlines as "
                              "checked; never invent citations."] if foreign else []}
        except Exception as e:
            logger.info("global research skipped: %r", e)
            return {"sources": [], "notes": [], "tavily_calls": 0, "meta": {"error": str(e)[:80]}, "national_ok": {}}

    async def _topic():
        try:
            return await legal_research.topic_sources(f"{message}\n{context}", nation, uk_c)
        except Exception as e:
            logger.info("topic legislation research skipped: %s", e)
            return {"sources": [], "topics": [], "status": "unavailable"}

    async def _eu():
        try:
            return await eu_law.eu_sources(message, eu_c)
        except Exception as e:
            logger.info("EU research skipped: %s", e)
            return {"sources": [], "status": "unavailable", "note": ""}

    # Official topic sources cover UK statute questions, so skip the general (non-official) web search for them.
    statute_topic = (country or "GB").upper() == "GB" and bool(legal_research.match_topics(f"{message}\n{context}"))

    # A jurisdiction whose official database is not connected gets only a short wait for general web results.
    web_wait = 4.0 if foreign and global_law.coverage(plan["primary"], plan.get("us_state")) != "verified" else 8.5

    async def _paid(include_domains, n):
        if paid != "ok":
            return [], paid
        if include_domains is None and statute_topic:
            return [], "skipped_official"
        if foreign and (include_domains is not None or not keep_web):
            return [], "skipped_official"  # UK sites do not answer another country's law; national sources run instead
        try:
            return await asyncio.wait_for(_tavily_search_ex(base_q, include_domains=include_domains, max_results=n,
                                                            search_depth="basic"), timeout=web_wait)
        except asyncio.TimeoutError:
            return [], "unavailable"

    try:
        # One slow source must not discard the others: keep whatever finished within the overall budget.
        tasks = [asyncio.ensure_future(c) for c in (_paid(AUTHORITY_DOMAINS, 3), _paid(None, 2), _statute(), _guidance(),
                                                    _topic(), _eu(), _global())]
        done, pending = await asyncio.wait(tasks, timeout=9.5)
        for t in pending:
            t.cancel()
        empty = [([], "unavailable"), ([], "unavailable"), [], ([], []), {"sources": [], "topics": [], "status": "unavailable"},
                 {"sources": [], "status": "unavailable", "note": ""},
                 {"sources": [], "tavily_calls": 0, "meta": {"all": plan["all"], "error": "timeout"}, "national_ok": {},
                  "notes": ["SOURCE LIMITS: the national-law research for this question did not finish in time. Give clearly "
                            "labelled general information only for non-UK law; never invent citations."] if foreign else []}]
        if pending:
            logger.warning("research: %d of 7 lookups did not finish in time — continuing with the rest", len(pending))
        (official, s1), (web, s2), statute, (guidance, g_failed), topic, eu, glob = [
            t.result() if t in done and not t.exception() else e for t, e in zip(tasks, empty)]
    except Exception as e:
        logger.warning("RAG gather failed: %s", e)
        return {**res, "status": "unavailable"}
    await _increment_usage(db, sum(1 for st in (s1, s2) if st == "ok") + glob.get("tavily_calls", 0))
    if "quota_exhausted" in (s1, s2) or "quota_exhausted" in (glob.get("meta", {}).get("site") or {}).values():
        _quota_until[0] = time.time() + QUOTA_COOLDOWN
    national = glob.get("notes", []) if glob.get("meta", {}).get("all") else [eu_law.national_gap_note(country)]
    notes = [n for n in [eu.get("note")] + national if n]
    notes.append("SOURCE DATES: each official source above shows the date Lex retrieved it from the official database. When "
                 "you rely on one, say it was checked on that date; never call it current beyond that date, and say plainly "
                 "if a source shows changes pending, was not retrieved, or has no retrieval date.")
    if topic["status"] in ("no_match", "search_only", "unavailable") and not foreign and not glob.get("national_ok", {}).get("GB"):
        notes.append("LEGISLATION COVERAGE: Lex's topic search did not retrieve the wording of a specific provision for this "
                     "question" + (" (the official lookup failed)" if topic["status"] == "unavailable" else "") +
                     ". That does NOT mean no law applies — say what could not be checked.")
    o_meta = {"official_research": {"topics": topic.get("topics", []), "topic_status": topic["status"],
                                    "eu_status": eu["status"], "notes": len(notes)},
              "global_research": {k: v for k, v in (glob.get("meta") or {}).items() if k != "site"}}

    seen = set()

    def dedupe(items):
        out = []
        for it in items:
            u = it.get("url") or ""
            if u and u not in seen:
                seen.add(u)
                out.append(it)
        return out

    rel_q = scrub(message)
    paid_official = [it for it in dedupe(official) if _relevant(it, rel_q)]
    # A result only counts as official if its real host is an official domain, whatever its title or text claims.
    official = dedupe(statute) + dedupe(topic["sources"]) + dedupe(guidance) + dedupe(glob.get("sources") or []) + dedupe(eu["sources"]) + \
        [it for it in paid_official if content_guard.official_url(it.get("url"))]
    web = [it for it in paid_official if not content_guard.official_url(it.get("url"))] + \
        [it for it in dedupe(web) if _relevant(it, rel_q)]
    official, _, k1 = _guard_items(official, keep_suspicious=True)
    web, dropped, k2 = _guard_items(web, keep_suspicious=False)
    g_meta = {"guidance_keys": [it["acas_key"] for it in guidance], "guidance_failed": g_failed,
              "paid_search": "ok" if "ok" in (s1, s2) or glob.get("tavily_calls") else (paid if paid != "ok" else (
                  "not_needed" if {s1, s2} == {"skipped_official"} and glob.get("sources") else "unavailable")),
              "web_search_skipped": s2 == "skipped_official",
              "injection": {"dropped": dropped, "kinds": sorted(k1 | k2)}, **o_meta}
    notes_txt = ("\n\n" + "\n".join(notes)) if notes else ""
    await global_law.record_metrics(db, {**(glob.get("meta") or {}), "uk_topic_status": topic["status"], "eu_status": eu["status"],
                                         "official_count": len(official), "web_count": len(web),
                                         "uk_paid_calls": sum(1 for st in (s1, s2) if st == "ok"),
                                         "verifications": [{"url": it.get("url"), "label": (it.get("title") or "")[:300]}
                                                           for it in official][:12]},
                                    int((time.monotonic() - t_start) * 1000), g_meta["paid_search"])
    if not official and not web:
        failed = {s1, s2} - {"ok", "skipped_official"}
        status = (paid if paid != "ok" else ("quota_exhausted" if "quota_exhausted" in failed else "unavailable")) \
            if failed else "no_results"
        return {**res, "status": status, "block": notes_txt, **g_meta}

    blocks, citations, sources, next_idx = [], [], [], 1
    for label, items, kind in (("OFFICIAL LEGAL SOURCES (UK legislation, official guidance, national law of other countries, EU law — each labelled)", official, "official"),
                               ("SUPPORTING WEB SOURCES", web, "web")):
        if not items:
            continue
        blocks.append(_format_block(label, items, start_index=next_idx))
        for it in items:
            citations.append({"n": next_idx, "title": it.get("title") or "(untitled)", "url": it.get("url") or "",
                              "source": "official_site_search" if it.get("site_search") else kind})
            sources.append({"n": next_idx, "title": it.get("title") or "", "content": it.get("content") or "", "url": it.get("url") or "",
                            "guidance": bool(it.get("acas_key"))})
            next_idx += 1
    body = content_guard.fence("\n\n".join(blocks), "RETRIEVED RESEARCH (web pages and official records)")
    if g_meta["paid_search"] not in ("ok", "not_needed"):
        body += ("\n\nNOTE: only the free official lookups above (legislation.gov.uk / acas.org.uk / EU Publications Office / connected national databases) were available for this "
                 "answer — wider research could not be run. Rely on these sources for what they cover; for anything else, "
                 "say plainly that it could not be checked against current sources just now.")
    block = (
        "\n\n=== LEGAL RESEARCH (official records — each shows its own retrieval date) ===\n"
        f"{body}{notes_txt}\n\n"
        "USE THESE SOURCES: Ground your answer in the material above. When you state "
        "a rule, cite the source like [1] or [2] matching the numbered list — only numbers 1 to "
        f"{next_idx - 1} exist. Only cite a number if that source actually says what you are claiming. Legislation and "
        "official guidance take priority: supporting web sources may add context but never override them. The territorial "
        "extent shown for legislation is where it is law — never infer UK-wide or Northern Ireland extent beyond it, and "
        "keep extent separate from whether it applies to the customer in practice. A legislation STATUS CHECK only confirms a "
        "provision exists and is in force; RETRIEVED WORDING shows what it says; neither proves your interpretation — say "
        "which applies, and if you rely on wording you were not given, say so plainly. Sources marked 'acas.org.uk "
        "(official guidance; wording retrieved …)' were fetched from Acas just now — cite them for points about Acas "
        "guidance or the Acas Code. Sources labelled 'found from the topic of the question' were chosen by Lex's topic map — use them only if they fit the customer's facts. Sources labelled as EU law are never UK law, and an EU directive is not the national law of an EU country — keep UK law, EU law and national law separate and say which one you are relying on. A 'search match only' source has no wording — do not state what it says. UK FACTS SIGNED OFF BY AI ADVOCATE'S REVIEWER are built-in knowledge, not retrieved text — where retrieved official sources conflict with them, say so. If the "
        "retrieved material does NOT cover the user's question, say so and give your "
        "best general guidance — never invent a citation, case, section or URL."
    )
    return {"status": "ok", "block": block, "citations": citations, "sources": sources, **g_meta}
