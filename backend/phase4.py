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
        raise HTTPException(429, "You've reached this month's Free AI-cost safeguard, which protects the Free service from very heavy "
                                 "in-depth use, so Lex is paused until " + renews_label() + " even if you still have usage units left. "
                                 "Emergency guidance and helplines stay free.")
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
NON_CUSTOMER = ("test", "internal", "demo")


def _stem(email: str) -> str:
    return (email or "").lower().split("@")[0].split("+")[0].replace(".", "").replace("_", "").rstrip("0123456789")


def _name(u: dict) -> str:
    return " ".join((u.get("full_name") or u.get("name") or "").lower().split())


def _ts(u: dict):
    try:
        d = u.get("created_at")
        d = d if isinstance(d, datetime) else datetime.fromisoformat(str(d).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _signals(us: list) -> list:
    """Review signals for a set of accounts; booleans only, raw device/network values are never returned."""
    sig = []
    devs = [u.get("signup_device_id") for u in us]
    if all(devs) and len(set(devs)) == 1:
        sig.append("same sign-up device")
    ips = [u.get("signup_ip") for u in us]
    if all(ips) and len(set(ips)) == 1:
        sig.append("same sign-up network")
    ts = [t for t in map(_ts, us) if t]
    if len(ts) == len(us) and (max(ts) - min(ts)).total_seconds() <= 86400:
        sig.append("registered within 24 hours")
    stems = [_stem(u.get("email")) for u in us]
    if all(len(x) >= 3 for x in stems) and len(set(stems)) == 1:
        sig.append("similar email names")
    names = [_name(u) for u in us]
    if all(names) and len(set(names)) == 1:
        sig.append("same account name")
    return sig


_P = {"id": 1, "email": 1, "full_name": 1, "name": 1, "created_at": 1, "signup_ip": 1, "signup_device_id": 1,
      "allowance_group": 1, "email_verified": 1, "tier": 1, "account_class": 1, "preview_qa": 1}


def _internal(u: dict) -> bool:
    return u.get("account_class") in NON_CUSTOMER or bool(u.get("preview_qa"))


def _acct(u: dict) -> dict:
    return {"id": u["id"], "email": u.get("email"), "created_at": u.get("created_at"), "linked_group": u.get("allowance_group"),
            "tier": u.get("tier") or "free", "account_class": u.get("account_class"), "verified": bool(u.get("email_verified"))}


async def duplicate_candidates(limit_n: int = 200, internal: bool = False) -> list:
    """Free accounts sharing a sign-up device or sign-up network (within 3 days). Similar names/emails only add weight;
    they never create a candidate on their own, and no signal is treated as proof. `internal` returns only development,
    test and internal accounts (Advanced System Settings); the everyday list excludes them."""
    free = {"tier": {"$in": ["free", None]}}
    groups, seen = [], set()
    for key in ("signup_device_id", "signup_ip"):
        pipe = [{"$match": {**free, key: {"$nin": [None, ""]}}},
                {"$group": {"_id": f"${key}", "n": {"$sum": 1}, "ids": {"$push": "$id"}}},
                {"$match": {"n": {"$gte": 2, "$lte": 12}}}, {"$limit": limit_n * 2}]
        async for g in _db.users.aggregate(pipe):
            us = [u async for u in _db.users.find({"id": {"$in": g["ids"]}}, _P)]
            us = [u for u in us if _internal(u) == internal]
            if key == "signup_ip":  # a network is shared by many households; only accounts opened close together
                us.sort(key=lambda u: str(u.get("created_at")))
                clusters, cur = [], []
                for u in us:
                    if cur and _ts(u) and _ts(cur[-1]) and (_ts(u) - _ts(cur[-1])).total_seconds() > 3 * 86400:
                        clusters.append(cur); cur = []
                    cur.append(u)
                clusters.append(cur)
            else:
                clusters = [us]
            for c in clusters:
                k = frozenset(u["id"] for u in c)
                if len(c) < 2 or k in seen:
                    continue
                seen.add(k)
                sig = _signals(c)
                groups.append({"accounts": [_acct(u) for u in c], "signals": sig,
                               "strength": "review" if len(sig) >= 2 else "weak"})
    groups.sort(key=lambda g: (g["strength"] != "review", -len(g["signals"])))
    return groups[:limit_n]


async def search_accounts(q: str) -> list:
    import re
    q = (q or "").strip()
    if len(q) < 3:
        raise HTTPException(400, "Type at least 3 characters of an email address or name.")
    rx = {"$regex": re.escape(q), "$options": "i"}
    us = [u async for u in _db.users.find({"$or": [{"email": rx}, {"full_name": rx}, {"name": rx}]}, _P).limit(20)]
    return [{**_acct(u), "internal": _internal(u)} for u in us]


async def compare(user_ids: list) -> dict:
    us = [u async for u in _db.users.find({"id": {"$in": user_ids}}, _P)]
    if len(us) < 2:
        raise HTTPException(400, "Choose at least two existing accounts.")
    sig = _signals(us)
    return {"accounts": [_acct(u) for u in us], "signals": sig, "strong_signals": [x for x in sig if x in (
        "same sign-up device", "same sign-up network")],
            "note": "Similar names or email addresses alone never establish common ownership."}


async def link_audit(limit_n: int = 30) -> list:
    return [a async for a in _db.p4_link_audit.find({}, {"_id": 0}).sort("at", -1).limit(limit_n)]


NOTICE = ("Your account has been linked to another account we believe belongs to you, so they now share one monthly free "
          "allowance. Your conversations, documents and cases stay completely separate. If this is wrong, reply to "
          "support@aiadvocate.co.uk and we will unlink it.")


async def link(user_ids: list, by: str, reason: str = "", confirmed: bool = False) -> str:
    if not confirmed:
        raise HTTPException(400, "Confirm that you have reviewed the evidence and understand the consequences.")
    if len((reason or "").strip()) < 10:
        raise HTTPException(400, "Record the evidence for linking (at least 10 characters).")
    users = [u async for u in _db.users.find({"id": {"$in": user_ids}}, _P)]
    if len(users) < 2:
        raise HTTPException(400, "Choose at least two existing accounts.")
    paid = [u.get("email") for u in users if (u.get("tier") or "free") not in ("free", "trial_pro")]
    if paid:
        raise HTTPException(400, f"Only Free allowances can be linked; paid account(s): {', '.join(paid)}.")
    if len({u.get("allowance_group") for u in users if u.get("allowance_group")}) > 0:
        raise HTTPException(409, "One or more of these accounts is already linked. Unlink that group first, then link again.")
    gid = sorted(users, key=lambda u: u.get("created_at") or "")[0]["id"]
    now = datetime.now(timezone.utc).isoformat()
    for u in users:
        await _db.users.update_one({"id": u["id"]}, {"$set": {"allowance_group": gid, "allowance_linked_at": now,
                                                              "allowance_linked_by": by}})
    await log_event("accounts_linked", None, {"accounts": len(users), "group": gid, "by": by})
    await _db.p4_link_audit.insert_one({"action": "linked", "user_ids": [u["id"] for u in users],
                                        "emails": [u.get("email") for u in users], "group": gid, "reason": reason.strip()[:500],
                                        "signals": _signals(users), "by": by, "at": now})
    return gid


async def unlink(user_ids: list, by: str, reason: str = "") -> int:
    gids = [u["allowance_group"] async for u in _db.users.find({"id": {"$in": user_ids}, "allowance_group": {"$nin": [None, ""]}},
                                                               {"allowance_group": 1})]
    if not gids:
        raise HTTPException(400, "None of these accounts is linked.")
    users = [u async for u in _db.users.find({"allowance_group": {"$in": gids}}, {"id": 1, "email": 1})]  # whole group, never a stranded member
    user_ids = [u["id"] for u in users]
    await _db.p4_link_audit.insert_one({"action": "unlinked", "user_ids": user_ids, "emails": [u.get("email") for u in users],
                                        "reason": (reason or "").strip()[:500], "by": by,
                                        "at": datetime.now(timezone.utc).isoformat()})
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
