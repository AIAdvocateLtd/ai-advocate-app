"""Launch preparation checks (mocked; no paid calls, no production data)."""
import asyncio
import re

import pytest
from fastapi import HTTPException

import phase4
import restricted_data
import server
import stage3


class _NoLLM:
    def __init__(self, *a, **k):
        raise AssertionError("emergency fallback must not call an AI provider")


def _p4_on():
    async def s():
        return {**phase4.DEFAULTS, "enabled": True}
    return s


@pytest.fixture(autouse=True)
def _no_db_settings(monkeypatch):
    async def s3():
        return {**stage3.DEFAULTS}
    monkeypatch.setattr(stage3, "settings", s3)


def test_emergency_guidance_when_ai_allowance_used_up(monkeypatch):
    async def deny(user):
        return False
    async def miss(*a):
        return None
    async def noop(*a, **k):
        return None
    monkeypatch.setattr(phase4, "settings", _p4_on())
    monkeypatch.setattr(stage3, "emergency_rights_allow", deny)
    monkeypatch.setattr(stage3, "emergency_rights_cached", miss)
    monkeypatch.setattr(server, "LlmChat", _NoLLM)
    class _Coll:
        insert_one = staticmethod(noop)
    class _DB:
        emergency_events = _Coll()
    monkeypatch.setattr(server, "db", _DB())
    out = asyncio.run(server.emergency_rights(server.EmergencyRequest(country="GB"), {"id": "u-synthetic"}))
    assert out["limited"] is True and out["rights_script"] == stage3.EMERGENCY_STATIC
    assert "999" in out["rights_script"]


def test_emergency_guidance_when_ai_fails(monkeypatch):
    class Boom:
        def __init__(self, *a, **k): pass
        def with_model(self, *a): return self
        def with_params(self, **k): return self
        async def send_message(self, m): raise RuntimeError("provider down")
    async def allow(user):
        return True
    async def miss(*a):
        return None
    monkeypatch.setattr(phase4, "settings", _p4_on())
    monkeypatch.setattr(stage3, "emergency_rights_allow", allow)
    monkeypatch.setattr(stage3, "emergency_rights_cached", miss)
    monkeypatch.setattr(server, "LlmChat", Boom)
    out = asyncio.run(server.emergency_rights(server.EmergencyRequest(country="GB"), {"id": "u-synthetic"}))
    assert out["rights_script"] == stage3.EMERGENCY_STATIC


def test_release_flags_cannot_touch_paid_limits_or_document_ai():
    assert "apply_paid" not in server.ReleaseFlag.model_fields and "ai_enabled" not in server.ReleaseFlag.model_fields
    with pytest.raises(HTTPException) as e:
        asyncio.run(server.admin_set_release_flag(server.ReleaseFlag(flag="stripe", enabled=True), {"id": "a"}))
    assert e.value.status_code == 400


def test_every_admin_route_goes_through_the_admin_mfa_gate():
    s = open(server.__file__).read()
    routes = re.findall(r'@api_router\.\w+\("(/admin[^"]*)"\)\n(?:@[^\n]*\n)*async def \w+\((.*?)\):\n(.{0,400})', s, re.S)
    assert len(routes) > 70
    bad = [r for r, a, body in routes if not re.search(r"require_admin|_check_admin_user|_admin_mfa_gate", a + body)]
    assert bad == []


def test_server_messages_match_translation_templates():
    js = open(server.__file__.replace("backend/server.py", "frontend/src/i18n.js")).read()
    blk = js[js.index("export const SERVER_TEMPLATES = {"):]
    blk = blk[:blk.index("};")]
    tpl = {k: v.replace("\\n", "\n") for k, v in re.findall(r'(srv\w+): "((?:[^"\\]|\\.)*)"', blk)}
    rx = lambda t: re.compile("^" + "(.+?)".join(re.escape(p) for p in re.split(r"\{\w+\}", t)) + "$", re.S)
    samples = {"srvShortUnits": phase4.short_msg(4, 2), "srvRestrictedHold": restricted_data.HOLD_MESSAGE,
               "srvUploadHold": restricted_data.UPLOAD_HOLD, "srvDupLinked": phase4.NOTICE,
               "srvNativeSignup": server._native_signup_message()}
    for k, v in samples.items():
        alt = tpl["srvNativeSignupWeb"] if k == "srvNativeSignup" else None
        assert rx(tpl[k]).match(v.strip()) or (alt and v.strip() == alt), k


def test_restricted_guard_defaults_on():
    src = open(restricted_data.__file__).read()
    assert 'if doc else True' in src
