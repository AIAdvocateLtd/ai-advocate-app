"""Instant legal lookups (legal_sources.provision) and the everyday-model switch. No AI calls, fake official site."""
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
import legal_sources as L  # noqa: E402
from tests.test_iter113_law_source_resilience import clml, _stored_rec  # noqa: E402

TEST_DB = "aa_lookup_test"
assert TEST_DB != os.environ["DB_NAME"]
IT = {"type": "ukpga", "year": "1996", "number": "18", "section": "94"}
KEY = "sec:ukpga/1996/18:94"
EFFECT = ('<ukm:UnappliedEffect Type="words substituted" AffectedProvisions="s. 94" AffectingURI="http://www.legislation.gov.uk/id/ukpga/2025/36" '
          'AffectingProvisions="s. 10"><ukm:InForce Date="2027-10-01"/></ukm:UnappliedEffect>')


@pytest.fixture
def env(monkeypatch):
    loop = asyncio.new_event_loop()
    d = AsyncIOMotorClient(os.environ["MONGO_URL"], io_loop=loop)[TEST_DB]
    loop.run_until_complete(d.client.drop_database(TEST_DB))  # throwaway test database only
    monkeypatch.setattr(L, "STORE_DB", d)
    calls = []

    def site(mode):
        async def f(url):
            calls.append(url)
            if mode == "down":
                return 503, "Site is currently undergoing scheduled maintenance"
            return 200, clml(IT, effects=EFFECT)
        monkeypatch.setattr(L, "_fetch", f)
    yield d, loop, site, calls
    loop.run_until_complete(d.client.drop_database(TEST_DB))
    loop.close()


def test_lookup_fetches_stores_and_reuses_without_refetch(env):
    d, loop, site, calls = env
    site("ok")
    r = loop.run_until_complete(L.provision("ukpga/1996/18", "94"))
    assert r["checked_now"] and r["fresh"] and "unfairly dismissed" in r["info"]["text"]
    assert r["effects"][0]["in_force_dates"] == ["2027-10-01"] and r["title"] == "Employment Rights Act 1996"
    doc = loop.run_until_complete(d.legislation_store.find_one({"_id": KEY}))
    assert set(doc) <= {"_id", "url", "title", "info", "freshness", "verified_at", "last_attempt", "source", "first_verified_at",
                        "effects", "versions"}, "public legislation only, no customer fields"
    r2 = loop.run_until_complete(L.provision("ukpga/1996/18", "94"))
    assert len(calls) == 1 and not r2["checked_now"] and r2["fresh"], "fresh stored copy is reused"


def test_lookup_outage_keeps_record_and_labels_it_stale(env):
    d, loop, site, calls = env
    site("ok")
    loop.run_until_complete(L.provision("ukpga/1996/18", "94"))
    old = (datetime.now(timezone.utc) - timedelta(hours=60)).isoformat()
    loop.run_until_complete(d.legislation_store.update_one({"_id": KEY}, {"$set": {"verified_at": old}}))
    site("down")
    r = loop.run_until_complete(L.provision("ukpga/1996/18", "94"))
    assert not r["fresh"] and not r["checked_now"] and r["verified_at"] == old
    doc = loop.run_until_complete(d.legislation_store.find_one({"_id": KEY}))
    assert doc["verified_at"] == old and "unfairly dismissed" in doc["info"]["text"], "failure never overwrites"
    assert doc["last_attempt"]["outcome"] == "HTTP 503"


def test_lookup_falls_back_to_verified_tracker_record_only(env):
    d, loop, site, calls = env
    site("down")
    assert loop.run_until_complete(L.provision("ukpga/1996/18", "94")) is None
    loop.run_until_complete(d.law_watch_records.insert_one({**_stored_rec(), "conflicts": ["x"], "wording_excerpt": "w"}))
    assert loop.run_until_complete(L.provision("ukpga/1996/18", "94")) is None, "conflicting record never offered"
    loop.run_until_complete(d.law_watch_records.update_one({}, {"$set": {"conflicts": []}}))
    r = loop.run_until_complete(L.provision("ukpga/1996/18", "94"))
    assert r["source"] == "law_tracker" and not r["fresh"] and r["info"]["truncated"]
    assert loop.run_until_complete(d.legislation_store.count_documents({})) == 0, "nothing written after a failed fetch"


def test_lookup_endpoint_rejects_non_official_urls():
    import re
    import server
    assert server._LEG_URL_RE.fullmatch("https://www.legislation.gov.uk/ukpga/2015/15/section/24")
    for bad in ("https://evil.example/ukpga/2015/15/section/24", "https://www.legislation.gov.uk/ukpga/2015/15/section/24/../../x",
                "http://www.legislation.gov.uk/ukpga/2015/15/section/24"):
        assert not server._LEG_URL_RE.fullmatch(bad)
    assert re  # noqa


def test_everyday_and_free_extension_on_by_default_and_switchable():
    import server
    run = lambda k: asyncio.new_event_loop().run_until_complete(server._speed(k))
    try:
        server._SPEED.update(at=10**12, doc=None)
        assert run("everyday") is True and run("everyday_free") is True and run("router_v2") is False and run("targeted_revise") is False
        server._SPEED["doc"] = {"enabled": True, "everyday": False}
        assert run("everyday") is False and run("parallel") is True
        server._SPEED["doc"] = {"enabled": False}
        assert run("everyday") is False and run("parallel") is False
        server._SPEED["doc"] = {"enabled": True, "everyday_free": False}
        assert run("everyday_free") is False and run("everyday") is True
    finally:
        server._SPEED.update(at=0, doc=None)
