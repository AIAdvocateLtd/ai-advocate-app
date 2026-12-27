# Phase C — AI Advocate Business Essentials: plan (27 Dec 2026)

## Separation from the Phase B release
- All C work sits behind `app_flags.business_mode`. It is ON in preview only. Production has no flag document, so it is OFF there.
- Even with the flag on, only accounts marked `preview_qa`, `internal` or `test` can see it (owner choice).
- With no access, nothing changes for a customer: no `space` filter is applied and no business prompt is added.
- So a Phase B deploy can include the C1 code safely: it stays inert until the owner switches it on.
- Prices, plans, Stripe, connectors and paid providers are untouched.

## What already exists and will be reused (no duplication)
| Need | Existing capability |
|---|---|
| Business legal assistance | Lex pipeline: research, legislation.gov.uk checks, verified rules, critic and reviser, strategic reasoning (switch) |
| Contracts and risk scanning | /contract/analyze, /contract/analyses, /contract/draft, /contract/negotiate, /contracts/analyze |
| Business documents | /letters/templates + /letters/generate + /legal-letter (tones up to pre-action and court), Word/PDF export (`_docx_bytes`), PDF |
| Employment and HR | ET deadline engine (verified 2026 rules), /forms/et1 drafting, Acas guidance fetch, employment letters |
| Commercial disputes and debt | Pre-action protocol letters, small-claims and simple-procedure guidance, courtroom practice, counter-ladder letters |
| Commercial property | /conveyancing, property guidance, case files |
| Documents and evidence | Case files, case document intelligence, evidence, witness statements, timeline, bundles |
| Calendar | /reminders + .ics export + reminder emails + deadline cards |
| Vault | Client-side encrypted Legal Vault, usage display, archive export |
| Solicitor hand-off | Firm portal and engagements |

## C1 — Business legal foundations
- **Done in preview, 27 Dec:**
  - `business.py`: flag and audience, Personal/Business switch, up to 5 business profiles (name encrypted; legal form, nation, sector, size, VAT, Companies House number).
  - Lex business context block (reuses all safeguards).
  - `space` separation of conversations, sessions, cases and auto-created cases.
  - Cross-conversation memory is scoped to the current space; long-term memory stays personal-only.
  - Profiles are included in account erasure.
- **Done 28 Dec:** separate Vault, documents, letters, contracts and reminders per business; business nation used for the law; detail reads blocked across spaces.
- **Next:**
  1. Business Legal Vault: Vault items gain a `space` field, shown separately per business.
  2. Space separation for legal_files, contract analyses, letters and reminders.
  3. Business jurisdiction default: a business's nation overrides the personal one in business mode.
  4. Business entries in the legal archive.

## C2 — Commercial legal toolkit (reuse first) — READY TO START: C1 spaces stamp every tool output, so C2 tools inherit separation automatically
1. **Contract risk scan (business view):** the existing analyser gains a B2B lens (UCTA, limitation of liability, auto-renewal, termination, IP, late payment).
2. **Contract library:** reuse analyses + Vault, plus renewal dates to reminders.
3. **Debt recovery flow:** invoice → Late Payment Act interest/compensation calculator (deterministic, rate table maintained with source) → reminder letter → letter before claim → MCOL/simple-procedure guidance.
4. **Employment and HR pack:** contract/statement of particulars, disciplinary and grievance letters (Acas Code), using existing letters and ET engine.
5. **Commercial property:** lease review, rent arrears, dilapidations (reuse contract analyser and letters).
6. **Business document generator:** NDAs, terms of business, service agreements (templates + Lex, Word/PDF export).

## C3 — Compliance and commercial launch
1. **Compliance calendar:** Companies House confirmation statement, accounts, VAT, PAYE, insurance and licences, from profile data. Deterministic dates, added to reminders.
2. **Contract renewal reminders:** from C2 extracted dates.
3. **Policies and procedures:** privacy notice, H&S, equality, disciplinary.
4. **Business formation information:** sole trader vs Ltd vs LLP, with gov.uk sources.
5. **Business plan and profitability assessment:** AI cost per business feature (existing spend categories); pricing options for owner approval only. No Stripe change without approval.

## Open owner decisions (C)
- Which plans include Business mode at launch (deferred by owner).
- When to widen the preview audience beyond internal/QA accounts.
- Whether business conversations may use long-term memory (after the memory privacy approvals).
