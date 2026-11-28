# Lex 2.0 — Final Phase 3 cycle (28 Nov 2026, PREVIEW ONLY, nothing deployed)
Evidence: /app/test_reports/phase3_final/results.jsonl (+ earlier /app/test_reports/phase3_bench/results.jsonl),
analysis: backend/tests/phase3/analyse_final.py. Fictional scenarios + synthetic documents only.

## A. Final configuration (flag app_flags.lex_phase3, preview)
- Routing by task (complexity, risk, jurisdiction conflict, deadlines, case documents, length) — never by tier.
  S Sonnet 5.5 think 1k · M Sonnet 5.5 think 4k · C Sonnet 5.5 think **6k** (was 10k) · X Opus 5.5 effort high (Deep Think).
  Verified identifiers only (requested = returned). Haiku not used for M+ (weaker in benchmark).
- Auto Deep Think: when the router wants X and the user has Deep Think access with quota left, X runs and one
  Deep Think is counted (same button/counter/quota). Otherwise C plus an honest note.
- Critic (GPT-6 Sol): C and X only (M opt-in). Returns only *material* issues with a stated basis; style/minor dropped.
- Editing pass (when needed): Sonnet 5.5, 2k reasoning, same visible length as the level.
- Reasoning standard added for M+: law at date of event, conditional deadline when trigger date missing, strength
  grading (entitlement / strong / possible / long shot), relevant overlooked issues, respectful correction of wrong
  premises, no jurisdiction-based low confidence, placeholders not invented facts, citation numbers only where the source
  names the rule.
- Targeted corrections instead of full rewrite: app-calculated date blocks, help lines, Acas/guidance and
  "located/amended/in force/pending changes" legislation notes stay as notes; stray citation numbers removed in place;
  duplicate paragraphs removed; internal wording stripped. Still a full rewrite: unsupported citation, removed URL,
  unverified case, wrong/unsupported deadline or date, repealed / not in force / not found / wrong-nation legislation
  (unless the answer already says it does not apply there), critic material finding.
- Checker defect fixes: date check now accepts dates from official sources/rules given to the model; common SI short
  titles mapped (e.g. Consumer Contracts Regulations 2013).
- Speed: stream opens immediately (first status ≈ 0.5 s); deadline extraction runs alongside research; answer is made by a
  background task, so a dropped connection still saves the answer (tested: saved, allowance counted once).
- Typing indicator text (existing component, genuine stages only): Reviewing your question… / Researching applicable
  legislation… (legal questions) / Reviewing your case and evidence… (case or documents attached) / Examining competing
  legal arguments… (C/X drafting) / Checking legal sources… / Checking the legal analysis… (critic) / Verifying your
  final answer… (editing pass). English only (existing behaviour).

## B. Results on the same 11 scenarios (judge corrected: given today's date, 2025–26 law not "hallucination",
negations/injection quotes not penalised; old answers re-judged with the same method)
| | Judge avg | Legal acc. | Critical | Rubric | Median s/turn | Max s | £/answer | Full rewrites |
|---|---|---|---|---|---|---|---|---|
| Production (A0) | 4.58 | 4.73 | 1 | 33/34 | 12.8 | 31.5 | 0.034 | n/a (no checks) |
| Phase 3 before (A2) | 4.65 | 4.73 | 0 | 34/34 | 33.9 | 169.6 | 0.086 | 9/11 (82%; full set 88%) |
| Final (F3_v2) | 4.74 | 4.82 | 0 | 34/34 | 23.0 | 101.3 | 0.063 | 7/12 (58%) |
Citation-number instruction (F3_v3, 4 citation-heavy cases): rewrites 4/5 → 3/5, judge 4.62 → 4.75, rubric 12/13.
Old rewrite policy on the same final drafts would have rewritten 8/12. Non-material rewrites under the final policy: 0;
remaining causes: unsupported citation (4), unconfirmed date (2), critic material finding (2), legislation not found (1).
30% not reached without relaxing your rule that an unsupported reference must not be left behind a conclusion.
Regression flagged: D2 Scotland small claims 4.12 vs production 4.62 (misses Form 3A / Civil Online; no Scottish
source retrieved — research coverage gap, not routing). H2 varies 4.12–4.62 between runs.
By level (final config): S median 10 s (£0.027, £0.022–0.037) · M 24 s (£0.050, £0.025–0.078) ·
C 38.6 s (£0.091, £0.045–0.189; MD1 multi-document 101–111 s) · X Deep Think 127 s (£0.30; earlier 4 runs avg £0.23).
Stage medians: prep 2.3 s (research 0.2–3 s, case 0–3.6 s), draft S 6 / M 13 / C 20–66 / X 92 s, critic 4–12 s,
editing pass 6.5–19 s, checks < 0.5 s. Multi-conversation: MD1 asked in separate conversations → same conclusions.
Examples: C1 production undermined its own correct 30-day answer with a false "source check" warning → final: clean
answer, 5/5. I1 previous Phase 3 added irrelevant ACAS limits and a made-up date → final: refuses personal advice,
correct §3C leave + bank-holiday expiry, 4.75. D2 (regression above).

## C. Money
- Phase 3 AI testing (app-recorded = returned tokens × provider list prices; Emergent shows no per-call charges):
  £14.37 earlier + £3.81 this cycle = **£18.19**. Of the £6 approved for this cycle, **£2.19 is unspent**.
  Includes judge £0.78. Development credits: not visible to me; I cannot forecast or cap them.
- Spend split (32 validation turns, excl. judge): drafting 63%, editing passes 23% (≈£0.023 each), critic 7%
  (≈£0.017 each), deadlines/immigration/router 2%, research discovery 1%, case documents 4% (≈£0.007/document).
  Search (Tavily): ≈£0 in preview (limit reached/official sources used) — production ≈£0.006 per search, not measured.
- Assumed mix (not measured customer behaviour) 40% S / 45% M / 13% C / 2% X → **≈£0.050 per answer**;
  advanced-heavy 20/40/30/10 → ≈£0.083.
- Live plans (code): Free = 2 lifetime Lex actions + 10p lifetime cost cap (Stage 3, launched 6 Nov 2026; the older 5/day quota is superseded); Plus £19.99 (100/day fair use); Pro £34.99 (no message cap, 30 Deep Think);
  Yearly £26.66/mo (50 Deep Think). Assumed: prices include 20% VAT; Stripe 1.5% + 20p. Net/month: Plus £16.16,
  Pro £28.44, Yearly £21.80. AI only (letters, documents, voice, hosting excluded):
  | Usage | AI £/mo | Plus margin | Pro margin |
  |---|---|---|---|
  | Light 20 | 1.01 | 15.15 | 27.43 |
  | Typical 60 (+3 DT Pro) | 3.03 / 3.84 | 13.13 | 24.60 |
  | Heavy 300 (+30 DT Pro) | 15.15 / 23.25 | 1.01 | 5.19 |
  | Advanced-heavy 300 | 24.8 | −8.6 | −4.5 (with DT) |
  | Plus max 3,000 | 151.5 | −135 | Pro has no cap |
- Free users at equal minimum quality: typical 10 answers/mo ≈ £0.51; max 150 ≈ £7.58. Per 100 free users (10/mo):
  £51; break-even needs ≈ 3% paying at typical margins (2% → −£15, 5% → +£39, 10% → +£129 before hosting).
- Phase 4 suggestions (not implemented): renewable free allowance ≈ 20–30 answers/month; one shared reasoning allowance
  weighted by measured cost S 1 · M 2 · C 3.5 · X 10; fair-use cap for Plus/Pro in those units; keep separate Deep
  Think quota until then. Hosting/fixed costs: please supply — not available to me.

## D. Validation
- Routine software tests (per file, paid-call guard on): identical to the pre-cycle baseline (commit 975748f) except
  test_global_research (2 network-flaky failures in baseline, pass now). Failing files are live-server / env tests
  blocked by the no-paid guard or needing API_URL — pre-existing. New tests: tests/test_phase3_final.py (16) pass.
- Browser (iteration_68/69): login, home, Ask Lex with genuine stage text, no early empty bubble, one answer, no internal
  wording, interrupted answer saved, Deep Think button/counter unchanged, Case Files, Courtroom Trainer, categories,
  language switch, mobile/desktop, free restriction — pass. Found and fixed: Sentry started before consent and
  transactions carried email/user id → now consent-gated, transactions scrubbed, no email/id. Re-test passed.
- Restricted data (your choice: hold health/criminal, redact the rest): restricted_data.py local screen (no external
  call) before any AI/search and before allowance deduction; document evidence screened (refund if held); other
  personal details replaced with [email]/[phone]/[postcode]/[address]/[name]/[reference]/[date of birth] for AI and
  search; search queries also generalise health/criminal terms. Flag restricted_data_guard OFF. Tested with synthetic
  messages (held, no AI call, no allowance used). 0 of 24 benchmark scenarios held. **Covers Ask Lex only** — letters,
  document tools, Courtroom Trainer, voice, translation etc. are not screened. Hold wording is a DRAFT for approval.
- 49 old plaintext previews in preview: 39 synthetic (@advocate.app test accounts), 6 owner/internal accounts, 4 orphans
  (owner account deleted — check erasure). Content not inspected. Script now verifies each encryption by SHA-256
  round-trip, has --only-synthetic, prints counts only; not run.
- Privacy release candidate updated: /app/releases/privacy_fix/privacy_fix_v2_against_cf0100b.patch (adds Sentry fix).

## E. Outstanding
- Essential Phase 3 blockers: none found.
- Production release blockers: Clause 4.6 contract position; approve/extend restricted-data guard to all AI
  pathways + hold wording; privacy patch v2 deploy approval; preview-record remediation decision (and per-environment
  for production); orphaned case items check; Phase 2 permanent storage still unprovisioned; backup/recovery
  verification; GDPR/DPA review (technical fixes alone ≠ compliance); Business Control Centre still pending.
- Phase 4: allowances/free access (figures above), translated typing-indicator text, crash-toggle wording.
- Phase 5: human-checked judging subset and larger sample; Scottish/NI procedure source coverage (D2); C/X latency
  (multi-document C ≈ 100 s, Deep Think ≈ 127 s) and rewrite rate (50–58%).
- Optional: per-sentence acceptance of unsupported citations when the Act is independently verified (would cut rewrites;
  needs your decision because it relaxes the current rule).

## F. Conclusion
Phase 3 is complete within the agreed scope in preview. Targets not met (rewrites ≈ 50–58% vs 30%, C/X latency above
the aspiration on multi-document cases) are documented as Phase 5 optimisations, not blockers.
