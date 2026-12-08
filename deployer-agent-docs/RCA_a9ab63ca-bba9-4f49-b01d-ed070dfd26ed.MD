# Read-Only Investigation — AI Advocate (aiadvocate.co.uk)

**Subject account:** northzone1000@gmail.com
**Deployment:** ai-law-guide-1 · DB: `ai-law-guide-1-ai_advocate_db` · active run `a9ab63ca-bba9-4f49-b01d-ed070dfd26ed`
**Scope:** strictly read-only. No DB writes, no Stripe writes, no settings/secrets/deploy changes. No card numbers / addresses / names printed. Stripe IDs shown as last-6 only.

---

## (A) Production `users` document (requested fields only)
Matched 1 doc (case-insensitive email).

| Field | Value (UTC) |
|---|---|
| id | `801112f5-55da-4f3f-98c9-6eda49bd85ff` |
| created_at | 2026-10-31T08:32:54.988856Z |
| tier | `free` |
| subscription_status | `canceled` |
| subscription_plan | `pro` |
| stripe_customer_id (last 6) | `o0pWZ8` |
| stripe_subscription_id (last 6) | `cWv59F` |
| subscription_started_at | 2026-10-31T13:54:15.333988Z |
| subscription_updated_at | 2026-12-08T09:04:44.725705Z |
| cancel_at_period_end | `false` |
| current_period_end | 2026-12-31T13:53:54Z |
| subscription_ended_at | 2026-12-08T09:04:46.504211Z |
| admin_cancel_at | *(field not present)* |
| comp_pro_until | 2027-01-07T09:17:42.772540Z |
| account_class | `customer` (account_class_at 2026-12-02T08:24:57Z, reason "real Stripe customer record") |
| deleted | *(field not present → not deleted)* |

Additional relevant flags present on the doc: `subscription_paused: true`, `comp_pro_granted_at: 2026-12-08T09:17:42.772540Z`.

---

## (B) Related docs (metadata only, no message bodies)

**admin_alerts (key `payfail:*`):** NONE. No alert with a `payfail:` key exists in the collection at all (count=0 for `payfail` prefix, and 0 for any key/detail referencing this customer id or email). → No payment-failure alert was ever recorded for this customer.

**Cancellation / statutory / refund case docs:** No `cancellation_cases` or `refund_cases` collection exists. `statutory_cases` is empty (count 0). `cases` has 0 docs for this user. → No case record was opened.

**comp_audit:** 1 record.
- action `grant`, 30 days, reason **"Goodwill"**, granted_by admin@aiadvocate.co.uk, at **2026-12-08T09:17:42.772540Z**, until 2027-01-07T09:17:42Z. target = this user.

**subscription_audit:** 2 records (both actor admin@aiadvocate.co.uk, status `done`):
- action **`pause`** at **2026-12-07T14:39:40.666056Z**
- action **`cancel_refund`** at **2026-12-08T09:04:46.693548Z**

**support / feedback / feature_requests:** 0 docs for this user_id/email in `feedback` and `feature_requests`. (No dedicated support-ticket collection present.)

**Email logs (automation_audit / email_* collections):** `automation_audit` has no entry referencing this email. `email_consent_log`, `email_prefs`, `email_suppression` all 0 for this user. Email *sends* were found only in backend logs — see (C).

---

## (C) Backend logs (Loki; retention available to me = last 24h / 1440 min max)

**POST /api/subscription/portal:** NONE observed in the available 24h window. Customer self-service portal calls and the earlier declined-payment events predate the retention window and are **not retrievable with my tooling** (log tool caps at 1440 minutes).

**Stripe webhook events (customer `…o0pWZ8`):** multiple `POST /api/stripe/webhook → 200 OK` in the last 24h. Correlated application log: `Subscription canceled for customer cus_…o0pWZ8 — consumer=1 firm=0`.

**Admin-driven Stripe activity observed in-window (all 200 OK), tied to the two audit actions above:**
- PAUSE (~2026-12-07T14:39Z): `POST /v1/subscriptions/sub_…cWv59F`; email sent: *"Your subscription is paused"*.
- CANCEL+REFUND (~2026-12-08T09:04Z): `GET /v1/subscriptions/sub_…cWv59F`, `GET /v1/charges?customer=cus_…o0pWZ8&limit=5`, `DELETE /v1/subscriptions/sub_…cWv59F`, `POST /v1/refunds` (200); webhook processed; email sent: *"Your subscription has been cancelled and refunded"*.
- A scheduled `_job_weekly_stripe_audit` runs balance_transactions sweeps (unrelated to this user).

Note: backend `/health` is returning 404 on the app (nginx→127.0.0.1:8001) and there were brief `connect() refused` lines at 2026-12-07T14:40Z — these coincide with a redeploy pod restart, not with this customer's billing. Flagged only as an observation; not part of this complaint.

---

## (D) & (E) Direct Stripe API reads — NOT EXECUTABLE with available tooling
The request asks to run read-only Stripe GET calls (Customer, Subscriptions, Invoices, Charges, Events, billing_portal configuration, account retry/email settings) **using the production Stripe key from inside the pod**.

I have **no tool that can do this**:
- `STRIPE_API_KEY` is confirmed **present / non-empty** in production secrets, but secret *values* are never returned to me.
- The only shell I can run (`run_in_eph_pod`) is an **isolated sandbox that receives NO app secrets** and cannot reach the live pod or third-party APIs.
- There is no "exec into the live production pod" capability.

Therefore Parts (D) and (E) **could not be performed**. The Stripe-side facts I *can* corroborate come only from the backend's own API-call logs in (C): a refund was issued (`POST /v1/refunds` → 200) and the subscription was deleted (`DELETE /v1/subscriptions/sub_…cWv59F` → 200) on 2026-12-08T09:04Z. To complete (D)/(E), run those GET calls from a session that holds the live Stripe key (e.g., Stripe Dashboard or an authorized admin endpoint).

---

## Reconstructed timeline (UTC)
- 2026-10-31T08:32:54Z — account created
- 2026-10-31T13:54:15Z — Pro subscription started (sub_…cWv59F)
- 2026-12-02T08:24:57Z — account_class → customer ("real Stripe customer record")
- 2026-12-07T14:39:40Z — admin **paused** subscription (Stripe POST subscription; "paused" email)
- 2026-12-08T09:04:44–46Z — admin **cancel+refund**: Stripe refund issued + subscription deleted; webhook customer.subscription.deleted processed; subscription_ended_at set; "cancelled and refunded" email
- 2026-12-08T09:17:42Z — admin granted **30-day comp Pro** (reason "Goodwill"), comp_pro_until 2027-01-07T09:17:42Z

## Current state / interpretation
The complaint (repeated declines, then a successful £34.99 Pro charge) was **resolved by an admin on 2026-12-07/08**: subscription paused, then **refunded and cancelled** in Stripe, and the user given **30 days of complimentary Pro** (until 2027-01-07). DB now reflects: `subscription_status=canceled`, `tier=free`, `subscription_paused=true`, `cancel_at_period_end=false`, active comp-Pro entitlement. No `payfail:` alert and no case record was ever created for the earlier declines — consistent with the declines occurring outside the 24h log/alert evidence I can see.

All findings above are from live tool reads. The earlier decline events, the successful £34.99 charge, and portal usage are **inferred from the complaint + current refunded/cancelled state**; they are **not directly visible** in the 24h backend-log window, and Stripe-object-level confirmation (D/E) was not obtainable.
