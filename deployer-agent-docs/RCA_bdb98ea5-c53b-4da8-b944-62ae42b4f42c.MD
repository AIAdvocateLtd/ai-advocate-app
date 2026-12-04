# READ-ONLY Production Investigation — aiadvocate.co.uk

Scope: strictly read-only. No deploy/redeploy/rollback/restart/secret/DB/Stripe/GitHub change was made.
Investigation time (UTC): ~2026-12-04T15:23Z.
Deployment: `ai-law-guide-1` (deployment_id `10af96b9-36d8-4336-b814-7da19ae5225b`), frontend_type=cloudflare, tier_1, cluster deployment-cluster-09. Live URL probed: https://ai-law-guide-1.emergent.host → HTTP 200. Custom domains aiadvocate.co.uk + www both verified, SSL active.

---
## 1. Current live release
- **Active run (live): `bdb98ea5-c53b-4da8-b944-62ae42b4f42c`**
- Type: redeploy · Status: success · Trigger (recorded): **`agentic`**
- Build started 2026-12-03T22:14:46Z, **promoted/live at 2026-12-03T22:22:21Z UTC** (finalize completed 22:22:21Z).
- Image: `customers-app-3@sha256:e446023f933176db575be48c132e9cb370703f38ab6c25daaff5bb60458900b3`
- job_id: `0256233c-9c29-4db1-95f6-c59d215eae51`
- Steps all green: wakeup→build→mongodb_migrate→manage_secrets→deploy→health_check.

## 2. Recent deployment history
NOTE: the history API returned the **5 most recent runs only** (not 10). Older entries are UNDETERMINABLE with available tools. All 5 share job_id `0256233c…` and trigger `agentic`; all type=redeploy, all success. No per-run commit/checkpoint ref is recorded by the pipeline (UNDETERMINABLE).

| run_id | status | created (UTC) | completed (UTC) | trigger | image |
|---|---|---|---|---|---|
| bdb98ea5… | success | 2026-12-03T22:14:46Z | 2026-12-03T22:22:21Z | agentic | app-3 (e446…) |
| c2577784… | success | 2026-12-03T06:18:47Z | 2026-12-03T06:26:18Z | agentic | app-5 (6a05…) |
| 45d0d4c4… | success | 2026-12-02T17:16:32Z | 2026-12-02T17:22:27Z | agentic | app-5 (d29a…) |
| 4aaf4897… | success | 2026-12-02T16:15:17Z | 2026-12-02T16:20:42Z | agentic | (n/a) |
| 94412407… | success | 2026-12-02T15:23:15Z | 2026-12-02T15:28:44Z | agentic | (n/a) |

- "Initiated by" detail: the only recorded attribution is trigger=`agentic` (initiated through the Emergent agent/E1 flow) and job_id `0256233c…` (emergent.yml records that job created 2026-12-02T07:15:52Z). **Whether a specific human authorized each run is NOT recorded** in data I can read — UNDETERMINABLE. There is no platform-auto/cron trigger label on any of these; all are `agentic`.
- Deployment first created 2026-06-30T09:49:17Z.

## 3. Deployments in last 72h
YES. As of ~2026-12-04T15:23Z, **all 5 runs above fall inside the last 72h** (earliest 2026-12-02T15:23Z). Most recent completion 2026-12-03T22:22:21Z. Code commit/checkpoint for each: **not recorded by pipeline → UNDETERMINABLE**; content can only be described by inspecting the live run's source (section 4).

## 4. Features reaching production (verified against the live run's source, which built the live image)
a) **Redesigned Control Centre — PRESENT.** `/app/frontend/src/cc/Support.jsx` EXISTS (plus Automation/Customers/Downgrade/Finance/Safeguards/ui). `ControlCentre.jsx` defines all five sections: "Business Overview", "Customer Management", "Finance & Billing", "Marketing & Growth", "Customer Support", plus "Advanced System Settings". CONFIRMED.

b) **Proposed Terms clauses 6c/6d — NOT in live served Terms.** The live Terms (MarketingSite.jsx TOS block) contain "**6c. Fair use**" and "**7. Misuse**" — there is **no** "6c (14-day cancellation/refunds)" and **no** "6d (renewal reminders)" numbered clause anywhere in served source (`grep "6d\."` = 0 hits). The proposed numbered clauses live ONLY in memory proposal docs (`memory/TERMS_PROPOSED_CHANGES.md`, `TERMS_PROPOSED_FULL.md`) — not served. NOTE: 14-day cooling-off/renewal-reminder *wording* does exist elsewhere in the running app (i18n `coolingOffMsg`, checkout express-start consent in App.js, ExtraCreditsCard) — but the owner's specific proposed Terms 6c/6d are NOT live.

c) **subscription_admin.py — PRESENT and mounted, but refund/downgrade workflow is DISABLED.** `backend/subscription_admin.py` exists; server.py builds it and mounts under `/api`. It defines 14-day statutory cooling-off refund logic and routes `GET /api/admin/subscribers/{id}/downgrade-preview` and `POST /api/admin/subscribers/{id}/downgrade-free`. HOWEVER module flags `ADMIN_DOWNGRADE_ENABLED=False` and `AUTO_REFUNDS_ENABLED=False` (comment: "Director decision (Dec 2026): … DEFERRED … switched off"); the downgrade-free route returns **403 "deferred"** when called. The **subscription-compliance cron IS present and enabled=true** in `.emergent/crons.yml` (daily 09:00 UK, DMCC reminders for contracts from 2027-01-01). The `subscription_audit` collection is **empty (0 docs)** — workflow never exercised.

d) **Phase 2 — PRESENT in source.** `frontend/src/localMedia.js` EXISTS, `frontend/src/CaseIntelPanel.js` EXISTS. `tesseract.js` is a declared dependency in `frontend/package.json` (`"tesseract.js":"5"`). Whether tesseract is tree-shaken into the served Cloudflare/R2 bundle depends on import; the built JS bundle itself was not disassembled here, so bundle inclusion is INFERRED (strong) from the declared dep + presence of the Phase-2 source files, not byte-confirmed.

e) **"director-review" — NOT served as a real page.** No route/path/asset named director-review exists in frontend or backend source (grep = 0 hits). The live URL `/director-review` returns HTTP 200 but the body is **identical to `/` (the SPA index.html)** — i.e. the Cloudflare SPA catch-all, not a dedicated director-review resource. So no distinct director-review content is published.

## 5. Config / data confirmations (no secret values printed)
Secrets (from active run; **list_secrets returns NO timestamps → all "updated timestamp" questions are UNDETERMINABLE**):
- STRIPE_API_KEY: present, non-empty. STRIPE_WEBHOOK_SECRET: present, non-empty. STRIPE_PUBLISHABLE_KEY present. (Empty Stripe price vars: STRIPE_PRICE_MONTHLY, STRIPE_PRICE_YEARLY are empty.)
- Security keys: JWT_SECRET present/non-empty; TOTP_ENC_KEY present/non-empty; AA_DATA_KEY present/non-empty; TURNSTILE_SECRET_KEY present/non-empty; WEBHOOK_CRON_SECRET present. (TURNSTILE_SITE_KEY is empty.)
- Secret *update timestamps* / "unchanged recently?": **UNDETERMINABLE** (no timestamp metadata exposed).

Production DB (db `ai-law-guide-1-ai_advocate_db`):
- users total: **350**.
- Paid tier (tier ∈ plus/pro): **66**. Of those, users with a real `stripe_subscription_id`: **4** (remaining 62 are comps/test/complimentary tiers, consistent with in-app note).
- subscription_audit: **0** docs.
- No `subscriptions` collection exists; subscription state lives on `users` + Stripe.

Release flags (`app_flags` collection, names + on/off only, last updated 2026-12-01/02 by user `be8653bb-e68e-4cc8-afa3-f349d022cf2a`):
- lex_phase1 = ON
- lex_phase3 = ON (critic=true)
- phase4 = ON (apply_paid=false)
- family_law = ON
- safeguarding = ON
- multilingual_lex = ON
- safety_translations = ON
- phase2_text_docs = ON

GitHub integration status: **UNDETERMINABLE** via available tools. `.emergent/emergent.yml` has no GitHub data; `.gitconfig` shows commit author `emergent-agent-e1 <github@emergent.sh>` (indicates agent-authored commits) but no live connection state is exposed.

---
## Bottom line on the owner's concern
- A deployment DID start AND complete in the last 72h — in fact 5 successful redeploys between 2026-12-02 15:23Z and 2026-12-03 22:22:21Z; the current live release is `bdb98ea5…` promoted 2026-12-03T22:22:21Z.
- Every one is tagged trigger=`agentic` (Emergent-agent initiated) under a single job `0256233c…`. The platform does NOT record a human-authorization actor or a commit ref per run, so I cannot confirm WHO authorized them — that attribution is undeterminable from deploy data.
- What actually shipped: Redesigned Control Centre (live), Phase-2 files (live), subscription_admin code (live but refund/downgrade DISABLED, compliance cron enabled). What did NOT ship as asked: the proposed numbered Terms clauses 6c/6d are NOT in the served Terms, and there is no public director-review page.
