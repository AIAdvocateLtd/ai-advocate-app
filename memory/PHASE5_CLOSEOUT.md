# Phase 5 Closeout — Preview only (Nov 2026)
Nothing was deployed or republished. No production data, Stripe settings, live subscriptions, customer accounts, emails or GitHub were touched. **AI spend in this closeout: £0.**

## 1. Corrections completed
- **Subscription screen (text only, same layout).**
  - This applies only when the Phase 4 flag is on. Live wording stays the same until release.
  - The outdated lines "2 free Lex questions (lifetime)" and "Deep Think — 30/50 a month" are gone.
  - Free shows "30 usage units every month — renews on the 1st" and "Bigger analyses use more units — Lex always tells you and asks first".
  - Pro shows "Advanced reasoning applied automatically to complex questions".
  - Yearly shows "£319.99 billed once a year, upfront — your allowance renews every month".
  - Plus, Pro and Yearly show their **current** entitlements (300 / 600 messages a month) plus a renewal line, because paid unit limits are still off (`apply_paid: false`). The "300 / 600 usage units every month" lines appear automatically if you switch that on.
  - A footnote reads "Existing subscribers keep their current plan terms."
  - Prices are unchanged: £0, £19.99 a month, £34.99 a month and £319.99 a year.
- **No unapproved lighter analysis.** If the full analysis isn't affordable and the customer hasn't confirmed, Lex now runs nothing and charges nothing. Before this fix it quietly ran a complex analysis instead. The lighter analysis runs only after the customer confirms the reduced cost.
- **Cancel shows as information, not an error.** Cancelling Will generation now shows the "Cancelled — no units were used" message as information instead of a red error.
- **Registration.**
  - With Phase 4 on, the native-app platform header can no longer skip the bot check.
  - In-app email sign-ups are asked to continue with Apple or Google, whose sign-in tokens are checked on the server, or to sign up on the website.
  - The earlier "2 per network" exception has been removed.
- **Admin MFA coverage.** The two waitlist admin endpoints had their own admin check and skipped the MFA gate. They are now covered. All 97 `/admin/*` routes and every Control Centre route now go through the MFA gate.
- **Restricted-data safeguard.**
  - It was **off in preview** (`restricted_data_guard.enabled: false`). It is now on.
  - The code default is now on whenever no flag record exists, so a release switches it on without a production database change.
- **Flag caching bug fixed.** The signup and emergency checks read a flag cache that was only filled on demand, so they could act as if the Phase 4 flag were off after a restart. The cache is now loaded at startup and those checks read the current setting.
- **Translations.** "Not now" reuses the existing approved translation in all 10 languages, and the OK button uses the existing `ok` translation.

## 2. Remaining translation strings (copy for your translator)
Supported language codes: en-GB (source), es-ES, fr-FR, ar-IQ (right-to-left), pl-PL, de-DE, hi-IN, ur-PK (right-to-left), it-IT, pt-PT, zh-CN.

Keep the placeholders in {braces} exactly as they are. The right-to-left handling stays as it is.

Frontend keys (file `frontend/src/i18n.js`, section `STRINGS[<code>]`):

| Key | English |
|---|---|
| usageConfirmTitle | Usage confirmation |
| usageConfirmAdvanced | This question requires advanced legal analysis and will use {units} units of your remaining allowance ({left} left this month). Would you like Lex to continue? |
| usageConfirmReduced | This question would benefit from a full advanced analysis ({full} units), but you have {left} units left this month. Lex can give a detailed but less comprehensive analysis using {units} units instead, and will tell you what it could not cover. Your allowance renews on {renews}. Continue? |
| usageInsufficient | This question needs {units} units and you have {left} left this month, so Lex has not started it and nothing was used. Your allowance renews on {renews}. Emergency guidance and helplines stay free. |
| usageToolConfirm | This will use {units} units of your remaining allowance ({left} left this month). Continue? |
| usageContinue | Continue |
| usageCancelled | Cancelled — no units were used. |
| usageCancel | (already covered by the existing `notNow` translation) |
| lexInterrupted | The connection was interrupted. Lex keeps working on your question and saves the answer to this conversation — reopen it shortly. You won't be charged twice. |

Server messages (currently English only; to show them in other languages they need a key added):

| Source | English |
|---|---|
| phase4.short_msg | This needs {need} usage units and you have {left} left this month. Your allowance renews on {date}. Emergency guidance and helplines stay free. |
| phase4 monthly limit | You've reached this month's free usage limit. It renews on {date}. |
| phase4.view | {left} of {limit} usage units left this month — renews {date}. |
| phase4.NOTICE (duplicate link) | Your account has been linked to another account we believe belongs to you, so they now share one monthly free allowance. Your conversations, documents and cases stay completely separate. If this is wrong, reply to support@aiadvocate.co.uk and we will unlink it. |
| hardship limit | This account already has hardship units this month; the monthly total cannot exceed 300. |
| restricted_data.HOLD_MESSAGE | The approved privacy wording (starts "For your privacy, Lex cannot currently process certain sensitive personal information…") |
| restricted_data.UPLOAD_HOLD | For your privacy, Lex cannot currently read uploaded documents, recordings or images while its privacy safeguards are being finalised. You can still describe your situation in general terms, without personal health or criminal details, and Lex can explain your rights, procedures and options. |
| native sign-up | To create an account in the app, please continue with {providers}, or sign up at aiadvocate.co.uk and then sign in here. ({providers} = "Google", "Apple or Google"; with neither: "To create an account in the app, please sign up at aiadvocate.co.uk and then sign in here.") |
| confirmation required (voice and other routes with no cost pop-up) | This question needs a deeper analysis ({units} units). Please ask it in the Lex chat, where you can see and confirm the cost first. Nothing was used for this message. |
| subscription lines | "{n} usage units every month — renews on the 1st (chat, letters and document checks)"; "Bigger analyses use more units — Lex always tells you and asks first"; "Advanced reasoning applied automatically to complex questions — up to {n} a month"; "£319.99 billed once a year, upfront — your allowance renews every month"; "— renews on the 1st of each month"; "Existing subscribers keep their current plan terms." |

Emergency rights: when the AI allowance is used up, people get the existing verified guidance, which already has translations. No new text is needed there.

## 3. Security status
**Resolved**
- The native platform header no longer skips the bot check when Phase 4 is on.
- Admin MFA now covers every admin API.

**Device identifier**
- **Not resolvable without fingerprinting.** The device ID only ever limited sign-ups to 2 per device per day. Changing or removing the ID gets around that limit, but it never gives anyone extra access.
- It is now treated purely as a hint for owner review. It is never used as proof of identity or to link accounts automatically.
- The real protections are on the server:
  - email verification is required before any use;
  - disposable email addresses are blocked;
  - the bot check runs on the web;
  - the network limit applies;
  - allowances are per account, with owner review of linked accounts.
- No extra blocking was added for households, shared networks or VPN users.

**Still outstanding**
- **Bot check off in preview.** `TURNSTILE_SECRET_KEY` is empty in preview, so preview has no bot check at all. Production must have the keys set; please confirm with Emergent Support.
- **No secure native-app check.** Properly verifying the native app (Apple App Attest / Google Play Integrity) needs new infrastructure, so it wasn't built.

## 4. Admin authenticator setup (your steps)
1. **Turn on your authenticator.** Sign in as the admin, then go to **Settings → Two-step sign-in**. Choose "Use an authenticator app (stronger)", then "Show QR code". Scan it with Google Authenticator, Microsoft Authenticator or Apple Passwords, enter the 6-digit code and press "Turn on".
2. **Save your recovery codes.** A "Save your recovery codes" box appears once. Write the codes on paper or store them in a password manager. Keep them away from your phone and not in email.
3. **Test recovery.** Sign out, then sign in again. At the 6-digit prompt, enter **one recovery code** instead of a code. Each code works only once, and the "recovery codes left" count will drop by one. Afterwards, check that a normal authenticator code also works.
4. **Sign out other sessions.** In the same card, use "Sign out other devices", or "Sign out all devices" to sign out everywhere.
5. **Make the authenticator mandatory for admins.** There is no on-screen switch. It is one admin request, `POST /api/admin/security/admin-totp-required` with `{"enabled": true, "code": "<current 6-digit code>"}`. It refuses to turn on unless your own authenticator is set up and the code is correct, so you can't lock yourself out. Do this only after step 3; I can run it for you in preview when you ask.
6. **What it protects.** Once on, admins without an authenticator get a 403 on every admin endpoint (all `/admin/*` plus the Control Centre APIs), not just in the interface.
- I have not switched it on.
- Passkeys are not built, and sign-in was not migrated.

## 5. Final test results (software tests, not legal AI quality)
- Backend: 48 passed across phase4, phase3_final, document-tools privacy and privacy fixes.
- New checks cover:
  - no silent lighter analysis;
  - a confirmed lighter analysis is charged at most what was confirmed;
  - the native header can't skip the bot check;
  - subscription wording;
  - Yearly gets 600 units every month.
- Browser tests (iterations 72, 73 and 74), all with AI and payment requests blocked; 0 attempts were caught by the block:
  - the subscription wording is correct with the layout unchanged;
  - cancelling in Ask Lex sends nothing;
  - restricted text is held on the device with no request sent;
  - cancelling Will generation sends nothing;
  - the admin allowances card renders.
- After iteration 74, two fixes were checked by API response only, not re-run in the browser: the "Existing subscribers" footnote (`/plans/allowances` now returns it) and the Will cancel message shown as information.
- **Not validated**
  - Case Review: no screen calls it, so customers can't reach it. It is covered by the confirm rule only.
  - The fallback when streaming fails (`/lex/chat`) uses the older routing; Phase 3 reasoning levels are not applied there.
  - Stopping an answer that has already started (the answer is charged once and saved; this wasn't re-tested here).
  - The older test suites that call the live preview over HTTP (firm login limits, privacy delete, Stripe price audit, emergency suite) are blocked by the no-paid-call guard, so those flows stay untested.
- None of this measures legal answer quality. That evidence remains the Phase 3 benchmark.

## 6. Financial reconciliation (estimates, not invoices or profit)
- **Precise cost per unit.** The assumed mix is 40% straightforward, 45% moderate, 13% complex and 2% advanced, at £0.027 / £0.050 / £0.091 / £0.30, giving **£0.051130 per answer**. That answer averages 2.06 units, so each unit costs **£0.024820**. With the **30% uncertainty contingency**, that is **£0.032266 per unit**.
- **Why Phase 5 differed.** The first Phase 5 report rounded the per-answer cost to £0.050 (giving £0.0243 and £0.0316 a unit). Phase 4 used "1 unit ≈ £0.025" with no contingency. The figures below replace both.
- **Yearly fee.** Calculated on **one** £319.99 payment: 1.5% + 20p = **£5.00 a year**. Plus fee £0.50 and Pro fee £0.72 are per monthly payment.
- The earlier "£26.66 a month" was a rounding label; £319.99 ÷ 12 = £26.67. The Phase 3 net figure for Yearly (£21.80) already matches the single annual payment. Pro's net with VAT corrects from £28.44 to £28.43.

| Plan | Net per month, no VAT | Net per month, 20% VAT | Full allowance cost (with contingency) | Contribution at full use, no VAT / VAT |
|---|---|---|---|---|
| Plus | £19.49 | £16.16 | £9.68 (300 units) | £9.81 / £6.48 |
| Pro | £34.27 | £28.43 | £19.36 (600 units) | £14.91 / £9.07 |
| Yearly | £26.25 | £21.80 | £19.36 | £6.89 / £2.44 |

- Free at full use costs £0.97 a month. The internal backstop is £1.50.
- Light use (10% of the allowance) and typical use (40%) scale those costs down.
- These figures are an **estimated subscription contribution, not net profit**.
- **Not included:**
  - hosting and the database;
  - Emergent platform and development credits;
  - search (about £0.006 a search);
  - voice, transcription and translation;
  - letters and documents beyond the unit weights;
  - emergency AI (up to 10 a month, about £1.18 per heavy user);
  - hardship units (up to 300 × £0.032 = £9.68 per grant);
  - legacy or unlimited accounts;
  - refunds and chargebacks;
  - support, legal review and insurance;
  - Stripe Billing or other add-on fees.
- Weights of 4 (complex) and 12 (advanced) are slightly more cautious than the cost ratios measured in Phase 3 (3.5 and 10).

## 7. Privacy status
- **Restricted-data safeguard:**
  - **Preview: on** (switched on in this closeout).
  - **Production: very likely off.** No flag record has ever been created there, and production runs code from before Phase 3/4. This can't be checked from preview.
  - Releasing the new code turns it on by default.
- Sensitive-data processing stays unavailable: uploads are held, health and criminal details are held on the device and on the server, and Phase 2 stays off for real documents.
- **The US backend** needs an assessment of the contract, transfer and data-protection arrangements (Clause 4.6). Its location alone doesn't make it lawful or unlawful.
- **Earlier weaknesses that may have exposed customer information.** These are technical findings for your own assessment. I looked at no customer content.
  1. Frontend Sentry had `sendDefaultPii: true`, so error reports could include IP address, cookies and request data, sent to Sentry (US).
  2. PostHog analytics could run before consent, and session recording could capture what people typed on screen.
  3. Plaintext copies of encrypted chat, transcript and witness text sat in `case_items.preview`. There are 49 records in this database (count only), some of which look like production data. They could be read by anyone with database access; there is no evidence of outside access.
  4. Search queries used to send unredacted personal details to the search provider. They are now minimised.
- **Urgent privacy fix, ready for your approval and not deployed:**
  - `releases/privacy_fix/privacy_fix_v2_against_cf0100b.patch` (Sentry, PostHog/consent, preview encryption on save, query minimisation);
  - `restricted_guard_default_on.patch`;
  - `encrypt_case_previews.py` (dry run by default, idempotent, checks each record against a hash, never prints content). **Not run.**

## 8. Production release checklist
**Your action**
- [ ] Approve the commercial configuration: allowances, `apply_paid`, the Free backstop, emergency 3 a day / 10 a month.
- [ ] Set up the admin authenticator, save and test recovery codes, then switch on mandatory admin MFA.
- [ ] Approve the historical preview encryption (run on the production database only after a backup).
- [ ] Arrange the remaining translations listed in section 2.
- [ ] Give final release approval, the release order, and a named rollback owner.

**Emergent Support's action**
- [ ] Written Clause 4.6 clarification: data processing, sub-processors and US hosting.
- [ ] Confirm the production backup for this project, the retention period, point-in-time restore, and costs.
- [ ] A tested restore into a separate, isolated environment.
- [ ] Recovery of the encryption key (`AA_DATA_KEY`) and deployment secrets, including that the Turnstile keys are set in production.

**External professional review**
- [ ] Privacy and legal review, including the earlier weaknesses in section 7, whether they need to be notified, and the data protection impact assessment.
- [ ] International data-transfer arrangements: the UK addendum or IDTA, and the transfer risk assessment.

**Engineering (preview, before release)**
- [ ] Essential checks still open: the streaming fallback route, stopping an answer mid-stream, and the live-HTTP legacy suites run against a non-production test environment.
- [ ] Controlled release: deploy, set the flags, run the smoke tests (login, usage notice, confirm and cancel, emergency guidance, admin card, checkout page loads with no charge), and watch spend alerts and `p4_events` for 48 hours.
- [ ] Rollback:
  - Switch features off with flags (`phase4.enabled=false`, `restricted_data_guard` stays on).
  - Roll back code separately from restoring the database; restore data only from backup.
  - Stripe is never touched.

## 9. Recommended release sequence
1. Privacy fix: v2 patch plus the safeguard on by default.
2. Legal-accuracy fixes.
3. Phase 1.
4. Phase 3.
5. Phase 4/5 with paid limits off: Free units, wording, admin card.
6. Only after review, the historical encryption.
7. Optionally, `apply_paid`.

Phase 2 stays disabled throughout.


## Addendum — final pre-launch corrections (Nov 2026, preview)
- **Fallback route.** `/lex/chat` now runs the exact streaming pipeline and collects the result. That keeps Phase 3 routing, the legal safeguards, the restricted-data screen, units, the request lock and confirmation. If no verified answer is produced, it returns 503 rather than a different analysis. The old buffered pipeline was removed.
- **No double processing.** The app no longer re-sends when the stream is refused (4xx) or after the server has accepted the request; in that case it shows `lexInterrupted`.
- **Confirmation on every route.** Advanced or complex analysis can't run on routes without a cost pop-up (such as voice) unless the customer confirmed. A lighter analysis runs only when the customer accepted that offer (`reduced_ok`).
- **Subscription wording.** Pro and Yearly show their current advanced-reasoning entitlement: up to 30 or 50 a month.
- **Native sign-up message.** It names only the sign-in options that are switched on.
  - Apple web sign-in is off (`APPLE_WEB_SIGNIN_ENABLED` is not set), so today only Google is named.
  - The app has no native Apple sign-in.
- **Tests.** Backend: 55 passed (mocked). Browser (iteration 75), all Lex routes mocked:
  - **passed:** footnote, Will cancel shown as information, fallback runs once, a refusal is not re-sent, reloading mid-answer sends nothing new;
  - **failed:** the Apple button is absent because it is switched off.
