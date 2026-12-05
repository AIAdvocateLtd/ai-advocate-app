"""Law monitoring: temporary failures are retried the same morning; the owner is told only if they persist."""
import asyncio
from datetime import timedelta

import httpx
import pytest

import law_watch as W
from tests.test_lex2_17_law_tracker import COLLS, ITEMS, LOOP, Mail, Src, TDB, baseline, daily, enable, pages, run

BAD = [W.item_key(ITEMS[1]), W.item_key(ITEMS[5])]


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    asyncio.set_event_loop(LOOP)
    monkeypatch.delenv("LAW_WATCH_KILL_SWITCH", raising=False)
    for c in COLLS:
        run(TDB[c].delete_many({}))
    yield
    for c in COLLS:
        run(TDB[c].delete_many({}))


def _setup():
    baseline()
    enable()
    flaky = Src(pages({k: httpx.ReadTimeout("slow") for k in BAD}))
    mail = Mail()
    out = daily(flaky, mail)
    return out, mail


def _later(hours):
    return W._now() + timedelta(hours=hours)


def test_first_failure_is_not_reported_and_waits_for_retries():
    out, mail = _setup()
    assert out["failed"] == 2 and out["final"] is False and mail.sent == []
    ov = run(W.overview(TDB))
    assert ov["last_failures"] == 0 and ov["retry_pending"] is True
    assert run(W.retry_failed(TDB, fetch=Src(pages()), notify=mail))["skipped"] == "too_soon"


def test_recovered_failures_are_recorded_quietly():
    _, mail = _setup()
    good = Src(pages())
    r = run(W.retry_failed(TDB, fetch=good, notify=mail, now=_later(2)))
    assert r["recovered"] == 2 and r["still_failed"] == 0 and r["final"] is True and mail.sent == []
    assert len(good.calls) == 2  # only the two failed provisions are re-checked
    assert run(TDB.law_watch_audit.count_documents({"action": "retry_recovered"})) == 1
    assert run(W.overview(TDB))["last_failures"] == 0
    assert run(W.retry_failed(TDB, fetch=good, notify=mail, now=_later(5)))["skipped"] == "nothing_to_retry"


def test_owner_is_told_only_when_failures_persist_after_the_last_retry():
    _, mail = _setup()
    still = Src(pages({k: (500, "") for k in BAD}))
    r1 = run(W.retry_failed(TDB, fetch=still, notify=mail, now=_later(2)))
    assert r1["final"] is False and mail.sent == []
    r2 = run(W.retry_failed(TDB, fetch=still, notify=mail, now=_later(4)))
    assert r2["final"] is True and r2["still_failed"] == 2
    assert len(mail.sent) == 1 and "still failing after 3 attempts" in mail.sent[0][0]
    assert run(W.overview(TDB))["last_failures"] == 2


def test_failed_check_is_never_read_as_confirmation():
    _setup()
    rec = run(TDB.law_watch_records.find_one({"key": BAD[0]}, {"_id": 0}))
    assert rec["last_check_failed_at"] > rec["last_checked"]  # last verified record kept, failure recorded
    assert any("could not be completed" in n for n in W.notes_for(rec, [], W._now().date()))


def test_fetch_retries_timeouts_and_server_errors(monkeypatch):
    monkeypatch.setattr(W, "FETCH_BACKOFF", (0, 0))
    seq = iter([httpx.ReadTimeout("slow"), httpx.Response(500), httpx.Response(200, text="<Legislation/>")])

    def handler(request):
        v = next(seq)
        if isinstance(v, Exception):
            raise v
        return v
    real = httpx.AsyncClient
    monkeypatch.setattr(W.httpx, "AsyncClient", lambda **k: real(transport=httpx.MockTransport(handler), **k))
    assert run(W._fetch("https://www.legislation.gov.uk/x/data.xml")) == (200, "<Legislation/>")


def test_permanent_problem_is_reported_straight_away_and_not_retried():
    baseline()
    enable()
    mail = Mail()
    out = daily(Src(pages({W.item_key(ITEMS[2]): (404, "")})), mail)  # provision no longer found: needs the owner now
    assert out["failed"] == 1 and out["final"] is True and out["failed_keys"] == [] and len(mail.sent) == 1
    assert run(W.retry_failed(TDB, fetch=Src(pages()), notify=mail, now=_later(2)))["skipped"] == "nothing_to_retry"


def test_silence_and_tones_are_not_treated_as_speech(tmp_path):
    import json
    import math
    import pathlib
    import subprocess
    src = pathlib.Path(__file__).resolve().parents[2] / "frontend/src/localMedia.js"
    body = src.read_text(encoding="utf-8")
    fn = body[body.index("export function hasSpeechEnergy"):body.index("export async function transcribeLocal")]
    sr = 16000
    tone = [0.3 * math.sin(2 * math.pi * 440 * i / sr) for i in range(2 * sr)]
    speechy = [0.3 * math.sin(2 * math.pi * 220 * i / sr) * (0.2 + abs(math.sin(2 * math.pi * 3 * i / sr))) for i in range(2 * sr)]
    (tmp_path / "t.mjs").write_text(fn + f"\nconsole.log(JSON.stringify([hasSpeechEnergy(new Float32Array({2 * sr})), "
                                    f"hasSpeechEnergy(Float32Array.from({json.dumps(tone)})), hasSpeechEnergy(Float32Array.from({json.dumps(speechy)}))]));")
    out = json.loads(subprocess.run(["node", str(tmp_path / "t.mjs")], capture_output=True, text=True, check=True).stdout)
    assert out == [False, False, True]
