"""Stripe SANDBOX end-to-end test (test mode only). Run: STRIPE_SANDBOX_KEY=sk_test_... python3 tests/stripe_sandbox_e2e.py
Isolation: separate database (aa_stripe_sandbox), test-mode key passed only to this process, unsigned local webhook delivery,
emails captured to a file (never sent). Live keys, live customers and the app database are never touched."""
import asyncio, json, os, sys, time, uuid
KEY = os.environ.get("STRIPE_SANDBOX_KEY", "")
assert KEY.startswith("sk_test_") and "emergent" not in KEY, "a real Stripe test-mode secret key (sk_test_...) is required"
os.environ.update(STRIPE_API_KEY=KEY, DB_NAME="aa_stripe_sandbox", STRIPE_WEBHOOK_SECRET="", EMAIL_CAPTURE_FILE="/tmp/sandbox_mail.jsonl")
import stripe
stripe.api_key = KEY
prices = {}
for tier, amt, iv in (("plus", 1999, "month"), ("pro", 3499, "month"), ("yearly", 31999, "year")):
    prices[tier] = stripe.Price.create(unit_amount=amt, currency="gbp", recurring={"interval": iv}, product_data={"name": f"Sandbox {tier}"}).id
os.environ.update(STRIPE_PRICE_PLUS=prices["plus"], STRIPE_PRICE_PRO=prices["pro"], STRIPE_PRICE_YEARLY_PRO=prices["yearly"])
sys.path.insert(0, "/app/backend")
open("/tmp/sandbox_mail.jsonl", "w").close()
import server  # noqa: E402  (reads the env above; .env never overrides existing variables)
from httpx import AsyncClient, ASGITransport  # noqa: E402
assert server.db.name == "aa_stripe_sandbox" and server.stripe.api_key == KEY
ADMIN = {"id": "sandbox-admin", "email": sorted(server.ADMIN_EMAILS)[0]}
server.app.dependency_overrides[server.require_admin] = lambda: ADMIN
R = {}


async def deliver(c, since, sub_id):
    """Post this subscription's Stripe events to the webhook exactly as Stripe would (unsigned, local)."""
    n = 0
    for ev in reversed(stripe.Event.list(created={"gte": since}, limit=100).data):
        o = ev.data.object
        if (o.get("subscription") or o.get("id")) == sub_id or o.get("id") == sub_id:
            await c.post("/api/webhook/stripe", content=json.dumps(ev.to_dict()), headers={"content-type": "application/json"}); n += 1
    return n


async def subscriber(c, tier="pro", card="pm_card_visa", clock=None, comp=False):
    uid, email = str(uuid.uuid4()), f"sandbox-{uuid.uuid4().hex[:6]}@example.com"
    kw = {"test_clock": clock} if clock else {}
    cus = stripe.Customer.create(email=email, **kw)
    pm = stripe.PaymentMethod.attach("pm_card_visa", customer=cus.id)
    stripe.Customer.modify(cus.id, invoice_settings={"default_payment_method": pm.id})
    sub = stripe.Subscription.create(customer=cus.id, items=[{"price": prices[tier]}])
    if card != "pm_card_visa":  # later renewals fail
        bad = stripe.PaymentMethod.attach(card, customer=cus.id)
        stripe.Customer.modify(cus.id, invoice_settings={"default_payment_method": bad.id})
        stripe.Subscription.modify(sub.id, default_payment_method=bad.id)
    doc = {"id": uid, "email": email, "full_name": "Sandbox Test", "stripe_customer_id": cus.id, "stripe_subscription_id": sub.id,
           "subscription_status": "active", "tier": tier, "account_class": "customer", "created_at": server.datetime.now(server.timezone.utc).isoformat()}
    if comp:
        doc["comp_pro_until"] = "2099-01-01T00:00:00+00:00"
    await server.db.users.insert_one(doc)
    return uid, sub.id, cus.id


async def main():
    c = AsyncClient(transport=ASGITransport(app=server.app), base_url="http://sandbox")
    await server._sa["ensure_indexes"]()
    t0 = int(time.time()) - 5
    # 1 end-of-period downgrade + duplicate prevention + webhook sync
    uid, sid, _ = await subscriber(c)
    p = (await c.get(f"/api/admin/subscribers/{uid}/downgrade-preview")).json()
    a = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "period_end", "request_id": p["request_id"]})
    b = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "period_end", "request_id": p["request_id"]})
    await deliver(c, t0, sid)
    u = await server.db.users.find_one({"id": uid})
    R["end_of_period"] = dict(first=a.status_code, duplicate=b.status_code, stripe_cancel_at_period_end=stripe.Subscription.retrieve(sid).cancel_at_period_end,
                              db_tier=u["tier"], db_cancel_at_period_end=u.get("cancel_at_period_end"))
    # 2 immediate downgrade, keep invoices, no refund; complimentary access preserved
    uid, sid, cus = await subscriber(c, comp=True)
    p = (await c.get(f"/api/admin/subscribers/{uid}/downgrade-preview")).json()
    a = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "immediate", "request_id": p["request_id"], "invoice_action": "keep"})
    await deliver(c, t0, sid)
    u = await server.db.users.find_one({"id": uid})
    R["immediate_no_refund"] = dict(status=a.status_code, stripe=stripe.Subscription.retrieve(sid).status, db_tier=u["tier"],
                                    refunds=len(stripe.Refund.list(limit=10).data and [x for x in stripe.Refund.list(limit=20).data if x.charge and stripe.Charge.retrieve(x.charge).customer == cus]),
                                    invoices=len(stripe.Invoice.list(customer=cus).data), comp_kept=bool(u.get("comp_pro_until")),
                                    effective_tier=server.user_to_public(u)["tier"])
    # 3 statutory (partial, with express request) and 4 goodwill refunds
    for kind in ("statutory", "goodwill"):
        uid, sid, cus = await subscriber(c)
        if kind == "statutory":
            await server.db.consumer_consents.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "kind": "immediate_start", "plan": "pro",
                                                         "at": server.datetime.now(server.timezone.utc).isoformat()})
        p = (await c.get(f"/api/admin/subscribers/{uid}/downgrade-preview")).json()
        a = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "immediate", "request_id": p["request_id"],
                         "statutory_refund": kind == "statutory", "discretionary_refund": kind == "goodwill"})
        ch = stripe.Charge.list(customer=cus).data[0]
        R[f"{kind}_refund"] = dict(status=a.status_code, refunded_pence=ch.amount_refunded, paid_pence=ch.amount, express_request=p["cooling_off"]["express_request"])
    # 5 failed-operation recovery: unknown subscriber -> 404 must not burn the request id
    rid = str(uuid.uuid4())
    x = await c.post("/api/admin/subscribers/nobody/downgrade-free", json={"mode": "immediate", "request_id": rid})
    y = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "immediate", "request_id": rid})
    R["failed_operation_recovery"] = dict(first=x.status_code, retry_same_id=y.status_code)
    # 6 outstanding invoice: void on immediate downgrade
    uid, sid, cus = await subscriber(c)
    inv = stripe.Invoice.create(customer=cus, subscription=sid, auto_advance=False)
    stripe.InvoiceItem.create(customer=cus, invoice=inv.id, amount=500, currency="gbp", description="sandbox open item")
    stripe.Invoice.finalize_invoice(inv.id, auto_advance=False)
    p = (await c.get(f"/api/admin/subscribers/{uid}/downgrade-preview")).json()
    a = await c.post(f"/api/admin/subscribers/{uid}/downgrade-free", json={"mode": "immediate", "request_id": p["request_id"], "invoice_action": "void"})
    R["outstanding_invoice"] = dict(preview_open=len(p["open_invoices"]), status=a.status_code, invoice_after=stripe.Invoice.retrieve(inv.id).status)
    # 7 failed payment recovery -> Stripe ends subscription -> automatic Free (test clock)
    clock = stripe.test_helpers.TestClock.create(frozen_time=int(time.time()))
    uid, sid, cus = await subscriber(c, card="pm_card_chargeCustomerFail", clock=clock.id)
    t1 = int(time.time()) - 5
    end = stripe.Subscription.retrieve(sid).items.data[0].current_period_end
    for days in (1, 4, 8, 15, 22, 31):  # renewal fails, Stripe retries per the sandbox's retry settings
        stripe.test_helpers.TestClock.advance(clock.id, frozen_time=end + days * 86400)
        while stripe.test_helpers.TestClock.retrieve(clock.id).status != "ready":
            time.sleep(2)
    await deliver(c, t1, sid)
    u = await server.db.users.find_one({"id": uid})
    R["failed_payment"] = dict(stripe_status=stripe.Subscription.retrieve(sid).status, db_status=u["subscription_status"], db_tier=u["tier"])
    R["audit_entries"] = await server.db.subscription_audit.count_documents({})
    R["emails"] = [json.loads(line)["subject"] for line in open("/tmp/sandbox_mail.jsonl")]
    print(json.dumps(R, indent=1))


asyncio.run(main())
