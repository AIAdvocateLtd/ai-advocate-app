import asyncio
import json

import pytest
from fastapi import HTTPException
from fastapi.responses import StreamingResponse

import server


def _sse(*events):
    async def gen():
        for e in events:
            yield f"data: {json.dumps(e)}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


def test_fallback_runs_the_same_streaming_pipeline_once(monkeypatch):
    calls = []

    async def fake_stream(data, user):
        calls.append(data.message)
        return _sse({"type": "meta", "session_id": "s1", "model": "routed-model", "citations": []},
                    {"type": "token", "text": "raw"},
                    {"type": "done", "full_text": "verified answer", "citations": [{"u": 1}], "deep_think_used": True})
    monkeypatch.setattr(server, "lex_chat_stream", fake_stream)
    out = asyncio.run(server.lex_chat(server.ChatMessage(message="q"), {"id": "u"}))
    assert calls == ["q"]  # one pipeline run, so one charge
    assert out["response"] == "verified answer" and out["model"] == "routed-model" and out["session_id"] == "s1"
    assert out["citations"] == [{"u": 1}] and out["deep_think_used"] is True


def test_fallback_shows_hold_or_incomplete_notice_not_another_analysis():
    out = asyncio.run(server._collect_lex_stream(_sse(
        {"type": "error", "code": "lex_incomplete", "message": "For your privacy, Lex cannot currently process..."},
        {"type": "done"})))
    assert out["incomplete"] is True and out["response"].startswith("For your privacy")


@pytest.mark.parametrize("events", [
    [{"type": "error", "message": "boom"}],
    [{"type": "meta", "session_id": "s"}, {"type": "token", "text": "partial"}],  # never finished
])
def test_fallback_fails_safe(events):
    with pytest.raises(HTTPException) as e:
        asyncio.run(server._collect_lex_stream(_sse(*events)))
    assert e.value.status_code == 503


def test_refusals_propagate_without_a_second_route(monkeypatch):
    async def refused(data, user):
        raise HTTPException(429, "limit reached")
    monkeypatch.setattr(server, "lex_chat_stream", refused)
    with pytest.raises(HTTPException) as e:
        asyncio.run(server.lex_chat(server.ChatMessage(message="q"), {"id": "u"}))
    assert e.value.status_code == 429


def test_legacy_buffered_pipeline_removed():
    assert not hasattr(server, "_lex_chat_legacy")


def test_confirmation_required_on_every_route():
    import phase4
    assert phase4.unconfirmed("C", None, False, 4) and phase4.unconfirmed("X", None, False, 4)  # e.g. voice, no pop-up
    assert not phase4.unconfirmed("M", None, False, 4) and not phase4.unconfirmed("S", None, False, 4)
    assert not phase4.unconfirmed("X", 12, False, 4)          # confirmed full analysis
    assert phase4.unconfirmed("X", 4, False, 4)               # lighter analysis never run unaccepted
    assert not phase4.unconfirmed("X", 4, True, 4)            # accepted lighter-analysis offer
    assert not phase4.unconfirmed("C", 2, False, 4)           # estimate said 2: runs complex, charged at most 2
