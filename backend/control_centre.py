"""Business Control Centre: account classification, overview, expenses, reports, alerts and audit trail."""
import asyncio
import csv
import hashlib
import io
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, Optional
from zoneinfo import ZoneInfo

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, EmailStr, Field

LONDON = ZoneInfo("Europe/London")
CLASSES = ["customer", "test", "demo", "internal", "unverified"]
# Customers by class, plus not-yet-classified accounts with real Stripe billing (Stripe is the source of truth).
GENUINE = {"deleted": {"$ne": True}, "$or": [
    {"account_class": "customer"},
    {"account_class": {"$in": [None, "unverified"]}, "is_test": {"$ne": True}, "is_owner": {"$ne": True}, "is_admin": {"$ne": True},
     "stripe_customer_id": {"$regex": "^cus_(?!test_)"}, "email": {"$not": re.compile(r"@aiadvocate\.co\.uk$", re.I)}}]}
TIER_MONTHLY = {"plus": 19.99, "pro": 34.99, "yearly": 319.99 / 12}
EXPENSE_CATEGORIES = {
    "ai_api": "AI API and token costs", "emergent": "Emergent subscription and development credits",
    "hosting": "Website hosting", "database": "MongoDB and database storage", "domain": "Domain registration and renewal",
    "email": "Business email services", "software": "Software subscriptions", "marketing": "Marketing and advertising",
    "insurance": "Business insurance", "professional": "Legal and professional fees", "other": "Other business expenses",
}
FREQ_MONTHS = {"monthly": 1, "quarterly": 3, "annually": 12}

_RESERVED_RX = re.compile(r"(@example\.(com|org|net)$|\.(test|invalid|example|localhost|local)$|"
                          r"^(delivered|bounced|complained)(\+[^@]*)?@resend\.dev$)", re.I)
_TEST_RX = re.compile(r"^(firmpytest|giftclaim_|recipient_|firmtest|shottest|pytest|test_|s3test-)", re.I)
_DEV_DOMAINS = ("@advocate.app", "@test.com", "@test.app", "@advocate.dev", "@aiadvocate.dev", "@adv.dev", "@example-fake.com")


def is_live() -> bool:
    """Preview pods must never send scheduled reports or automatic alert emails (only explicit admin tests)."""
    return "preview.emergentagent.com" not in (os.environ.get("FRONTEND_URL") or "")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(d) -> Optional[str]:
    return d.isoformat() if isinstance(d, datetime) else d


def _real_stripe(u: dict) -> bool:
    cid, sid = u.get("stripe_customer_id") or "", u.get("stripe_subscription_id") or ""
    return bool(cid) and not cid.startswith("cus_test_") and (not sid or not sid.startswith("sub_test"))


def classify(u: dict, admin_emails: list) -> tuple:
    """(class, reason) from reliable evidence only; anything uncertain is 'unverified'."""
    e = (u.get("email") or "").strip().lower()
    if u.get("is_test"):
        return "test", "flagged as test account"
    if u.get("is_demo") or u.get("auth_provider") == "demo":
        return "demo", "demo login"
    if e in admin_emails or u.get("is_owner") or u.get("is_admin") or e.endswith("@aiadvocate.co.uk"):
        return "internal", "staff or administrator"
    if not _real_stripe(u):
        if _RESERVED_RX.search(e):
            return "test", "reserved test domain (cannot receive email)"
        if _TEST_RX.search(e) or (u.get("full_name") or "").startswith("TEST_"):
            return "test", "automated test fixture pattern"
        if e.endswith(_DEV_DOMAINS):
            return "test", "developer testing domain"
    if _real_stripe(u):
        return "customer", "real Stripe customer record"
    if u.get("email_verified") is True and u.get("auth_provider") in ("google", "apple") and u.get("created_at"):
        return "customer", "verified Google/Apple registration"
    if u.get("email_verified") is True and u.get("signup_ip"):
        return "customer", "verified email via the signup form"
    return "unverified", "not enough evidence"


async def classify_missing(db, admin_emails: list) -> int:
    """Startup: give every account without a class an evidence-based one (admin choices are never overwritten)."""
    n = 0
    async for u in db.users.find({"account_class": {"$exists": False}}, {"_id": 0}):
        cls, why = classify(u, admin_emails)
        await db.users.update_one({"id": u["id"], "account_class": {"$exists": False}}, {"$set": {
            "account_class": cls, "account_class_reason": why, "account_class_source": "auto", "account_class_at": _now().isoformat()}})
        n += 1
    return n


def class_for_new(email: str, admin_emails: list) -> tuple:
    """New registrations: customer unless clear internal or test evidence (automated tests use test domains)."""
    cls, why = classify({"email": email}, admin_emails)
    return ("customer", "normal registration") if cls == "unverified" else (cls, why)


def _uk(d: datetime) -> datetime:
    return d.astimezone(LONDON)


def _period(name: str) -> tuple:
    now = _uk(_now())
    if name == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif name == "7d":
        start = now - timedelta(days=7)
    elif name == "month":
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif name == "year":
        start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        start = now - timedelta(days=30)
    return start.astimezone(timezone.utc), _now()


def _add_months(d: datetime, n: int) -> datetime:
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    for day in (d.day, 30, 29, 28):
        try:
            return d.replace(year=y, month=m, day=day)
        except ValueError:
            continue


def expense_in_range(x: dict, start: datetime, end: datetime) -> float:
    """Amount (GBP) of one expense falling inside [start, end); recurring ones carry forward until ended."""
    try:
        first = datetime.fromisoformat(x["start_date"]).replace(tzinfo=timezone.utc)
    except Exception:
        return 0.0
    stop = datetime.fromisoformat(x["end_date"]).replace(tzinfo=timezone.utc) if x.get("end_date") else None
    step = FREQ_MONTHS.get(x.get("frequency"))
    total, d, i = 0.0, first, 0
    while d < end and i < 600:
        if d >= start and (stop is None or d <= stop):
            total += float(x.get("amount_gbp") or 0)
        if not step:
            break
        i += 1
        d = _add_months(first, step * i)
    return round(total, 2)


class ClassifyIn(BaseModel):
    user_ids: list[str] = Field(..., min_length=1, max_length=500)
    account_class: Literal["customer", "test", "demo", "internal", "unverified", "auto"]


class ExpenseIn(BaseModel):
    category: Literal[tuple(EXPENSE_CATEGORIES)]
    description: str = Field(..., min_length=1, max_length=200)
    amount_gbp: float = Field(..., ge=0, le=1_000_000)
    frequency: Literal["one_off", "monthly", "quarterly", "annually"]
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    kind: Literal["actual", "estimated"] = "actual"
    original_currency: Optional[str] = Field(None, max_length=3)
    original_amount: Optional[float] = Field(None, ge=0)


class ReportSettingsIn(BaseModel):
    daily_enabled: bool
    daily_hour: int = Field(..., ge=0, le=23)
    weekly_enabled: bool
    weekly_day: int = Field(..., ge=0, le=6)  # 0 = Monday
    weekly_hour: int = Field(..., ge=0, le=23)


class RecipientIn(BaseModel):
    email: EmailStr


class CodeIn(BaseModel):
    code: str = Field(..., min_length=6, max_length=6)


DEFAULT_REPORTS = {"recipient": "admin@aiadvocate.co.uk", "recipient_verified": True, "daily_enabled": True, "daily_hour": 8,
                   "weekly_enabled": True, "weekly_day": 0, "weekly_hour": 8}
WORKFLOWS = [
    ("Customer registration and onboarding", "automatic", "signup, verification email, onboarding screens"),
    ("Welcome emails", "automatic", "sent on signup"),
    ("Marketing consent management", "automatic", "unticked signup checkbox + Settings → Email preferences"),
    ("Automated unsubscribes", "automatic", "unsubscribe link + one-click header"),
    ("Manual admin unsubscribe", "automatic", "Marketing and Emails section"),
    ("Subscription activation and cancellation", "automatic", "Stripe webhooks update the account"),
    ("Payment receipts", "automatic", "Stripe sends receipts"),
    ("Failed payment handling", "automatic", "account marked past due; Stripe retries; alert raised here"),
    ("Subscription renewal notifications", "automatic", "Stripe renewal emails"),
    ("Customer usage allowances", "automatic", "enforced on the server for every request"),
    ("AI spending monitoring", "automatic", "hourly spend check + site spending brake"),
    ("Abuse and suspicious activity detection", "automatic", "abuse guards, network signup limits, injection detection"),
    ("Customer support classification and escalation", "partial", "suggestions inbox only; no ticket triage yet"),
    ("Customer-requested deadline reminders", "automatic", "daily scheduled job"),
    ("Trustpilot invitations respecting consent", "automatic", "consent + suppression checked on every send"),
    ("Legal change detection and escalation", "automatic", "06:00 daily check of 17 provisions; changes queued for review"),
    ("Database backups", "infrastructure", "Managed by Emergent; backups and 7-day point-in-time recovery confirmed by Emergent Support"),
    ("System health monitoring", "automatic", "hourly sweep raises alerts here"),
    ("Business performance reporting", "automatic", "daily and weekly email reports"),
]


def build(db, require_admin, *, admin_emails, stripe_mod, stripe_key, stage3, law_watch, send_email, cron_secret_ok):
    r = APIRouter()
    state = {"rev_cache": {}}

    async def audit(job: str, action: str, status: str = "ok", detail: str = "", actor: str = "system"):
        await db.automation_audit.insert_one({"id": str(uuid.uuid4()), "at": _now().isoformat(), "job": job,
                                              "action": action, "status": status, "detail": detail[:500], "actor": actor})

    async def report_settings() -> dict:
        doc = await db.admin_report_settings.find_one({"_id": "reports"}, {"_id": 0}) or {}
        return {**DEFAULT_REPORTS, **{k: v for k, v in doc.items() if k in DEFAULT_REPORTS or k == "pending_recipient"}}

    async def authorised(email: str) -> bool:
        e = email.lower()
        if e in admin_emails:
            return True
        return bool(await db.users.find_one({"email": e, "deleted": {"$ne": True},
                                             "$or": [{"is_owner": True}, {"is_admin": True}]}, {"_id": 1}))

    async def raise_alert(kind: str, severity: str, title: str, detail: str = "", key: Optional[str] = None, html: Optional[str] = None,
                          force_email: bool = False):
        """Deduplicated alert; urgent ones are emailed immediately (once per key) to the verified report recipient."""
        key = key or f"{kind}:{title}"
        res = await db.admin_alerts.update_one(
            {"key": key}, {"$setOnInsert": {"id": str(uuid.uuid4()), "key": key, "kind": kind, "severity": severity,
                                            "title": title[:200], "detail": detail[:800], "at": _now().isoformat(),
                                            "acknowledged": False}}, upsert=True)
        if res.upserted_id is None or severity != "urgent" or not (is_live() or force_email):
            return
        s = await report_settings()
        if s["recipient_verified"] and await authorised(s["recipient"]):
            try:
                await send_email(to=s["recipient"], subject=f"[AI Advocate urgent] {title}"[:140], kind="admin",
                                 body_html=(html or f"<p><strong>{title}</strong></p><p>{detail}</p>")
                                 + "<p>Open the Business Control Centre → Overview to review.</p>")
            except Exception:
                pass
        await audit("alerts", f"urgent alert: {title}", "sent")

    state["raise_alert"] = raise_alert

    # ---- revenue (Stripe balance transactions: actual money collected) ----
    def _stripe_sum(start: datetime, end: datetime) -> dict:
        out = {"collected": 0.0, "refunds": 0.0, "fees": 0.0, "disputes": 0.0, "currencies": set(), "count": 0}
        txs = stripe_mod.BalanceTransaction.list(created={"gte": int(start.timestamp()), "lt": int(end.timestamp())},
                                                 limit=100, api_key=stripe_key)
        for t in txs.auto_paging_iter():
            out["currencies"].add(t.currency)
            amt, fee = t.amount / 100, (t.fee or 0) / 100
            if t.type in ("charge", "payment"):
                out["collected"] += amt
                out["count"] += 1
            elif t.type in ("refund", "payment_refund"):
                out["refunds"] += -amt
            elif t.type == "adjustment":
                out["disputes"] += -amt
            out["fees"] += fee
        out["currencies"] = sorted(out["currencies"])
        return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in out.items()}

    async def revenue(start: datetime, end: datetime) -> dict:
        if not stripe_key:
            return {"available": False, "note": "Stripe is not configured."}
        ck = (int(start.timestamp()) // 600, int(end.timestamp()) // 600)
        hit = state["rev_cache"].get(ck)
        if hit and hit[0] > _now():
            return hit[1]
        try:
            data = await asyncio.to_thread(_stripe_sum, start, end)
            data.update(available=True, test_mode=stripe_key.startswith("sk_test"),
                        note="Actual Stripe balance transactions" + (" (Stripe TEST mode — not real money)" if stripe_key.startswith("sk_test") else "")
                        + ("" if data["currencies"] in ([], ["gbp"]) else f"; currencies: {', '.join(data['currencies'])} (shown unconverted)"))
        except Exception as e:
            data = {"available": False, "note": f"Stripe unavailable: {type(e).__name__}"}
        if len(state["rev_cache"]) > 100:
            state["rev_cache"].clear()
        state["rev_cache"][ck] = (_now() + timedelta(minutes=10), data)
        return data

    async def ai_cost(start: datetime, end: datetime) -> float:
        return await stage3._sum_cost({"ts": {"$gte": start.isoformat(), "$lt": end.isoformat()}})

    async def expenses_total(start: datetime, end: datetime) -> dict:
        rows = await db.business_expenses.find({"deleted": {"$ne": True}}, {"_id": 0}).to_list(2000)
        by_cat, actual, est = {}, 0.0, 0.0
        for x in rows:
            a = expense_in_range(x, start, end)
            if a:
                by_cat[x["category"]] = round(by_cat.get(x["category"], 0) + a, 2)
                if x.get("kind") == "estimated":
                    est += a
                else:
                    actual += a
        return {"actual": round(actual, 2), "estimated": round(est, 2), "by_category": by_cat, "entries": len(rows)}

    async def financials(start: datetime, end: datetime) -> dict:
        rev, exp, ai = await revenue(start, end), await expenses_total(start, end), await ai_cost(start, end)
        ai_manual = "ai_api" in exp["by_category"]
        ai_counted = 0.0 if ai_manual else ai  # recorded AI expenses replace the estimate: no double counting
        out = {"revenue": rev, "expenses": exp, "ai_cost_estimated": ai, "ai_cost_counted": round(ai_counted, 2),
               "ai_cost_source": "recorded expense" if ai_manual else "estimate from token usage"}
        if rev.get("available"):
            total_exp = exp["actual"] + exp["estimated"] + ai_counted + rev["fees"]
            profit = rev["collected"] - rev["refunds"] - rev["disputes"] - total_exp
            net_rev = rev["collected"] - rev["refunds"] - rev["disputes"]
            out.update(total_operating_expenses=round(total_exp, 2), estimated_profit=round(profit, 2),
                       net_collected=round(net_rev - rev["fees"], 2),
                       estimated_margin_pct=(round(profit / net_rev * 100, 1) if net_rev > 0 else None),
                       profit_status=("estimated — no business expenses recorded for this period" if not (exp["actual"] or exp["estimated"])
                                      else "estimated — includes estimated costs" if (exp["estimated"] or not ai_manual)
                                      else "estimated — reconcile against your accounts"))
        else:
            out.update(profit_status="not available — Stripe revenue could not be read")
        return out

    # ---- metrics ----
    async def metrics(start: datetime, end: datetime) -> dict:
        s, e = start.isoformat(), end.isoformat()
        live = {**GENUINE}
        regs = await db.users.count_documents({**live, "created_at": {"$gte": s, "$lt": e}})
        paying_q = {**live, "stripe_subscription_id": {"$exists": True, "$nin": [None, ""]}, "subscription_status": {"$in": ["active", "trialing"]}}
        paying = await db.users.find(paying_q, {"_id": 0, "tier": 1}).to_list(20000)
        new_subs = await db.users.count_documents({"$and": [paying_q, {"$or": [{"subscription_started_at": {"$gte": s}}, {"subscription_updated_at": {"$gte": s}, "created_at": {"$gte": s}}]}]})
        cancelled = await db.users.count_documents({"$and": [live, {"$or": [{"subscription_status": "canceled"}, {"cancel_at_period_end": True}]}],
                                                    "subscription_updated_at": {"$gte": s}})
        customers = await db.users.count_documents(live)
        has_sub = {"stripe_subscription_id": {"$exists": True, "$nin": [None, ""]}}
        past_due = await db.users.count_documents({**live, **has_sub, "subscription_status": {"$in": ["past_due", "unpaid", "incomplete"]}})
        pct = lambda n: round(n / customers * 100, 1) if customers else None
        others = {c: await db.users.count_documents({"account_class": c, "deleted": {"$ne": True}}) for c in ("test", "demo", "internal")}
        return {"customers": customers, "paying": len(paying), "new_registrations": regs, "new_subscriptions": new_subs,
                "cancellations": cancelled, "past_due": past_due,
                "complimentary": await db.users.count_documents({"deleted": {"$ne": True}, "account_class": {"$nin": ["test", "demo", "internal"]},
                                                                 "comp_pro_until": {"$gt": e}, "stripe_subscription_id": {"$in": [None, ""]}}),
                "excluded_accounts": others,
                "mrr": round(sum(TIER_MONTHLY.get(p.get("tier"), 0) for p in paying), 2),
                "active_conversion_pct": pct(len(paying)), "subscribed_rate_pct": pct(len(paying) + past_due),
                "unverified_accounts": await db.users.count_documents({"account_class": {"$in": ["unverified", None]}, "deleted": {"$ne": True}}),
                **(await _consent_counts(s))}

    async def _consent_counts(since: str) -> dict:
        ids = [u["id"] for u in await db.users.find(GENUINE, {"_id": 0, "id": 1}).to_list(50000)]
        f = {"user_id": {"$in": ids}, "at": {"$gte": since}}
        return {"marketing_optins": await db.email_consent_log.count_documents({**f, "action": "consent"}),
                "unsubscribes": await db.email_consent_log.count_documents({**f, "action": "withdraw"})}

    async def perf_summary(start) -> dict:
        """Lex speed and cost, aggregated only (no conversation content)."""
        excl = [u["id"] for u in await db.users.find({"account_class": {"$in": ["test", "demo", "internal"]}}, {"_id": 0, "id": 1}).to_list(50000)]
        docs = await db.conversations.find({"created_at": {"$gte": start.isoformat()}, "safety_checks.pipeline": {"$exists": True},
                                            "user_id": {"$nin": excl}},
                                           {"_id": 0, "safety_checks.pipeline": 1, "safety_checks.phase3": 1, "model_used": 1}
                                           ).to_list(5000)
        pl = [d["safety_checks"]["pipeline"] for d in docs]

        def pct(key, q):
            v = sorted(p[key] for p in pl if isinstance(p.get(key), (int, float)))
            return round(v[min(len(v) - 1, int(len(v) * q))] / 1000, 1) if v else None
        tot = [p["total_ms"] for p in pl if p.get("total_ms")]
        reqs = {r["_id"]: r["n"] async for r in db.lex_requests.aggregate([
            {"$match": {"started_at": {"$gte": start.isoformat()}, "user_id": {"$nin": excl}}},
            {"$group": {"_id": "$status", "n": {"$sum": 1}}}])}
        cost = [c async for c in db.llm_usage.aggregate([
            {"$match": {"ts": {"$gte": start.isoformat()}, "status": "ok", "user_id": {"$nin": excl}}},
            {"$group": {"_id": "$call_site", "n": {"$sum": 1}, "gbp": {"$sum": "$cost_gbp"}, "ms": {"$avg": "$latency_ms"}}}])]
        by = {c["_id"] or "other": c for c in cost}
        lex_gbp = sum(c["gbp"] or 0 for c in cost if str(c["_id"] or "").startswith(("lex", "deepthink", "immigration")))
        n = len(pl)

        def share(k):
            return round(k / n, 2) if n else None
        return {"answers": len(pl), "measured": len(tot),
                "total_s": {"median": pct("total_ms", .5), "p95": pct("total_ms", .95)},
                "first_visible_s": {"median": pct("first_visible_ms", .5)},
                "slow_share": round(sum(1 for t in tot if t > 40000) / len(tot), 2) if tot else None,
                "draft_s": pct("draft_ms", .5), "review_s": pct("critic_ms", .5), "edit_s": pct("revise_ms", .5),
                "research_s": pct("research_ms", .5),
                "reviewed_share": share(sum(1 for p in pl if p.get("critic_ms") is not None)),
                "rewrite_share": share(sum(1 for p in pl if p.get("revised"))),
                "patched_share": share(sum(1 for p in pl if p.get("patch_edits"))),
                "deep_model_share": share(sum(1 for d in docs if "opus" in str(d.get("model_used")))),
                "requests": reqs, "ai_cost_gbp": round(sum(c["gbp"] or 0 for c in cost), 2),
                "cost_per_answer_gbp": round(lex_gbp / n, 3) if n else None,
                "everyday_share": share(sum(1 for p in pl if (p.get("everyday") or {}).get("complex"))),
                "provider_latency_s": {k: round((v["ms"] or 0) / 1000, 1) for k, v in by.items()
                                       if k in ("lex_stream", "lex-critic", "lex-revise", "lex-patch")}}

    async def law_summary() -> dict:
        ov = await law_watch.overview(db)
        pending = await db.law_update_proposals.find({"status": "awaiting_review"}, {"_id": 0, "detected_at": 1}).to_list(500)
        week_ago = (_now() - timedelta(days=7)).isoformat()
        overdue = sum(1 for p in pending if str(p.get("detected_at") or "") < week_ago)
        last_ok = ov.get("last_successful_check")
        return {"enabled": ov["monitoring_on"], "emergency_stop": ov["emergency_stop"], "provisions": ov["records"],
                "last_successful_check": last_ok, "last_failures": ov.get("last_failures", 0),
                "awaiting_review": len(pending), "overdue_reviews": overdue, "outstanding_amendments": ov.get("pending_amendments", 0),
                "system_error": bool(ov.get("last_run") and ov["last_run"].get("result") == "error"),
                "source_incident": ({k: (ov["incident"] or {}).get(k) for k in ("open", "opened_at", "reason", "site_wide", "attempts",
                                                                                "next_at", "closed_at")} | {"provisions": len((ov["incident"] or {}).get("keys") or [])})
                if ov.get("incident") else None,
                "scope_note": f"{ov['records']} selected UK provisions — not comprehensive UK legal coverage."}

    async def ai_summary() -> dict:
        b = await stage3.brake_status()
        s3 = await stage3.settings()
        today, month = _period("today"), _period("month")
        return {"today_gbp": await ai_cost(*today), "month_gbp": await ai_cost(*month), "daily_alert_gbp": b.get("alert_at_gbp"),
                "brake_limit_gbp": b["brake_at_gbp"], "brake_paused": b["paused"], "brake_reason": b["reason"],
                "protections_on": all(s3[k] for k in ("spend_guard_enabled", "site_brake_enabled", "abuse_guards_enabled")),
                "actual_provider_costs": "Not available automatically — check your Universal Key balance and Tavily bill.",
                "open_spend_alerts": await db.admin_alerts.count_documents({"kind": "spending", "acknowledged": False})}

    async def backup_status() -> dict:
        keys = [os.environ.get(k) for k in ("ATLAS_PUBLIC_KEY", "ATLAS_PRIVATE_KEY", "ATLAS_PROJECT_ID", "ATLAS_CLUSTER_NAME")]
        if not all(keys):
            return {"connected": False, "status": "confirmed_by_provider",
                    "facts": [["Production backups", "Confirmed by Emergent Support (in writing)"],
                              ["Point-in-time recovery", "Confirmed: 7 days"],
                              ["Snapshots", "6-hourly and daily (7 days), weekly (4 weeks), monthly (12 months), yearly (1 year)"],
                              ["Additional restoration test", "Deferred by director (not performed)"],
                              ["Exact recovery point", "Not independently verified"]],
                    "note": "Emergent manages the production database; this app cannot read live backup status itself. Vault files and "
                            "case documents are stored inside the database, so they are covered by the same backups."}
        pub, priv, proj, cluster = keys
        base = f"https://cloud.mongodb.com/api/atlas/v2/groups/{proj}/clusters/{cluster}/backup"
        hdr = {"Accept": "application/vnd.atlas.2023-01-01+json"}
        try:
            async with httpx.AsyncClient(timeout=15, auth=httpx.DigestAuth(pub, priv)) as c:
                snaps = (await c.get(f"{base}/snapshots", headers=hdr, params={"itemsPerPage": 5})).json()
                sched = (await c.get(f"{base}/schedule", headers=hdr)).json()
            done = [x for x in snaps.get("results", []) if x.get("status") == "completed"]
            last = max((x.get("createdAt") for x in done), default=None)
            overdue = not last or datetime.fromisoformat(last.replace("Z", "+00:00")) < _now() - timedelta(hours=26)
            return {"connected": True, "status": "overdue" if overdue else "ok", "last_backup": last,
                    "next_backup": sched.get("nextSnapshot"), "retention": sched.get("policies"),
                    "encrypted": "Atlas encrypts snapshots at rest"}
        except Exception as e:
            return {"connected": True, "status": "error", "note": f"Atlas API error: {type(e).__name__}"}

    ROUTINE_ALERT_KEYS = re.compile(r"^(?:payfail:|lawchange:)")  # automated; kept in history only
    LAW_FAIL_KEYS = r"^(?:lawfail:|lawretry:|lawcrash:|sweep:[^:]+:Last law monitoring run had failures)"
    LAW_LATE_KEYS = r"^sweep:[^:]+:Today's law monitoring run has not completed"

    async def resolve_alerts(pattern: str, why: str) -> None:
        """Open alerts for an incident that has recovered are closed automatically; they stay in the alert history."""
        at = _now().isoformat()
        res = await db.admin_alerts.update_many({"acknowledged": False, "key": {"$regex": pattern}},
                                                {"$set": {"acknowledged": True, "ack_by": "auto: " + why, "ack_at": at, "resolved_at": at}})
        if res.modified_count:
            await audit("alerts", f"auto-resolved {res.modified_count} alert(s): {why}")

    async def attention() -> list:
        items = []

        def add(sev, area, title, detail="", **extra):
            items.append({"severity": sev, "area": area, "title": title, "detail": detail, **extra})
        ai = await ai_summary()
        if ai["brake_paused"]:
            add("urgent", "AI spending", "Site spending brake is active", f"Today £{ai['today_gbp']:.2f}")
        elif ai["daily_alert_gbp"] and ai["today_gbp"] > ai["daily_alert_gbp"]:
            add("warning", "AI spending", "AI spending above the daily alert level", f"£{ai['today_gbp']:.2f} today")
        law = await law_summary()  # routine detected changes are handled automatically; only failures are shown
        law_bad = bool(law["last_failures"] or law["system_error"])
        if law_bad:  # the law tracker has already emailed the owner about this run: shown once, not re-sent by the sweep
            add("urgent", "Legal compliance", "Last law monitoring run had failures", f"{law['last_failures']} failed check(s)", no_sweep=True)
        else:
            await resolve_alerts(LAW_FAIL_KEYS, "law monitoring recovered")
        uk = _uk(_now())
        if law["enabled"] and (uk.hour >= 7) and (not law["last_successful_check"] or law["last_successful_check"][:10] < uk.date().isoformat()):
            add("urgent", "Legal compliance", "Today's law monitoring run has not completed")
        elif law["last_successful_check"]:
            await resolve_alerts(LAW_LATE_KEYS, "today's law monitoring run completed")
        # Payment retries, blocked requests and account classification run automatically: not shown here.
        failed = await db.automation_audit.count_documents({"status": "failed", "at": {"$gte": (_now() - timedelta(hours=48)).isoformat()}})
        if failed:
            add("urgent", "Automation", f"{failed} automation job failure(s) in the last 48 hours")
        bk = await backup_status()
        if bk["status"] in ("overdue", "error"):
            add("urgent", "Backups", "Database backup overdue or unreadable", bk.get("note", ""))
        for a in await db.admin_alerts.find({"acknowledged": False, "key": {"$not": ROUTINE_ALERT_KEYS}}, {"_id": 0}).sort("at", -1).to_list(50):
            if law_bad and re.match(LAW_FAIL_KEYS, a.get("key") or ""):
                continue  # same incident as the law item above: one entry, not three
            items.append({"severity": a["severity"], "area": a["kind"], "title": a["title"], "detail": a.get("detail", ""),
                          "alert_id": a["id"], "at": a["at"]})
        order = {"urgent": 0, "warning": 1, "info": 2}
        return sorted(items, key=lambda x: order.get(x["severity"], 3))

    # ---- report ----
    async def build_report(kind: str) -> dict:
        end = _now()
        start = end - (timedelta(days=7) if kind == "weekly" else timedelta(days=1))
        m, fin, law, ai, att = await metrics(start, end), await financials(start, end), await law_summary(), await ai_summary(), await attention()
        rev = fin["revenue"]
        money = (lambda v: f"£{v:,.2f}" if isinstance(v, (int, float)) else "—")
        rows = [
            ("New genuine registrations", m["new_registrations"]), ("New paid subscribers", m["new_subscriptions"]),
            ("Cancellations", m["cancellations"]), ("Active paid subscribers", m["paying"]),
            ("Monthly recurring revenue (from active plans)", money(m["mrr"])),
            ("Revenue collected (Stripe)", money(rev.get("collected")) if rev.get("available") else rev.get("note")),
            ("Refunds", money(rev.get("refunds"))), ("Payment fees", money(rev.get("fees"))),
            ("Failed payments (past due)", m["past_due"]), ("Estimated AI spending", money(fin["ai_cost_estimated"])),
            ("Recorded business expenses", money(fin["expenses"]["actual"] + fin["expenses"]["estimated"])),
            ("Estimated operating profit", money(fin.get("estimated_profit")) + f" ({fin['profit_status']})"),
            ("Marketing opt-ins / unsubscribes", f"{m['marketing_optins']} / {m['unsubscribes']}"),
            ("Law monitoring", ("On" if law["enabled"] else "OFF") + f", last success {(law['last_successful_check'] or 'none')[:16]}"),
            ("Legal changes awaiting professional review", law["awaiting_review"]),
            ("AI protections", "on" if ai["protections_on"] else "CHECK"),
        ]
        attn = [a for a in att if a["severity"] in ("urgent", "warning")]
        html = (f"<h2 style='color:#b8860b'>AI Advocate {kind} business report</h2>"
                f"<p style='color:#666'>{_uk(start):%d %b %Y %H:%M} – {_uk(end):%d %b %Y %H:%M} (UK time). Test and internal accounts excluded.</p>"
                "<table style='border-collapse:collapse;width:100%'>" + "".join(
                    f"<tr><td style='padding:6px;border-bottom:1px solid #eee'>{k}</td><td style='padding:6px;border-bottom:1px solid #eee;text-align:right'><strong>{v}</strong></td></tr>"
                    for k, v in rows) + "</table>"
                + "<h3>Needs your attention</h3>" + ("<ul>" + "".join(f"<li><strong>{a['area']}</strong>: {a['title']}</li>" for a in attn) + "</ul>"
                                                     if attn else "<p>Nothing needs your attention.</p>")
                + "<p style='color:#666;font-size:12px'>Profit is an estimate. AI costs are estimated from token usage. "
                  "No customer case details are included in this report.</p>")
        return {"kind": kind, "metrics": m, "rows": [[k, str(v)] for k, v in rows], "attention": attn, "html": html,
                "period_start": start.isoformat(), "period_end": end.isoformat()}

    async def send_report(kind: str, dedupe: Optional[str], actor: str = "scheduler", test: bool = False) -> dict:
        s = await report_settings()
        if not (s["recipient_verified"] and await authorised(s["recipient"])):
            await raise_alert("automation", "warning", "Business report not sent: recipient is not verified")
            return {"ok": False, "reason": "recipient not verified"}
        if dedupe and await db.admin_reports.find_one({"dedupe": dedupe, "status": "sent"}, {"_id": 1}):
            return {"ok": True, "duplicate": True}
        rep = await build_report(kind)
        subject = f"{'[TEST] ' if test else ''}AI Advocate {kind} business report — {_uk(_now()):%d %b %Y}"
        ok = False
        for attempt in range(3):
            try:
                ok = await send_email(to=s["recipient"], subject=subject, body_html=rep["html"], kind="admin")
                if ok:
                    break
            except Exception:
                ok = False
            await asyncio.sleep(2 * (attempt + 1))
        doc = {"id": str(uuid.uuid4()), "kind": kind, "test": test, "dedupe": dedupe, "status": "sent" if ok else "failed",
               "sent_to": s["recipient"], "at": _now().isoformat(), "rows": rep["rows"], "attention": rep["attention"],
               "period_start": rep["period_start"], "period_end": rep["period_end"], "actor": actor}
        await db.admin_reports.insert_one(dict(doc))
        await audit("reports", f"{kind} report {'test ' if test else ''}send", "ok" if ok else "failed", s["recipient"], actor)
        if not ok:
            await raise_alert("automation", "urgent", f"{kind.title()} business report failed to send", key=f"report-fail:{dedupe or doc['id']}")
        doc.pop("_id", None)
        return {"ok": ok, "report": doc}

    async def _spend_digest(week: str):
        """One weekly email consolidating routine customer spend flags (informational, no restrictions)."""
        import spend_monitor
        owner = getattr(stage3, "_email_owner", None)
        if spend_monitor._db is None or owner is None:
            return
        if ((await db.app_settings.find_one({"_id": "spend_digest"})) or {}).get("week") == week:
            return
        await db.app_settings.update_one({"_id": "spend_digest"}, {"$set": {"week": week}}, upsert=True)
        n = await spend_monitor.weekly_digest(owner)
        await audit("spend_digest", f"weekly customer AI usage summary: {n} customer(s)")

    async def _spend_resolve():
        import spend_monitor
        if spend_monitor._db is not None and (n := await spend_monitor.resolve_spend_alerts()):
            await audit("alerts", f"auto-resolved {n} spend alert(s): spend back to normal")

    _DRAFTS = Path(__file__).parent / "legal_drafts"

    @r.get("/admin/control/legal-drafts")
    async def legal_drafts(name: Optional[str] = None, _: dict = Depends(require_admin)):
        """Draft contractual documents for the director's review only (never shown to customers)."""
        files = sorted(p.name for p in _DRAFTS.glob("*.md"))
        if name is None:
            return {"files": files, "status": "draft — not published"}
        if name not in files:
            raise HTTPException(404, "Unknown document")
        return {"name": name, "text": (_DRAFTS / name).read_text(encoding="utf-8")}

    @r.get("/admin/control/usage-preferences")
    async def usage_preferences(_: dict = Depends(require_admin)):
        """Aggregated stored onboarding answers for genuine customer accounts. Counts only; no per-customer data."""
        counts = {k: 0 for k in ("personal", "business", "both", "skip")}
        async for g in db.users.aggregate([{"$match": GENUINE}, {"$group": {"_id": "$usage_preference", "n": {"$sum": 1}}}]):
            if g["_id"] in counts:
                counts[g["_id"]] += g["n"]
        total = await db.users.count_documents(GENUINE)
        respondents = counts["personal"] + counts["business"] + counts["both"]
        pct = lambda n: round(100 * n / respondents, 1) if respondents else 0.0  # noqa: E731
        biz = counts["business"] + counts["both"]
        return {"total_customers": total, "counts": counts, "not_answered": total - respondents - counts["skip"],
                "respondents": respondents, "business_or_both": biz, "business_or_both_pct": pct(biz),
                "pct": {k: pct(counts[k]) for k in ("personal", "business", "both")},
                "denominator": "customers who chose Personal, Business or Both (Skip and unanswered excluded)",
                "at": _now().isoformat()}

    @r.get("/admin/control/customer-spend")
    async def customer_spend(_: dict = Depends(require_admin)):
        import spend_monitor
        return await spend_monitor.overview()

    async def hourly():
        """Hourly: reports when due (catches up after a missed hour), health sweep alerts."""
        uk = _uk(_now())
        try:  # law monitoring: temporary failures from the 06:00 run are re-checked later the same morning
            async def _notify(subject, html):
                for ae in admin_emails:
                    await send_email(to=ae, kind="firm", subject=subject, body_html=html)
            lw = await law_watch.retry_failed(db, notify=_notify)
            if lw.get("final") and lw.get("still_failed"):
                await raise_alert("legal_compliance", "warning", "Law monitoring checks still failing after automatic retries",
                                  f"{lw['still_failed']} provision(s)", key=f"lawretry:{lw['day']}")
            if lw.get("attempt"):
                await audit("law-watch-retry", f"attempt {lw['attempt']}: {lw['recovered']} recovered, {lw['still_failed']} still failing")
            rc = await law_watch.recovery_check(db, notify=_notify)  # open outage: re-checked every few hours, not just tomorrow
            if rc.get("attempt"):
                await audit("law-watch-recovery", f"attempt {rc['attempt']}: {rc.get('recovered', 0)} verified again, {rc['still_failed']} still failing")
        except Exception as e:
            await audit("law-watch-retry", "same-morning law monitoring retry", "failed", type(e).__name__)
        s = await report_settings()
        if not is_live():
            return
        try:
            if s["daily_enabled"] and uk.hour >= s["daily_hour"]:
                await send_report("daily", f"daily:{uk.date().isoformat()}")
            if s["weekly_enabled"] and uk.weekday() == s["weekly_day"] and uk.hour >= s["weekly_hour"]:
                await send_report("weekly", f"weekly:{uk.isocalendar()[0]}-W{uk.isocalendar()[1]:02d}")
                await _spend_digest(f"{uk.isocalendar()[0]}-W{uk.isocalendar()[1]:02d}")
            await _spend_resolve()
            for a in await attention():
                if a["severity"] == "urgent" and "alert_id" not in a and not a.get("no_sweep"):
                    await raise_alert(a["area"].lower().replace(" ", "_"), "urgent", a["title"], a["detail"],
                                      key=f"sweep:{uk.date().isoformat()}:{a['title']}")
            await audit("hourly-sweep", "reports and health sweep")
        except Exception as e:
            await audit("hourly-sweep", "reports and health sweep", "failed", type(e).__name__)
            await raise_alert("automation", "urgent", "Hourly automation sweep failed", type(e).__name__, key=f"sweep-fail:{uk:%Y-%m-%d-%H}")

    state["hourly"] = hourly

    # ---- routes ----
    @r.get("/admin/control/overview")
    async def overview(period: Literal["today", "7d", "30d", "month", "year"] = "30d", _: dict = Depends(require_admin)):
        start, end = _period(period)
        return {"period": period, "start": start.isoformat(), "metrics": await metrics(start, end),
                "financials": await financials(start, end), "law": await law_summary(), "ai": await ai_summary(),
                "lex_performance": await perf_summary(start),
                "attention": await attention(), "backups": await backup_status()}

    @r.get("/admin/control/attention")
    async def attention_route(_: dict = Depends(require_admin)):
        return {"items": await attention()}

    @r.post("/admin/control/alerts/{alert_id}/ack")
    async def ack(alert_id: str, admin: dict = Depends(require_admin)):
        res = await db.admin_alerts.update_one({"id": alert_id}, {"$set": {"acknowledged": True, "ack_by": admin.get("email"), "ack_at": _now().isoformat()}})
        if not res.matched_count:
            raise HTTPException(404, "Alert not found")
        await audit("alerts", "acknowledged", detail=alert_id, actor=admin.get("email"))
        return {"ok": True}

    @r.post("/admin/control/alerts/test")
    async def test_alert(admin: dict = Depends(require_admin)):
        key = f"test:{uuid.uuid4()}"
        await raise_alert("test", "urgent", "TEST — urgent alert delivery check",
                          "Controlled administrator-only test. No customer received this.", key=key, force_email=True)
        s = await report_settings()
        await audit("alerts", "test urgent alert", detail=s["recipient"], actor=admin.get("email"))
        return {"ok": True, "sent_to": s["recipient"], "key": key}

    @r.get("/admin/control/audit")
    async def audit_list(q: str = "", _: dict = Depends(require_admin)):
        f = {"$or": [{k: {"$regex": re.escape(q), "$options": "i"}} for k in ("job", "action", "detail", "actor", "status")]} if q else {}
        return {"items": await db.automation_audit.find(f, {"_id": 0}).sort("at", -1).to_list(200)}

    @r.get("/admin/control/automation")
    async def automation(_: dict = Depends(require_admin)):
        last = {}
        for name in ("deadline-reminders", "review-requests", "law-watch", "admin-hourly"):
            row = await db.cron_runs.find({"_id": {"$regex": f"^{name}:"}}, {"_id": 0, "at": 1}).sort("at", -1).to_list(1)
            last[name] = row[0]["at"] if row else None
        return {"workflows": [{"name": n, "status": s, "how": h} for n, s, h in WORKFLOWS], "last_runs": last,
                "backups": await backup_status()}

    # account classification
    @r.post("/admin/control/classify/run")
    async def classify_run(apply: bool = False, admin: dict = Depends(require_admin)):
        counts, changes = {c: 0 for c in CLASSES}, 0
        async for u in db.users.find({"deleted": {"$ne": True}}, {"_id": 0}):
            if u.get("account_class_source") == "admin":
                counts[u["account_class"]] += 1
                continue
            cls, why = classify(u, admin_emails)
            if cls == "unverified" and u.get("account_class") == "customer" and u.get("account_class_reason") == "normal registration":
                cls, why = "customer", "normal registration"  # signups stay customers; only real evidence can override
            counts[cls] += 1
            if apply and (u.get("account_class") != cls or u.get("account_class_reason") != why):
                changes += 1
                await db.users.update_one({"id": u["id"]}, {"$set": {"account_class": cls, "account_class_reason": why,
                                                                     "account_class_source": "auto", "account_class_at": _now().isoformat()}})
        if apply:
            await audit("classification", f"automatic classification applied ({changes} changed)", detail=str(counts), actor=admin.get("email"))
        stored = {c: 0 for c in CLASSES}
        for row in await db.users.aggregate([{"$match": {"deleted": {"$ne": True}}}, {"$group": {"_id": "$account_class", "n": {"$sum": 1}}}]).to_list(10):
            stored[row["_id"] if row["_id"] in stored else "unverified"] += row["n"]
        return {"applied": apply, "counts": counts, "stored": stored, "changed": changes}

    @r.get("/admin/control/accounts")
    async def accounts(account_class: str = "unverified", q: str = "", page: int = 1, _: dict = Depends(require_admin)):
        f = {"deleted": {"$ne": True}, "account_class": {"$in": ["unverified", None]} if account_class == "unverified" else account_class}
        if q:
            f["$or"] = [{"email": {"$regex": re.escape(q), "$options": "i"}}, {"full_name": {"$regex": re.escape(q), "$options": "i"}}]
        page = max(1, page)
        rows = await db.users.find(f, {"_id": 0, "id": 1, "email": 1, "full_name": 1, "tier": 1, "subscription_status": 1, "created_at": 1,
                                       "auth_provider": 1, "account_class": 1, "account_class_reason": 1, "account_class_source": 1}
                                   ).sort("created_at", -1).skip((page - 1) * 50).limit(50).to_list(50)
        return {"items": rows, "total": await db.users.count_documents(f), "page": page}

    @r.post("/admin/control/accounts/classify")
    async def classify_manual(data: ClassifyIn, admin: dict = Depends(require_admin)):
        if data.account_class == "auto":  # hand the account back to evidence-based classification
            n = 0
            async for u in db.users.find({"id": {"$in": data.user_ids}}, {"_id": 0}):
                cls, why = classify(u, admin_emails)
                await db.users.update_one({"id": u["id"]}, {"$set": {"account_class": cls, "account_class_reason": why,
                                                                     "account_class_source": "auto", "account_class_at": _now().isoformat()}})
                n += 1
            await audit("classification", f"{n} account(s) reset to automatic", actor=admin.get("email"))
            return {"ok": True, "updated": n}
        res = await db.users.update_many({"id": {"$in": data.user_ids}}, {"$set": {
            "account_class": data.account_class, "account_class_reason": f"set by {admin.get('email')}",
            "account_class_source": "admin", "account_class_at": _now().isoformat()}})
        await audit("classification", f"{res.modified_count} account(s) set to {data.account_class}", actor=admin.get("email"))
        return {"ok": True, "updated": res.modified_count}

    # expenses
    @r.get("/admin/control/expenses")
    async def expenses(_: dict = Depends(require_admin)):
        rows = await db.business_expenses.find({"deleted": {"$ne": True}}, {"_id": 0}).sort("start_date", -1).to_list(2000)
        return {"items": rows, "categories": EXPENSE_CATEGORIES}

    @r.post("/admin/control/expenses")
    async def add_expense(data: ExpenseIn, admin: dict = Depends(require_admin)):
        doc = {**data.model_dump(), "id": str(uuid.uuid4()), "created_at": _now().isoformat(), "created_by": admin.get("email")}
        await db.business_expenses.insert_one(dict(doc))
        await audit("expenses", f"added {data.category} £{data.amount_gbp:.2f} {data.frequency}", actor=admin.get("email"))
        return doc

    @r.put("/admin/control/expenses/{eid}")
    async def edit_expense(eid: str, data: ExpenseIn, admin: dict = Depends(require_admin)):
        res = await db.business_expenses.update_one({"id": eid, "deleted": {"$ne": True}},
                                                    {"$set": {**data.model_dump(), "updated_at": _now().isoformat()}})
        if not res.matched_count:
            raise HTTPException(404, "Expense not found")
        await audit("expenses", f"edited {eid}", actor=admin.get("email"))
        return {"ok": True}

    @r.delete("/admin/control/expenses/{eid}")
    async def del_expense(eid: str, admin: dict = Depends(require_admin)):
        res = await db.business_expenses.update_one({"id": eid}, {"$set": {"deleted": True, "deleted_at": _now().isoformat()}})
        if not res.matched_count:
            raise HTTPException(404, "Expense not found")
        await audit("expenses", f"removed {eid}", actor=admin.get("email"))
        return {"ok": True}

    @r.get("/admin/control/expenses.csv")
    async def expenses_csv(_: dict = Depends(require_admin)):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["date", "category", "description", "amount_gbp", "frequency", "end_date", "actual_or_estimated", "original_currency", "original_amount"])
        async for x in db.business_expenses.find({"deleted": {"$ne": True}}, {"_id": 0}).sort("start_date", 1):
            w.writerow([x["start_date"], EXPENSE_CATEGORIES.get(x["category"], x["category"]), x["description"], f"{x['amount_gbp']:.2f}",
                        x["frequency"], x.get("end_date") or "", x.get("kind", "actual"), x.get("original_currency") or "GBP", x.get("original_amount") or ""])
        return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="aiadvocate-expenses.csv"'})

    @r.get("/admin/control/financials")
    async def fin_route(year: int = 0, _: dict = Depends(require_admin)):
        y = year or _uk(_now()).year
        months = []
        for m in range(1, 13):
            start = datetime(y, m, 1, tzinfo=LONDON).astimezone(timezone.utc)
            if start > _now():
                break
            end = min(_add_months(start, 1), _now())
            f = await financials(start, end)
            months.append({"month": f"{y}-{m:02d}", "collected": f["revenue"].get("collected"), "refunds": f["revenue"].get("refunds"),
                           "fees": f["revenue"].get("fees"), "expenses": round(f["expenses"]["actual"] + f["expenses"]["estimated"], 2),
                           "ai_cost": f["ai_cost_counted"], "profit": f.get("estimated_profit")})
        return {"year": y, "months": months, "note": "All profit figures are estimates before tax."}

    # reports
    @r.get("/admin/control/reports")
    async def reports(_: dict = Depends(require_admin)):
        s = await report_settings()
        s.pop("pending_recipient", None)
        hist = await db.admin_reports.find({}, {"_id": 0}).sort("at", -1).to_list(30)
        return {"settings": s, "history": hist}

    @r.put("/admin/control/reports/settings")
    async def set_reports(data: ReportSettingsIn, admin: dict = Depends(require_admin)):
        await db.admin_report_settings.update_one({"_id": "reports"}, {"$set": data.model_dump()}, upsert=True)
        await audit("reports", "schedule changed", detail=str(data.model_dump()), actor=admin.get("email"))
        return await reports(admin)

    @r.post("/admin/control/reports/recipient")
    async def set_recipient(data: RecipientIn, admin: dict = Depends(require_admin)):
        email = data.email.lower()
        if not await authorised(email):
            raise HTTPException(403, "Reports can only go to an authorised administrator address.")
        code = f"{secrets.randbelow(10 ** 6):06d}"
        await db.admin_report_settings.update_one({"_id": "reports"}, {"$set": {"pending_recipient": {
            "email": email, "code_hash": hashlib.sha256(code.encode()).hexdigest(), "attempts": 0,
            "expires": (_now() + timedelta(minutes=30)).isoformat()}}}, upsert=True)
        await send_email(to=email, subject="Confirm AI Advocate business report address", kind="admin",
                         body_html=f"<p>Your confirmation code is <strong style='font-size:20px'>{code}</strong>.</p><p>It expires in 30 minutes.</p>")
        await audit("reports", "recipient verification code sent", detail=email, actor=admin.get("email"))
        return {"ok": True, "sent_to": email}

    @r.post("/admin/control/reports/recipient/verify")
    async def verify_recipient(data: CodeIn, admin: dict = Depends(require_admin)):
        doc = await db.admin_report_settings.find_one({"_id": "reports"}) or {}
        p = doc.get("pending_recipient")
        if not p or p["expires"] < _now().isoformat() or p.get("attempts", 0) >= 5:
            raise HTTPException(400, "No valid pending code. Request a new one.")
        if not secrets.compare_digest(hashlib.sha256(data.code.encode()).hexdigest(), p["code_hash"]):
            await db.admin_report_settings.update_one({"_id": "reports"}, {"$inc": {"pending_recipient.attempts": 1}})
            raise HTTPException(400, "That code is not correct.")
        await db.admin_report_settings.update_one({"_id": "reports"}, {"$set": {"recipient": p["email"], "recipient_verified": True},
                                                                       "$unset": {"pending_recipient": ""}})
        await audit("reports", "recipient changed", detail=p["email"], actor=admin.get("email"))
        return {"ok": True, "recipient": p["email"]}

    @r.post("/admin/control/reports/test")
    async def test_report(kind: Literal["daily", "weekly"] = "daily", admin: dict = Depends(require_admin)):
        return await send_report(kind, None, actor=admin.get("email"), test=True)

    @r.post("/cron/admin-hourly")
    async def cron_hourly(request_auth: bool = Depends(cron_secret_ok)):
        # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
        asyncio.create_task(hourly())
        return {"ok": True, "queued": True}

    return r, state
