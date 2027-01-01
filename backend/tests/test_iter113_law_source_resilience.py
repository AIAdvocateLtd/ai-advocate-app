"""Law tracker + Lex legislation checks under outages (deterministic: fake official responses, no network, no AI)."""
import asyncio
import os
from datetime import date, datetime, timedelta, timezone

import httpx
import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
import law_watch as W  # noqa: E402
import legal_sources as L  # noqa: E402
import legal_reasoning  # noqa: E402

TEST_DB = "aa_lawwatch_test"
assert TEST_DB != os.environ["DB_NAME"]
TODAY = date(2027, 1, 1)
TITLES = {("ukpga", "1996", "18"): "Employment Rights Act 1996", ("ukpga", "2010", "15"): "Equality Act 2010"}


def clml(it, text="An employee has the right not to be unfairly dismissed by his employer.", extent="E+W+S",
         prospective=False, effects="", start="2020-01-01", close=True):
    part = W._PART.get(it["type"], "section")
    title = TITLES.get((it["type"], it["year"], it["number"]), f"Fictional {it['type']} {it['year']}")
    status = ' Status="Prospective"' if prospective else ""
    x = (f'<Legislation xmlns:ukm="m"><ukm:Metadata><dc:title>{title}</dc:title><dc:modified>2026-10-01</dc:modified>'
         f'<dct:valid>2026-10-01</dct:valid>{effects}</ukm:Metadata><Primary><Body>'
         f'<P1group RestrictExtent="{extent}" RestrictStartDate="{start}"{status}><Title>Heading</Title>'
         f'<P1 id="{part}-{it["section"]}"><Pnumber>{it["section"]}</Pnumber><P1para><Text>{text}</Text></P1para></P1></P1group>'
         f'</Body></Primary>')
    return x + ("</Legislation>" if close else "")


ALL = W.scope_items(W.SCOPES[W.SCHEDULE_SCOPE])


class Site:
    """Fake legislation.gov.uk: mode ok / maintenance / timeout / ratelimit / html / truncated; counts requests."""

    def __init__(self, mode="ok", texts=None, overrides=None):
        self.mode, self.calls, self.texts, self.overrides = mode, [], texts or {}, overrides or {}
        self.down = set()

    async def __call__(self, url):
        self.calls.append(url)
        key = url.replace(f"{L.LEG}/", "").replace("/data.xml", "")
        if self.mode == "maintenance" or key in self.down:
            return 503, "Site is currently undergoing scheduled maintenance. Please check back soon"
        if self.mode == "timeout":
            raise httpx.ReadTimeout("slow")
        if self.mode == "ratelimit":
            return 429, "Too many requests"
        if self.mode == "html":
            return 200, "<html><body>Sorry, something went wrong</body></html>"
        it = next(i for i in ALL if W.item_key(i) == key)
        if key in self.overrides:
            return 200, self.overrides[key]
        return 200, clml(it, text=self.texts.get(key, "An employee has the right not to be unfairly dismissed by his employer."),
                         close=self.mode != "truncated")


@pytest.fixture
def db():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    d = AsyncIOMotorClient(os.environ["MONGO_URL"])[TEST_DB]
    loop.run_until_complete(d.client.drop_database(TEST_DB))  # throwaway test database only
    yield d, loop
    loop.run_until_complete(d.client.drop_database(TEST_DB))
    loop.close()
    asyncio.set_event_loop(asyncio.new_event_loop())  # leave an open loop for other test files


def _run(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()
        asyncio.set_event_loop(asyncio.new_event_loop())


def run(loop, coro):
    return loop.run_until_complete(coro)


def baseline(d, loop):
    rep = run(loop, W.run_check(d, Site(), dry_run=False, scheduled=True, items=ALL, feeds=False, facts=False, today=TODAY))
    assert rep["summary"]["checked"] == 17 and rep["summary"]["to_write"] == 17
    return rep


def test_normal_availability_records_all_17(db):
    d, loop = db
    baseline(d, loop)
    recs = run(loop, d.law_watch_records.find({}, {"_id": 0}).to_list(50))
    assert len(recs) == 17 and all(r["last_attempt"]["outcome"] == "verified" and r["url"].startswith(L.LEG) for r in recs)
    r = next(r for r in recs if r["key"] == "ukpga/1996/18/section/94")
    assert r["jurisdiction"] == "england_wales" and r["extent"] == "E+W+S" and r["text_hash"] and r["version_start_date"] == "2020-01-01"


def test_site_outage_one_probe_no_overwrite(db):
    d, loop = db
    baseline(d, loop)
    before = {r["key"]: r for r in run(loop, d.law_watch_records.find({}, {"_id": 0}).to_list(50))}
    site = Site("maintenance")
    rep = run(loop, W.run_check(d, site, dry_run=False, scheduled=True, items=ALL, feeds=False, facts=False, today=TODAY))
    assert len(site.calls) == 2, "two polite probes while the site is down, not 17"
    assert rep["summary"]["unavailable"] == 17 and rep["summary"]["source_outage"] and rep["summary"]["to_write"] == 0
    assert "scheduled maintenance" in rep["summary"]["outage_reason"]
    after = {r["key"]: r for r in run(loop, d.law_watch_records.find({}, {"_id": 0}).to_list(50))}
    for k, r in after.items():
        assert r["text_hash"] == before[k]["text_hash"] and r["version_id"] == before[k]["version_id"]
        assert r["last_checked"] == before[k]["last_checked"] and r["last_attempt"]["outcome"] == "failed"
    assert run(loop, d.law_update_proposals.count_documents({})) == 0, "an outage is never an amendment"


@pytest.mark.parametrize("mode,reason", [("timeout", "response timed out"), ("ratelimit", "rate limited"),
                                         ("html", "incomplete or unexpected"), ("truncated", "incomplete or unexpected")])
def test_failed_or_incomplete_responses_never_change_law(db, mode, reason):
    d, loop = db
    baseline(d, loop)
    rep = run(loop, W.run_check(d, Site(mode), dry_run=False, scheduled=True, items=ALL, feeds=False, facts=False, today=TODAY))
    assert rep["summary"]["unavailable"] == 17 and rep["summary"]["to_write"] == 0 and rep["proposed_updates"] == []
    assert reason in rep["items"][0]["error"]
    assert run(loop, d.law_watch_history.count_documents({"superseded_at": {"$ne": None}})) == 0


def test_fetch_backoff_honours_retry_after_and_skips_maintenance(monkeypatch):
    waits, n = [], {"c": 0}
    real_sleep = asyncio.sleep

    async def fake_sleep(s):
        waits.append(s)
        await real_sleep(0)
    monkeypatch.setattr(W.asyncio, "sleep", fake_sleep)

    def handler(req):
        n["c"] += 1
        if "maint" in str(req.url):
            return httpx.Response(503, text="Site is currently undergoing scheduled maintenance")
        return httpx.Response(429, headers={"Retry-After": "7"}, text="slow down") if n["c"] < 3 else httpx.Response(200, text="<Legislation/>")
    real = httpx.AsyncClient
    monkeypatch.setattr(W.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    code, _ = _run(W._fetch("https://www.legislation.gov.uk/x"))
    assert code == 200 and n["c"] == 3 and all(7 <= w <= 8.5 for w in waits)
    n["c"], waits[:] = 0, []
    code, body = _run(W._fetch("https://www.legislation.gov.uk/maint"))
    assert code == 503 and n["c"] == 1 and not waits and "maintenance" in body


def test_recovery_one_alert_then_verified_email(db):
    d, loop = db
    baseline(d, loop)
    mails = []

    async def notify(subj, html):
        mails.append(subj)
    day, t0 = W._london_day(), datetime.now(timezone.utc)
    run(loop, d.law_watch_audit.insert_one({"_id": f"daily:{day}", "at": (t0 - timedelta(hours=5)).isoformat(), "result": "checked_with_failures",
                                            "failed": 17, "failed_keys": [W.item_key(i) for i in ALL], "final": False, "retries": 1,
                                            "last_attempt_at": (t0 - timedelta(hours=2)).isoformat()}))
    out = run(loop, W.retry_failed(d, Site("maintenance"), notify, now=t0))
    assert out["final"] and out["still_failed"] == 17 and len(mails) == 1 and "still failing" in mails[0]
    inc = run(loop, d.law_watch_settings.find_one({"_id": "incident"}))
    assert inc["open"] and inc["site_wide"] is False or inc["open"]
    # too soon, then still down: no further emails
    assert run(loop, W.recovery_check(d, Site("maintenance"), notify, now=t0 + timedelta(minutes=30)))["skipped"] == "too_soon"
    r = run(loop, W.recovery_check(d, Site("maintenance"), notify, now=t0 + timedelta(hours=1, minutes=1)))
    assert r["still_failed"] == 17 and len(mails) == 1
    inc = run(loop, d.law_watch_settings.find_one({"_id": "incident"}))
    assert inc["next_at"] > (t0 + timedelta(hours=2)).isoformat(), "gaps grow (1h, 2h, 4h, 6h)"
    # a new daily failure of the same outage does not email again
    assert run(loop, W.open_incident(d, [{"key": "ukpga/1996/18/section/94", "error": "x"}], None, t0)) is False
    # source back: verified again, incident closed, exactly one recovery email
    r = run(loop, W.recovery_check(d, Site("ok"), notify, now=t0 + timedelta(hours=4)))
    assert r["recovered"] == 17 and len(mails) == 2 and "verified again" in mails[1]
    assert not run(loop, d.law_watch_settings.find_one({"_id": "incident"}))["open"]
    ov = run(loop, W.overview(d))
    assert ov["incident"]["open"] is False and ov["last_failures"] == 0


def test_genuine_amendment_goes_to_review_and_keeps_history(db):
    d, loop = db
    baseline(d, loop)
    k = "ukpga/1996/18/section/94"
    rep = run(loop, W.run_check(d, Site(texts={k: "An employee has the right not to be unfairly dismissed (amended wording)."}),
                                dry_run=False, scheduled=True, items=ALL, feeds=False, facts=False, today=TODAY))
    assert rep["summary"]["changed"] == 1 and rep["proposed_updates"][0]["key"] == k
    assert "wording_amended" in rep["proposed_updates"][0]["changes"]
    rec = run(loop, d.law_watch_records.find_one({"key": k}))
    assert rec["review_pending"] and rec["previous_text_hash"]
    assert run(loop, d.law_watch_history.count_documents({"key": k})) == 2
    assert run(loop, d.law_update_proposals.find_one({"key": k}))["status"] == "awaiting_review"


def test_future_commencement_and_transitional_effects():
    it = {"type": "ukpga", "year": "2010", "number": "15", "section": "123", "jurisdiction": "england_wales"}
    eff = ('<ukm:UnappliedEffect Type="coming into force" AffectedProvisions="s. 123" AffectingURI="http://www.legislation.gov.uk/id/ukpga/2026/9">'
           '<ukm:InForce Date="2027-10-01"/></ukm:UnappliedEffect>')
    rec = W.parse_meta(clml(it, prospective=True, effects=eff), it, TODAY)
    c = W.commencement(rec, TODAY)
    assert rec["status"] == "not_in_force" and c["state"] == "not_yet_in_force" and c["date"] == "2027-10-01"
    eff2 = ('<ukm:UnappliedEffect Type="words substituted" AffectedProvisions="s. 123(1)" AffectingURI="http://www.legislation.gov.uk/id/ukpga/2026/9">'
            '<ukm:InForce Date="2027-04-06"/></ukm:UnappliedEffect>')
    rec2 = W.parse_meta(clml(it, effects=eff2), it, TODAY)
    rec2.update(title="Equality Act 2010", identifier="ukpga/2010/15", provision="section 123", url=f"{L.LEG}/ukpga/2010/15/section/123",
                commencement=W.commencement(rec2, TODAY))
    notes = W.notes_for(rec2, [date(2019, 5, 1)], TODAY)
    assert any("not yet shown in its text" in n and "2027-04-06" in n for n in notes)
    assert any("earlier, so a different version may have applied" in n for n in notes)  # historical version pointer


def test_jurisdiction_selection():
    assert W.jurisdiction_for("FR", None) is None and W.jurisdiction_for("GB", "scotland") == "scotland"
    it = {"type": "asp", "year": "2016", "number": "19", "section": "51", "jurisdiction": "scotland"}
    assert W.check_item and W.validate_item(it) is None
    assert W.validate_item({**it, "jurisdiction": "atlantis"}) == "unsupported_jurisdiction"


def _stored_rec(extent="E+W+S", days_old=1):
    return {"key": "ukpga/1996/18/section/94", "title": "Employment Rights Act 1996", "url": f"{L.LEG}/ukpga/1996/18/section/94",
            "status": "in_force", "extent": extent, "conflicts": [], "anomalies": [], "pending_effects": [],
            "verification": {"A_metadata": {"verified": True}},
            "last_checked": (datetime.now(timezone.utc) - timedelta(days=days_old)).isoformat()}


def _down(monkeypatch, rec):
    async def boom(url):
        raise RuntimeError("legislation.gov.uk unavailable (HTTP 503)")
    monkeypatch.setattr(L, "_fetch", boom)
    L._cache.clear()

    async def lookup(act, year, sec):
        return rec if rec and L._title_match(f"{act} {year}", rec["title"]) and rec["key"].endswith(f"/{sec}") else None
    monkeypatch.setattr(L, "STORED_LOOKUP", lookup)


ANSWER = "Under section 94 of the Employment Rights Act 1996 you have the right not to be unfairly dismissed. [CONFIDENCE: HIGH]"


def test_lex_uses_last_verified_record_clearly_labelled(monkeypatch):
    _down(monkeypatch, _stored_rec())
    cites = []
    out, rep = _run(L.check_answer(ANSWER, "england", cites))
    assert rep["verdicts"] == ["last_verified"]
    assert "last verified on" in out and "has not been re-confirmed today" in out
    assert "[CONFIDENCE: MEDIUM]" in out and "[CONFIDENCE: HIGH]" not in out, "no confident label while unconfirmed"
    assert len(cites) == 1 and cites[0]["claim_check"] == "last_verified" and "not re-confirmed today" in cites[0]["title"]
    assert "status checked only: exists and in force" not in out + cites[0]["title"]
    key = legal_reasoning._key(L.extract_refs(ANSWER)[0])
    label, why = legal_reasoning._law_verified(ANSWER, {key: rep["results"][0] | {"verdict": "last_verified"}}, {}, {})
    assert label == "unverified", "reasoning/reviewer never count a stored record as checked today"


def test_lex_stored_record_respects_jurisdiction(monkeypatch):
    _down(monkeypatch, _stored_rec(extent="E+W"))
    out, rep = _run(L.check_answer(ANSWER, "scotland", []))
    assert rep["verdicts"] == ["wrong_jurisdiction"] and "does not extend to Scotland" in out


@pytest.mark.parametrize("rec", [None, _stored_rec(days_old=8)])
def test_lex_without_recent_record_says_unverified_no_citation(monkeypatch, rec):
    _down(monkeypatch, rec)
    cites = []
    out, rep = _run(L.check_answer(ANSWER, "england", cites))
    assert rep["verdicts"] == ["lookup_failed"] and "treat it as unverified" in out and cites == []
    assert "[CONFIDENCE: MEDIUM]" in out


def test_lex_live_check_pauses_after_site_failure(monkeypatch):
    n = {"c": 0}

    def handler(req):
        n["c"] += 1
        return httpx.Response(503, text="maintenance")
    real = httpx.AsyncClient
    monkeypatch.setattr(L.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    L._OUTAGE.update(until=0.0, reason="")
    _run(L._fetch(f"{L.LEG}/ukpga/1996/18/section/94/data.xml"))
    with pytest.raises(RuntimeError):
        _run(L._fetch(f"{L.LEG}/ukpga/1996/18/section/95/data.xml"))
    assert n["c"] == 1
    L._OUTAGE.update(until=0.0, reason="")


@pytest.mark.parametrize("which", [0, 1, 5])
def test_single_provision_failure_is_not_a_site_outage(db, which):
    """Whichever provision fails (including the first probe), the other 16 are still checked and verified."""
    d, loop = db
    baseline(d, loop)
    site = Site()
    site.down = {W.item_key(ALL[which])}
    rep = run(loop, W.run_check(d, site, dry_run=False, scheduled=True, items=ALL, feeds=False, facts=False, today=TODAY))
    assert not rep["summary"]["source_outage"] and rep["summary"]["unavailable"] == 1 and rep["summary"]["checked"] == 16
    assert len(site.calls) == 17
    bad = [i for i in rep["items"] if i["result"] != "checked"]
    assert [i["key"] for i in bad] == [W.item_key(ALL[which])] and "not requested" not in bad[0]["error"]
    assert W.incident_email("2027-01-01", 2, bad, rep, {})[1].count("individual failures") == 1


def test_stale_or_failed_record_never_fresh_or_confident(monkeypatch):
    """A stored record older than 30 days is not offered; a recent one is labelled with its date, never 'checked today',
    never HIGH confidence, and the deadline/reasoning layer treats it as unverified."""
    for days, verdict in ((6, "last_verified"), (8, "lookup_failed")):
        _down(monkeypatch, _stored_rec(days_old=days))
        cites = []
        out, rep = _run(L.check_answer(ANSWER, "england", cites))
        assert rep["verdicts"] == [verdict] and "[CONFIDENCE: HIGH]" not in out
        assert not any("status checked only: exists and in force" in c["title"] for c in cites)
        if verdict == "last_verified":
            assert "has not been re-confirmed today" in out and "last verified on" in out
    rec = {**_stored_rec(), "identifier": "ukpga/1996/18", "provision": "section 94", "last_check_failed_at": "2027-01-01T10:04:28+00:00",
           "last_checked": "2026-12-31T06:04:32+00:00"}
    note = W.notes_for(rec, [], TODAY)[0]
    assert "could not be completed" in note and "unconfirmed" in note and "2026-12-31" in note


def test_legislation_store_freshness_and_no_bad_writes(db, monkeypatch):
    d, loop = db
    monkeypatch.setattr(L, "STORE_DB", d)
    it = {"type": "ukpga", "year": "1996", "number": "18", "section": "94"}
    calls = {"n": 0}

    async def site(url):
        calls["n"] += 1
        if "/section/" in url:
            return 200, clml(it)
        raise AssertionError(url)

    async def resolve(act, year):
        return {"id": "ukpga/1996/18", "title": "Employment Rights Act 1996"}
    monkeypatch.setattr(L, "_fetch", site)
    monkeypatch.setattr(L, "resolve_act", resolve)
    L._cache.clear()
    ref = L.extract_refs(ANSWER)[0]
    r1 = run(loop, L.check_ref(ref, "england"))
    assert r1["verdict"] == "in_force" and calls["n"] == 1
    doc = run(loop, d.legislation_store.find_one({"_id": "sec:ukpga/1996/18:94"}))
    assert doc["freshness"] in ("stable", "volatile") and doc["url"].endswith("/section/94") and "user" not in str(doc).lower()
    L._cache.clear()
    assert run(loop, L.check_ref(ref, "england"))["verdict"] == "in_force" and calls["n"] == 1, "fresh store reused"
    old = (datetime.now(timezone.utc) - timedelta(hours=60)).isoformat()
    run(loop, d.legislation_store.update_one({"_id": "sec:ukpga/1996/18:94"}, {"$set": {"verified_at": old}}))
    L._cache.clear()

    async def down(url):
        return 503, "maintenance"
    monkeypatch.setattr(L, "_fetch", down)
    monkeypatch.setattr(L, "STORED_LOOKUP", None)
    r3 = run(loop, L.check_ref(ref, "england"))
    assert r3["verdict"] == "lookup_failed", "stale store is never presented as verified"
    assert run(loop, d.legislation_store.find_one({"_id": "sec:ukpga/1996/18:94"}))["verified_at"] == old, "failure never overwrites"

    async def html(url):
        return 200, "<html>error</html>"
    monkeypatch.setattr(L, "_fetch", html)
    assert run(loop, L.check_ref(ref, "england"))["verdict"] == "lookup_failed"
    assert L.freshness({"status": "in_force", "pending_changes": True}) == "volatile"
    assert L.freshness({"status": "in_force", "version_date": "2001-01-01"}) == "stable"
