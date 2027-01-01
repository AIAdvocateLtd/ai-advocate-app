# Lex speed programme — results (preview, 2027-01-01)

Baseline checkpoint: commit 3d021b4 (before any change; use platform Rollback to return). Switches: app_flags `lex_speed`.
- parallel / live_status / fast_path: ACCEPTED, on by default (set `enabled:false` or key false to switch off).
- router_v2 (Sonnet for ordinary questions): REJECTED — blind benchmark 20 cases: median 43.7→23.6 s, cost −47%, but
  repeatable judge losses (contract_b2b −2.6, late_pay −1.4, deposit −1.1, consumer −0.9, family/renters/wales −0.5..0.8).
- targeted_revise (JSON patch edits): REJECTED — edit took 9–10 s vs 10–12 s full rewrite (no real gain), small quality dips.
Benchmark files: /app/test_reports/lex_speed_benchmark*.json (+ _judges.json = 3 blind judge passes per pair).
Variant C (accepted set only, Opus routing unchanged), 11 cases: median 54.7→43.4 s, cost £1.41→£1.20, judge 8.34 vs 8.33,
deterministic fact checks 9/11 → 10/11. Strategic case slower in that sample (56→74 s, Opus variance + 2nd edit).
Implemented also: end-to-end total_ms/first_visible_ms in safety_checks.pipeline; Control Centre "Lex speed & cost" card;
prewarm of EU/national caches delayed 90 s after boot and run sequentially; verified legislation store
(db.legislation_store, legal_sources.store_get/put: stable 48 h / volatile 6 h, version history, failures never written);
law-tracker fallback max age 7 days (2 days for changing / not-in-force provisions).
Equal plans: free users already get X (Opus) through phase4 units when the deterministic level wants X; the Haiku "complex"
router applies to Pro only. Extending it to free ≈ Opus on ~50% of free legal answers at 12 units each — commercial
decision pending, not implemented.
