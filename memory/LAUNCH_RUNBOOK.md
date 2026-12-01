# Lex 2.0 — Controlled Production Release Runbook (prepared, NOT executed)

## What the platform allows (confirmed with Emergent Support)
- Deploying always ships the **whole current workspace**. You can't deploy an older checkpoint or a single patch on its own.
- Rolling back erases later work, and you can't roll forward again. If a rollback is ever needed, use Save to GitHub first.
- Production data, including feature flags, **persists across redeploys**. Flags missing in production count as **OFF**: lex_phase1, lex_phase3, phase4, case_intel_phase2, family_law, safeguarding, multilingual_lex and safety_translations (checked in code and in a preview run with the flag values removed). The restricted-data guard is the exception: it counts as **ON** unless it is explicitly switched off.
- So the staged sequence is done as **one code deploy with every new phase switched off, followed by switching flags on one at a time**. The urgent privacy release can't go out separately from the rest of the code.

## What blocks what
**Blocks the first (protective) deploy — keep this list short so privacy containment isn't delayed:**
1. Your explicit approval to deploy.
2. Save to GitHub (rollback point).
3. Emergent Support confirms a recent **production database backup** exists and how a restore is requested.
4. The production values of `AA_DATA_KEY` (case-preview encryption), `TOTP_ENC_KEY` (authenticator secrets) and `JWT_SECRET` are recorded in your own secure place (password manager), so they can be recovered. Losing `AA_DATA_KEY` makes encrypted previews unreadable; losing `TOTP_ENC_KEY` locks out authenticator sign-in (recovery codes still work). Legal Vault items are encrypted on the customer's device, so they depend on the customer's own Vault PIN, not a server key.
5. Production bot protection: `TURNSTILE_SECRET_KEY` (server) and `REACT_APP_TURNSTILE_SITE_KEY` (website) both have a live value (confirmed 29 Nov 2026 without reading values). Whether they are the *right* pair is only proven by one real website sign-up after deploy. The backend `TURNSTILE_SITE_KEY` is an unused fallback and can stay empty. If sign-up fails after deploy: tell Emergent Support, or set `TURNSTILE_DISABLED=1` as a temporary switch (sign-up then has no bot check; Google sign-in is unaffected).
6. After deploy: read the release flags and run the smoke tests below.

**Does NOT block the first deploy** (only later steps): translations and their review, multilingual Lex, Family Law, safeguarding, Phases 1/3/4/5, admin MFA enforcement.

**Blocks later steps:**
| Step | Needs first |
|---|---|
| Phase 1, 3, 4/5 flags | step-by-step smoke tests after the protective deploy |
| `family_law`, `safeguarding` | your approval; directory check up to date (next due 2027-02-28) |
| `multilingual_lex` | your approval; real-AI spot check of multilingual answers (not yet done) |
| `safety_translations` | professional review of the 14 safety-critical keys in 10 languages |
| Relaxing `restricted_data_guard`, wider languages, uploads, Phase 2 | Clause 4.6 clarification with Emergent, professional privacy/legal review (DPIA), international transfer arrangements |
| Historical preview encryption | separate approval + verified backup + a **safe, isolated restore test** (via Emergent Support, never on production) |
| Paid unit limits | separate commercial approval |

## Initial protective configuration (exact flags)
| Function | Flag | First deploy |
|---|---|---|
| Privacy fixes (Sentry scrubbing, consent-first analytics, encrypted new previews, minimised research queries) | none (always on in code) | on |
| Restricted-data screening (device + server), upload/voice hold, language hold | `restricted_data_guard` | on (missing = on) |
| Legal-accuracy fixes already in code | none | on |
| Phase 1 | `lex_phase1` | off |
| Phase 2 | `case_intel_phase2` (+ `ai_enabled`) | off |
| Phase 3 | `lex_phase3` (+ `critic`) | off |
| Phases 4/5 (units, hardship, duplicate linking, Deep Think removal, account classification) | `phase4` | off |
| New paid unit limits | `phase4.apply_paid` | off (can't be switched on by the flag tool) |
| Family Law + public Help & Support page | `family_law` | off |
| AI safeguarding (support cards, held-message support box) | `safeguarding` | off |
| Expanded multilingual Lex | `multilingual_lex` | off |
| Unreviewed safety translations + translated directory text | `safety_translations` | off |
| Historical record encryption | not a flag (script) | not run |

Things to know about this configuration:
- **Deep Think stays as it is in production today** until `phase4` is on; its removal is part of Phase 4.
- **The public /help page is part of `family_law`.** It can't be switched on separately. Until then, the free non-AI Emergency Rights guidance stays available as today, and held messages tell people to contact local emergency services.
- **No automatic data migration.** Indexes are created (additive). The only new startup write, account classification for the Control Centre, now runs only when `phase4` is switched on (additive; never overwrites an admin's choice). Existing startup jobs from the current production version are unchanged.
- **Customer-visible changes in the first deploy:** uploads, recordings, photos and voice input are held; messages with health or criminal details are held; messages in languages the screen can't check are held. Nothing is charged for a held message. Draft notice: `SERVICE_NOTICE_DRAFT.md` (not sent).
- **Phase 2 later needs:** Clause 4.6 answer from Emergent, the DPIA and privacy review, confirmation of where originals and case memory may be stored (no new storage was provisioned), then `ai_enabled` switched on by Emergent/you separately.

## If the deploy fails (backup confirmation still outstanding)
- **Build fails:** the deploy doesn't go live; the current production version keeps running unchanged. Send the error to Emergent Support or me.
- **Goes live but a feature misbehaves:** switch that flag off (all new features already are). Privacy fixes and the model fix have no flag.
- **Goes live and is badly broken:** roll back to the previous deployment via Emergent (redeploy the earlier version). The old version still has the retired AI model (emergency, letters and tools fail) and the known privacy weaknesses, so use this only to stop a worse failure, and plan a fixed redeploy straight away.
- **Data:** this release runs no migration and rewrites no customer records, so a code rollback needs no data restore. Never request a database restore unless records are actually damaged, and then only through Emergent Support.
- **Keys:** unchanged by the deploy; if a key is lost or replaced by mistake, put back the live value from your password manager.

## Consolidated activation (one script, run after the hotfix is live)
Run in the Console on https://aiadvocate.co.uk while signed in as admin. It switches on each eligible flag in order, waits for it to take effect, reads it back, and stops at the first failure.
```js
(async()=>{const H={"Content-Type":"application/json",Authorization:"Bearer "+localStorage.getItem("aa_token")};
const steps=[{flag:"lex_phase1",enabled:true},{flag:"lex_phase3",enabled:true,critic:true},{flag:"phase4",enabled:true},{flag:"family_law",enabled:true},{flag:"safeguarding",enabled:true}];
for(const s of steps){const r=await fetch("/api/admin/release-flags",{method:"POST",headers:H,body:JSON.stringify(s)});const j=await r.json();
 if(!r.ok||!j.ok){console.error("STOPPED at",s.flag,j);return;} console.log("on:",s.flag,"- waiting 35s");await new Promise(t=>setTimeout(t,35000));}
console.log(await (await fetch("/api/admin/release-flags",{headers:H})).json());})();
```
Undo any one: the same POST with `enabled:false` (takes effect in about 30 s).
Phase 4 adds four reporting fields (`account_class`, `account_class_reason`, `account_class_source:"auto"`, `account_class_at`) to accounts that don't have them. These are used only for Control Centre reports, never for access or entitlements. To undo, remove those fields where `account_class_source` is "auto"; ask Emergent Support or me to prepare it, and don't run it without approval.

## Owner-controlled switches (no codes or passwords in chat)
Use a desktop browser, signed in to the production site as admin. Open the developer console (F12 → Console) and paste one of the snippets below. Your 6-digit code is typed into your own browser's pop-up and goes only to your own backend.

```js
// Read the release flags
fetch("/api/admin/release-flags",{headers:{Authorization:"Bearer "+localStorage.getItem("aa_token")}}).then(r=>r.json()).then(console.log)
// Switch one flag: lex_phase1 | lex_phase3 | phase4 | restricted_data_guard | case_intel_phase2 | family_law | safeguarding | multilingual_lex | safety_translations
fetch("/api/admin/release-flags",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+localStorage.getItem("aa_token")},body:JSON.stringify({flag:"lex_phase1",enabled:true})}).then(r=>r.json()).then(console.log)
// Lex 3 needs its critic on too: {flag:"lex_phase3",enabled:true,critic:true}
// Admin security status (shows how many recovery codes are left — never the codes)
fetch("/api/auth/security/status",{headers:{Authorization:"Bearer "+localStorage.getItem("aa_token")}}).then(r=>r.json()).then(console.log)
// Mandatory admin MFA (ONLY after you confirm recovery codes are saved and a recovery has been tested)
fetch("/api/admin/security/admin-totp-required",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+localStorage.getItem("aa_token")},body:JSON.stringify({enabled:true,code:prompt("Current 6-digit authenticator code")})}).then(r=>r.json()).then(console.log)
```

- **Safety limits on the flag switch:**
  - You can't switch on paid limits (`apply_paid`) or Phase 2 document AI (`ai_enabled`) with it. Both stay off.
  - Every change is recorded in `p4_events`.
  - Changes take effect within about 30 seconds.
- **Switching admin MFA off again** also needs a current code.
- **Once admin MFA is on,** every `/admin/*` and Control Centre API rejects admins who have no authenticator (403). That includes the waitlist routes.

## Activating mandatory admin MFA (owner only, in your own browser)
Nobody else needs, or should ever be given, your codes, password, QR code, recovery codes or session token.
1. **Saved:** confirm your recovery codes are stored somewhere safe offline (a password manager or paper), away from your phone.
2. **Test a recovery:** in a private browser window, sign in to the admin account and, when asked for the 6-digit code, enter **one recovery code** instead. Sign-in should work. Then run the "Admin security status" snippet in your normal window: `recovery_codes_left` should be one lower, and that code no longer works.
   - Low on codes? Generate a fresh set in the app's security settings (needs a current authenticator code); old codes stop working, so save the new set first.
3. **Activate:** run the "Mandatory admin MFA" snippet. Your browser asks for your current 6-digit code; it goes only to your own backend. It refuses if your authenticator isn't set up or the code is wrong.
4. **Check:** sign out and sign back in normally with your authenticator app (not a recovery code) to confirm normal access still works; the Control Centre loads; the release-flags snippet still works. From then on every `/admin/*` and Control Centre API refuses admins without an authenticator (403).
5. **Switching it off** again also needs a current code. Lost your phone? Sign in with a recovery code, then set up the authenticator again.

## Release sequence
1. **Deploy (the privacy and security release).**
   - Before deploying: Save to GitHub, then record that production flags are absent or off by running the "Read the release flags" snippet in production after deploy.
   - Live once deployed:
     - Sentry with personal data removed;
     - PostHog only after consent;
     - previews encrypted on save;
     - research queries minimised;
     - restricted-data screening on, with uploads held;
     - legal-accuracy guidance (always on);
     - the safe fallback route;
     - the admin MFA gate (enforcement still off);
     - registration hardening (needs phase4 for the native rule).
   - Phases 1, 3, 4 and 2 are all off.
2. **Legal accuracy.** This is already live from step 1 because `lex_guidance` isn't behind a flag. Smoke-test it.
3. **Phase 1.** Set `lex_phase1` on.
4. **Phase 3.** Set `lex_phase3` on with the critic on.
5. **Phase 4/5.** Set `phase4` on.
   - This brings Free 30 units, the subscription wording, the confirmations, emergency at 3 a day and 10 a month, and the admin allowances card.
   - `apply_paid` stays false.
5b. **Family Law & Divorce, safeguarding and languages (after validation).**
   - Set `family_law` on. This adds the tile, the Family section and the public /help page.
   - Then set `safeguarding` on. This adds the safety guidance in Lex answers and the verified contact cards.
   - Both are OFF in production until you switch them on.
   - `multilingual_lex` on: Lex replies in whatever language the customer writes in (not just the 11 app languages), follows an explicit language request, keeps the case when the language changes, and can write a letter in a different language from the chat. Off = previous behaviour.
     - While `restricted_data_guard` is on (it is, by default), messages in languages the privacy screen can't check are **held on the device and the server** with an explanation (nothing sent, nothing charged). In practice that means: English and the 10 other app languages go through; other scripts (Greek, Cyrillic, Hebrew, Armenian, Syriac, Japanese, Korean, Bengali, Gurmukhi…), Latin-script languages with letters outside the app's languages (Turkish, Romanian, Vietnamese…) and longer transliterated text are held. This is a privacy safeguard and applies even with `multilingual_lex` off.
     - Wider languages only reach Lex once Clause 4.6 is resolved and the guard may be relaxed, or reliable screening exists for them.
   - `safety_translations` on: shows the translated safety-critical wording (danger box, silent-call advice, hold messages, shared-device advice). **Only after professional language review.** Off = those lines stay in verified English; all other translations show regardless.
6. **Encrypt historical previews.** Only after separate approval and a verified backup:
   ```
   python3 encrypt_case_previews.py          # dry-run count
   python3 encrypt_case_previews.py --apply  # after approval
   ```
7. **Paid unit limits.** Only with separate commercial approval. Not switchable with the flag tool.

Phase 2 (`case_intel_phase2`) stays OFF throughout.

## Smoke tests after each step (synthetic accounts, no payments)
- **Sign-in:** website sign-up and login; Google button visible; native sign-up message names only Google and the website.
- **Usage:** the usage notice text is correct; a complex question shows the confirmation, and "Not now" sends nothing and shows "Cancelled — no units were used".
- **Restricted data:** a message with health or criminal details shows the hold message; an upload is held; a Greek or Russian test sentence shows the language hold (nothing sent).
- **Languages:** switch the app to Polish and Arabic: the Family Law tile, Help & Support and usage confirmations are translated; Arabic/Urdu read right to left with phone numbers left to right.
- **Emergency:** the button is visible; guidance appears (with the AI allowance used up, the static helplines appear).
- **Subscription screen:** prices are £0, £19.99/month, £34.99/month and £319.99/year; no "Deep Think" and no "lifetime"; the footnote is visible.
- **Admin:**
  - the Control Centre loads, including the allowances card;
  - `/api/admin/stripe-price-audit` shows all `match: true` (read-only; nothing is charged);
  - the release flags read back as expected.
- **Account deletion:** a synthetic account deletes, and logging in again returns 401.

## Monitoring (first 48 hours, then weekly)
- **Spend:** the daily spend alert email (`AA_DAILY_LLM_BUDGET_GBP`) and the free safety brake.
- **Usage:** Control Centre spend/usage figures and the `p4_events` counts (holds, emergency static, release flags).
- **Errors:** Sentry error rate, now with personal data removed.
- **Payments:** the Stripe dashboard for failed payments.
- **Support:** the support inbox and Suggestions inbox.

## Rollback (named rollback owner: the account owner, or someone they appoint)
- **Behaviour problem.** Switch the relevant flag off with the snippet: phase4, then lex_phase3, then lex_phase1. This takes effect in about 30 seconds and needs no deploy.
  - Do NOT switch `restricted_data_guard` off.
- **Code problem.** Redeploy a known-good workspace. Production data is untouched by redeploys. Rolling back the workspace erases later work, so Save to GitHub first.
- **Data problem.** Restore the database **only** from Emergent's production backup, through Emergent Support. Restoring is separate from code rollback, and nothing is restored automatically.
- **Never:** change Stripe products, prices or subscriptions as part of a rollback.

**Rollback owner's duties:**
- decide whether to roll back;
- run the flag switch;
- contact Emergent Support for a redeploy or restore;
- record the time, the reason and what was changed.
