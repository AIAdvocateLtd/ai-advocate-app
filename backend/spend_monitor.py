"""Customer AI spend monitoring (notify-only for paid plans): metrics, alert classification, weekly digest.
Never restricts a customer — restrictions remain the separately approved stage3 switches."""
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)
UK = ZoneInfo("Europe/London")
_db = None

PRICE = {"plus": 19.99, "pro": 34.99, "yearly": 319.99 / 12, "trial_pro": 0.0}
ESCALATE_DAY_MULT = 3          # same-day spend at 3x the daily flag level is "unusually high" (told at once)
FIRST_WEEK_DAYS = 7            # new customers exploring: routine flags go to the weekly digest only
NON_CUSTOMER = ("test", "demo", "internal")
ABUSE_HOUR = {"burst_blocked": 3, "msg_dup_blocked": 6, "retry_blocked": 2}  # blocks within the last hour


def init(db):
    global _db
    _db = db


def _now():
    return datetime.now(timezone.utc)


def monthly_net(tier: str) -> float:
    """Subscription revenue per month after 20% VAT and Stripe's UK card fee (1.5% + 20p)."""
    p = PRICE.get(tier, 0.0)
    if not p:
        return 0.0
    charge = 319.99 if tier == "yearly" else p
    fee = (charge * 0.015 + 0.20) / (12 if tier == "yearly" else 1)
    return round(p / 1.2 - fee, 2)


def _period_start(user: dict) -> datetime:
    """Start of the current monthly allowance/billing month, anchored on the subscription start day."""
    now = _now()
    try:
        s = datetime.fromisoformat(str(user.get("subscription_started_at") or user.get("created_at")).replace("Z", "+00:00"))
    except Exception:
        return now - timedelta(days=30)
    s = s if s.tzinfo else s.replace(tzinfo=timezone.utc)
    y, m = now.year, now.month
    for _ in range(2):
        try:
            cand = s.replace(year=y, month=m)
        except ValueError:
            cand = s.replace(year=y, month=m, day=28)
        if cand <= now:
            return max(cand, s)
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    return s


async def _sum(match: dict) -> float:
    r = await _db.llm_usage.aggregate([{"$match": match}, {"$group": {"_id": None, "c": {"$sum": "$cost_gbp"}}}]).to_list(1)
    return round(r[0]["c"], 4) if r else 0.0


async def metrics(user: dict) -> dict:
    uid, now = user["id"], _now()
    midnight = now.astimezone(UK).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    since = lambda d: {"user_id": uid, "ts": {"$gte": d.isoformat()}}  # noqa: E731
    d30 = since(now - timedelta(days=30))
    by_model = await _db.llm_usage.aggregate([{"$match": d30}, {"$group": {"_id": "$model_actual", "calls": {"$sum": 1},
                                                                        "cost": {"$sum": "$cost_gbp"}}}]).to_list(30)
    by_feature = await _db.llm_usage.aggregate([{"$match": d30}, {"$group": {"_id": "$feature", "calls": {"$sum": 1},
                                                                          "cost": {"$sum": "$cost_gbp"}}}]).to_list(30)
    reqs = await _db.llm_usage.aggregate([{"$match": {**d30, "request_id": {"$ne": None}}},
                                          {"$group": {"_id": "$request_id", "ok": {"$max": {"$cond": [{"$eq": ["$status", "ok"]}, 1, 0]}}}},
                                          {"$group": {"_id": None, "n": {"$sum": 1}, "ok": {"$sum": "$ok"}}}]).to_list(1)
    tier = user.get("tier") or "free"
    cost30 = await _sum(d30)
    n_ok = reqs[0]["ok"] if reqs else 0
    created = str(user.get("created_at") or "")
    net = monthly_net(tier) if not user.get("comp_pro_until") or user.get("stripe_subscription_id") else 0.0
    return {"user_id": uid, "email": user.get("email"), "tier": tier, "account_class": user.get("account_class") or "unclassified",
            "today_gbp": await _sum(since(midnight)), "d7_gbp": await _sum(since(now - timedelta(days=7))), "d30_gbp": cost30,
            "period_gbp": await _sum(since(_period_start(user))), "requests_30d": reqs[0]["n"] if reqs else 0, "successful_30d": n_ok,
            "avg_per_request_gbp": round(cost30 / n_ok, 4) if n_ok else None,
            "by_model": sorted([{"model": x["_id"], "calls": x["calls"], "cost_gbp": round(x["cost"], 4)} for x in by_model],
                               key=lambda r: -r["cost_gbp"]),
            "by_feature": sorted([{"feature": x["_id"], "calls": x["calls"], "cost_gbp": round(x["cost"], 4)} for x in by_feature],
                                 key=lambda r: -r["cost_gbp"]),
            "monthly_revenue_net_gbp": net, "est_contribution_30d_gbp": round(net - cost30, 2),
            "first_week": bool(created) and created >= (now - timedelta(days=FIRST_WEEK_DAYS)).isoformat()}


async def abuse_signals(user_id: str) -> dict:
    hour = _now() - timedelta(hours=1)
    out = {}
    for kind, n in ABUSE_HOUR.items():
        c = await _db.s3_events.count_documents({"user_id": user_id, "kind": kind, "at": {"$gte": hour}})
        if c >= n:
            out[kind] = c
    return out


def classify(today: float, flag_at: float, abuse: dict) -> str:
    if abuse:
        return "suspected_abuse"
    if today >= flag_at * ESCALATE_DAY_MULT:
        return "unusually_high"
    return "intensive_usage"


CATEGORY_TEXT = {"intensive_usage": "Normal intensive usage", "unusually_high": "Unusually high expenditure",
                 "suspected_abuse": "Suspected automated misuse"}


def email_html(user: dict, category: str, m: dict, restricted: bool, extra: str = "") -> str:
    status = ("<strong>A restriction has been applied</strong> under the approved fair-use settings." if restricted else
              "<strong>Informational only — no restriction has been applied.</strong> The customer keeps full access.")
    return (f"<p><strong>{CATEGORY_TEXT[category]}</strong> — {user.get('email')} ({user.get('tier')}).</p><p>{status}</p>"
            f"<p>Estimated AI spend: today £{m['today_gbp']:.2f} · 7 days £{m['d7_gbp']:.2f} · 30 days £{m['d30_gbp']:.2f} · "
            f"this billing month £{m['period_gbp']:.2f}. Average per answered request: "
            f"{'£%.2f' % m['avg_per_request_gbp'] if m['avg_per_request_gbp'] is not None else '—'}. "
            f"Estimated 30-day contribution after VAT and card fees: £{m['est_contribution_30d_gbp']:.2f}.</p>"
            + (f"<p>{extra}</p>" if extra else "") +
            ("<p>This customer registered in the last 7 days; heavy exploring in the first week is expected.</p>" if m["first_week"] else "")
            + "<p>Figures are estimates at provider list prices, not your confirmed Universal Key billing.</p>")


async def weekly_digest(send) -> Optional[int]:
    """One consolidated weekly email listing every customer with routine (informational) spend flags in the last 7 days."""
    since = (_now() - timedelta(days=7)).astimezone(UK).date().isoformat()
    flags = await _db.s3_flags.find({"day": {"$gte": since}, "category": "intensive_usage"}, {"_id": 0}).to_list(500)
    uids = sorted({f["user_id"] for f in flags})
    rows = []
    for uid in uids:
        u = await _db.users.find_one({"id": uid}, {"_id": 0})
        if not u or (u.get("account_class") in NON_CUSTOMER):
            continue
        m = await metrics(u)
        days = sorted({f["day"] for f in flags if f["user_id"] == uid})
        rows.append(f"<tr><td>{u.get('email')} ({u.get('tier')}){' · first week' if m['first_week'] else ''}</td>"
                    f"<td>{len(days)}</td><td>£{m['d7_gbp']:.2f}</td><td>£{m['d30_gbp']:.2f}</td>"
                    f"<td>£{m['est_contribution_30d_gbp']:.2f}</td></tr>")
    if not rows:
        return 0
    await send("AI Advocate — weekly customer AI usage summary (informational)",
               "<p>Customers who passed the daily spend notification level in the last 7 days. "
               "<strong>Informational only — no restrictions were applied.</strong></p>"
               "<table border='1' cellpadding='4' style='border-collapse:collapse'><tr><th>Customer</th><th>Days flagged</th>"
               "<th>7 days</th><th>30 days</th><th>Est. 30-day contribution</th></tr>" + "".join(rows) + "</table>"
               "<p>Estimates at provider list prices. Unusually high spend or suspected misuse is emailed immediately instead.</p>")
    return len(rows)


async def resolve_spend_alerts() -> int:
    """Close open spend alerts once the flagged UK day has passed and today's spend is back under that day's level."""
    today = _now().astimezone(UK).date().isoformat()
    n = 0
    for a in await _db.admin_alerts.find({"acknowledged": False, "key": {"$regex": r"^spend:"}}, {"_id": 0}).to_list(200):
        _, uid, day = (a["key"].split(":") + ["", ""])[:3]
        if day and day < today:
            flag = await _db.s3_flags.find_one({"user_id": uid, "day": day}, {"_id": 0, "spent_gbp": 1, "flag_at": 1})
            m_today = await _sum({"user_id": uid, "ts": {"$gte": _now().astimezone(UK).replace(
                hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc).isoformat()}})
            if m_today < float((flag or {}).get("flag_at") or 3.0):
                await _db.admin_alerts.update_one({"key": a["key"]}, {"$set": {"acknowledged": True, "ack_by": "auto: spend back to normal",
                                                                             "ack_at": _now().isoformat(), "resolved_at": _now().isoformat()}})
                n += 1
    return n


async def overview() -> dict:
    """Advanced: routine monitoring of genuine customers' estimated AI spend (30 days) + test/internal kept separate."""
    since = (_now() - timedelta(days=30)).isoformat()
    per_user = await _db.llm_usage.aggregate([{"$match": {"ts": {"$gte": since}}},
                                              {"$group": {"_id": "$user_id", "c": {"$sum": "$cost_gbp"}}}]).to_list(5000)
    rows, other, background = [], 0.0, 0.0
    for r in per_user:
        if not r["_id"]:
            background += r["c"]
            continue
        u = await _db.users.find_one({"id": r["_id"]}, {"_id": 0})
        if not u or u.get("account_class") in NON_CUSTOMER:
            other += r["c"]
            continue
        if r["c"] >= 0.01:
            rows.append(await metrics(u))
    rows.sort(key=lambda m: -m["d30_gbp"])
    return {"customers": rows[:50], "customer_total_30d_gbp": round(sum(m["d30_gbp"] for m in rows), 2),
            "testing_internal_30d_gbp": round(other, 2), "background_30d_gbp": round(background, 2),
            "note": "Estimated at provider list prices. Confirmed Universal Key billing is shown only in your Emergent account "
                    "(Account Settings → Credit Usage); it is not available to the app."}
