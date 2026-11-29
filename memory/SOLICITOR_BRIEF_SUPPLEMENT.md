# Supplement to the AI Advocate Solicitor Brief (Nov 2026)
This brings the existing brief (Admin → Settings → Solicitor Brief PDF) up to date. It is a factual technical briefing for the reviewer. It is **not** legal approval, and it doesn't replace review by a data-protection specialist.

## A. Corrections to the existing brief
| Brief says | Current position |
|---|---|
| "Anthropic … via UK/EU-hosted gateway" | Several providers (Anthropic, OpenAI, Google Gemini) are reached through Emergent's integration proxy. The backend and database run on Emergent's infrastructure, which is understood to be in the US. The gateway's location and contract terms are **unverified**. |
| "7-day free trial then …" | There is no automatic trial; trials are granted manually. The Free plan exists: 2 lifetime questions in current production, and 30 renewable units a month is proposed. |
| Document upload "OCR'd and fed into the LLM … stored encrypted in Vault" | Uploads, recordings and images are held in the new release while the privacy safeguards are pending. Phase 2 document intelligence stays off in production. The Legal Vault is encrypted on the device with a PIN. |
| Special category lawful basis "explicit consent + substantial public interest" | This needs specialist review. Consent alone may not resolve the processor or contract restrictions below. |
| Subprocessors list | Add Emergent (platform, hosting, AI proxy) and Google Gemini (text). Check the Sentry region (Germany ingest) and the PostHog region (EU host). Tavily is US-based. |

## B. Topics for review
1. **Emergent Clause 4.6.** A written clarification of the restrictions on special category and criminal-offence data is outstanding. Pending clearance, the app holds health and criminal details on the device and on the server.
2. **Special category and criminal-offence data.** Legal questions often contain these. Covered: the Schedule 1 DPA 2018 conditions, the appropriate policy document, and family-law cases (domestic abuse, children).
3. **International transfers.** US hosting and US subprocessors (Tavily, AI providers). Covered: the UK Addendum or IDTA, a transfer risk assessment and onward transfers. US location alone neither makes the transfer lawful nor unlawful.
4. **Four earlier privacy weaknesses.**
   - Sentry personal data (from 19 May 2026).
   - PostHog before consent (from 19 May 2026; session recording off and text masked).
   - Unencrypted case-file previews (from 15 May 2026).
   - Unminimised research queries to Tavily (from 21 May 2026).
   - The fixes are prepared and not deployed. Exposure categories are set out in PHASE5_CLOSEOUT.md §7.
5. **Historical unencrypted previews.** There are 49 in preview; the production count is unconfirmed. A remediation script is prepared, but it hasn't been run.
6. **DPIA.** DPIA.md exists and needs updating for the points above.
7. **Processor and subprocessor contracts.** Article 28 terms with Emergent and each subprocessor.
8. **Possible notification duties.** Articles 33 and 34, and the ICO registration status.
9. **Terms and Privacy Policy accuracy.** Check: plans and allowances (messages vs units), the Free plan, trials, the subprocessor list, regions, document handling and retention.
10. **Legal information vs regulated advice.** Covered: the disclaimers, solicitor referral, and the optional £49 solicitor check.

## C. Not covered by a general solicitor review
Clause 4.6 contract interpretation, the transfer risk assessment, the DPIA sign-off, and any breach-notification decision may need a data-protection specialist.
