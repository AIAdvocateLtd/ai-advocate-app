"""Retired-model fix: every AI call uses a live model; AI failures never leak raw errors; Emergency Rights always
answers with verified non-AI guidance when the AI fails, times out or returns nothing. Mocked AI only (no cost)."""
import ast
import asyncio
import inspect
import json
import re
import typing
import uuid
from pathlib import Path

import pytest
from fastapi import HTTPException

import lex_phase3
import server
import stage3
from tests.test_stage3_limits import LOOP, db, run

LIVE = {"claude-sonnet-5-5", "claude-haiku-4-5-20251001", "claude-haiku-5-5", "claude-opus-5-5", "gemini-2.5-flash",
        "gpt-5.2", "gpt-6-sol"}  # each answered a 1-token ping on 30 Nov 2026
RETIRED = "claude-sonnet-4-5-20250929"
BACKEND = Path("/app/backend")


def _with_model_ids():
    out = []
    for f in BACKEND.glob("*.py"):
        for n in ast.walk(ast.parse(f.read_text())):
            if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "with_model" and len(n.args) == 2 \
                    and isinstance(n.args[1], ast.Constant):
                out.append((f.name, n.args[1].value))
    return out


def test_no_call_uses_the_retired_model():
    ids = _with_model_ids()
    assert ids and all(m in LIVE for _, m in ids), [x for x in ids if x[1] not in LIVE]
    for f in BACKEND.glob("*.py"):
        for i, line in enumerate(f.read_text().splitlines(), 1):
            if RETIRED in line:  # only the price table and the historical spend filter may still name it
                assert f.name == "server.py" and ("13.20" in line or "_LEX_REPLY_Q" in line or "model_requested" in line), (f.name, i)
    routed = {v["model"] for v in lex_phase3.LEVELS.values()} | {v["model"] for v in lex_phase3.CRITIC.values()}
    assert routed <= LIVE
    assert {"claude-haiku-5-5", "gpt-5.2"} <= LIVE and "gpt-5.2" in inspect.getsource(server)  # free/plus routes


def test_device_copy_of_emergency_guidance_matches_server():
    js = (Path("/app/frontend/src/App.js")).read_text()
    m = re.search(r"^const EMERGENCY_STATIC = (\".*\");$", js, re.M)
    assert m and json.loads(m.group(1)) == stage3.EMERGENCY_STATIC
    assert "catch (e) { setRights(EMERGENCY_STATIC" in js


class Rec:
    SEEN, MODE = [], "ok"

    def __init__(self, *a, **k):
        pass

    def with_model(self, provider, model):
        Rec.SEEN.append(model)
        return self

    def with_params(self, **k):
        return self

    async def send_message(self, msg):
        if Rec.MODE == "error":
            raise RuntimeError("litellm.NotFoundError: model claude-x not_found")
        if Rec.MODE == "timeout":
            raise asyncio.TimeoutError()
        if Rec.MODE == "empty":
            return ""
        return '{"summary": "Test answer.", "items": [], "steps": []}'


@pytest.fixture()
def user(monkeypatch):
    asyncio.set_event_loop(LOOP)
    monkeypatch.setattr(server, "LlmChat", Rec)
    Rec.SEEN.clear()
    uid = f"TEST_mc_{uuid.uuid4().hex[:8]}"
    run(db.users.insert_one({"id": uid, "email": f"{uid}@example.com", "tier": "pro", "subscription_status": "active",
                             "country": "GB", "email_verified": True}))
    run(db.conversations.insert_one({"id": uid, "user_id": uid, "session_id": "mc-session", "user_message": SAMPLE,
                                     "assistant_response": "Earlier Lex answer.", "created_at": "2026-11-30T00:00:00+00:00"}))
    yield run(db.users.find_one({"id": uid}, {"_id": 0}))
    for c in ("conversations", "users", "usage", "emergency_events", "s3_events", "s3_consumptions", "llm_usage", "reminders", "letters"):
        run(db[c].delete_many({"$or": [{"id": uid}, {"user_id": uid}]}))


@pytest.mark.parametrize("mode", ["error", "timeout", "empty"])
def test_emergency_rights_always_gives_verified_guidance(user, mode):
    Rec.MODE = mode
    r = run(server.emergency_rights(server.EmergencyRequest(country="GB", language="en-GB"), user))
    assert r["rights_script"] == stage3.EMERGENCY_STATIC and r["fallback"] and r["support_contacts"]
    assert "999" in r["rights_script"]


def test_emergency_rights_uses_live_model(user):
    Rec.MODE = "ok"
    r = run(server.emergency_rights(server.EmergencyRequest(country="GB", language="en-GB"), user))
    assert r["rights_script"].startswith('{"summary"') and Rec.SEEN == ["claude-sonnet-5-5"]


SAMPLE = "My landlord in Manchester has kept my deposit for three months and ignores my emails."


def _value(name, ann):
    origin = typing.get_origin(ann)
    if origin is typing.Literal:
        return typing.get_args(ann)[0]
    if origin is typing.Union:
        return _value(name, [a for a in typing.get_args(ann) if a is not type(None)][0])
    if ann is int or ann is float:
        return 1
    if ann is bool:
        return False
    if origin in (list, typing.List) or ann is list:
        return []
    if origin in (dict, typing.Dict) or ann is dict:
        return {}
    return {"country": "GB", "language": "en-GB", "jurisdiction": "england"}.get(name, SAMPLE)


OVERRIDES = {"role": lambda: next(iter(server.PRACTICE_ROLES)), "text": lambda: SAMPLE, "session_id": lambda: "mc-session"}


def _build(cls):
    vals = {n: _value(n, f.annotation) for n, f in cls.model_fields.items() if f.is_required()}
    vals.update({n: f() for n, f in OVERRIDES.items() if n in cls.model_fields})
    return cls(**vals)


JSON_ENDPOINTS = ["lex_practice", "lex_outcome_ladder", "lex_do_nothing_sim", "lex_devil_advocate", "lex_live_assist",
                  "lex_translate", "generate_letter", "contract_draft", "outcome_predict", "legal_aid_draft_application",
                  "forms_et1_draft", "letters_counter_ladder"]


def _call(name, user):
    fn = getattr(server, name)
    kwargs = {}
    for p, prm in inspect.signature(fn).parameters.items():
        ann = prm.annotation
        if inspect.isclass(ann) and issubclass(ann, server.BaseModel):
            kwargs[p] = _build(ann)
        elif p in ("user", "current_user", "_", "admin"):
            kwargs[p] = user
        elif prm.default is not inspect.Parameter.empty:
            d = prm.default
            kwargs[p] = getattr(d, "default", d) if type(d).__module__.startswith("fastapi") else d
    return run(fn(**kwargs))


@pytest.mark.parametrize("name", JSON_ENDPOINTS)
def test_tools_use_live_model_and_never_leak_provider_errors(user, name):
    Rec.MODE = "ok"
    try:
        _call(name, user)
    except HTTPException as e:  # mocked text may not parse as the tool's structure: a plain retry message, never a crash
        assert e.status_code in (502, 503) and "litellm" not in str(e.detail), e.detail
    assert Rec.SEEN and set(Rec.SEEN) <= LIVE, Rec.SEEN
    Rec.MODE, Rec.SEEN[:] = "error", []
    try:
        _call(name, user)
    except HTTPException as e:
        assert "litellm" not in str(e.detail) and "not_found" not in str(e.detail), e.detail
    except Exception as e:  # an unhandled provider error would become a generic 500, never shown verbatim
        assert "litellm" in str(e)


def test_every_tool_call_caps_thinking_so_answers_are_never_empty():
    src = (BACKEND / "server.py").read_text()
    assert src.count('"claude-sonnet-5-5").with_params(**_tool_params(') + len(re.findall(
        r'"claude-sonnet-5-5"\)\s+\.with_params\(\*\*_tool_params\(', src)) >= 31
    assert not re.search(r'"claude-sonnet-5-5"\)\s*\.with_params\(max_tokens=', src)
    p = server._tool_params(1200)
    assert p["max_tokens"] == 2224 and p["extra_body"]["thinking"]["budget_tokens"] == 1024


def test_failed_emergency_script_does_not_use_the_allowance(user):
    Rec.MODE = "error"
    for _ in range(2):
        run(server.emergency_rights(server.EmergencyRequest(country="GB", language="en-GB", location="Leeds"), user))
    docs = run(db.usage.find({"feature": "emergency_rights", "user_id": {"$in": [user["id"], server.phase4.group(user)]}},
                             {"_id": 0, "count": 1}).to_list(10))
    assert sum(d.get("count", 0) for d in docs) == 0
