# Lex 2.0 — Controlled Production Release Runbook (prepared, NOT executed)

## What the platform allows (confirmed with Emergent Support)
- Deploying always ships the **whole current workspace**. You can't deploy an older checkpoint or a single patch on its own.
- Rolling back erases later work, and you can't roll forward again. If a rollback is ever needed, use Save to GitHub first.
- Production data, including feature flags, **persists across redeploys**. Flags missing in production count as **OFF**: lex_phase1, lex_phase3, phase4 and case_intel_phase2. The restricted-data guard is the exception: it counts as **ON** unless it is explicitly switched off.
- So the staged sequence is done as **one code deploy with every new phase switched off, followed by switching flags on one at a time**. The urgent privacy release can't go out separately from the rest of the code.

## Owner-controlled switches (no codes or passwords in chat)
Use a desktop browser, signed in to the production site as admin. Open the developer console (F12 → Console) and paste one of the snippets below. Your 6-digit code is typed into your own browser's pop-up and goes only to your own backend.

```js
// Read the release flags
fetch("/api/admin/release-flags",{headers:{Authorization:"Bearer "+localStorage.getItem("aa_token")}}).then(r=>r.json()).then(console.log)
// Switch one flag: lex_phase1 | lex_phase3 | phase4 | restricted_data_guard | case_intel_phase2 | family_law | safeguarding
fetch("/api/admin/release-flags",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+localStorage.getItem("aa_token")},body:JSON.stringify({flag:"lex_phase1",enabled:true})}).then(r=>r.json()).then(console.log)
// Lex 3 needs its critic on too: {flag:"lex_phase3",enabled:true,critic:true}
// Mandatory admin MFA (ONLY after you confirm recovery codes are saved and a recovery has been tested)
fetch("/api/admin/security/admin-totp-required",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+localStorage.getItem("aa_token")},body:JSON.stringify({enabled:true,code:prompt("Current 6-digit authenticator code")})}).then(r=>r.json()).then(console.log)
```

- **Safety limits on the flag switch:**
  - You can't switch on paid limits (`apply_paid`) or Phase 2 document AI (`ai_enabled`) with it. Both stay off.
  - Every change is recorded in `p4_events`.
  - Changes take effect within about 30 seconds.
- **Switching admin MFA off again** also needs a current code.
- **Once admin MFA is on,** every `/admin/*` and Control Centre API rejects admins who have no authenticator (403). That includes the waitlist routes.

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
5b. **Family Law & Divorce and safeguarding (after validation).**
   - Set `family_law` on. This adds the tile, the Family section and the public /help page.
   - Then set `safeguarding` on. This adds the safety guidance in Lex answers and the verified contact cards.
   - Both are OFF in production until you switch them on.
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
- **Restricted data:** a message with health or criminal details shows the hold message; an upload is held.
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
