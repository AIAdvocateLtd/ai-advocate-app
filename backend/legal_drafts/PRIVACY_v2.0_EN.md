# AI Advocate — Privacy Policy
**Version 2.0 — DRAFT for the director's approval. NOT published.**
Publication date: [set on approval] · Effective date: [same as Terms v2.0] · Replaces: website Privacy Policy v1.1.1 (28 May 2026) and the in-app "Privacy Policy (summary)".
English is the authoritative version. This draft was prepared with AI assistance. It has not been reviewed by a solicitor.
Items in [square brackets] are facts that must be confirmed before publication.

---

**1. Who is responsible for your data.** AI Advocate Ltd (company number 16612244, registered in England and Wales; registered office 20–22 Wenlock Road, London, England, N1 7GU) is the data controller. ICO registration: ZC158457. Contact: privacy@aiadvocate.co.uk or support@aiadvocate.co.uk. Data protection contact: dpo@aiadvocate.co.uk.

**2. What we collect.**
- **Account data:** your email address, your name, a hashed password (bcrypt), your country, legal jurisdiction, language, and your optional answer to "How will you use AI Advocate?" (Personal, Business, Both or Skip). This answer is used only for counts in aggregate and does not change your plan.
- **Your legal content:** your messages to Lex and Lex's answers, cases, letters, notes and documents. These are encrypted in our database. Digital PDF and Word documents are read on your device, and only the text is sent. Reading of photos, scans and voice recordings is currently paused.
- **Vault:** items are encrypted on your device with your PIN, and we cannot read them.
- **Billing:** your plan, Stripe customer and subscription references, payment status, and records of any refunds and cancellations. Card details are held by Stripe only.
- **Usage and safety data:** usage-unit counts, estimated AI cost per request, error logs, security events, records used to limit free-account creation, and records of messages sent very quickly or repeated (kept for up to 1 hour).
- **Emergency SOS:** your location, only when you trigger it yourself.
- **Analytics:** anonymous product analytics and crash reporting, only with your cookie consent.

**3. Why we use it (UK GDPR Article 6).** To provide the App (contract). To prevent fraud and abuse (legitimate interests). Analytics (consent). Emergency SOS (vital interests). Tax and billing records (legal obligation). Where your content reveals special-category information, such as health information, we process it only to provide the service you asked for, under your explicit consent (Article 9(2)(a)) [confirm with solicitor].

**4. Who processes it for us.**
- **AI models and the AI gateway:** Anthropic (Claude), OpenAI and Google (Gemini), reached through our hosting provider Emergent's AI gateway.
- **Web search for legal sources:** Tavily, which receives your query text only.
- **Payments:** Stripe.
- **Hosting and database:** Emergent (managed cloud and MongoDB).
- **Email:** Resend, through Emergent.
- **Error monitoring:** Sentry.
- **Analytics:** PostHog, with consent only.
- **Optional sign-in:** Google or Apple.
We do not sell your data. Data may be processed outside the UK, for example in the United States and India (Emergent states that it processes data in those countries) [confirm the production hosting and backup region with Emergent]. We rely on the UK International Data Transfer Agreement / Addendum or the UK–US data bridge where applicable [confirm for each processor].

**5. How long we keep it.**
| Data | Where | How long |
|---|---|---|
| **(a) Your account and legal content** | Active application database | While your account is open. Items you delete from a case go to Recently deleted and are permanently removed after **30 days**. Vault items wiped with the panic control are removed after **24 hours**. |
| **(b) Deleting your account** | Active application database | When you delete your account in Settings, any paid subscription is cancelled. Your personal data and legal content are then **deleted from the active database straight away**. If any step fails, it is retried automatically about every 6 hours until it completes. Case documents are also cryptographically shredded, so stored copies cannot be read. |
| **(c) Backups** | Hosting provider | Our provider keeps encrypted backups of the whole database on a fixed schedule: hourly and daily copies for 7 days, weekly for 4 weeks, and monthly for up to 12 months. Point-in-time recovery covers 7 days. Data cannot be removed from an individual backup. Deleted data therefore remains in backup copies until they expire, **at the latest about 12 months after deletion** [confirm frequency and maximum retention in writing with Emergent]. Backups are used only to recover from a serious incident, never for any other purpose. If a backup is ever restored, we repeat every recorded deletion before the restored data is used (see clause 6). |
| **(d) AI providers and the AI gateway** | Third-party processors | Messages are sent to the AI provider only to produce an answer. Providers may keep request data for a limited period for abuse monitoring under their own terms, and our agreements do not allow them to use it to train their models [confirm the current retention periods for Anthropic, OpenAI, Google and the Emergent AI gateway; these are not yet confirmed in writing]. |
| **(e) Billing, tax and audit records** | Our records and Stripe | Invoices, payments, refunds and cancellation records are kept for **6 years** from the end of the financial year, as UK tax law requires. Stripe keeps its own records under its terms. |
| **(f) Usage and cost statistics** | Our records | Kept after deletion only with your identity replaced by a one-way code. These records still count as pseudonymised personal data and are kept only for financial and spending-limit accounting [set a retention period, for example 6 years in line with billing records]. Totals that cannot be linked to anyone are not personal data. |
| **(g) Emergency SOS location log** | Our records | Deleted after 30 days. |
| **(h) Email consent and unsubscribe records** | Our records | Kept, under a one-way code, as long as needed to prove we respected your choice. |

**6. Keeping deleted data out of use.** Backups are encrypted and access is restricted. When an account is deleted, its internal account ID and the deletion date are recorded on a deletion record. This record holds no name, email address or content. A copy is also kept outside the database, so restoring an older backup cannot remove it. Deleted case documents are recorded in the same way and are cryptographically shredded. If a backup is ever restored, the App repeats every recorded deletion when it starts, and then every 6 hours. A deleted account cannot sign in or be used, even before that deletion is repeated. Records that the law requires us to keep (clause 5(e)) stay in their anonymised form.

**7. Your rights.** You can access, correct, export, delete, restrict or object to the processing of your data. Use Settings for export and deletion, or email privacy@aiadvocate.co.uk. We reply within one month. You can complain to the ICO (ico.org.uk).

**8. Security.** TLS in transit. Encryption at rest of your legal content (Fernet) and of the hosting provider's storage (AES-256). Bcrypt-hashed passwords. Device-side vault encryption. Access controls. Staff and administrators cannot read your private legal content through the App's admin tools. No system is 100% secure.

**9. Children.** The App is not for anyone under 18.

**10. Cookies and local storage.** We use essential storage for sign-in, language and settings. Analytics only runs with your consent.

**11. Changes.** We tell you about material changes in the App and by email at least 14 days before they apply. Every version is numbered and dated, and previous versions are kept.

## Retention: confirmed vs awaiting written confirmation
| Item | Status | Source |
|---|---|---|
| Active-database deletion on account closure, with automatic retries | **Confirmed** | App code (account_erasure.py), tested with fictional accounts |
| Recently deleted items removed after 30 days; panic-wiped Vault items after 24 hours | **Confirmed** | App code (recycle-bin sweeper) |
| Account and case-document deletion record, copied outside the database | **Confirmed** | App code, tested by simulating a restore |
| SOS audit log 30 days; rapid-message records 1 hour | **Confirmed** | App code |
| Billing records kept 6 years | **Confirmed** | Legal requirement (HMRC); Stripe keeps its own records |
| Backup schedule (hourly/daily 7 days, weekly 4 weeks, monthly up to 12 months; 7-day point-in-time recovery) | **Published by Emergent, not confirmed in writing for this project** | Emergent documentation via Emergent Support; some versions say every 6 hours instead of hourly |
| Backup region and encryption key handling | **Not confirmed** | Emergent says data is processed in the US and India; backup region not published |
| Emergent AI gateway retention of prompts and answers | **Not confirmed** | Not documented |
| Retention and no-training terms of Anthropic, OpenAI, Google, Tavily, Resend, Sentry, PostHog | **Not confirmed for this account** | Each provider's own terms |
| "45 days after account confirmation" erasure of Emergent account data | **Applies to Emergent's own customer account (AI Advocate Ltd), not to app end-users** | Emergent documentation |

The Privacy Policy draft states only the confirmed items as facts. Everything else is in square brackets and must not be published until it is confirmed or removed.

## Facts to confirm before publication
2. **Emergent:** exact backup frequency, maximum backup retention, backup region, whether backups are purged when the hosting account closes, and AI gateway retention of prompts and responses. Emergent Support says these are not fully documented; ask support@emergent.sh in writing.
3. Current retention and no-training terms for Anthropic, OpenAI, Google, Tavily, Resend, Sentry and PostHog, and the transfer mechanism for each.
4. The removed claim "Our servers are in the EU" (privacy v1.1.1) is not verified. Emergent states US and India.
5. Retention period for pseudonymised usage and cost records.
