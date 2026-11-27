# Divorce accuracy hotfix — isolated release package (NOT deployed)

Prepared 26 November 2026. Awaiting owner approval **and** confirmed production database recovery arrangements.

## Contents
**v2 (27 Nov 2026):** `legal_accuracy_hotfix_v2_against_cf0100b.patch` = divorce fix + latest tips controls (checked pool only, jurisdiction by country/UK nation, non-English withheld unless an owner-approved translation exists, no AI-written tips, redundancy £751 and automatic-unfair-dismissal corrections, admin translation route). Tested on a copy of cf0100b: tips 5, divorce 4, phase2e 36, law-watch 43 — 88 passed. Supersedes `legal_accuracy_hotfix_against_cf0100b.patch`. NOT deployed.

`divorce_hotfix_against_cf0100b.patch` — applies to the live production code (checkpoint `cf0100b`, the release deployed
25 Nov 2026 12:49 UTC). It changes only:

| File | Change |
|---|---|
| backend/lex_guidance.py | England & Wales divorce rule rewritten (no-fault, D8/online, sole/joint, £628, Help with Fees, marriage certificate, 14-day acknowledgement, 20 weeks + 6 weeks 1 day, consent order £62); new Northern Ireland rule (fault-based; never apply E&W process). Scotland rule unchanged. |
| backend/server.py | D8 form fields: "grounds" replaced by "application_type_sole_or_joint" + "case_number"; key-date checklist prompt gets the ACCURACY rule and the official-source rules block. |
| backend/tests/test_divorce_hotfix.py | 4 deterministic tests (new). |
| backend/tests/test_lex2_phase2e_corrections.py | Expected count of official-rule injections 5 → 6. |

No Lex 2.0 Phase 1 code, no Business Control Centre code, no prompt/model/allowance changes.

## Sources (checked 26 November 2026)
- https://www.gov.uk/divorce/file-for-divorce — £628 fee, online/D8, sole/joint, documents, 20 weeks, 6 weeks 1 day.
- https://www.gov.uk/government/publications/fees-in-the-civil-and-family-courts-main-fees-ex50/family-court-fees-ex50 — divorce £628, consent order £62.
- Matrimonial Causes (Northern Ireland) Order 1978 Part II; nidirect / Department of Justice NI — NI remains fault-based.

## Test results (on a copy of the production code with the patch applied)
- test_divorce_hotfix.py: 4 passed
- test_lex2_phase2e_corrections.py: 36 passed
- test_lex2_2c_law_watch.py: 43 passed

## Deployment constraint
The Emergent pipeline deploys the whole workspace. The workspace currently also contains the pending Business Control
Centre (active code) and Lex Phase 1 (dormant unless `app_flags.lex_phase1` is enabled; production has no such record).
Options, each requiring owner approval:
1. Ship the hotfix together with the Control Centre release once database backups are confirmed (Phase 1 ships switched off).
2. Truly isolated: platform rollback to checkpoint `cf0100b`, apply this patch, deploy, then roll the workspace forward to
   the latest checkpoint. More steps and more risk of losing preview work; only with explicit approval.

## Rollback
Code: redeploy the previous production image / checkpoint `cf0100b`. No database changes are made by this hotfix.
