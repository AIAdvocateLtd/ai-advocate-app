# AI Advocate — Read-Only Production Verification

**Scope:** read-only. No redeploy, no env/secret/data/cron changes. Aggregate counts only.
**Deployment:** ai-law-guide-1 (aiadvocate.co.uk, www.aiadvocate.co.uk — both verified)
**DB read:** ai-law-guide-1-ai_advocate_db (managed cluster)

Note on the release handle: the request referenced `5d59cf55-…` dispatched ~09:20 UTC. Deployer metadata exposes only `job_id=0256233c-9c29-4db1-95f6-c59d215eae51`; the live run post-dates the dispatch and is the newest successful run, so it is the release in question. I could not directly correlate the `5d59cf55` request id (not surfaced by tooling).

---

## 1. Live deployment / health — PASS
- **Live run id:** `df1f07b4-bafd-4f24-a047-6eee761404be` (type=redeploy, status=success)
- **Completed:** 2026-11-24T10:45:24Z (created 10:39:53Z)
- **Live image digest:** `sha256:351254866afff3df3a5b21fe8f8c8884440771cb3656ffb2dc2022394cb04d61` (ECR customers-app-2)
- **Backend health:** `GET /api/health` → 404 and `GET /health` → 404 — **no such route exists** in this app. `GET /` → **200** with real app HTML (Cloudflare frontend). Backend process is up (serving, and app logs show live outbound requests). Health verified via `/` 200, not `/api/health`.
- **New tracebacks since deploy:** NONE. The only error lines in the last 24h are startup-transient nginx `connect() failed (111: Connection refused) ... /health` at 10:44–10:45 (during rollout before uvicorn bound) plus `GET /health 404`. No Python tracebacks, no 5xx.

## 2. Live source code contents — PASS (all present)
grep of deployed `/app/backend/server.py` (eph sandbox on the live run's source):
- `_tool_research` (L12332), `_tool_verification` (L12372), `_doc_finish` (L12418), `_outcome_finish` (L13782), `_verified_cases` (L13761), `_dec_uploads` (L12672), `_json_obj` (L12315) — **all present**.
- `lex_uploads.insert_one` at L12981 sets `"text": encrypt_text(text)` (L12990) — **PASS**. `app_crypto.PREFIX = "enc:v1:"`.
- `/backup/export` (L16749) calls `account_erasure.clean(bundle, decrypt_text)` (L16767) — **PASS**.
- Vault single-item delete `DELETE /vault/items/{id}` (L7958) → `vault_items.delete_one(...)` (L7960) — **PASS**. (Full-wipe/panic paths use delete_many by design.)
- Sweeper (L16939): `vault_items.delete_many({"deleted": True, "purge_after_24h": True, "deleted_at": {"$lt": wcut}})` — purge requires deleted + purge_after_24h + aged — **PASS**.
- `/legal-letter` (L4876) → `stage3.charge(user, "free", "letters_generate")` (L4884); `/record/analyze` (L4941) → `stage3.charge(user, "free", "evidence_analyze")` (L4962) — **PASS**.

## 3. lex_uploads / legal_files encryption — PASS (code) / data largely legacy plaintext
- **lex_uploads total: 48**
  - text starting `enc:v1:`: **0**
  - legacy plaintext (not enc): **48**
  - created since deploy (ts≥2026-11-24T10:45): **0** → encryption path not exercised post-deploy (newest uploads are days 2026-11-21 & 2026-11-23, pre-deploy). So "new uploads are encrypted" is **NOT VERIFIED** (no new uploads to observe); the insert code IS correct.
- **legal_files total: 42** — letter text stored in a `content` field. `content` starting `enc:v1:`: **1**; remaining 41 plaintext/legacy. Observation: the letter-gen insert (L4935) writes `"content": letter` **without encrypt_text** — legal_files content is NOT wrapped like lex_uploads.text (potential at-rest gap, by current code).
- **MongoDB encryption-at-rest (platform/Atlas):** **CANNOT VERIFY.** No available tool exposes managed-cluster encryption-at-rest settings. Only app-level field encryption (`enc:v1:`) is observable.

## 4. vault_items purge safety — PASS
- total: **7**; deleted=True: **6**; purge_after_24h=True: **0**.
- The 6 legacy soft-deleted items lack `purge_after_24h`, so the sweeper's filter (`deleted AND purge_after_24h AND aged`) cannot match them → **none purged by the release; legacy deleted items still present.** PASS.

## 5. /document/analyze & /outcome/predict since deploy — PASS (no errors)
- Route log lines (last 24h) for document/analyze, outcome/predict: **0**.
- `llm_usage` rows since deploy (ts≥2026-11-24T10:45): **0** total.
- 5xx since deploy: **none**.
- Interpretation: no traffic to these endpoints since deploy, therefore no errors. "Requests present" = **NOT VERIFIED** (none occurred); "no 5xx" = PASS.

## 6. Free allowance — PASS
- `app_settings _id "stage3"` document stores only `launched_at`. The three fields are not persisted; `stage3.settings()` (L153) merges code DEFAULTS over the doc, so **effective values**: `free_lifetime_enabled=True`, `free_lifetime_actions=2`, `allowances_v2_enabled=False` (stage3.py DEFAULTS L18/19/32).
- usage bucket `s3-lifetime` / feature `free_actions`: 24 buckets, count values all **1 or 2**, **max 2, none >2** → lifetime free cap (2) respected. **PASS**.
- ET1 draft (`/forms/et1/draft` L14384) and legal-aid draft (`/legal-aid/draft-application` L14195): **neither handler has a tier gate (no `tier_has_access`/402) nor a `stage3.charge` call** → free tier is NOT blocked and these actions are NOT metered against the free allowance. There is no dedicated `llm_usage.feature` for these routes, so per-route free usage **cannot be attributed** (NOT VERIFIED at route granularity). Context: free-tier `llm_usage` rows over last 30 days = **36** (cannot be tied specifically to these two routes). Flagged observation: free users can invoke ET1/legal-aid drafting unmetered.

## 7. Stripe price-id env — present/absent (names only; values never exposed; cannot diff vs prior release)
Present (non-empty): STRIPE_PRICE_PLUS, STRIPE_PRICE_PRO, STRIPE_PRICE_YEARLY_PRO, STRIPE_PRICE_SANITY_CHECK, STRIPE_PRICE_FIRM_FEATURED, STRIPE_PRICE_FIRM_PRACTICE, STRIPE_PRICE_FIRM_PREMIUM, STRIPE_PRICE_FIRM_VERIFIED, STRIPE_PRICE_TOPUP_CRISIS_PACK, STRIPE_PRICE_TOPUP_DAY_PASS, STRIPE_PRICE_TOPUP_DOC_PACK, STRIPE_PRICE_TOPUP_LETTER_PACK, STRIPE_PRICE_TOPUP_WEEKEND_PASS. Also present: STRIPE_API_KEY, STRIPE_PUBLISHABLE_KEY, STRIPE_WEBHOOK_SECRET.
**Empty:** STRIPE_PRICE_MONTHLY, STRIPE_PRICE_YEARLY.
"Unchanged" = **NOT VERIFIED** (no baseline/history and values are never returned). All price-id names exist; two are blank — confirm intended.

## 8. law_watch — PASS (with caveat)
- Latest `law_watch_audit` daily entry: **`daily:2026-11-24`** — action=scheduled_run, actor=`scheduler`, at 2026-11-24T06:01:37Z, result=checked, checked/proposed=0, failed=0, saved=0. It is the **only** `daily:*` doc present.
- **2026-11-25 06:00 London run: NOT recorded** — no `daily:2026-11-25` doc exists. Either it has not yet reached/run that slot, or it did not run. **NOT VERIFIED that today's run happened.**
- Schedule doc (`_id:"schedule"`) and `_id:"emergency_stop"` are **absent** → `schedule_state` defaults **enabled=True** (monitoring scheduled ON), scope `all_17`, time **06:00 Europe/London**. Kill switch: `emergency_stop` absent and `LAW_WATCH_KILL_SWITCH` env not set → **OFF**. The admin `writes` window (law_watch_settings `_id:"writes"`) expired 2026-11-19T21:49Z (OFF). Recent non-daily audit rows are 2026-11-19 admin writes toggles + one `apply` (17 keys saved).
- **Next run:** next 06:00 Europe/London daily tick (scheduler enabled, kill switch off).

---
## PASS/FAIL summary
1. Live/health — **PASS** (health via `/` 200; no `/api/health` route; no tracebacks)
2. Code functions/behaviors — **PASS** (all 7 fns + all 5 behaviors present)
3. lex_uploads/legal_files enc — code **PASS**; lex_uploads 48 all legacy plaintext / 0 enc / 0 since deploy (new-upload encryption **NOT VERIFIED**, no new uploads); legal_files 42, 1 enc content (plaintext by code); Atlas at-rest **CANNOT VERIFY**
4. vault purge safety — **PASS** (7/6 deleted/0 purge-flagged; none purged)
5. document/analyze & outcome/predict since deploy — **PASS** (0 requests, 0 llm_usage, 0 5xx; traffic **NOT VERIFIED**)
6. Free allowance — **PASS** (enabled=True, actions=2, v2=False; free_actions max 2, none >2; ET1/legal-aid ungated+unmetered for free — route-level free usage **NOT VERIFIED**)
7. Stripe price ids — names present (2 empty: MONTHLY, YEARLY); "unchanged" **NOT VERIFIED**
8. law_watch — **PASS** (daily:2026-11-24 ok, schedule ON, kill switch OFF); 2026-11-25 run **NOT VERIFIED** (no entry)
