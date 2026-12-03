"""Director subscription controls: downgrade to Free, UK statutory cooling-off refunds, audit + duplicate protection.

Consumer Contracts Regulations 2013: a subscription is treated as a SERVICE, so a consumer who cancels within 14 days of
the contract is refunded in full, less (only if they expressly asked for immediate start and were told) a proportionate
amount for the time already supplied (reg. 36(4)). Goodwill refunds are separate and always need the director's tick.
"""
import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Literal, Optional

import stripe
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

logger = logging.getLogger(__name__)
COOLING_OFF_DAYS = 14
IMMEDIATE_START_TEXT_V1 = ("I want my AI Advocate plan to start now. I understand I can cancel within 14 days of subscribing "
                           "and get a refund, less a proportionate amount for the days I have already used.")


def _now():
    return datetime.now(timezone.utc)


def _ts(v):
    return datetime.fromtimestamp(v, tz=timezone.utc) if v else None


def build(db, require_admin, get_user, send_update, alert, plan_labels, price_to_tier, plan_price):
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
        if not start or _now() > start + timedelta(days=COOLING_OFF_DAYS):
            return out
        out["in_window"] = True
        out["window_ends"] = (start + timedelta(days=COOLING_OFF_DAYS)).isoformat()
        prior = [s for s in stripe.Subscription.list(customer=sub["customer"], status="all", limit=10).to_dict().get("data", [])
                 if s["id"] != sub["id"]]
        consent = await db.consumer_consents.find_one({"user_id": u["id"], "kind": "immediate_start",
                                                       "at": {"$lte": (start + timedelta(days=1)).isoformat()}}, {"_id": 0}, sort=[("at", -1)])
        out["express_request"] = bool(consent and (start - timedelta(days=1)).isoformat() <= consent["at"] <= (start + timedelta(days=1)).isoformat())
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
        if not u or (u.get("account_class") in ("test", "demo", "internal")):
            return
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
        auto = ended and not co["refer"]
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
        try:
            await send_update(case["email"], u.get("full_name") or "", "Your cancellation refund", body)
        except Exception as e:
            logger.warning(f"statutory refund email failed: {e}")
        return amt

    @r.get("/admin/statutory-cases")
    async def list_cases(_: dict = Depends(require_admin)):
        return {"items": await db.statutory_cases.find({}, {"_id": 0}).sort("at", -1).to_list(100)}

    class CaseDecision(BaseModel):
        decision: Literal["refund", "decline"]
        note: str = ""

    @r.post("/admin/statutory-cases/{case_id}")
    async def decide(case_id: str, data: CaseDecision, admin: dict = Depends(require_admin)):
        case = await db.statutory_cases.find_one_and_update({"id": case_id, "status": "pending"}, {"$set": {"status": "processing"}}, projection={"_id": 0})
        if not case:
            raise HTTPException(409, "This case has already been decided")
        if data.decision == "decline":
            await db.statutory_cases.update_one({"id": case_id}, {"$set": {"status": "declined", "note": data.note[:500], "by": admin["email"],
                                                                         "resolved_at": _now().isoformat()}})
            await audit(admin["email"], {"id": case["user_id"], "email": case["email"]}, "statutory_refund_declined", {"case_id": case_id, "note": data.note[:500]})
            return {"ok": True, "status": "declined"}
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
        text_version: Literal["v1"] = "v1"

    @r.post("/subscription/immediate-start-consent")
    async def record_consent(data: ConsentIn, user: dict = Depends(get_user)):
        """Express request for immediate start + acknowledgement (CCR 2013 regs 36–37), recorded before checkout."""
        await db.consumer_consents.insert_one({"id": str(uuid.uuid4()), "user_id": user["id"], "kind": "immediate_start", "plan": data.plan[:20],
                                               "text": IMMEDIATE_START_TEXT_V1, "version": data.text_version, "at": _now().isoformat()})
        return {"ok": True}

    @r.get("/admin/control/support")
    async def support_overview(_: dict = Depends(require_admin)):
        """Reported Lex problems (thumbs-down with optional comment), open suggestions and refund decisions."""
        reports = await db.feedback.find({"rating": "down"}, {"_id": 0}).sort("created_at", -1).to_list(50)
        emails = {u["id"]: u["email"] for u in await db.users.find({"id": {"$in": list({x["user_id"] for x in reports})}},
                                                                   {"_id": 0, "id": 1, "email": 1}).to_list(100)}
        for x in reports:
            x["email"] = emails.get(x["user_id"], "")
        return {"lex_reports": reports, "open_lex_reports": await db.feedback.count_documents({"rating": "down", "resolved_at": None}),
                "open_suggestions": await db.feature_requests.count_documents({"resolved_at": {"$in": [None, "", False]}}),
                "pending_refund_decisions": await db.statutory_cases.count_documents({"status": "pending"})}

    @r.post("/admin/control/support/reports/{fid}/resolve")
    async def resolve_report(fid: str, admin: dict = Depends(require_admin)):
        res = await db.feedback.update_one({"id": fid, "resolved_at": None}, {"$set": {"resolved_at": _now().isoformat(), "resolved_by": admin["email"]}})
        if not res.matched_count:
            raise HTTPException(409, "Already resolved or not found")
        return {"ok": True}

    async def ensure_indexes():
        await db.statutory_cases.create_index("subscription_id", unique=True)
        await db.subscription_audit.create_index([("user_id", 1), ("at", -1)])

    return r, {"on_customer_cancel": on_customer_cancel, "audit": audit, "ensure_indexes": ensure_indexes}
