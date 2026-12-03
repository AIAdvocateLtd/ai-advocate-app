# Proposed Terms & Conditions changes — awaiting the director's approval (NOT yet applied)

Reviewed against the Consumer Contracts (Information, Cancellation and Additional Charges) Regulations 2013 (CCR), the Consumer Rights Act 2015 (CRA), the Arbitration Act 1996 s.91, and the DMCC Act 2024 subscription regime. This is an AI-assisted review, not solicitor advice.

## Must change (current wording is unenforceable against consumers or inaccurate)
1. **Clause 6 (refunds)**: "Cancel any time at least 24 hours before the next renewal" gives no 14-day right. Replace it with:
   > 6. Subscriptions, cancellation and refunds. Paid plans renew automatically each month (or year for Pro Yearly) until you cancel. **14-day right to cancel:** you can cancel within 14 days of first subscribing and receive a refund. If you asked for your plan to start straight away, we deduct a proportionate amount for the days you used before cancelling. **After 14 days:** cancelling stops future renewals, you keep access until the end of the period you have paid for, and no further charges are taken. Your statutory rights, including where the service is not as described or not provided with reasonable care and skill, are not affected. Any other refund is at our discretion. To cancel, use Manage subscription in Settings or email support@aiadvocate.co.uk.
2. **Clause 6a (Free allowance)**: this still says "2 lifetime Lex questions". The approved model is 30 usage units a month, renewed on the 1st. The public `/subscription/tiers` list says the same outdated thing.
3. **Clause 16 (mandatory ICC arbitration and class-action waiver)**: this is unfair under CRA Part 2 and automatically unfair for claims up to £5,000 (Arbitration Act 1996 s.91). It costs consumers money. Remove it for consumers, keeping the courts of England & Wales and "if you live in Scotland or Northern Ireland, you may also bring proceedings there".
4. **Clause 14 (indemnity for any decision based on output)**: this is likely unfair against consumers. Limit it to the consumer's breach of the Terms or unlawful use.
5. **Clause 12/13 ("AS IS", liability cap of £50 or 3 months' fees)**: CRA s.31 and s.57 do not allow excluding the statutory duty of reasonable care and skill. Add: "This does not limit your rights under the Consumer Rights Act 2015."

## Before 1 January 2027 (DMCC subscription regime)
- The commencement date is reported as **1 January 2027**. The Consumer Subscription Contracts (Cancellation and Information) Regulations 2026 were laid in **draft** on 19 October 2026. Confirm they have been made before relying on that date.
- Needed:
  - Key pre-contract information shown before payment. Partly done now in the in-app notice and the Stripe Checkout text.
  - A **reminder notice** before each Pro Yearly renewal, and every 6 months for monthly plans, sent by email (a durable medium).
  - A **renewal cooling-off period** of 14 days after a Pro Yearly renewal.
  - Cancellation by easy means, including online, in a single communication. This already exists through the Stripe portal and Settings.
  - An end-of-contract notice confirming cancellation.
- I have not built the reminder or renewal cooling-off emails; they need your approval. Yearly renewals inside 14 days are already flagged to you for a decision rather than refused.

## Already built (preview)
- Before checkout, the in-app notice explains the 14-day right and renewal terms and records the customer's express request to start now (stored with a timestamp). Stripe Checkout shows the same summary.
- Clear-cut 14-day cancellations (subscription ended, first subscription, single payment) are **refunded automatically**: full, or less the proportionate days used if the express request was recorded. Uncertain cases go to Customer Support → Cancellation refunds. Refunds that are legally due are never automatically refused.
- Statutory refunds and goodwill refunds are kept separate. Goodwill refunds always need your tick.
- No blanket 24-hour restriction is introduced.
