"""Isolated check of subscription_admin against an in-memory FAKE Stripe (no real Stripe calls), separate test DB."""
import asyncio
import sys
import uuid
from datetime import UTC, datetime

sys.path.insert(0, "/app/backend")
import time
import types

import stripe
from dotenv import dotenv_values
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from motor.motor_asyncio import AsyncIOMotorClient

stripe.api_key = "sk_test_fake_never_sent"
S, CH, REF, INV = {}, {}, [], {}


class Obj(dict):
    def __getattr__(self, k):
        return self[k]
    def to_dict(self):
        return self


def L(items):
    return Obj(data=items)


def _sub_create(customer, items):
    now = int(time.time()); sid = f"sub_{uuid.uuid4().hex[:10]}"
    S[sid] = Obj(id=sid, customer=customer, status="active", start_date=now, created=now, current_period_start=now, current_period_end=now + 30 * 86400,
               cancel_at_period_end=False, items=Obj(data=[Obj(id="si_1", price=Obj(id=items[0]["price"]))]))
    CH.setdefault(customer, []).insert(0, Obj(id=f"ch_{uuid.uuid4().hex[:8]}", amount=3499, amount_refunded=0, paid=True, status="succeeded", refunded=False, disputed=False))
    return S[sid]


def _refund(charge, amount, **k):
    REF.append(Obj(charge=charge, amount=amount, **k)); return Obj(amount=amount)


stripe.Price = types.SimpleNamespace(create=lambda **k: Obj(id="price_fake_pro"))
stripe.Customer = types.SimpleNamespace(create=lambda **k: Obj(id=f"cus_{uuid.uuid4().hex[:8]}"))
stripe.Subscription = types.SimpleNamespace(
    create=_sub_create, retrieve=lambda sid: S[sid],
    modify=lambda sid, **k: S[sid].update(k) or S[sid],
    cancel=lambda sid, **k: S[sid].update(status="canceled") or S[sid],
    list=lambda customer, **k: L([x for x in S.values() if x.customer == customer]))
stripe.Charge = types.SimpleNamespace(list=lambda customer, **k: L(CH.get(customer, [])))
stripe.Refund = types.SimpleNamespace(create=_refund, list=lambda charge=None, **k: L([r for r in REF if r.charge == charge]))
stripe.Invoice = types.SimpleNamespace(list=lambda **k: L([]), void_invoice=lambda i: None)
import subscription_admin as sa

db = AsyncIOMotorClient(dotenv_values("/app/backend/.env")["MONGO_URL"])["aa_selftest_subadmin"]
ADMIN = {"id": "admin", "email": "admin@aiadvocate.co.uk"}
mails, alerts = [], []


async def _admin():
    return ADMIN


async def send(email, name, head, body):
    mails.append((email, head, body))


async def alert(*a, **k):
    alerts.append(a)


async def main():
    price = stripe.Price.create(unit_amount=3499, currency="gbp", recurring={"interval": "month"}, product_data={"name": "QA Pro"})
    router, hooks = sa.build(db, _admin, _admin, send, alert, {"pro": "Pro (£34.99/month)"}, {price.id: "pro"}, {"yearly": 319.99})
    await hooks["ensure_indexes"]()
    app = FastAPI(); app.include_router(router, prefix="/api")
    c = AsyncClient(transport=ASGITransport(app=app), base_url="http://t")

    async def subscriber(consent=False):
        uid = str(uuid.uuid4())
        if consent:
            await db.consumer_consents.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "kind": "immediate_start", "plan": "pro",
                                                   "at": datetime.now(UTC).isoformat()})
        cus = stripe.Customer.create(email=f"qa-{uid[:8]}@example.com", payment_method="pm_card_visa",
                                     invoice_settings={"default_payment_method": "pm_card_visa"})
        sub = stripe.Subscription.create(customer=cus.id, items=[{"price": price.id}])
        await db.users.insert_one({"id": uid, "email": f"qa-{uid[:8]}@example.com", "stripe_customer_id": cus.id,
                                   "stripe_subscription_id": sub.id, "subscription_status": "active", "tier": "pro"})
        return uid, sub.id, cus.id

    res = {}
    uid, sid, _ = await subscriber()
    p = (await c.get(f"/api/admin/subscribers/{uid}/downgrade-preview")).json()
    res["preview"] = (p["plan"], p["cooling_off"]["in_window"], p["cooling_off"]["statutory_refund_gbp"], p["cooling_off"]["express_request"])
    r1 = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "period_end", "request_id": p["request_id"]})
    r2 = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "period_end", "request_id": p["request_id"]})
    res["period_end"] = (r1.status_code, stripe.Subscription.retrieve(sid).cancel_at_period_end, r2.status_code)

    uid, sid, cus = await subscriber()
    p = (await c.get(f"/api/admin/subscribers/{uid}/downgrade-preview")).json()
    r = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "immediate", "request_id": p["request_id"], "invoice_action": "keep"})
    u = await db.users.find_one({"id": uid})
    res["immediate_no_refund"] = (r.status_code, stripe.Subscription.retrieve(sid).status, u["tier"], len(stripe.Refund.list(limit=5, charge=stripe.Charge.list(customer=cus).data[0].id).data),
                                  len(stripe.Invoice.list(customer=cus).data))

    uid, sid, cus = await subscriber(consent=True)
    p = (await c.get(f"/api/admin/subscribers/{uid}/downgrade-preview")).json()
    both = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "immediate", "request_id": p["request_id"], "discretionary_refund": True, "statutory_refund": True})
    retry = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "immediate", "request_id": p["request_id"], "statutory_refund": True})
    refs = stripe.Refund.list(charge=stripe.Charge.list(customer=cus).data[0].id).data
    res["statutory"] = (both.status_code, retry.status_code, p["cooling_off"]["express_request"], p["cooling_off"]["statutory_refund_gbp"], [x.amount for x in refs])

    uid, sid, cus = await subscriber()
    stripe.Subscription.cancel(sid)
    await hooks["on_customer_cancel"](cus, stripe.Subscription.retrieve(sid).to_dict(), True)
    case = await db.statutory_cases.find_one({"subscription_id": sid})
    res["auto_statutory"] = (case and case["status"], case and case.get("refund_gbp"))
    res["audit_entries"] = await db.subscription_audit.count_documents({})
    res["mails"] = [m[1] for m in mails]
    for k, v in res.items():
        print(k, v)


asyncio.run(main())
