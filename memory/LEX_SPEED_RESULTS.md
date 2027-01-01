# Lex speed programme — results (preview, 2027-01-01, not deployed)

Baseline checkpoint: commit 3d021b4 (platform Rollback). Switches: app_flags `lex_speed` (enabled + per-change keys).
Benchmark files (/app/test_reports): lex_speed_benchmark*.json (run 1: A original vs B router_v2+targeted, 20 cases; v2: 11 cases
A vs C = speed set incl. targeted_revise, Opus kept), lex_everyday_benchmark.json (D = everyday, 20 cases vs run-1 A texts,
3 blind judge passes each), lex_everyday_ni_benchmark.json (4 NI cases A vs D), lex_reviewer_study.json, lex_everyday_spotcheck.json.
NB: legislation.gov.uk was in scheduled maintenance (HTTP 503) for every run — both variants equally affected.

## Switch state (defaults when no flag doc = production after deploy)
ON: parallel, live_status, fast_path, everyday. OFF: router_v2 (rejected), targeted_revise (rejected), everyday_free (needs approval).

## Everyday model (accepted)
Haiku "complex" verdict → reasoning level C (Sonnet, 6k thinking, complex-matter prompt, independent review) instead of Opus.
Opus kept for: manual Deep Think, deterministic X rules (many documents / conflict), and Northern Ireland matters (NI benchmark:
Opus better 4/4, incl. D applying GB six-month ET limit to NI). Plan-neutral for paid plans (Plus now gets the C uplift too).
20 cases: median 43.7→36.3 s, p95 59.7→44.3 s (substantive median 50.3→38.5 s), cost £2.02→£1.38, judge 7.89→7.94 (greeting
bug fixed), Opus 14/20→1/20. Remaining weaker spots: answers more cautious when the official site is unreachable (late_pay did not
name the 1998 Act; earlier NI answer withheld "8 weeks").
Bug fixed: immigration AI check flagged "Hello Lex" ~1 in 6 → greeting/thanks-only messages skip the AI topic check.

## Rejected
router_v2 (level() only, Sonnet M for ordinary questions): 46% faster, −47% cost, but repeatable judge losses and genuine errors
(CRA deductions in first 6 months, Renters' Rights Act periodic tenancies, CRA wrongly suggested for small businesses, Debt Claims
Protocol 30 days for sole traders). targeted_revise: patch edit 9–10 s vs 10–12 s full rewrite, mixed quality.

## Reviewer validation (10 fictional answers, everyday config)
16 findings: 12 genuine material, 2 genuine minor, 2 style, 0 false positives. Released answer beat draft in 9/10 (judge 6.79→7.44);
the one loss had a style-only finding. Conclusion: keep independent review on C/X; drafts are not safe to stream early.

## Free plan (decision pending)
everyday_free: Free complex questions run at C but are charged at the level shown before (no new unit rule needed for preflight).
Cost: Sonnet-C ≈ £0.084/answer vs M ≈ £0.065 (+≈£0.02); Opus ≈ £0.14. Units still cap cost (30 units/month).

## Also implemented
Instant legal lookups: GET /api/legislation/provision?url= (auth, 30/min, no AI, no allowance) + LegislationLookup.jsx under
legislation citations. Store re-confirms when outside freshness window; failure never overwrites; law-tracker fallback labelled.
Control Centre card: test/demo/internal excluded, Lex-only cost per answer, everyday share.
