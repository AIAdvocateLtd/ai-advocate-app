"""Phase 4 (preview flag app_flags.phase4): renewable shared usage units, duplicate-account linking, hardship units.
Atomic: a unit charge is one conditional update, so concurrent requests cannot pass the limit."""
import math
import time
from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pymongo import ReturnDocument

UK = ZoneInfo("Europe/London")
DEFAULTS = {
    "enabled": False,
    "units": {"free": 30, "plus": 300, "pro": 600, "yearly": 600, "trial_pro": 600},
    "apply_paid": False,          # paid customers keep today's entitlements until you approve
    "free_cost_cap_gbp": 1.50,    # internal backstop per free allowance (estimated cost, not billing)
    "confirm_from_units": 4,      # existing confirm pop-up before tasks of this size or more
    "emergency": [3, 10],         # AI rights scripts per day / month, then verified non-AI guidance
}
# Units per task: Lex by reasoning level; tools from existing measured/estimated cost (1 unit ≈ £0.025).
LEVEL_UNITS = {"S": 1, "M": 2, "C": 4, "X": 12}
KIND_UNITS = {"msgs": 1, "letters": 2, "analyses": 3, "translations": 1, "practice": 1, "outcome": 2,
              "case_review": 4, "contracts": 3, "voice": 1, "hearing_min": 1, "will": 4}
FEATURE_KIND = {"practice": "practice", "outcome_predict": "outcome", "case_review": "case_review",
                "contracts_analyze": "contracts", "voice": "voice", "hearing_transcribe": "hearing_min",
                "will_generate": "will"}
# Paid-only today; open to Free within units when the flag is on. live_assist (human/live sessions) stays paid.
OPEN_TO_FREE = {"court_categories", "practice", "premium_templates", "voice", "contracts_analyze", "contract_draft",
                "contract_negotiate", "outcome_predict", "case_review", "hearing_transcribe", "advanced_doc_review"}

_db = None
_CACHE = {"at": 0.0, "s": dict(DEFAULTS)}


def init(db):
    global _db
    _db = db


async def settings() -> dict:
    if time.monotonic() - _CACHE["at"] > 5 and _db is not None:
        doc = await _db.app_flags.find_one({"_id": "phase4"}, {"_id": 0}) or {}
        _CACHE.update(at=time.monotonic(), s={**DEFAULTS, **doc})
    return _CACHE["s"]


def on() -> bool:
    return bool(_CACHE["s"].get("enabled"))


def _month() -> str:
    return datetime.now(timezone.utc).astimezone(UK).strftime("%Y-%m")


def renews_label() -> str:
    n = datetime.now(timezone.utc).astimezone(UK)
    nxt = datetime(n.year + (n.month == 12), n.month % 12 + 1, 1)
    return nxt.strftime("1 %B %Y")


async def applies(user: dict, tier: str) -> bool:
    s = await settings()
    if not s["enabled"] or user.get("s3_exempt"):
        return False
    return tier == "free" or (s["apply_paid"] and tier in s["units"])


def group(user: dict) -> str:
    return user.get("allowance_group") or user["id"]


def _key(user: dict):
    return {"user_id": f"p4:{group(user)}", "bucket": f"p4-{_month()}", "feature": "units"}


async def limit(user: dict, tier: str) -> int:
    s = await settings()
    bonus = await _db.p4_bonus.find_one({"group": group(user), "month": _month()}, {"_id": 0, "units": 1})
    return int(s["units"].get(tier, s["units"]["free"])) + int((bonus or {}).get("units") or 0)


async def used(user: dict) -> int:
    d = await _db.usage.find_one(_key(user), {"_id": 0, "count": 1})
    return int((d or {}).get("count") or 0)


async def _cost_this_month(user: dict) -> float:
    ids = [u["id"] async for u in _db.users.find({"$or": [{"id": user["id"]}, {"allowance_group": group(user)}]}, {"id": 1})]
    start = datetime.now(timezone.utc).astimezone(UK).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    agg = _db.llm_usage.aggregate([{"$match": {"user_id": {"$in": ids}, "ts": {"$gte": start.astimezone(timezone.utc).isoformat()}}},
                                   {"$group": {"_id": None, "c": {"$sum": "$cost_gbp"}}}])
    rows = await agg.to_list(1)
    return float(rows[0]["c"]) if rows else 0.0


def short_msg(need: int, left: int) -> str:
    return (f"This needs {need} usage units and you have {max(left, 0)} left this month. Your allowance renews on "
            f"{renews_label()}. Emergency guidance and helplines stay free.")


async def charge(user: dict, tier: str, units: int):
    """Atomically reserve `units`; returns the usage entry, or raises 429 with an honest message."""
    s = await settings()
    lim, key = await limit(user, tier), _key(user)
    if tier == "free" and await _cost_this_month(user) >= float(s["free_cost_cap_gbp"]):
        await log_event("cost_backstop", user)
        raise HTTPException(429, "You've reached this month's free usage limit. It renews on " + renews_label() + ".")
    await _db.usage.update_one(key, {"$setOnInsert": {"count": 0}}, upsert=True)
    ok = await _db.usage.find_one_and_update({**key, "count": {"$lte": lim - units}},
                                             {"$inc": {"count": units}, "$set": {"updated_at": datetime.now(timezone.utc).isoformat()}},
                                             return_document=ReturnDocument.AFTER)
    if not ok:
        await log_event("insufficient_units", user, {"need": units})
        raise HTTPException(429, short_msg(units, lim - await used(user)))
    return (key["user_id"], key["bucket"], key["feature"])


def unconfirmed(wanted: str, units_ok: Optional[int], reduced_ok: bool, threshold: int) -> bool:
    """True when running this level would exceed what the customer saw: no preflight for a confirmable task, or a
    lighter analysis they did not accept."""
    need = LEVEL_UNITS[wanted]
    if units_ok is None:
        return need >= threshold
    return wanted == "X" and int(units_ok) < need and not reduced_ok


async def charge_level(consume, wanted: str, units_ok: Optional[int]) -> Optional[str]:
    """Charge the level the task warrants (base 1 unit already taken). A lighter analysis runs only when the customer
    confirmed it (units_ok); otherwise None so the caller explains. Never charged above units_ok."""
    levels = [wanted]
    if wanted == "X" and units_ok and int(units_ok) < LEVEL_UNITS["X"]:
        levels = ["C"]  # the customer confirmed the lighter analysis; never run a reduced one unconfirmed
    for lv in levels:
        u = LEVEL_UNITS[lv] - 1
        if units_ok:
            u = min(u, max(int(units_ok) - 1, 0))
        if u <= 0 or await consume(u):
            return lv
    return None


def units_for(kind: str, amount: int = 1) -> int:
    if kind == "hearing_min":
        return max(1, math.ceil(amount / 5))  # 1 unit per 5 recorded minutes
    return KIND_UNITS.get(kind, 0) * amount


async def log_event(kind: str, user: Optional[dict], extra: Optional[dict] = None):
    """Counts for the Business Control Centre report (no message text)."""
    await _db.p4_events.insert_one({"kind": kind, "user_id": (user or {}).get("id"), "at": datetime.now(timezone.utc).isoformat(),
                                    **(extra or {})})


async def view(user: dict, tier: str) -> Optional[dict]:
    if not await applies(user, tier):
        return None
    lim, u = await limit(user, tier), await used(user)
    text = f"{max(lim - u, 0)} of {lim} usage units left this month — renews {renews_label()}."
    if user.get("allowance_group"):
        text += " " + NOTICE  # customer notification + appeal route, shown in the existing usage notice
    return {"units_limit": lim, "units_used": u, "units_left": max(lim - u, 0), "renews": renews_label(), "text": text}


# ---------- duplicate-account review (owner decides; nothing automatic) ----------
async def duplicate_candidates(limit_n: int = 200) -> list:
    """Free accounts sharing a sign-up device, plus supporting signals. A shared device alone is never treated as proof."""
    pipe = [{"$match": {"tier": {"$in": ["free", None]}, "signup_device_id": {"$nin": [None, ""]}}},
            {"$group": {"_id": "$signup_device_id", "n": {"$sum": 1},
                        "users": {"$push": {"id": "$id", "email": "$email", "ip": "$signup_ip", "at": "$created_at",
                                            "group": "$allowance_group", "verified": "$email_verified"}}}},
            {"$match": {"n": {"$gte": 2}}}, {"$limit": limit_n}]
    out = []
    async for g in _db.users.aggregate(pipe):
        us = g["users"]
        ips = {u.get("ip") for u in us if u.get("ip")}
        signals = ["same sign-up device"]
        if len(ips) == 1 and ips != {None}:
            signals.append("same sign-up network")
        stems = {(u.get("email") or "").split("@")[0].split("+")[0].replace(".", "").rstrip("0123456789") for u in us}
        if len(stems) < len(us):
            signals.append("similar email names")
        out.append({"accounts": [{"id": u["id"], "email": u.get("email"), "created_at": u.get("at"),
                                  "linked_group": u.get("group")} for u in us],
                    "signals": signals, "strength": "review" if len(signals) >= 2 else "weak"})
    return out


NOTICE = ("Your account has been linked to another account we believe belongs to you, so they now share one monthly free "
          "allowance. Your conversations, documents and cases stay completely separate. If this is wrong, reply to "
          "support@aiadvocate.co.uk and we will unlink it.")


async def link(user_ids: list, by: str) -> str:
    users = [u async for u in _db.users.find({"id": {"$in": user_ids}}, {"id": 1, "created_at": 1})]
    if len(users) < 2:
        raise HTTPException(400, "Choose at least two existing accounts.")
    gid = sorted(users, key=lambda u: u.get("created_at") or "")[0]["id"]
    now = datetime.now(timezone.utc).isoformat()
    for u in users:
        await _db.users.update_one({"id": u["id"]}, {"$set": {"allowance_group": gid, "allowance_linked_at": now,
                                                              "allowance_linked_by": by}})
    await log_event("accounts_linked", None, {"accounts": len(users), "group": gid, "by": by})
    return gid


async def unlink(user_ids: list, by: str) -> int:
    r = await _db.users.update_many({"id": {"$in": user_ids}}, {"$unset": {"allowance_group": "", "allowance_linked_at": "",
                                                                          "allowance_linked_by": ""}})
    await log_event("accounts_unlinked", None, {"accounts": r.modified_count, "by": by})
    return r.modified_count


async def grant_bonus(user_id: str, units: int, by: str, note: str = "") -> dict:
    """Owner-approved hardship/sponsored units for this month only (no documents collected)."""
    u = await _db.users.find_one({"id": user_id}, {"id": 1, "allowance_group": 1})
    if not u or not 0 < units <= 300:
        raise HTTPException(400, "Unknown account or units outside 1–300.")
    cur = await _db.p4_bonus.find_one({"group": group(u), "month": _month()}, {"units": 1}) or {}
    if int(cur.get("units") or 0) + units > 300:
        raise HTTPException(409, "This account already has hardship units this month; the monthly total cannot exceed 300.")
    await _db.p4_bonus.update_one({"group": group(u), "month": _month()},
                                  {"$inc": {"units": units}, "$push": {"grants": {"units": units, "by": by, "note": note[:200],
                                                                                    "at": datetime.now(timezone.utc).isoformat()}}},
                                  upsert=True)
    await log_event("hardship_units", u, {"units": units})
    return {"group": group(u), "month": _month(), "added": units}


async def revoke_bonus(user_id: str, by: str) -> int:
    """Removes this month's unused hardship units (units already used stay used)."""
    u = await _db.users.find_one({"id": user_id}, {"id": 1, "allowance_group": 1})
    if not u:
        raise HTTPException(404, "Unknown account.")
    r = await _db.p4_bonus.find_one_and_update({"group": group(u), "month": _month()},
                                               {"$set": {"units": 0}, "$push": {"grants": {"revoked_by": by,
                                                "at": datetime.now(timezone.utc).isoformat()}}})
    await log_event("hardship_revoked", u)
    return int((r or {}).get("units") or 0)


async def report() -> dict:
    """Backend report for the existing Business Control Centre (counts and estimated £ only)."""
    m = _month()
    start = datetime.now(timezone.utc).astimezone(UK).replace(day=1, hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc).isoformat()
    units = [d async for d in _db.usage.find({"bucket": f"p4-{m}", "feature": "units"}, {"_id": 0, "count": 1})]
    by_tier = {}
    agg = _db.llm_usage.aggregate([{"$match": {"ts": {"$gte": start}, "model_actual": {"$ne": "fake"}}},
                                   {"$group": {"_id": {"$ifNull": ["$tier", "system"]}, "gbp": {"$sum": "$cost_gbp"},
                                               "calls": {"$sum": 1}}}])
    async for r in agg:
        by_tier[r["_id"] or "system"] = {"estimated_gbp": round(r["gbp"], 2), "calls": r["calls"]}
    access = {}
    async for r in _db.llm_usage.aggregate([{"$match": {"ts": {"$gte": start}, "model_actual": {"$ne": "fake"}}},
                                            {"$group": {"_id": {"$ifNull": ["$access", "plan"]}, "gbp": {"$sum": "$cost_gbp"}}}]):
        access[str(r["_id"])] = round(r["gbp"], 2)  # plan / free / units / emergency / credits ...
    hardship = [d async for d in _db.p4_bonus.find({"month": m}, {"_id": 0, "group": 1, "units": 1})]
    ev = {}
    async for r in _db.p4_events.aggregate([{"$match": {"at": {"$gte": start}}}, {"$group": {"_id": "$kind", "n": {"$sum": 1}}}]):
        ev[r["_id"]] = r["n"]
    dup_blocks = await _db.s3_events.count_documents({"kind": "msg_dup_blocked", "at": {"$gte": datetime.fromisoformat(start)}})
    return {"month": m, "allowances_active": len(units), "units_used_total": sum(int(d.get("count") or 0) for d in units),
            "estimated_ai_cost_by_plan": by_tier, "estimated_ai_cost_by_access": access,
            "hardship_units_granted": sum(int(h.get("units") or 0) for h in hardship), "hardship_accounts": len(hardship),
            "events": ev, "duplicate_requests_blocked": dup_blocks,
            "duplicate_account_candidates": len(await duplicate_candidates()),
            "note": "Estimated from token counts × provider list prices; not Emergent billing."}
