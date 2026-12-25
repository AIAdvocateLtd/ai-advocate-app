# Phase B — final decisions pack (25 Dec 2026, preview only; nothing deployed, sent or switched on)

## 1. Privacy decisions for the director (nothing decided on your behalf)
1. **Deletion-ledger incident (INCIDENT_2026-12-deletion-ledger.md):**
   - Decide whether this is reportable to the ICO. If you do report, the 72-hour window runs to about 27 Dec 2026, 12:20 UTC (from when we became aware).
   - Decide whether the 2 genuine production customers need to be told. Their records held only account IDs and dates, and they are now protected.
   - The incident stays open until Emergent answers Support questions S1–S4 below.
2. **Long-term memory activation:**
   - Approve the DPIA (PHASE_B_DPIA_DRAFT.md) and its lawful basis (consent: explicit opt-in, nothing preselected).
   - Approve the retention rule: notes live only while their source conversation exists, and are erased with the account.
   - Approve the Privacy Policy wording, then separately approve switching memory on in production.
3. **Deactivated accounts:** choose a maximum dormancy period. Today a deactivated account is kept until the customer signs in again or deletes it. One option is permanent deletion after 24 months, with a 30-day warning email.
4. **Clear My Data scope:** confirm that solicitor-engagement threads (shared with the firm) may stay after Clear My Data. Permanent deletion does remove them.
5. **Retention wording for the Privacy Policy:**
   - payment and tax records: 6 years, anonymised
   - deletion records: 400 days, IDs and dates only
   - AI usage cost records: anonymised
   - security log: kept after Clear My Data
6. **Translations:** the account-option texts in the 10 non-English languages are machine-translated and should be reviewed by native speakers before release.
7. **Clause 4.6:** this restriction stays in force. Any change waits for Emergent's written answer (S8).

## 2. Consolidated Emergent Support questions (one message; supersedes PHASE_B_RELEASE_PREP.md §A)
S1. **Storage separation:** are the object-storage namespaces for this job's preview and production deployments separate, or shared because they use the same key? Can either environment read or overwrite the other's objects?
S2. **Separate credentials:** can we have a separate storage credential or namespace per environment?
S3. **Object versions:** are earlier versions of an overwritten object kept? If so, for how long, and can they be purged? (This concerns the retired shared object `deletion-ledger/accounts.json`.)
S4. **Access to the shared object:** apart from our two app environments, could any other party or process have accessed that object?
S5. **Backups:** what is the maximum retention of production database backups, who can trigger a restore, and are we notified when one happens?
S6. **Data location:** in which region are the database, logs, backups and object storage held?
S7. **Provider retention:** how long do Emergent and each AI provider keep Universal Key prompts and responses? Do zero-retention or no-training terms apply? Please also send the DPA, subprocessor list and UK international-transfer mechanism.
S8. **Clause 4.6:** what contractual and technical safeguards would allow processing of special-category, criminal-offence or other restricted data, if that is ever wanted?
S9. **Own provider keys:**
   - Can we use our own Anthropic, OpenAI and Google keys in production, and are there extra fees?
   - Are routing, extended thinking and reasoning settings preserved with our own keys?
   - Is prompt caching passed through, with the discount applied and reported?
S10. **Spend monitoring:** can AI provider spend be seen separately from development and hosting credits?
S11. **Emergent for ChatGPT:**
   - Does it support existing jobs?
   - Can it be limited to read-only access, or to one job?
   - Does it use the same credits?
   - Can it deploy, or reach production data?
(The OpenAI "Sign in with ChatGPT" draft in PHASE_B_RELEASE_PREP.md §B is unchanged and still unsent.)

## 3. Release contents awaiting approval (preview)
- **Verified-rule confidence (all areas):**
  - When Lex is given a rule marked VERIFIED BY THE APP, the editor and independent-reviewer passes now see that rule and the app-calculated dates.
  - Claims resting on that rule are labelled "Current law (verified by the app on legislation.gov.uk)".
  - Sentences casting doubt on the rule are removed. Sentences naming another Act, and fact checks, are kept.
  - Memory no longer stores or recalls Lex's views on legal rules or rule-derived deadlines.
  - Dates are calculated, never hard-coded.
- **Deadline calculation:** "My employment ended on …" is now recognised as the dismissal or termination date. Before, the app made no deadline card for it.
- **Account options:**
  - Clear My Data (type CLEAR plus identity check; account and billing continue)
  - Deactivate (identity check; signed out everywhere; reminder and review emails paused; a paid plan stops renewing at the end of the period; signing in again reactivates)
  - Permanently Delete (type DELETE plus identity check; Stripe cancelled; irreversible)
  - Identity check: your password, or an emailed 6-digit code for Google or Apple accounts.
- Everything else (layout, sidebar, exports, calendar, strategic reasoning switch, memory choice) is unchanged from the previous report.
