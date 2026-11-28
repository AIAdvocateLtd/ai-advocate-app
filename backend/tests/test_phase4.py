"""Phase 4 software tests — local test database only, no AI or HTTP calls."""
import asyncio
import os
import uuid

import pytest
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorClient

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
import phase4
import restricted_data
import stage3

PHASE4 = True


def run(coro):
    try:
        return asyncio.run(coro)
    finally:
        asyncio.set_event_loop(asyncio.new_event_loop())  # leave a loop for other test modules


async def _setup(**flag):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[f"p4test_{uuid.uuid4().hex[:8]}"]
    phase4.init(db)
    stage3.init(db)
    await db.app_flags.insert_one({"_id": "phase4", "enabled": True, **flag})
    phase4._CACHE["at"] = 0
    await phase4.settings()
    return db


async def _user(db, uid, **kw):
    u = {"id": uid, "email": f"{uid}@example.test", "tier": "free", "created_at": "2026-11-01T00:00:00", **kw}
    await db.users.insert_one(dict(u))
    return u


def test_weights_match_measured_cost_ratios():
    assert phase4.LEVEL_UNITS == {"S": 1, "M": 2, "C": 4, "X": 12}
    # 1 unit ≈ £0.025: S £0.027, M £0.050, C £0.091, X £0.30 (Phase 3 measurements, estimates)
    for lvl, gbp in {"S": 0.027, "M": 0.050, "C": 0.091, "X": 0.30}.items():
        assert abs(phase4.LEVEL_UNITS[lvl] * 0.025 - gbp) / gbp < 0.15
    assert phase4.units_for("letters") == 2 and phase4.units_for("hearing_min", 12) == 3


def test_concurrent_requests_cannot_pass_the_limit():
    async def go():
        db = await _setup()
        u = await _user(db, "c1")
        res = await asyncio.gather(*[phase4.charge(u, "free", 2) for _ in range(25)], return_exceptions=True)
        ok = [r for r in res if not isinstance(r, Exception)]
        assert len(ok) == 15 and await phase4.used(u) == 30
        await db.client.drop_database(db.name)
    run(go())


def test_monthly_renewal_and_no_reset_by_logout(monkeypatch):
    async def go():
        db = await _setup()
        u = await _user(db, "r1")
        await phase4.charge(u, "free", 30)
        with pytest.raises(HTTPException):
            await phase4.charge(u, "free", 1)
        assert await phase4.used(dict(u)) == 30  # a fresh session/reinstall reads the same server-side counter
        monkeypatch.setattr(phase4, "_month", lambda: "2099-01")
        assert await phase4.used(u) == 0
        await phase4.charge(u, "free", 12)
        await db.client.drop_database(db.name)
    run(go())


def test_consume_refund_gives_units_back_once():
    async def go():
        db = await _setup()
        u = await _user(db, "f1")
        assert await stage3.consume(u, "free", "lex_chat") is True
        assert await stage3.consume(u, "free", "lex_level", amount=3, soft=True) is True
        assert await phase4.used(u) == 4
        await stage3.refund("f1", "lex_level")
        await stage3.refund("f1", "lex_chat")
        await stage3.refund("f1", "lex_chat")  # a duplicate refund must not create extra units
        assert await phase4.used(u) == 0
        await db.client.drop_database(db.name)
    run(go())


def test_free_user_gets_advanced_level_within_units_and_confirmed_fallback_only():
    async def go():
        db = await _setup()
        u = await _user(db, "x1")
        await phase4.charge(u, "free", 1)  # base unit
        lv = await phase4.charge_level(lambda n: stage3.consume(u, "free", "lex_level", amount=n, soft=True), "X", None)
        assert lv == "X" and await phase4.used(u) == 12
        await phase4.charge(u, "free", 14)  # 26 used, 4 left
        await phase4.charge(u, "free", 1)
        lv = await phase4.charge_level(lambda n: stage3.consume(u, "free", "lex_level", amount=n, soft=True), "X", None)
        assert lv is None  # unaffordable and not confirmed → no silent lighter analysis
        lv = await phase4.charge_level(lambda n: stage3.consume(u, "free", "lex_level", amount=n, soft=True), "X", 4)
        assert lv == "C"  # the customer confirmed the lighter analysis
        lv = await phase4.charge_level(lambda n: stage3.consume(u, "free", "lex_level", amount=n, soft=True), "C", None)
        assert lv is None  # nothing left: caller refunds and explains
        await db.client.drop_database(db.name)
    run(go())


def test_never_charged_above_confirmed_units():
    async def go():
        db = await _setup()
        u = await _user(db, "k1")
        await phase4.charge(u, "free", 1)
        lv = await phase4.charge_level(lambda n: stage3.consume(u, "free", "lex_level", amount=n, soft=True), "C", 2)
        assert lv == "C" and await phase4.used(u) == 2  # confirmed 2 → charged 2 even though the task was bigger
        await db.client.drop_database(db.name)
    run(go())


def test_paid_entitlements_unchanged_unless_approved():
    async def go():
        db = await _setup()
        u = await _user(db, "p1", tier="pro")
        assert await phase4.applies(u, "pro") is False
        assert await stage3.replaces_legacy(u, "pro", "deep_think") is False
        await db.client.drop_database(db.name)
    run(go())


def test_cost_backstop_and_hardship_units():
    async def go():
        db = await _setup()
        u = await _user(db, "b1")
        await phase4.grant_bonus("b1", 20, "owner")
        assert await phase4.limit(u, "free") == 50
        from datetime import datetime, timezone
        await db.llm_usage.insert_one({"user_id": "b1", "ts": datetime.now(timezone.utc).isoformat(), "cost_gbp": 1.6})
        with pytest.raises(HTTPException):
            await phase4.charge(u, "free", 1)
        await db.client.drop_database(db.name)
    run(go())


def test_household_not_flagged_and_linking_is_owner_only_and_reversible():
    async def go():
        db = await _setup()
        await _user(db, "h1", signup_device_id="dev-A", signup_ip="1.2.3.4")
        await _user(db, "h2", signup_device_id="dev-B", signup_ip="1.2.3.4")  # same household network, own device
        await _user(db, "d1", email="jo.bloggs@example.test", signup_device_id="dev-C", signup_ip="5.5.5.5")
        await _user(db, "d2", email="jobloggs2@example.test", signup_device_id="dev-C", signup_ip="5.5.5.5")
        c = await phase4.duplicate_candidates()
        ids = [{a["id"] for a in g["accounts"]} for g in c]
        assert {"d1", "d2"} in ids and not any("h1" in s or "h2" in s for s in ids)
        assert c[0]["strength"] == "review"
        assert (await db.users.find_one({"id": "d2"})).get("allowance_group") is None  # nothing automatic
        await phase4.link(["d1", "d2"], "owner")
        d1, d2 = await db.users.find_one({"id": "d1"}), await db.users.find_one({"id": "d2"})
        await phase4.charge(d1, "free", 20)
        with pytest.raises(HTTPException):
            await phase4.charge(d2, "free", 11)  # one shared allowance
        assert "stay completely separate" in (await phase4.view(d2, "free"))["text"]
        await phase4.unlink(["d1", "d2"], "owner")
        d2 = await db.users.find_one({"id": "d2"})
        assert await phase4.used(d2) == 0  # legitimate own allowance restored
        await db.client.drop_database(db.name)
    run(go())


def test_emergency_ai_limit_then_verified_static():
    async def go():
        db = await _setup()
        u = await _user(db, "e1")
        got = [await stage3.emergency_rights_allow(u) for _ in range(4)]
        assert got == [True, True, True, False]
        await db.client.drop_database(db.name)
    run(go())


def test_restricted_screen_json_and_approved_wording():
    assert restricted_data.screen_json({"facts": "My employer sacked me after my cancer diagnosis", "country": "GB"})
    assert restricted_data.screen_json({"letter": {"details": "I was arrested last year"}}) == "criminal"
    assert restricted_data.screen_json({"facts": "Landlord kept my deposit", "language": "en"}) is None
    assert restricted_data.HOLD_MESSAGE.startswith("For your privacy, Lex cannot currently process certain sensitive")
    assert restricted_data.UPLOAD_PATHS.match("/api/cases/abc/upload-file")
    assert restricted_data.AI_JSON_PATHS.match("/api/letters/generate") and restricted_data.AI_JSON_PATHS.match("/api/forms/et1/draft")


def test_scotland_and_ni_small_claims_sources():
    import lex_guidance
    sc = lex_guidance.block("Can I sue my builder in Glasgow for the £2,400 he owes me?", "", "scotland")
    assert "simple procedure" in sc.lower() and "Form 3A" in sc and "Civil Online" in sc and "ssi/2016/200" in sc
    ni = lex_guidance.block("Can I make a small claim in Belfast for my deposit?", "", "northern_ireland")
    assert "Northern Ireland Courts and Tribunals Service" in ni and "not Money Claim Online" in ni
    en = lex_guidance.block("Can I make a small claim for my deposit?", "", "england")
    assert "Form 3A" not in en


def test_confirmed_reduced_analysis_runs_complex_not_advanced():
    async def go():
        db = await _setup()
        u = await _user(db, "rd1")
        await phase4.charge(u, "free", 1)
        lv = await phase4.charge_level(lambda n: stage3.consume(u, "free", "lex_level", amount=n, soft=True), "X", 4)
        assert lv == "C" and await phase4.used(u) == 4
        await db.client.drop_database(db.name)
    run(go())


def test_yearly_gets_600_every_month_when_approved(monkeypatch):
    async def go():
        db = await _setup(apply_paid=True)
        u = await _user(db, "y1", tier="yearly")
        assert await phase4.limit(u, "yearly") == 600
        await phase4.charge(u, "yearly", 600)
        with pytest.raises(HTTPException):
            await phase4.charge(u, "yearly", 1)
        monkeypatch.setattr(phase4, "_month", lambda: "2099-02")  # next month of the same annual subscription
        assert await phase4.used(u) == 0 and await phase4.limit(u, "yearly") == 600
        await db.client.drop_database(db.name)
    run(go())


def test_hardship_cap_revoke_and_shared_emergency_for_linked():
    async def go():
        db = await _setup()
        await _user(db, "hs1")
        await phase4.grant_bonus("hs1", 250, "owner")
        with pytest.raises(HTTPException):
            await phase4.grant_bonus("hs1", 60, "owner")  # monthly total max 300
        assert await phase4.revoke_bonus("hs1", "owner") == 250
        assert await phase4.limit(await db.users.find_one({"id": "hs1"}), "free") == 30
        await _user(db, "l1")
        await _user(db, "l2")
        await phase4.link(["l1", "l2"], "owner")
        a, b = await db.users.find_one({"id": "l1"}), await db.users.find_one({"id": "l2"})
        got = [await stage3.emergency_rights_allow(a) for _ in range(2)] + [await stage3.emergency_rights_allow(b) for _ in range(2)]
        assert got == [True, True, True, False]  # linked accounts share 3/day
        await db.client.drop_database(db.name)
    run(go())


def test_insufficient_never_silently_reduced():
    import asyncio, phase4
    calls = []
    async def consume(u):
        calls.append(u)
        return u <= 3  # only enough for complex
    assert asyncio.run(phase4.charge_level(consume, "X", None)) is None  # unconfirmed: no lighter analysis
    assert calls == [11]
    calls.clear()
    assert asyncio.run(phase4.charge_level(consume, "X", 4)) == "C"  # confirmed lighter analysis
    assert calls == [3]


def test_tier_copy_preview_wording():
    import server
    out = {"fair_use_note": "", "tiers": [
        {"id": "free", "highlights": ["2 free Lex questions (lifetime)", "x"]},
        {"id": "plus", "highlights": ["m", "y"]},
        {"id": "pro", "highlights": ["Everything in Plus", "m", "🧠 Deep Think — 30 / month"]},
        {"id": "yearly", "highlights": ["Everything in Pro", "🧠 Deep Think — 50 / month (bigger cap)"]}]}
    p4 = {"units": {"free": 30, "plus": 300, "pro": 600, "yearly": 600}, "apply_paid": False}
    server._apply_p4_tier_copy(out, p4, lambda t: f"{t} msgs")
    text = " ".join(" ".join(t["highlights"]) for t in out["tiers"])
    assert "Deep Think" not in text and "lifetime" not in text
    assert "30 usage units every month" in text and "£319.99 billed once a year" in text
    assert "plus msgs" in text and "300 usage units" not in text  # paid limits off: current entitlements shown
    out2 = {"fair_use_note": "", "tiers": [{"id": "plus", "highlights": ["m"]}]}
    server._apply_p4_tier_copy(out2, {**p4, "apply_paid": True}, lambda t: "m")
    assert out2["tiers"][0]["highlights"][0].startswith("300 usage units every month")


def test_native_platform_header_never_skips_bot_check(monkeypatch):
    import asyncio, server, phase4
    from fastapi import HTTPException
    from starlette.requests import Request
    monkeypatch.setattr(server, "TURNSTILE_SECRET_KEY", "test-secret")
    async def on():
        return {**phase4.DEFAULTS, "enabled": True}
    async def log(*a, **k):
        return None
    monkeypatch.setattr(phase4, "settings", on)
    monkeypatch.setattr(phase4, "log_event", log)
    req = Request({"type": "http", "headers": [(b"x-client-platform", b"ios-native")], "client": ("1.2.3.4", 1)})
    try:
        asyncio.run(server.verify_turnstile(None, req))
        assert False, "native header must not skip the bot check"
    except HTTPException as e:
        assert e.status_code == 400 and "aiadvocate.co.uk" in e.detail
