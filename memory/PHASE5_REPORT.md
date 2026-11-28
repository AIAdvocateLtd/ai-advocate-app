# Phase 5 — Final Security, Validation & Release Preparation (PREVIEW ONLY)
Date: Nov 2026. Nothing deployed. No production data, Stripe settings, live subscriptions or paid AI used.

## Built / changed in preview
- Plans (phase4.py): Free 30, Plus 300, Pro 600, Yearly 600 units **every calendar month** during the annual term. Prices in code checked: £0 / £19.99 per month / £34.99 per month / £319.99 per year billed once a year. Paid limits stay staged (apply_paid off) until the owner switches them on. Legacy and current paid customers keep their current terms.
- No surprise downgrade: if the full advanced analysis costs more units than you have left, Lex now offers a confirmed lighter analysis and says so clearly ("not as comprehensive"). If you don't have enough for even that, it shows a renewal message and charges nothing. The charge never goes above the confirmed units (charge_level honours units_ok).
- Ask Lex cancel path rebuilt so an error can't let the question send anyway. A critical bug was found and fixed here (iteration 72). Retest passed (iteration 73).
- Confirmation for tools that cost 4 or more units (Case Review, Will generation). An axios interceptor uses the existing confirm pop-up. If you cancel, nothing is sent and no units are used.
- Usage messages are added as i18n keys (usageConfirmAdvanced/Reduced/Insufficient/Tool/Cancelled…). **They show in English in the other 10 languages for now.** The existing i18n_translate.py script needs a small paid AI run, which is not approved.
- Business Control Centre → Customers → new "Shared free allowances" card (AdminAllowances.js):
  - usage and estimated spend (free, emergency, hardship);
  - correct price guide;
  - suspected-duplicate groups showing only signals that aren't sensitive;
  - manual Link, Unlink and Restore;
  - hardship grant (1–300 by email) and revoke.
  - No legal content is shown. Admin-only, and every action is logged to p4_events.
- Hardship: the total per account per month is capped at 300 units, so grants can't stack past the cap. Revoke endpoint added.
- Emergency AI (3 a day, 10 a month) is counted per linked allowance group, so confirmed duplicate accounts can't multiply it. Emergency guidance that doesn't use AI stays unlimited.
- Registration hardening (a fix in proportion to the risk, no fingerprinting or paid service): a request claiming to be the native app can't skip the bot check more than 2 times per network per 24h. After that it gets 429. The signup records signup_bot_check. The device ID is now treated only as a hint.
- Tests: test_phase4.py has 17 checks, all passing. The no-paid-call guard is kept.

## Login security review (read-only, nothing switched on)
- Already in place: TOTP authenticator app, email codes, recovery codes, Google/Apple sign-in, session revocation, guarding against repeated guesses, and an admin MFA enforcement switch (admin_totp_required).
- JWT sessions last 30 days. Shortening admin sessions is recommended.
- The admin MFA switch should be turned on only after the owner has set up an authenticator, saved recovery codes and tested a recovery. That is not done.
- Passkeys are not supported. They would need a migration that isn't approved, so they are not built.

## Financial model (estimates, not invoices)
- Cost per unit is £0.0243 (assumed mix: £0.050 per answer ÷ 2.06 units). With a 30% buffer for uncertainty it is **£0.0316**.
- Net monthly revenue after Stripe fees (assumed 1.5% + 20p):

| Plan | Net per month, no VAT | Net per month, 20% VAT | Cost if the full allowance is used | Contribution at full use, no VAT / VAT |
|---|---|---|---|---|
| Plus | £19.49 | £16.16 | £9.48 | £10.01 / £6.68 |
| Pro | £34.27 | £28.44 | £18.95 | £15.32 / £9.49 |
| Yearly (£319.99 upfront ÷ 12) | £26.25 | £21.80 | £18.95 | £7.30 / £2.85 |

- Light use (10%) and typical use (40%) cost about 10% and 40% of the full-use figure.
- Free account at full use: £0.95 a month (the backstop is £1.50).
- Emergency AI at the maximum 10 a month: about £1.18 per user.
- Hosting, development and Emergent credits are not included. Real invoices are not available.
- Legacy unlimited accounts are an open-ended risk until their terms are reviewed.

## Not done / needs owner decision
1. Subscription modal wording is out of date: "2 free Lex questions (lifetime)" and "Deep Think — 50/month" for Yearly Pro. It needs approval to change the subscription screen. Suggested wording: "30 usage units every month" and "600 usage units every month".
2. Translation of the new usage messages (small paid AI run).
3. Historical plaintext previews: releases/privacy_fix/encrypt_case_previews.py is prepared and idempotent. It must not be run without owner approval and a confirmed backup.
4. Emergent Clause 4.6 clarification, legal/privacy review, US backend location, a backup/PITR restore test, key recovery, and final commercial approval. **These block production.**
5. Phase 2 stays disabled for real documents. Uploads (voice, photos, documents) can't be screened on the device before they are sent, so they stay unavailable for restricted use.
6. Scottish/NI checks were kept to the existing regressions from earlier phases. No new paid AI tests.
7. Older live-server/event-loop test suites are still not reliable. They are not part of the routine safety tests.

## Release plan (do not execute without approval)
Order: privacy fixes → legal accuracy → Phase 1 → Phase 3 → Phase 4/5 (shared units, Control Centre). Phase 2 stays off.
1. Before release: backup verified, secrets present, flags set (phase4 enabled, apply_paid off, restricted_data_guard configured).
2. Smoke tests: login, usage notice, confirm/cancel, emergency guidance, admin card, checkout page loads (no charge).
3. To turn off: set feature flag phase4.enabled=false. Usage goes back to the old behaviour with no code rollback. Rolling back code is separate from restoring the database (use a PITR restore only for data).
4. Monitoring: daily spend alerts, p4_events, Sentry (cleaned of personal data).
5. Customer release note (draft): "Lex now uses one monthly allowance of usage units that renews each month. Bigger analyses tell you the cost first, and you can always cancel. Emergency rights guidance stays free and unlimited."
