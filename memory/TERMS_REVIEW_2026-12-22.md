# Terms & Privacy reconciliation — 22 Dec 2026 (READ-ONLY, nothing changed or published)
Sources: in-app onboarding Terms = server.py TERMS_BODY_EN (+ TERMS_SUMMARIES, 10 languages) via GET /api/legal/terms;
website = public/terms.html (v1.5, 2026-10-14) and public/privacy.html (v1.1.1, 2026-05-28); MarketingSite.jsx (unrouted copy).
Earlier proposals: memory/TERMS_PROPOSED_CHANGES.md, memory/TERMS_PROPOSED_FULL.md — never published (confirmed live run bdb98ea5: "Proposed Terms 6c/6d NOT live").

| # | Topic | In-app Terms (onboarding) | Website | Actual behaviour |
|---|---|---|---|---|
| 1 | Effective date | Shows TODAY's date (TermsScreen uses new Date()) | terms v1.5 2026-10-14; privacy v1.1.1 2026-05-28 | No fixed version date |
| 2 | Free allowance | 6a "2 lifetime Lex questions" | terms.html "30 usage units a month" | 30 units/month (phase4 on) |
| 3 | Pauses | 6a one-hour pause / until midnight | same | Paid pauses off (paid_limits_effective_at None, apply_paid false); paid = owner notification only. Still active for all: 8 msgs/min burst block, duplicate-message block; Free site-wide brake (Free AI paused to midnight if total Free spend high) |
| 4 | Cancellation | 6 "at least 24 hours before renewal" | "at least 24 hours before"; 14-day right; "waive the cooling-off right" after use | Cancel any time in-app (no 24h limit), access to period end; 14-day check opens statutory case; AUTO_REFUNDS_ENABLED=False (director decides) |
| 5 | Disputes | 16 mandatory ICC arbitration + class-action waiver; 15 E&W exclusive | E&W courts, "unless your local consumer-protection law provides otherwise" — no arbitration | — |
| 6 | Liability cap | £50 or 3 months' fees | £100 or 12 months' fees | — |
| 7 | Retention after deletion | Privacy E "up to 24 months after deletion request" | "permanently erased within 30 days"; billing anonymised after 6 years | Immediate erasure (account_erasure.erase_user); failed steps retried by sweeper; usage/cost/gift/audit records kept anonymised; database backup retention not verifiable from code |
| 8 | Translations | Hand-written 11-point SUMMARIES, not translations; omit 6a, 24h, retention; still state arbitration + class waiver; English stated authoritative | — | — |
