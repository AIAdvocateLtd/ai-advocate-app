# RCA — aiadvocate.co.uk release-flag "Wider multilingual Lex" stays Off (READ-ONLY investigation)

Scope: production read-only. No deploys, no DB/Stripe writes, no emails were performed.

## 1. Live release, health, DB binding, build verification (deploy be56d829)
- **Live release id**: active run `25da6aca-e166-4f27-a1db-dcf63851c0b0` (type=redeploy, tier_1, cloudflare frontend). Image `sha256:52c2e12a636de8a47fb4687716befa865f50f0e44090c11edb77f517df136712`.
- **Promotion time**: 2026-12-02T09:14:52Z (pod boot line `Starting FastAPI backend` confirms this is the serving pod).
- **GET /api/**: 200, body `{"app":"AI Advocate","status":"ok"}`.
- **DB binding**: `ai-law-guide-1-ai_advocate_db` — matches expected.
- **Build verification — ALL PASS (fetched live from https://aiadvocate.co.uk; identical hash on emergent.host):**
  - Live bundle hash: `main.6747b499.js`.
  - `/sw.js` (HTTP 200) contains `aa-v2` = true and `no-store` = true (Cache-Control: `no-cache, no-store, must-revalidate, max-age=0`).
  - `main.6747b499.js` (HTTP 200) contains `multilingual_lex` = true, `Reports anything that does not take effect` = true, `handled automatically` = true (and the card label `Wider multilingual Lex`).
  - `/welcome.html` (HTTP 200): `2 free Lex questions` = absent, `Deep Think` = absent, `EU-West MongoDB Atlas` = absent.
  - `/terms.html` (HTTP 200): `30 usage units` = present.
  - `GET /api/admin/safety-translation-review.xlsx` without auth → **401 `{"detail":"Not authenticated"}`**.

➡️ Deploy be56d829 (run 25da6aca) is fully live and correct. The Release-switches card and the `multilingual_lex` flag are present in the live bundle.

## 2. Evidence for the "stays Off" report (since the 09:14:52Z promotion)
- **ALL backend `/api/admin/release-flags` lines since promotion**: only **GET … 200 OK** (multiple read calls that render the card). **Zero POST** `/api/admin/release-flags`. The only POST anywhere in the window is `POST /api/admin/control/classify/run?apply=false` 200.
- **Auth / step-up / TOTP**: no `/api/auth/admin` step-up calls and no TOTP errors. `GET /api/auth/security/status` 200 and `GET /api/auth/me` 200 — the admin session is valid and authenticator-gated admin access is already satisfied. No 401/403/5xx on any admin route.
- **app_flags doc `multilingual_lex`**: **does NOT exist** (so the card correctly renders "Off").
- **p4_events kind=release_flag**: 5 docs, **all dated 2026-12-01** — lex_phase1 (13:07:21), lex_phase3 (13:09:08), phase4 (13:09:44), family_law (13:10:19), safeguarding (13:10:55). **None for `multilingual_lex`; none on/after 2026-12-02.**
- **Audit entries mentioning release_flag/multilingual since 2026-12-02**: there is **no `admin_audit` collection** (76 collections; absent). `automation_audit` → 0 matches; `security_events` → 0 matches.

## 3. Full db.app_flags contents (5 documents)
1. `lex_phase1` — enabled:true — updated_at 2026-12-01T13:07:21.070027Z — updated_by be8653bb-e68e-4cc8-afa3-f349d022cf2a
2. `lex_phase3` — enabled:true, critic:true — updated_at 2026-12-01T13:09:08.318001Z — updated_by be8653bb-…
3. `phase4` — enabled:true, apply_paid:false — updated_at 2026-12-01T13:09:44.243824Z — updated_by be8653bb-…
4. `family_law` — enabled:true — updated_at 2026-12-01T13:10:19.950188Z — updated_by be8653bb-…
5. `safeguarding` — enabled:true — updated_at 2026-12-01T13:10:55.747946Z — updated_by be8653bb-…

(No `multilingual_lex`, no `restricted_data_guard`, no `case_intel_phase2`, no `safety_translations`.)

## 4. POST status / detail
**No POST `/api/admin/release-flags` arrived at all** since the 09:14:52Z promotion (only GET reads). There is therefore no status/detail string to report. The live bundle hash is **`main.6747b499.js`**.

## Root cause
The new release is live and correct, but `multilingual_lex` was **never successfully switched on** because the activation request never reached the backend: since go-live the server has received only GET reads of `/admin/release-flags` and zero POSTs, there is no `multilingual_lex` doc in `app_flags`, and no `release_flag` event/audit entry since 2026-12-02. The backend POST route (`admin_set_release_flag`, server.py:19093) uses the **same `_check_admin_user` dependency as the GET**, which is returning 200 — so auth/step-up is NOT the blocker; a dispatched POST would have succeeded and written the flag + a p4_event.

In this UI (AdminReleaseFlags.js) the ONLY control that turns an eligible flag ON is the **"Activate all eligible upgrades"** button, behind a confirm dialog; the POST fires only after the user confirms (individual eligible rows expose only a "Switch off" button once already on). With no POST recorded, the activation was not completed — the confirm dialog was not confirmed, or the tab/client abandoned the request before dispatch (e.g. a stale/cached tab, or the dialog dismissed). Nothing failed server-side.

## Suggested fix (User action — no code/deploy/infra change needed)
On the live site, hard-refresh / open an incognito window to ensure `main.6747b499.js` is loaded, go to Control Centre → Release switches, click **"Activate all eligible upgrades"**, **confirm the dialog**, and let the ~35s check run. The already-valid admin authenticator session will carry the POST. If it still shows Off afterwards, open DevTools → Network, reproduce, and capture the `POST /api/admin/release-flags` request — report its HTTP status and JSON `detail`. (As of this investigation, no such POST has ever hit the server.)
