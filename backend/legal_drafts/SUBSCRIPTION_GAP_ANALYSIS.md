# Subscription rules from 1 January 2027 — what the App already does, and the gaps
**Update 22 Dec 2026: gaps 1, 3, 5 and 8 are now built in preview (not deployed).** Gap 12 (courtesy reminders for contracts made before 2027) was not approved and is not built.
**Laws checked:**
- DMCC Act 2024 Part 4 Chapter 2, commenced by SI 2026/1365.
- Consumer Subscription Contracts (Cancellation and Information) Regulations 2026 (SI 2026/1275).
- Government guidance of 10 December 2026.

**Scope:** these rules apply only to contracts entered into **on or after 1 January 2027**. Contracts made earlier stay under the Consumer Contracts Regulations 2013, plus the Consumer Rights Act 2015 for all contracts.

**Plans covered:** Plus, Pro and Pro Yearly (all auto-renew). Top-up passes and gifts do not auto-renew, so they are outside these rules. Trial and complimentary access never converts to a paid plan automatically, so no "free trial" rules apply today.

| Requirement | What the App does now | Gap | Work needed |
|---|---|---|---|
| **1. Key information before payment**, all together, before the buy step | A "Before you subscribe" pop-up is shown before Stripe Checkout and records the "start now" request with a time. It covers auto-renewal, the 14-day right, how to cancel, reminder timing, and the Pro Yearly price with its monthly equivalent. | The pop-up does **not** state, for the plan chosen: its own price and how often it is charged (it is only on the plan card, not shown with the rest), that there is no minimum term, the minimum total owed (one period's price), that no notice is needed to end the plan, Pro Yearly's 14-day right after each renewal, or a link to the full information. | **Small:** make the pop-up text depend on the plan chosen and add a link to the Terms. Translate it into all 11 languages. |
| **2. Full information before the contract**, made available through a clear link | The Terms link is on the website and in onboarding. | The current Terms lack the trader's address, the complaints procedure and a statement of Consumer Rights Act rights. Terms v2.0 adds all three. There is no direct link from the payment pop-up. | Covered by publishing v2.0, plus the link above. |
| **3. Durable copy after purchase**, before the service starts | A "Your subscription: key terms" email is sent after checkout. | It doesn't include the price and frequency, the minimum total, the reminder timing, Pro Yearly's renewal right, the trader's address, or the complaints procedure. | **Small:** extend the email text. |
| **4. Final buy step must clearly say the customer will pay** | Stripe Checkout in subscription mode shows a "Subscribe" button. | None found. Check it once on a phone. | — |
| **5. Reminders** | Built and scheduled daily, for contracts from 1 January 2027 only. Monthly plans get a reminder 7–3 days before the last renewal in each 6-month period. Pro Yearly gets reminders 28–21 days and 7–3 days before renewal. The reminder states the amount, date, previous amount, minimum owed, how to stop and the deadline. Each reminder is recorded. | There is no automatic **retry or alert** if an email fails (it is only marked "not sent"). Failing to send a reminder gives the customer a right to cancel with a refund. | **Small:** alert you, and retry the next day, when a required notice fails. |
| **6. Easy online cancellation** | One-step cancel in Settings and the plan screen, the Stripe portal, or email. Giving a reason is optional. | None found. | — |
| **7. Cancellation confirmation** | Sent for every cancellation, in-app or through the portal, with the end date and that nothing more is owed. | None found. It goes out by email (durable). | — |
| **8. 14-day right for new contracts** | When a customer cancels within 14 days, a case opens in the Control Centre with the refund amount worked out. Automatic refunds are **off**, so you decide each case. | **(a)** A customer who cancels in-app within 14 days only stops renewal. There is no clear "cancel now and get my 14-day refund" choice, so their intention has to be confirmed by hand. **(b)** There is no visible 14-day **deadline** for paying the refund on each case. **(c)** An email cancellation is entirely manual. | **Medium:** add a 14-day choice to the in-app cancel screen (cancel now with the calculated refund, or keep access to the end of the period), and show the refund deadline on each case. Refunds would still need your approval unless you switch automation on. |
| **9. Refund calculation** | Full refund if there was no "start now" request. Otherwise the price minus the days used (days used ÷ days in the period). Refunds go back to the original card through Stripe. | Matches the rules for a service contract. The proportionate charge depends on the "start now" request and the information given, both of which are recorded. | — |
| **10. 14 days after each Pro Yearly renewal** | Built: a separate notice on the first day, refund worked out as the unused part, and the Control Centre case. | The notice must contain nothing else. It is a separate email, so this is met. | — |
| **11. Renewal payment timing** | Stripe charges at the start of each period. | None found. | — |
| **12. Contracts before and after 1 January 2027** | The rules applied follow each subscription's start date. Plan changes keep the original contract; re-joining starts a new one. | Guidance recommends the same treatment for existing contracts as good practice; earlier contracts currently get no reminders. | **Optional:** send the same reminders to existing contracts as a courtesy. |

## Work I recommend (not started; needs your approval)
1. **Before 1 January 2027:**
   - Make the pre-payment pop-up show the chosen plan's details, plus a link to the Terms (item 1).
   - Extend the after-purchase confirmation email (item 3).
2. **Next:**
   - In-app "cancel within 14 days with refund" choice and a refund deadline on each case (item 8).
   - Alert and retry when a required notice fails (item 5).
3. **Optional:** reminders for existing contracts as a courtesy (item 12).

None of this changes prices, entitlements, Stripe products or payment arrangements.
