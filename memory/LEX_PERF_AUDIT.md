# Lex performance audit (2027-01-01) — findings only, no architecture changed

Evidence: production aggregates (deployer, 30 days, N=96 answers, /app/deployer-agent-docs/RCA_6e81cb9f-...MD);
preview real-AI runs (tests/concurrency/run_perf_audit.py + perf_harness.py; results /app/test_reports/lex_perf_audit*.json).

## Production (30 days) — stage medians / p95 (ms)
draft 40298/105165 · critic 12847/21758 · revise 13200/21792 · prep 3854/7767 · research 2169/4742 · verify 258/3075 · deadlines wait 0/4885
revised 69.8% · second revision 18.8% · critic findings (material) mean 2.77 · levels X 43 / C 21 / M 17 / S 7 / none 8 ·
models: Opus 43, Sonnet 45, Haiku 8 · lex_requests 7d: 9 completed, 2 interrupted.

## Root causes (ranked)
1. Opus "Deep Think" auto-applied for Pro when the Haiku router says "complex" (49% of prod answers). Drafts 20–58 s vs Sonnet 9–32 s.
2. Sequential critic (gpt-6-sol, 5–12 s) + full-answer rewrite (Sonnet, 6–14 s; twice in 19%) after the draft.
3. Nothing visible until all of the above finish (Phase 1 holds tokens) → perceived latency = total.
4. Reasoning budgets (C 6k, M 4k think tokens) → 4–13 s before first token.
5. Pre-draft sequential small calls: router 0.4–2.6 s, immigration check 0.35–0.5 s, discovery 1–1.7 s (prep median 3.9 s).
Not causes: auth (6 ms), quotas/screening (<20 ms), DB (<20 ms), legislation.gov.uk checks (0.15–0.2 s each), gateway (direct
Sonnet via same gateway: TTFT 0.7 s for a greeting).

## Plan (awaiting approval)
P0 parallel pre-draft calls; honest stage statuses; Control Centre performance card (aggregates only).
P1 (blind A/B on fixed fictional benchmark first): Opus only for genuine X triggers; revise only for central material findings
with targeted edits; stream the final edit pass.
P2 verified legislation store with freshness classes; tune thinking budgets; deterministic fast path for greetings.
