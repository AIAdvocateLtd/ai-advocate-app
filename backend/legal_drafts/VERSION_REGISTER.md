# Terms version register and publication process (DRAFT — nothing published, sent or invalidated)

## Register
| Document | Version | Status | Publication date | Effective date | Notification date | Archived copy |
|---|---|---|---|---|---|---|
| **In-app Terms + Privacy summary** | unversioned (2026) | **Current** | not recorded | **Not recorded.** The screen shows the date it is viewed (a display fault, fixed on publication of v2.0) | — | Snapshot to be saved on publication of v2.0 |
| **Website Terms** | v1.5 | **Current** | 14 Oct 2026 | 14 Oct 2026 | — | Git history |
| **Website Privacy Policy** | v1.1.1 | **Current** | 28 May 2026 | 28 May 2026 | — | Git history |
| **In-app translated summaries** (10 languages) | unversioned | **Current** | — | — | — | Git history |
| **Terms of Service** | **2.0** | **Draft** | [on approval] | [notification + 14 days] | [on approval] | — |
| **Privacy Policy** | **2.0** | **Draft** | [on approval] | same as Terms | same | — |
| **Translated summaries** | **2.0-S** | **Draft** | with v2.0 | with v2.0 | — | — |

## Customer acceptance — current position and proposal
- **Today:** acceptance is stored only on the customer's device (`aa_terms` in local storage). No version, date or account record is kept on the server.
- **Proposed (needs approval; not built):**
  - Record each acceptance on the server in a `terms_acceptances` collection: user, version, date and time, and language.
  - New customers accept v2.0 at sign-up.
  - Existing customers are bound after the 14-day notice and continued use, as allowed by clause 19 of the current Terms.
  - Existing customers see a one-time "Updated Terms" acknowledgement in the App. This **never blocks** the App, Emergency Rights or cancellation.

## Publication steps (after the director approves the final wording)
1. Fill in the registered office address and the confirmed retention facts (see the end of the Privacy Policy draft). Choose the clause 12 option.
2. Archive the current versions as fixed copies: the in-app text, terms.html v1.5 and privacy.html v1.1.1.
3. Publish v2.0 in one change everywhere it appears:
   - In the App: server `TERMS_BODY_EN` and the 10 translated summaries.
   - On the website: `terms.html` and `privacy.html`, plus `MarketingSite.jsx` (not linked on the live site, but updated for consistency).
   - The Terms screen shows "Version 2.0 · Effective [date]" instead of today's date.
4. On the same day, send the customer notice (`CUSTOMER_NOTICE_v2.0_EN.md`) and record the notification date. The effective date is 14 or more days later.
5. Until the effective date, existing customers remain under the current Terms. Clauses that already favour customers (removal of the 24-hour rule and of arbitration) are honoured from publication.
6. Update the register and keep previous versions available on request.

## Legislation checked (22 Dec 2026)
| Status | Law | What applies |
|---|---|---|
| **In force now** | Consumer Contracts Regulations 2013 | 14-day cancellation. A proportionate deduction is allowed only if the customer expressly asked for an immediate start and was told about the right to cancel. If the information was not given, the period is extended by up to 12 months. |
| **In force now** | Consumer Rights Act 2015 | Reasonable care and skill (s.49), which cannot be excluded (s.57). Unfair and non-transparent terms are not binding on consumers (Part 2, s.62 and s.68). |
| **In force now** | Arbitration Act 1996 s.91 | Pre-dispute consumer arbitration clauses are automatically unfair for claims up to £5,000. |
| **From 1 January 2027** | DMCC Act 2024 Part 4 Chapter 2, commenced by SI 2026/1365 (made 15 Dec 2026), and the Consumer Subscription Contracts (Cancellation and Information) Regulations 2026, SI 2026/1275 (made 3 Dec 2026) | Applies only to contracts entered into on or after 1 January 2027. Requires key pre-contract information on the payment screen, a durable-medium copy after purchase, and reminder notices (every 6 months for monthly plans; two before yearly renewals). Also requires a 14-day renewal cooling-off period for renewals onto 12 months or more, with a separate cooling-off notice. Further requirements: online exit, end-of-contract notices, and a refund within 14 days, less a proportionate amount for services already supplied. |
| **From 1 January 2027** | Government guidance published 10 Dec 2026 | The initial cooling-off right cannot be waived for mixed digital content/service contracts, but a proportionate amount is payable where express consent and the correct information were given. Government guidance recommends the same protections for earlier contracts as good practice. |

**What the App already does for the 2027 rules (in code):**
- **Pre-checkout notice:** shown before payment, with a timestamped record of any express immediate-start request.
- **Reminders and cooling-off notices (daily scheduled task):** reminder windows of 28–21 and 7–3 days before yearly renewals, and 7–3 days before monthly renewals every 6 months. A renewal cooling-off notice is sent for yearly renewals.
- **Cancellation:** end-of-contract emails, and online cancellation in a single step.
- **Refunds:** automatic statutory refunds are **switched off**, so you decide each case in the Control Centre.

**Not verified here:** that the Stripe Checkout page meets the "key information all together" requirement on every device. Check it once on a phone before 1 January 2027.
