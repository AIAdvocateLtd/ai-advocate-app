"""Director subscription controls: downgrade to Free, UK statutory cooling-off refunds, audit + duplicate protection.

Consumer Contracts Regulations 2013: a subscription is treated as a SERVICE, so a consumer who cancels within 14 days of
the contract is refunded in full, less (only if they expressly asked for immediate start and were told) a proportionate
amount for the time already supplied (reg. 36(4)). Goodwill refunds are separate and always need the director's tick.
"""
import os
import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Literal, Optional

import stripe
from fastapi import APIRouter, Depends, HTTPException

import subscription_info
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

logger = logging.getLogger(__name__)
COOLING_OFF_DAYS = 14
# Director decision (Dec 2026): custom admin downgrade and automated refund workflows are DEFERRED. The code is kept for
# future use but is switched off; customers manage plans in the Stripe Customer Portal and refunds use the existing controls.
ADMIN_DOWNGRADE_ENABLED = False
AUTO_REFUNDS_ENABLED = False
IMMEDIATE_START_TEXT_V1 = ("I want my AI Advocate plan to start now. I understand I can cancel within 14 days of subscribing "
                           "and get a refund, less a proportionate amount for the days I have already used.")


def _now():
    return datetime.now(timezone.utc)


def _ts(v):
    return datetime.fromtimestamp(v, tz=timezone.utc) if v else None


DMCC_START = datetime(2027, 1, 1, tzinfo=timezone.utc)  # DMCC Act 2024 Pt 4 Ch 2 (SI 2026/1365) + SI 2026/1275: contracts from this date


CANCEL_REASONS = {  # id -> (label shown to the customer, Stripe cancellation_details.feedback)
    "too_expensive": ("Subscription is too expensive", "too_expensive"),
    "answers": ("Lex's answers did not meet my expectations", "low_quality"),
    "difficult": ("Application is difficult to use", "too_complex"),
    "technical": ("Technical or performance problems", "low_quality"),
    "privacy": ("Privacy restrictions or interruptions", "other"),
    "features": ("Features did not meet my requirements", "missing_features"),
    "not_needed": ("No longer require legal assistance", "unused"),
    "other": ("Other", "other"),
}
STRIPE_FEEDBACK_TO_REASON = {"too_expensive": "too_expensive", "low_quality": "answers", "too_complex": "difficult",
                             "missing_features": "features", "unused": "not_needed"}
OVERDUE_STATUSES = ("past_due", "unpaid", "incomplete")
WEBHOOK_EVENTS_NEEDED = ("checkout.session.completed", "customer.subscription.updated", "customer.subscription.deleted",
                         "invoice.payment_failed", "invoice.paid")


def regime(start) -> str:
    """'dmcc' for contracts entered on/after 1 Jan 2027 (DMCC Act 2024 Part 4 Ch 2); 'ccr' (CCR 2013) for earlier ones."""
    return "dmcc" if start and start >= DMCC_START else "ccr"


REMINDER_WINDOWS = {"year_early": (28, 21), "year_final": (7, 3), "month": (7, 3)}  # days before renewal (stated pre-contract)


def build(db, require_admin, get_user, send_update, alert, plan_labels, price_to_tier, plan_price, cron_ok=None):
    r = APIRouter()

    async def audit(actor: str, user: dict, action: str, detail: dict, status: str = "done"):
        await db.subscription_audit.insert_one({"id": str(uuid.uuid4()), "at": _now().isoformat(), "actor": actor,
                                                "user_id": user.get("id"), "email": user.get("email"), "action": action,
                                                "status": status, "detail": detail})

    def _paid_charge(customer_id: str) -> Optional[dict]:
        for c in stripe.Charge.list(customer=customer_id, limit=10).to_dict().get("data", []):
            if c.get("paid") and c.get("status") == "succeeded" and not c.get("refunded") and not c.get("disputed"):
                return c
        return None

    async def cooling_off(u: dict, sub: dict) -> dict:
        """Facts the director (or the automation) needs to apply the statutory 14-day right correctly."""
        start = _ts(sub.get("start_date") or sub.get("created"))
        item = (sub.get("items") or {}).get("data", [{}])[0]
        p_start = _ts(sub.get("current_period_start") or item.get("current_period_start"))
        p_end = _ts(sub.get("current_period_end") or item.get("current_period_end"))
        out = {"in_window": False, "refer": None, "statutory_refund_gbp": 0.0, "unused_refund_gbp": 0.0, "paid_gbp": 0.0,
               "period_end": p_end.isoformat() if p_end else None, "subscribed_at": start.isoformat() if start else None}
        charge = _paid_charge(sub["customer"])
        if charge:
            paid = (charge["amount"] - (charge.get("amount_refunded") or 0)) / 100
            out.update(paid_gbp=round(paid, 2), charge_id=charge["id"])
            if p_start and p_end and p_end > p_start:
                frac_left = max(0.0, min(1.0, (p_end - _now()) / (p_end - p_start)))
                out["unused_refund_gbp"] = round(paid * frac_left, 2)
        out["regime"] = regime(start)
        interval = (item.get("price") or {}).get("recurring", {}).get("interval") or (item.get("plan") or {}).get("interval")
        renewal = bool(start and p_start and p_start > start + timedelta(days=1))
        if renewal and out["regime"] == "dmcc" and interval == "year" and _now() <= p_start + timedelta(days=COOLING_OFF_DAYS):
            # DMCC renewal cooling-off (12-month renewals): proportionate refund for the renewal period's unused share.
            out.update(in_window=True, renewal_cooling_off=True, window_ends=(p_start + timedelta(days=COOLING_OFF_DAYS)).isoformat(),
                       refer=None if charge else "No settled renewal payment was found to refund.")
            used = max(0.0, min(1.0, (_now() - p_start) / (p_end - p_start))) if p_end else 0.0
            out["deduction_gbp"] = round(out["paid_gbp"] * used, 2)
            out["statutory_refund_gbp"] = round(max(0.0, out["paid_gbp"] - out["deduction_gbp"]), 2)
            out["calculation"] = (f"Renewal £{out['paid_gbp']:.2f} − £{out['deduction_gbp']:.2f} for {used * 100:.1f}% of the new year used "
                                  f"= £{out['statutory_refund_gbp']:.2f}")
            return out
        if not start or _now() > start + timedelta(days=COOLING_OFF_DAYS) or renewal:
            return out
        out["in_window"] = True
        out["window_ends"] = (start + timedelta(days=COOLING_OFF_DAYS)).isoformat()
        prior = [s for s in stripe.Subscription.list(customer=sub["customer"], status="all", limit=10).to_dict().get("data", [])
                 if s["id"] != sub["id"]]
        consent = await db.consumer_consents.find_one({"user_id": u["id"], "kind": "immediate_start",
                                                       "at": {"$lte": (start + timedelta(days=1)).isoformat()}}, {"_id": 0}, sort=[("at", -1)])
        out["express_request"] = bool(consent and (start - timedelta(days=1)).isoformat() <= consent["at"] <= (start + timedelta(days=1)).isoformat())
        if out["express_request"] and out["regime"] == "dmcc" and consent.get("version") != subscription_info.KEY_INFO_VERSION:
            out["express_request"] = False  # DMCC: no deduction unless the full required information was shown with the request
            out["no_deduction_reason"] = "The required pre-contract information was not shown with the start-now request."
        if not charge:
            out["refer"] = "No settled payment was found to refund."
        elif prior:
            out["refer"] = "The customer has had an earlier subscription; check whether this is a new contract."
        elif charge.get("amount_refunded"):
            out["refer"] = "Part of this payment has already been refunded."
        elif out["paid_gbp"] > plan_price.get("yearly", 0) + 0.01:
            out["refer"] = "The payment is larger than any plan price."
        days_used = max(0.0, (_now() - start).total_seconds() / 86400)
        period_days = max(1.0, ((p_end - p_start).total_seconds() / 86400) if p_start and p_end else 30.0)
        deduction = out["paid_gbp"] * min(1.0, days_used / period_days) if out["express_request"] else 0.0
        out["statutory_refund_gbp"] = round(max(0.0, out["paid_gbp"] - deduction), 2)
        out["deduction_gbp"] = round(deduction, 2)
        out["calculation"] = (f"£{out['paid_gbp']:.2f} paid − £{deduction:.2f} for {days_used:.1f} of {period_days:.0f} days used "
                              f"(start-now request recorded) = £{out['statutory_refund_gbp']:.2f}" if out["express_request"] else
                              f"Full refund of £{out['paid_gbp']:.2f}: " + (out.get("no_deduction_reason") or "no start-now request was recorded, so no deduction applies."))
        return out

    async def _load(user_id: str):
        u = await db.users.find_one({"id": user_id}, {"_id": 0})
        if not u or not u.get("stripe_subscription_id"):
            raise HTTPException(404, "Subscriber not found")
        try:
            sub = stripe.Subscription.retrieve(u["stripe_subscription_id"]).to_dict()
        except stripe.error.StripeError as e:
            raise HTTPException(400, f"Stripe error: {e.user_message or str(e)}")
        return u, sub

    @r.get("/admin/subscribers/{user_id}/downgrade-preview")
    async def downgrade_preview(user_id: str, _: dict = Depends(require_admin)):
        if not ADMIN_DOWNGRADE_ENABLED:
            raise HTTPException(403, "Admin downgrade to Free is deferred; customers change plans in Manage subscription")
        u, sub = await _load(user_id)
        if sub.get("status") in ("canceled", "incomplete_expired"):
            raise HTTPException(409, "This subscription has already ended")
        open_inv = [{"id": i["id"], "amount_gbp": round(i["amount_remaining"] / 100, 2), "status": i["status"],
                     "due": _ts(i.get("due_date") or i.get("created")).isoformat()}
                    for i in stripe.Invoice.list(subscription=sub["id"], status="open", limit=10).to_dict().get("data", [])]
        co = await cooling_off(u, sub)
        comp = u.get("comp_pro_until") and str(u["comp_pro_until"]) > _now().isoformat()
        return {"email": u["email"], "plan": price_to_tier.get(sub["items"]["data"][0]["price"]["id"]) or u.get("tier"),
                "status": sub["status"], "cancel_at_period_end": bool(sub.get("cancel_at_period_end")),
                "open_invoices": open_inv, "cooling_off": co, "complimentary_until": u.get("comp_pro_until") if comp else None,
                "request_id": str(uuid.uuid4())}

    class DowngradeIn(BaseModel):
        mode: Literal["immediate", "period_end"]
        request_id: str
        invoice_action: Literal["void", "keep"] = "keep"
        discretionary_refund: bool = False
        statutory_refund: bool = False

    @r.post("/admin/subscribers/{user_id}/downgrade-free")
    async def downgrade_free(user_id: str, data: DowngradeIn, admin: dict = Depends(require_admin)):
        if not ADMIN_DOWNGRADE_ENABLED:
            raise HTTPException(403, "Admin downgrade to Free is deferred; customers change plans in Manage subscription")
        lock = f"downgrade:{data.request_id}"
        try:
            await db.admin_action_locks.insert_one({"_id": lock, "at": _now().isoformat()})
        except DuplicateKeyError:
            raise HTTPException(409, "This downgrade has already been submitted")
        try:
            return await _downgrade(user_id, data, admin)
        except Exception:
            # Nothing irreversible happened in Stripe (cancellation is the last risky step), so the director may retry.
            await db.admin_action_locks.delete_one({"_id": lock, "done": {"$ne": True}})
            raise

    async def _downgrade(user_id: str, data, admin: dict):
        lock = f"downgrade:{data.request_id}"
        u, sub = await _load(user_id)
        if sub.get("status") in ("canceled", "incomplete_expired"):
            raise HTTPException(409, "This subscription has already ended")
        if data.discretionary_refund and data.statutory_refund:
            raise HTTPException(400, "Choose either the statutory refund or a goodwill refund, not both")
        sid, plan = sub["id"], price_to_tier.get(sub["items"]["data"][0]["price"]["id"]) or u.get("tier")
        label = plan_labels.get(plan, "paid plan").split(" (")[0]
        detail = {"mode": data.mode, "from_plan": plan, "request_id": data.request_id}
        try:
            await db.users.update_one({"id": user_id}, {"$set": {"admin_cancel_at": _now().isoformat()}})
            if data.mode == "period_end":
                stripe.Subscription.modify(sid, cancel_at_period_end=True)
                end = _ts(sub.get("current_period_end") or sub["items"]["data"][0].get("current_period_end"))
                end_label = end.strftime("%d %B %Y") if end else "the end of your billing period"
                await db.users.update_one({"id": user_id}, {"$set": {"cancel_at_period_end": True, "downgrade_to_free_at": end.isoformat() if end else None,
                                                                     "subscription_updated_at": _now().isoformat()}})
                mail = (f"Your plan will change to Free on {end_label}",
                        f"As requested, your AI Advocate {label} will end on <strong>{end_label}</strong> and your account will then "
                        "move to the Free plan. You keep all paid features until then and you won't be charged again. Your cases, "
                        "letters and files are kept.")
            else:
                co = await cooling_off(u, sub) if (data.discretionary_refund or data.statutory_refund) else {}
                if data.statutory_refund and not co.get("in_window"):
                    raise HTTPException(400, "The 14-day cancellation period has ended; use a goodwill refund instead")
                await db.users.update_one({"id": user_id}, {"$set": {"suppress_cancel_email": True}})
                voided = []
                if data.invoice_action == "void":
                    for inv in stripe.Invoice.list(subscription=sid, status="open", limit=10).to_dict().get("data", []):
                        stripe.Invoice.void_invoice(inv["id"])
                        voided.append(inv["id"])
                stripe.Subscription.cancel(sid, invoice_now=False, prorate=False)  # no new invoice, no extra charge
                await db.admin_action_locks.update_one({"_id": lock}, {"$set": {"done": True}})  # cancelled: never repeat
                amount = co.get("statutory_refund_gbp") if data.statutory_refund else co.get("unused_refund_gbp") if data.discretionary_refund else 0
                refunded, refund_failed = 0.0, None
                if amount and co.get("charge_id"):
                    try:
                        ref = stripe.Refund.create(charge=co["charge_id"], amount=int(round(amount * 100)),
                                                   metadata={"kind": "statutory" if data.statutory_refund else "goodwill", "request_id": data.request_id},
                                                   idempotency_key=f"refund-{data.request_id}").to_dict()
                        refunded = (ref.get("amount") or 0) / 100
                    except stripe.error.StripeError as e:  # plan change stands; the refund waits for the director
                        refund_failed = e.user_message or str(e)
                        await db.statutory_cases.update_one({"subscription_id": sid}, {"$setOnInsert": {
                            "id": str(uuid.uuid4()), "subscription_id": sid, "user_id": u["id"], "email": u["email"], "at": _now().isoformat(),
                            "facts": {**co, "statutory_refund_gbp": amount}, "status": "pending",
                            "reason": f"Refund failed during the downgrade ({refund_failed}); retry it here."}}, upsert=True)
                        await alert("billing", "warning", "A downgrade refund failed and needs retrying", f"{u['email']} · £{amount:.2f}",
                                    key=f"refundfail:{data.request_id}")
                detail["refund_failed"] = refund_failed
                now = _now().isoformat()
                await db.users.update_one({"id": user_id}, {"$set": {"subscription_status": "canceled", "tier": "free", "subscription_ended_at": now,
                                                                     "cancel_at_period_end": False, "subscription_updated_at": now}})
                detail.update(voided_invoices=voided, refund_gbp=refunded, refund_kind="statutory" if data.statutory_refund else "goodwill" if refunded else None)
                body = (f"As requested, your AI Advocate {label} has ended today and your account is now on the Free plan. "
                        "You won't be charged again. Your cases, letters and files are kept.")
                if refunded:
                    body += f" We've refunded <strong>£{refunded:.2f}</strong> to your card; it usually appears within 5–10 working days."
                if voided:
                    body += " Your unpaid invoice has been cancelled, so nothing more is owed."
                elif data.invoice_action == "keep" and await _open_count(sid):
                    body += " An earlier unpaid invoice remains due."
                mail = ("Your plan has changed to Free", body)
        except HTTPException:
            await db.users.update_one({"id": user_id}, {"$unset": {"suppress_cancel_email": ""}})
            raise
        except stripe.error.StripeError as e:
            await db.users.update_one({"id": user_id}, {"$unset": {"suppress_cancel_email": ""}})
            await audit(admin["email"], u, "downgrade_free", {**detail, "error": e.user_message or str(e)}, "failed")
            raise HTTPException(400, f"Stripe error: {e.user_message or str(e)}")
        await audit(admin["email"], u, "downgrade_free", detail)
        try:
            await send_update(u["email"], u.get("full_name") or "", mail[0], mail[1])
        except Exception as e:
            logger.warning(f"downgrade email failed for {user_id}: {e}")
        return {"ok": True, **detail}

    async def _open_count(sid):
        return len(stripe.Invoice.list(subscription=sid, status="open", limit=3).to_dict().get("data", []))

    # ---- statutory cooling-off refunds (customer-initiated cancellations) ----
    async def on_customer_cancel(customer_id: str, sub: dict, ended: bool):
        """Called from the Stripe webhook when a customer (not the director) cancels. Straightforward 14-day cases are
        refunded automatically; anything uncertain is referred to the director. Never runs twice for one subscription."""
        u = await db.users.find_one({"stripe_customer_id": customer_id}, {"_id": 0})
        if u and (sub.get("cancellation_details") or {}).get("reason") != "payment_failed":  # involuntary endings are not feedback
            await record_feedback(u, sub, *_portal_feedback(sub), source="stripe_portal")
        if not u or (u.get("account_class") in ("test", "demo", "internal")):
            return
        if not ended and sub.get("status") in OVERDUE_STATUSES:
            await _end_overdue_now(u, sub["id"])  # nothing paid for this period: end it so the declined payment is not retried
            return
        if not ended:
            await end_notice(u, sub)
        if await db.statutory_cases.find_one({"subscription_id": sub["id"]}):
            return
        try:
            co = await cooling_off(u, sub)
        except stripe.error.StripeError as e:
            logger.warning(f"cooling-off check failed: {e}")
            return
        if not co["in_window"] or co["statutory_refund_gbp"] <= 0:
            return
        case = {"id": str(uuid.uuid4()), "subscription_id": sub["id"], "user_id": u["id"], "email": u["email"], "at": _now().isoformat(),
                "facts": co, "status": "pending"}
        auto = AUTO_REFUNDS_ENABLED and ended and not co["refer"]
        if ended and not co["refer"] and not AUTO_REFUNDS_ENABLED:
            case["reason"] = "Cancelled within 14 days: a statutory refund is due. Issue it with the existing Refund control (or Stripe Dashboard), then mark it done here."
        if not ended:
            case["reason"] = "Cancelled within 14 days but kept access to the end of the period; confirm whether they are exercising the 14-day right."
        elif co["refer"]:
            case["reason"] = co["refer"]
        try:
            await db.statutory_cases.insert_one(case)
        except DuplicateKeyError:
            return
        if auto:
            await _issue(case, "automation")
        else:
            await alert("billing", "warning", "Possible 14-day cancellation refund needs your decision",
                        f"{u['email']} · statutory refund up to £{co['statutory_refund_gbp']:.2f} · Customer Support → Cancellation refunds",
                        key=f"statutory:{sub['id']}")

    async def _issue(case: dict, actor: str) -> float:
        co = case["facts"]
        ref = stripe.Refund.create(charge=co["charge_id"], amount=int(round(co["statutory_refund_gbp"] * 100)),
                                   metadata={"kind": "statutory", "case_id": case["id"]}, idempotency_key=f"statutory-{case['id']}").to_dict()
        amt = (ref.get("amount") or 0) / 100
        await db.statutory_cases.update_one({"id": case["id"]}, {"$set": {"status": "refunded", "refund_gbp": amt, "resolved_at": _now().isoformat(), "by": actor}})
        u = await db.users.find_one({"id": case["user_id"]}, {"_id": 0}) or {"email": case["email"]}
        await audit(actor, u, "statutory_refund", {"case_id": case["id"], "refund_gbp": amt, "deduction_gbp": co.get("deduction_gbp")})
        body = (f"You cancelled within your 14-day cancellation period, so we've refunded <strong>£{amt:.2f}</strong> to your card. "
                "It usually appears within 5–10 working days.")
        if co.get("deduction_gbp"):
            body += f" This is your payment less £{co['deduction_gbp']:.2f} for the days you used after asking for your plan to start straight away."
        await _notice({**u, "email": case["email"]}, case["subscription_id"], "refund_confirmation", "1", "Your cancellation refund", body)
        return amt

    @r.get("/admin/statutory-cases")
    async def list_cases(_: dict = Depends(require_admin)):
        items = await db.statutory_cases.find({}, {"_id": 0}).sort("at", -1).to_list(100)
        for c in items:
            if c.get("refund_due_by"):
                c["days_remaining"] = round((datetime.fromisoformat(c["refund_due_by"]) - _now()).total_seconds() / 86400, 1)
            ch = (c.get("facts") or {}).get("charge_id")
            if c.get("status") in ("pending", "processing") and ch:
                try:  # shows a refund already made in Stripe, so it is never paid twice
                    c["stripe_refunded_gbp"] = round((stripe.Charge.retrieve(ch).to_dict().get("amount_refunded") or 0) / 100, 2)
                except stripe.error.StripeError:
                    pass
        return {"items": items}

    class ChannelCancelIn(BaseModel):
        email: str
        received_at: str
        channel: Literal["email", "phone", "letter", "other"] = "email"
        note: str = ""

    @r.post("/admin/statutory-cases/record-cancellation")
    async def record_channel_cancel(data: ChannelCancelIn, admin: dict = Depends(require_admin)):
        """A clear 14-day cancellation received outside the app (e.g. by email) takes effect from the date it was received."""
        u = await db.users.find_one({"email": data.email.strip().lower()}, {"_id": 0})
        if not u or not u.get("stripe_subscription_id"):
            raise HTTPException(404, "No subscription found for that email address")
        try:
            received = datetime.fromisoformat(data.received_at).replace(tzinfo=timezone.utc) if "T" not in data.received_at \
                else datetime.fromisoformat(data.received_at)
        except ValueError:
            raise HTTPException(400, "Use the date the cancellation was received (YYYY-MM-DD)")
        if received > _now() + timedelta(minutes=5):
            raise HTTPException(400, "The received date cannot be in the future")
        try:
            sub = stripe.Subscription.retrieve(u["stripe_subscription_id"]).to_dict()
            res = await cooling_off_cancel(u, sub, data.channel, received, actor=admin["email"])
        except stripe.error.StripeError as e:
            raise HTTPException(400, f"Stripe error: {e.user_message or str(e)}")
        await db.statutory_cases.update_one({"id": res["case_id"]}, {"$set": {"channel_note": data.note[:500], "recorded_by": admin["email"]}})
        return {"ok": True, **res}

    class CaseDecision(BaseModel):
        decision: Literal["refund", "decline"]
        note: str = ""

    @r.post("/admin/statutory-cases/{case_id}")
    async def decide(case_id: str, data: CaseDecision, admin: dict = Depends(require_admin)):
        case = await db.statutory_cases.find_one_and_update({"id": case_id, "status": "pending"}, {"$set": {"status": "processing"}}, projection={"_id": 0})
        if not case:
            raise HTTPException(409, "This case has already been decided")
        if data.decision == "decline" and len(data.note.strip()) < 10:
            await db.statutory_cases.update_one({"id": case_id}, {"$set": {"status": case["status"] if case["status"] != "processing" else "pending"}})
            raise HTTPException(400, "Give the reason no statutory refund is due (at least 10 characters)")
        if data.decision == "decline":
            await db.statutory_cases.update_one({"id": case_id}, {"$set": {"status": "declined", "note": data.note[:500], "by": admin["email"],
                                                                         "resolved_at": _now().isoformat()}})
            await audit(admin["email"], {"id": case["user_id"], "email": case["email"]}, "statutory_refund_declined", {"case_id": case_id, "note": data.note[:500]})
            return {"ok": True, "status": "declined"}
        if not AUTO_REFUNDS_ENABLED:  # the refund itself is made with the existing, proven refund controls
            await db.statutory_cases.update_one({"id": case_id}, {"$set": {"status": "refunded_manually", "by": admin["email"], "note": data.note[:500],
                                                                         "resolved_at": _now().isoformat()}})
            await audit(admin["email"], {"id": case["user_id"], "email": case["email"]}, "statutory_refund_recorded", {"case_id": case_id})
            return {"ok": True, "status": "refunded_manually"}
        try:
            return {"ok": True, "status": "refunded", "refund_gbp": await _issue(case, admin["email"])}
        except stripe.error.StripeError as e:
            await db.statutory_cases.update_one({"id": case_id}, {"$set": {"status": "pending"}})
            raise HTTPException(400, f"Stripe error: {e.user_message or str(e)}")

    @r.get("/admin/subscription-audit")
    async def audit_list(user_id: Optional[str] = None, _: dict = Depends(require_admin)):
        q = {"user_id": user_id} if user_id else {}
        return {"items": await db.subscription_audit.find(q, {"_id": 0}).sort("at", -1).to_list(200)}

    class ConsentIn(BaseModel):
        plan: str
        text_version: Literal["v1", "v2"] = "v1"
        lang: str = "en-GB"

    def _key_info(plan: str, lang: str) -> dict:
        if plan not in plan_price:
            raise HTTPException(400, "Unknown plan")
        return subscription_info.key_info(plan, lang, plan_price[plan], plan_labels.get(plan, plan).split(" (")[0])

    @r.get("/subscription/key-info")
    async def key_info(plan: str, lang: str = "en-GB"):
        return _key_info(plan, lang)

    @r.post("/subscription/immediate-start-consent")
    async def record_consent(data: ConsentIn, user: dict = Depends(get_user)):
        """Express request for immediate start + acknowledgement (CCR 2013 regs 36–37), recorded before checkout."""
        doc = {"id": str(uuid.uuid4()), "user_id": user["id"], "kind": "immediate_start", "plan": data.plan[:20],
               "text": IMMEDIATE_START_TEXT_V1, "version": data.text_version, "at": _now().isoformat()}
        if data.text_version == subscription_info.KEY_INFO_VERSION:
            ki = _key_info(data.plan, data.lang)
            doc.update(text=ki["start"], lang=ki["lang"], info_shown=ki["lines"], terms_url=ki["terms_url"])
        await db.consumer_consents.insert_one(doc)
        return {"ok": True}

    async def _lex_reports():
        """Every thumbs-down report, tagged by who sent it: confirmed test/developer/internal accounts are 'development'."""
        reports = await db.feedback.find({"rating": "down"}, {"_id": 0}).sort("created_at", -1).to_list(5000)
        users = {u["id"]: u for u in await db.users.find(
            {"id": {"$in": list({x.get("user_id") for x in reports})}},
            {"_id": 0, "id": 1, "email": 1, "account_class": 1, "is_test": 1, "deleted": 1}).to_list(1000)}
        for x in reports:
            u = users.get(x.get("user_id"))
            x["email"] = (u or {}).get("email", "")
            x["reporter"] = ("development" if u and (u.get("account_class") in ("test", "demo", "internal") or u.get("is_test"))
                             else "account_deleted" if not u or u.get("deleted") else "customer")
        return reports

    @r.get("/admin/control/support")
    async def support_overview(scope: Literal["everyday", "development"] = "everyday", _: dict = Depends(require_admin)):
        """Reported Lex problems (thumbs-down with optional comment), open suggestions and refund decisions. The everyday
        view hides confirmed test, developer and internal feedback; it stays in Advanced System Settings (scope=development)."""
        allr = await _lex_reports()
        reports = [x for x in allr if (x["reporter"] == "development") == (scope == "development")]
        return {"lex_reports": reports[:100], "open_lex_reports": sum(1 for x in reports if not x.get("resolved_at")),
                "open_suggestions": await db.feature_requests.count_documents({"resolved_at": {"$in": [None, "", False]}}),
                "pending_refund_decisions": await db.statutory_cases.count_documents({"status": "pending"})}

    @r.post("/admin/control/support/reports/{fid}/resolve")
    async def resolve_report(fid: str, admin: dict = Depends(require_admin)):
        res = await db.feedback.update_one({"id": fid, "resolved_at": None}, {"$set": {"resolved_at": _now().isoformat(), "resolved_by": admin["email"]}})
        if not res.matched_count:
            raise HTTPException(409, "Already resolved or not found")
        return {"ok": True}

    # ---- DMCC subscription regime: reminder, cooling-off and end-of-contract notices (durable, recorded) ----
    async def _notice(u: dict, sub_id: str, kind: str, key: str, subject: str, body: str, deadline: Optional[str] = None) -> bool:
        try:
            await db.compliance_notices.insert_one({"_id": f"{sub_id}:{kind}:{key}", "user_id": u.get("id"), "email": u.get("email"),
                                                    "subscription_id": sub_id, "kind": kind, "subject": subject, "body": body,
                                                    "at": _now().isoformat(), "sent": False, "attempts": 0, "deadline": deadline})
        except DuplicateKeyError:
            return False
        await _attempt(f"{sub_id}:{kind}:{key}", u.get("full_name") or "")
        return True

    RETRY_HOURS = (1, 6, 24, 48)  # after the first attempt; then the director is alerted once

    async def _attempt(nid: str, name: str = "") -> bool:
        n = await db.compliance_notices.find_one({"_id": nid})
        if not n or n.get("sent"):
            return True
        if not name and n.get("user_id"):
            name = ((await db.users.find_one({"id": n["user_id"]}, {"_id": 0, "full_name": 1})) or {}).get("full_name") or ""
        try:
            ok, err = bool(await send_update(n["email"], name, n["subject"], n["body"])), None
        except Exception as e:
            ok, err = False, type(e).__name__
        tries = int(n.get("attempts") or 0) + 1
        upd = {"sent": ok, "attempts": tries, "last_attempt_at": _now().isoformat(), "last_error": None if ok else (err or "not delivered")}
        if ok:
            upd["delivered_at"] = _now().isoformat()
        else:
            upd["next_retry_at"] = (_now() + timedelta(hours=RETRY_HOURS[tries - 1])).isoformat() if tries <= len(RETRY_HOURS) else None
        await db.compliance_notices.update_one({"_id": nid}, {"$set": upd, "$push": {"log": {"at": _now().isoformat(), "ok": ok, "error": upd["last_error"]}}})
        if not ok and (tries > len(RETRY_HOURS) or _deadline_at_risk(n)):
            await alert("billing", "warning", "A required customer notice could not be delivered",
                        f"{n['email']} · {n['kind'].replace('_', ' ')} · {tries} attempts · contact the customer directly",
                        key=f"notice-fail:{nid}")
        return ok

    def _deadline_at_risk(n: dict) -> bool:
        """Reminders that will miss their statutory window if not delivered within a day."""
        due = n.get("deadline")
        return bool(due and due <= (_now() + timedelta(days=1)).isoformat())

    async def retry_notices() -> dict:
        now = _now().isoformat()
        q = {"sent": False, "next_retry_at": {"$ne": None, "$lte": now}}
        done = failed = 0
        for n in await db.compliance_notices.find(q, {"_id": 1}).to_list(500):
            if not await db.compliance_notices.find_one_and_update({"_id": n["_id"], **q}, {"$set": {"next_retry_at": None}}):
                continue  # claimed by another worker: never sent twice
            if await _attempt(n["_id"]):
                done += 1
            else:
                failed += 1
        recent = (_now() - timedelta(days=7)).isoformat()  # older unsent notices are left for the director, never resent in bulk
        legacy = await db.compliance_notices.update_many({"sent": False, "attempts": {"$exists": False}, "at": {"$gte": recent}},
                                                         {"$set": {"attempts": 1, "next_retry_at": now}})
        return {"delivered": done, "still_failing": failed, "queued_legacy": legacy.modified_count}

    def _months_between(a, b):
        return (b.year - a.year) * 12 + (b.month - a.month)

    async def compliance_run() -> dict:
        """Daily: send the notices each contract's regime requires. CCR (pre-2027) contracts get none unless required."""
        sent = {"reminders": 0, "cooling_off": 0, "checked": 0}
        q = {"stripe_subscription_id": {"$nin": [None, ""]}, "subscription_status": {"$in": ["active", "trialing", "past_due"]},
             "account_class": {"$nin": ["test", "demo", "internal"]}}
        for u in await db.users.find(q, {"_id": 0}).to_list(2000):
            if await db.deletion_ledger.find_one({"kind": "account", "id": u.get("id")}, {"_id": 1}):
                continue  # a deleted account restored from a backup is never contacted
            try:
                sub = stripe.Subscription.retrieve(u["stripe_subscription_id"]).to_dict()
            except stripe.error.StripeError:
                continue
            sent["checked"] += 1
            start = _ts(sub.get("start_date") or sub.get("created"))
            if regime(start) != "dmcc" or sub.get("status") not in ("active", "trialing", "past_due"):
                continue
            item = sub["items"]["data"][0]
            price = item.get("price") or {}
            interval = (price.get("recurring") or {}).get("interval")
            p_start = _ts(sub.get("current_period_start") or item.get("current_period_start"))
            p_end = _ts(sub.get("current_period_end") or item.get("current_period_end"))
            amount = (price.get("unit_amount") or 0) / 100
            label = plan_labels.get(price_to_tier.get(price.get("id")), "AI Advocate plan").split(" (")[0]
            days = (p_end - _now()).total_seconds() / 86400 if p_end else -1
            when = p_end.strftime("%d %B %Y") if p_end else ""
            def body(extra=""):
                per = "year" if interval == "year" else "month"
                monthly = f" (equivalent to £{amount / 12:.2f} a month)" if interval == "year" else ""
                return (f"<strong>Your {label} renews automatically on {when}</strong> and £{amount:.2f}{monthly} will be taken then, unless "
                        f"you stop it before that date. The previous payment was £{amount:.2f}. After that, £{amount:.2f} is charged every {per} "
                        f"until you cancel; the minimum you will owe if it renews is £{amount:.2f}. To stop the renewal, open AI Advocate → "
                        f"Settings → Cancel subscription, or email support@aiadvocate.co.uk, before {when}.{extra}")
            if not sub.get("cancel_at_period_end") and p_end:
                if interval == "year":
                    for kind in ("year_early", "year_final"):
                        hi, lo = REMINDER_WINDOWS[kind]
                        if lo <= days <= hi and await _notice(u, sub["id"], f"reminder_{kind}", str(int(p_end.timestamp())),
                                                              f"Reminder: your AI Advocate plan renews on {when}",
                                                              body(" After renewal you can still cancel within 14 days for a refund of the unused part."),
                                                              deadline=(p_end - timedelta(days=lo)).isoformat()):
                            sent["reminders"] += 1
                elif _months_between(start, p_end) % 6 == 0:  # last renewal payment in each six-month period
                    hi, lo = REMINDER_WINDOWS["month"]
                    if lo <= days <= hi and await _notice(u, sub["id"], "reminder_6m", str(int(p_end.timestamp())),
                                                          f"Reminder: your AI Advocate plan renews on {when}", body(),
                                                          deadline=(p_end - timedelta(days=lo)).isoformat()):
                        sent["reminders"] += 1
            if interval == "year" and p_start and start and p_start > start + timedelta(days=1) and _now() <= p_start + timedelta(days=2):
                ends = (p_start + timedelta(days=COOLING_OFF_DAYS)).strftime("%d %B %Y")
                if await _notice(u, sub["id"], "renewal_cooling_off", str(int(p_start.timestamp())), "Your renewal: 14-day right to cancel",
                                 f"Your {label} has renewed and continues. You have a right to cancel within 14 days, from "
                                 f"{p_start.strftime('%d %B %Y')} until {ends}. To cancel, email support@aiadvocate.co.uk or use Settings → "
                                 "Cancel subscription. If you cancel in this period we refund the renewal payment, less a proportionate amount "
                                 "for the days of the new period you have already used."):
                    sent["cooling_off"] += 1
        sent["retries"] = await retry_notices()
        sent["refund_deadlines"] = await refund_deadline_check()
        return sent

    STATUTORY_LINE = ("If you subscribed within the last 14 days, your 14-day right to cancel still applies and we'll confirm any refund "
                      "you're entitled to by email.")

    async def end_notice(u: dict, sub: dict, overdue_gbp: float = 0.0):
        """Cancellation acknowledgement on a durable medium (all contracts): request date, final access date, payments outstanding."""
        item = sub["items"]["data"][0]
        today = _now().strftime("%d %B %Y")
        if sub.get("status") == "canceled" or overdue_gbp:
            body = (f"We've received your cancellation on <strong>{today}</strong> and your subscription has ended today. "
                    f"Your account is now on the Free plan and your cases, letters and files are kept. ")
            body += (f"Your declined payment of £{overdue_gbp:.2f} will not be retried and we won't attempt to charge your card again. "
                     if overdue_gbp else "There are no outstanding payments and no further payment attempts will be made. ")
        else:
            end = _ts(sub.get("cancel_at") or sub.get("current_period_end") or item.get("current_period_end"))
            if not end:
                return
            body = (f"We've received your cancellation on <strong>{today}</strong>. Your plan ends on <strong>{end.strftime('%d %B %Y')}</strong>; "
                    "you keep paid features until then. There are no outstanding payments and you won't be charged again. After that your "
                    "account moves to the Free plan and your cases, letters and files are kept. ")
        await _notice(u, sub["id"], "end_of_contract", "1", "Your AI Advocate subscription has been cancelled", body + STATUTORY_LINE)

    def _portal_feedback(sub: dict):
        cd = sub.get("cancellation_details") or {}
        fb, comment = cd.get("feedback"), (cd.get("comment") or "").strip()
        return (STRIPE_FEEDBACK_TO_REASON.get(fb, "other") if fb else None), comment

    async def record_feedback(u: dict, sub: dict, reason: Optional[str], comment: str, source: str):
        """One record per cancelled subscription (reason optional) for Marketing & Growth; no case or conversation data."""
        try:
            await db.cancellation_feedback.insert_one({
                "id": str(uuid.uuid4()), "subscription_id": sub["id"], "user_id": u.get("id"), "at": _now().isoformat(),
                "plan": u.get("subscription_plan") or u.get("tier"), "reason": reason if reason in CANCEL_REASONS else None,
                "comment": (comment or "")[:1000], "source": source, "account_class": u.get("account_class") or "unclassified"})
        except DuplicateKeyError:
            pass

    async def _open_due(sid: str) -> float:
        inv = stripe.Invoice.list(subscription=sid, status="open", limit=10).to_dict().get("data", [])
        return round(sum((i.get("amount_remaining") or i.get("amount_due") or 0) for i in inv) / 100, 2)

    async def _end_overdue_now(u: dict, sid: str, details: Optional[dict] = None) -> dict:
        """Overdue subscriptions end immediately: Stripe stops retrying its open invoices once the subscription is cancelled."""
        due = await _open_due(sid)
        await db.users.update_one({"id": u["id"]}, {"$set": {"cancel_confirmed_sid": sid}})  # the end-of-subscription email is not repeated
        sub = stripe.Subscription.cancel(sid, **({"cancellation_details": details} if details else {})).to_dict()
        await db.users.update_one({"id": u["id"]}, {"$set": {"subscription_status": "canceled", "tier": "free", "cancel_at_period_end": False,
                                                             "subscription_ended_at": _now().isoformat()}})
        await end_notice(u, sub, overdue_gbp=due or 0.0)
        return sub

    async def contract_confirmation(u: dict, plan: str):
        """Durable copy of the key subscription terms after purchase (CCR reg 16 / DMCC s.257(9)); once per subscription."""
        ki = _key_info(plan, "en-GB") if plan in plan_price else None
        label = plan_labels.get(plan, "AI Advocate plan").split(" (")[0]
        sid = u.get("stripe_subscription_id") or u["id"]
        info = "".join(f"<li>{x}</li>" for x in (ki["lines"] if ki else []))
        body = (f"Thank you for subscribing to <strong>{label}</strong>. Your subscription started on {_now().strftime('%d %B %Y')}. "
                f"Please keep this email: it is your record of the key terms.<ul>{info}</ul>"
                "<strong>How to cancel:</strong> Settings → Cancel subscription in the app, or email support@aiadvocate.co.uk. "
                "Within 14 days of subscribing you can choose to cancel straight away and receive any refund due; otherwise "
                "cancelling stops the next renewal and you keep access to the end of the paid period.<br><br>"
                "<strong>Refunds:</strong> refunds due under your 14-day right are paid within 14 days of your cancellation, to the "
                "card you used. If you asked for your plan to start straight away, a proportionate amount for the days used is "
                "deducted; otherwise the refund is in full.<br><br>"
                "<strong>Your rights:</strong> the service must be provided with reasonable care and skill (Consumer Rights Act 2015). "
                "Complaints: support@aiadvocate.co.uk. Lex provides AI-generated legal information, not legal advice.<br><br>"
                f"<strong>Provider:</strong> {subscription_info.TRADER}<br>Full Terms: {subscription_info.TERMS_URL}")
        await _notice(u, sid, "contract_confirmation", "1", f"Your {label} subscription: confirmation and key terms", body)

    # ---- customer self-service cancellation (Settings / plan window) ----
    async def _own_sub(user: dict) -> dict:
        sid = user.get("stripe_subscription_id")
        if not sid:
            raise HTTPException(404, "No subscription to cancel.")
        try:
            return stripe.Subscription.retrieve(sid).to_dict()
        except stripe.error.InvalidRequestError:
            raise HTTPException(404, "We couldn't find an active subscription on your account. Please contact support@aiadvocate.co.uk.")
        except stripe.error.StripeError as e:
            raise HTTPException(400, f"We couldn't reach our payment provider: {e.user_message or 'please try again'}")

    @r.get("/subscription/cancel-info")
    async def cancel_info(user: dict = Depends(get_user)):
        sub = await _own_sub(user)
        item = sub["items"]["data"][0]
        overdue = sub.get("status") in OVERDUE_STATUSES
        end = _ts(sub.get("cancel_at") or sub.get("current_period_end") or item.get("current_period_end"))
        co = {}
        if not overdue and sub.get("status") != "canceled":
            try:
                c = await cooling_off(user, sub)
                if c.get("in_window"):
                    co = {"window_ends": c.get("window_ends"), "refund_gbp": c.get("statutory_refund_gbp"),
                          "calculation": c.get("calculation"), "renewal": bool(c.get("renewal_cooling_off"))}
            except stripe.error.StripeError:
                co = {}
        return {"cooling_off": co, "status": sub.get("status"), "overdue": overdue, "overdue_gbp": await _open_due(sub["id"]) if overdue else 0,
                "already_cancelling": bool(sub.get("cancel_at_period_end")) or sub.get("status") == "canceled",
                "final_access": (_now() if overdue else end).isoformat() if (overdue or end) else None,
                "reasons": [{"id": k, "label": v[0]} for k, v in CANCEL_REASONS.items()]}

    class CancelIn(BaseModel):
        reason: Optional[Literal[tuple(CANCEL_REASONS)]] = None  # optional: cancellation never depends on it
        comment: Optional[str] = None
        mode: Literal["period_end", "cooling_off"] = "period_end"

    async def cooling_off_cancel(u: dict, sub: dict, channel: str, received_at: Optional[datetime] = None, actor: str = "customer") -> dict:
        """Statutory 14-day cancellation: the contract ends immediately; the refund due is recorded with its 14-day deadline.
        The director's approval only records the payment; it never delays the cancellation itself."""
        received_at = received_at or _now()
        co = await cooling_off(u, sub)
        if not co.get("in_window") or (co.get("window_ends") and received_at.isoformat() > co["window_ends"]):
            raise HTTPException(409, "The 14-day cancellation period has ended for this subscription.")
        sid = sub["id"]
        await db.users.update_one({"id": u["id"]}, {"$set": {"suppress_cancel_email": True, "cancel_confirmed_sid": sid}})
        try:
            for inv in stripe.Invoice.list(subscription=sid, status="open", limit=10).to_dict().get("data", []):
                stripe.Invoice.void_invoice(inv["id"])
            if sub.get("status") != "canceled":
                sub = stripe.Subscription.cancel(sid, invoice_now=False, prorate=False).to_dict()  # no further charges
        except stripe.error.StripeError:
            await db.users.update_one({"id": u["id"]}, {"$unset": {"suppress_cancel_email": "", "cancel_confirmed_sid": ""}})
            raise
        now = _now()
        await db.users.update_one({"id": u["id"]}, {"$set": {"subscription_status": "canceled", "tier": "free", "cancel_at_period_end": False,
                                                             "subscription_ended_at": now.isoformat(), "subscription_updated_at": now.isoformat()}})
        due_by = received_at + timedelta(days=COOLING_OFF_DAYS)
        case = {"id": str(uuid.uuid4()), "subscription_id": sid, "user_id": u["id"], "email": u["email"], "at": now.isoformat(),
                "cancelled_at": received_at.isoformat(), "refund_due_by": due_by.isoformat(), "channel": channel, "facts": co,
                "status": "pending" if co["statutory_refund_gbp"] > 0 else "no_refund_due",
                "reason": co.get("refer") or "14-day cancellation: the subscription has ended. Pay the refund with the existing Refund control "
                          "(or Stripe Dashboard) before the deadline, then mark it done here."}
        existing = await db.statutory_cases.find_one({"subscription_id": sid}, {"_id": 0})
        if existing:
            if existing["status"] in ("pending", "processing"):
                await db.statutory_cases.update_one({"id": existing["id"]}, {"$set": {k: case[k] for k in ("cancelled_at", "refund_due_by", "channel", "facts", "reason")}})
            case = {**existing, **{k: case[k] for k in ("cancelled_at", "refund_due_by", "channel")}}
        else:
            await db.statutory_cases.insert_one(dict(case))
        await audit(actor, u, "cooling_off_cancelled", {"channel": channel, "refund_gbp": co["statutory_refund_gbp"], "case_id": case["id"]})
        refund = co["statutory_refund_gbp"]
        body = (f"We've received your cancellation under your 14-day right on <strong>{received_at.strftime('%d %B %Y')}</strong>. "
                "Your subscription has ended today, your account is now on the Free plan and you won't be charged again. "
                "Your cases, letters and files are kept. ")
        body += (f"A refund of <strong>£{refund:.2f}</strong> is due ({co.get('calculation', '')}). It will be paid to your card by "
                 f"<strong>{due_by.strftime('%d %B %Y')}</strong>." if refund > 0 else "No payment was taken, so no refund is due.")
        await _notice(u, sid, "cooling_off_cancellation", "1", "Your AI Advocate subscription has been cancelled", body)
        if refund > 0:
            await alert("billing", "warning", "14-day cancellation: refund due",
                        f"{u['email']} · £{refund:.2f} · pay by {due_by.strftime('%d %B %Y')} · Customer Support → Cancellation refunds",
                        key=f"statutory:{sid}")
        return {"refund_gbp": refund, "refund_due_by": due_by.isoformat(), "calculation": co.get("calculation"), "case_id": case["id"]}

    async def refund_deadline_check() -> int:
        """One alert when a statutory refund is within 3 days of its deadline, and one if it becomes overdue."""
        n = 0
        for c in await db.statutory_cases.find({"status": {"$in": ["pending", "processing"]}, "refund_due_by": {"$ne": None}}, {"_id": 0}).to_list(500):
            left = (datetime.fromisoformat(c["refund_due_by"]) - _now()).total_seconds() / 86400
            if left <= 3:
                stage = "overdue" if left < 0 else "due-soon"
                await alert("billing", "urgent" if left < 0 else "warning",
                            "Statutory refund overdue" if left < 0 else "Statutory refund deadline in 3 days or less",
                            f"{c['email']} · £{c['facts'].get('statutory_refund_gbp', 0):.2f} · due {c['refund_due_by'][:10]}",
                            key=f"refund-deadline:{stage}:{c['id']}")
                n += 1
        return n

    @r.post("/subscription/cancel")
    async def cancel_own(data: CancelIn, user: dict = Depends(get_user)):
        sub = await _own_sub(user)
        if sub.get("status") == "canceled" or sub.get("cancel_at_period_end"):
            return {"ok": True, "already": True}
        comment = (data.comment or "").strip()[:1000]
        details = {}
        if data.reason:
            details["feedback"] = CANCEL_REASONS[data.reason][1]
        if data.reason or comment:
            details["comment"] = " — ".join(x for x in (CANCEL_REASONS[data.reason][0] if data.reason else "", comment) if x)[:5000]
        if data.mode == "cooling_off" and sub.get("status") not in OVERDUE_STATUSES:
            try:
                res = await cooling_off_cancel(user, sub, "in_app")
                if details:
                    await record_feedback(user, sub, data.reason, comment, source="in_app")
            except stripe.error.StripeError as e:
                raise HTTPException(400, f"Cancellation didn't go through: {e.user_message or 'please try again'}")
            return {"ok": True, "mode": "cooling_off", "final_access": _now().isoformat(), **res}
        try:
            if sub.get("status") in OVERDUE_STATUSES:
                sub = await _end_overdue_now(user, sub["id"], details or None)
                await record_feedback(user, sub, data.reason, comment, source="in_app")  # stored only once Stripe accepts it
                mode = "ended_now"
            else:
                sub = stripe.Subscription.modify(sub["id"], cancel_at_period_end=True,
                                                 **({"cancellation_details": details} if details else {})).to_dict()
                await record_feedback(user, sub, data.reason, comment, source="in_app")
                await db.users.update_one({"id": user["id"]}, {"$set": {"cancel_at_period_end": True, "cancel_requested_at": _now().isoformat()}})
                await end_notice(user, sub)  # the customer chose to keep access, so no 14-day refund case is opened
                mode = "period_end"
        except stripe.error.StripeError as e:
            raise HTTPException(400, f"Cancellation didn't go through: {e.user_message or 'please try again'}")
        await audit("customer", user, "cancel_requested", {"mode": mode, "reason": data.reason})
        item = sub["items"]["data"][0]
        end = _now() if mode == "ended_now" else _ts(sub.get("cancel_at") or sub.get("current_period_end") or item.get("current_period_end"))
        return {"ok": True, "mode": mode, "final_access": end.isoformat() if end else None}

    # ---- failed payments: the customer is told once per invoice; the owner only when they could not be told ----
    async def on_payment_failed(inv: dict):
        u = await db.users.find_one({"stripe_customer_id": inv.get("customer")}, {"_id": 0})
        if not u or not inv.get("id"):
            return
        amount = (inv.get("amount_due") or 0) / 100
        nxt = _ts(inv.get("next_payment_attempt"))
        await audit("stripe", u, "payment_failed", {"invoice": inv["id"], "amount_gbp": amount, "attempt": inv.get("attempt_count"),
                                                    "next_attempt": nxt.isoformat() if nxt else None})
        if u.get("account_class") in ("test", "demo", "internal") or u.get("subscription_status") == "canceled":
            return
        app_url = (os.environ.get("FRONTEND_URL") or "https://aiadvocate.co.uk").rstrip("/")
        pay = inv.get("hosted_invoice_url") or f"{app_url}/"  # fallback: Settings → Manage billing
        retry = (f"We'll try again automatically on <strong>{nxt.strftime('%d %B %Y')}</strong>." if nxt
                 else "No further automatic attempts will be made.")
        body = (f"We couldn't take your payment of <strong>£{amount:.2f}</strong> for your AI Advocate subscription. {retry} "
                "While a payment is outstanding your account uses Free plan features.<br><br>"
                f"<a href=\"{pay}\" style=\"color:#b8860b;font-weight:600;\">Update payment details and pay</a><br><br>"
                f"If you'd rather stop, you can <a href=\"{app_url}/?open=cancel-subscription\" style=\"color:#b8860b;\">cancel your subscription</a> "
                "at any time (Settings → Cancel subscription). Once cancelled, no further payment attempts are made.")
        if not await _notice(u, inv["id"], "payment_failed", "1", "Your AI Advocate payment didn't go through", body):
            return
        sent = await db.compliance_notices.find_one({"_id": f"{inv['id']}:payment_failed:1"}, {"sent": 1})
        if not (sent or {}).get("sent"):
            await alert("billing", "warning", "A customer could not be told about their failed payment",
                        f"{u['email']} · £{amount:.2f} · please contact them", key=f"payfail-notify:{inv['id']}")

    async def on_payment_recovered(inv: dict):
        if not inv.get("id") or not await db.subscription_audit.find_one({"action": "payment_failed", "detail.invoice": inv["id"]}):
            return
        if await db.subscription_audit.find_one({"action": "payment_recovered", "detail.invoice": inv["id"]}):
            return
        u = await db.users.find_one({"stripe_customer_id": inv.get("customer")}, {"_id": 0}) or {}
        await audit("stripe", u, "payment_recovered", {"invoice": inv["id"], "amount_gbp": (inv.get("amount_paid") or 0) / 100})
        await db.admin_alerts.update_many({"key": f"payfail-notify:{inv['id']}", "acknowledged": False},
                                          {"$set": {"acknowledged": True, "ack_by": "auto: payment recovered", "ack_at": _now().isoformat()}})

    @r.get("/admin/billing/webhook-check")
    async def webhook_check(_: dict = Depends(require_admin)):
        """Read-only: which events the Stripe webhook endpoint(s) for this app are subscribed to."""
        try:
            eps = stripe.WebhookEndpoint.list(limit=20).to_dict().get("data", [])
        except stripe.error.StripeError as e:
            raise HTTPException(400, f"Stripe: {e.user_message or str(e)}")
        out = []
        for ep in eps:
            ev = set(ep.get("enabled_events") or [])
            out.append({"url": ep.get("url"), "status": ep.get("status"), "livemode": ep.get("livemode"),
                        "events": {e: ("*" in ev or e in ev) for e in WEBHOOK_EVENTS_NEEDED}})
        mine = [o for o in out if "/api/" in (o["url"] or "") and "webhook" in (o["url"] or "")]
        missing = sorted({e for o in mine for e, ok in o["events"].items() if not ok}) if mine else list(WEBHOOK_EVENTS_NEEDED)
        return {"endpoints": out, "missing": missing}

    @r.get("/admin/control/cancellation-feedback")
    async def cancellation_feedback(_: dict = Depends(require_admin)):
        rows = await db.cancellation_feedback.find({"account_class": {"$nin": ["test", "demo", "internal"]}}, {"_id": 0, "user_id": 0}) \
            .sort("at", -1).to_list(2000)
        since = (_now() - timedelta(days=90)).isoformat()
        recent = [x for x in rows if x["at"] >= since]
        labels = {k: v[0] for k, v in CANCEL_REASONS.items()}
        by = {}
        for x in recent:
            by[x.get("reason") or "none"] = by.get(x.get("reason") or "none", 0) + 1
        months = {}
        for x in rows:
            m = months.setdefault(x["at"][:7], {"month": x["at"][:7], "total": 0})
            m["total"] += 1
        return {"total_90d": len(recent), "total_all": len(rows),
                "by_reason": sorted([{"id": k, "label": labels.get(k, "No reason given"), "count": c,
                                      "pct": round(100 * c / len(recent))} for k, c in by.items()], key=lambda r: -r["count"]),
                "months": sorted(months.values(), key=lambda m: m["month"])[-6:],
                "comments": [{"at": x["at"], "plan": x.get("plan"), "reason": labels.get(x.get("reason"), "No reason given"),
                              "comment": x["comment"]} for x in rows if x.get("comment")][:20]}

    if cron_ok:
        @r.post("/cron/subscription-compliance")
        async def cron_compliance(_ok: bool = Depends(cron_ok)):
            import asyncio
            asyncio.create_task(compliance_run())
            return {"ok": True, "queued": True}

    @r.get("/admin/compliance-notices")
    async def notices(_: dict = Depends(require_admin)):
        return {"items": await db.compliance_notices.find({}, {"body": 0}).sort("at", -1).to_list(200)}

    async def ensure_indexes():
        await db.statutory_cases.create_index("subscription_id", unique=True)
        await db.subscription_audit.create_index([("user_id", 1), ("at", -1)])
        await db.cancellation_feedback.create_index("subscription_id", unique=True)
        await db.compliance_notices.create_index([("sent", 1), ("next_retry_at", 1)])

    return r, {"on_customer_cancel": on_customer_cancel, "audit": audit, "ensure_indexes": ensure_indexes,
               "compliance_run": compliance_run, "end_notice": end_notice, "contract_confirmation": contract_confirmation,
               "on_payment_failed": on_payment_failed, "on_payment_recovered": on_payment_recovered, "retry_notices": retry_notices,
               "refund_deadline_check": refund_deadline_check}
