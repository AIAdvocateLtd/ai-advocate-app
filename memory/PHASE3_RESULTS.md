# Phase 3 — implementation & benchmark results (27 Nov 2026, preview only)

## Privacy corrections (release candidate: /app/releases/privacy_fix/privacy_fix_against_cf0100b.patch — NOT deployed)
- Removed the unconditional pre-consent PostHog snippet (US) from public/index.html. Verified: 0 PostHog/Sentry requests
  and no window.posthog on first load without consent.
- Consent-gated analytics: autocapture off, mask_all_text on, session recording/heatmaps/surveys off, URL query strings
  and element text stripped, event properties allow-listed (no free text/names/contact/case fields), email not sent.
- Sentry backend: send_default_pii=False, request bodies never sent, local variables off, before_send keeps only
  method + URL path, drops user/extra/breadcrumb data and frame vars. Frontend: sendDefaultPii false, scrubbed events,
  input/console/click-text breadcrumbs dropped.
- Case Files previews copied from encrypted chats, audio/video transcripts and witness statements are now encrypted at
  write and decrypted at every read path. Existing plaintext copies: 49 in preview; remediation script
  releases/privacy_fix/encrypt_case_previews.py (dry-run by default, idempotent, no deletion) — needs approval per env.
- Web-search queries: privacy_scrub.scrub_query removes emails, phones, NI numbers, postcodes, street addresses, titled
  names, "my name is…", reference numbers, birth dates before Tavily.
- Tests: tests/test_privacy_fixes.py.

## Clause 4.6 interim controls (PROPOSALS — need approval; none implemented)
All AI calls (incl. today's Ask Lex) go through Emergent's proxy. A warning alone is insufficient. Options, smallest first:
1. Local (no-AI) detector before any AI call for special-category/criminal indicators (health conditions, diagnoses,
   medication, disability, sexual life, religion, union membership, convictions/charges/arrests).
2. On detection: (a) redact the specific sensitive details from what is sent to AI (keeps service, may lower quality), or
   (b) hold the request and show existing-style error text asking the customer to rephrase without those details.
3. Medical negligence checker and criminal/police-specific flows: temporary hold (inherently special-category) until 4.6
   is clarified. Customer wording for 2b/3 to be approved.
4. Longer term: direct provider DPAs (own keys, zero-retention) or Emergent written confirmation.

## Models verified through the existing key (requested → returned, all genuine, no alias substitution seen)
gpt-6-astra→gpt-6-astra · gpt-6-sol→gpt-6-sol · gpt-6-luna→gpt-6-luna · gpt-5.2→gpt-5.2 · claude-opus-5-5→same ·
claude-sonnet-5-5→same · claude-haiku-5-5→same · gemini-4-argon→gemini/gemini-4-argon · gemini-3.1-pro-preview→same ·
gemini-3.8-flash→same. Reasoning controls that work via the proxy: OpenAI `reasoning_effort` (needs
allowed_openai_params; Sol high = 991 reasoning tokens vs low 127), Anthropic thinking budget (Sonnet 8k budget used
1,782) and Opus `output_config.effort`, Gemini `reasoning_effort` (accepted; reasoning tokens not reported).
Charges: Emergent does not expose per-call charges; costs = returned tokens × provider list prices (app table).

## Implementation (flag app_flags.lex_phase3, preview only; needs Phase 1 flag)
lex_phase3.py: level S/M/C/X from existing signals (reasoning depth, high-stakes, jurisdiction conflict, deadlines,
case documents read, length) — tier is NOT used. X = Deep Think (only with existing Deep Think access/quota; otherwise C +
honest note). Configs: S Sonnet 5.5 think 1k · M Sonnet 5.5 think 4k · C Sonnet 5.5 think 10k, 7k out · X Opus 5.5
effort high, 10k out. Staged reasoning prompts for C/X. Cross-provider critic (GPT-6 Sol for Anthropic drafts) on C/X and
high-risk M; its findings go into the one existing Phase 1 revision; customer sees one answer. Internal-wording
backstop (strip_internal), clause/page citation rule, Housing Act amended-section fix. Tests: tests/test_lex_phase3.py.
Production models/settings/counters unchanged.

## Benchmark (24 fictional scenarios; judge = Gemini 3.1 Pro vs official-source references; rubric regexes)
| Arm (24 scen.) | Rubric | Judge avg | Critical | Median s/turn | £/answer | Revised |
|---|---|---|---|---|---|---|
| A0 production (Pro Sonnet, no Phase 1) | 70/71 | 4.69 | 1 | 13.1 | 0.033 | 0/24 |
| A0 free model (Haiku 5.5) | 66/71 | 4.04 | 5 | 11.5 | 0.021 | 15/24 |
| A1 Phase 1+2 | 66/71 | 4.62 | 3 | 21.8 | 0.053 | 20/24 |
| A2 Phase 3 routing + critic | 67/71 | 4.69 | 1* | 32.8 | 0.082 | 21/24 |
Hard 8: A2 4.86 (£0.129) · Opus 5.5 4.83 (£0.236) · Sonnet C no critic 4.81 (£0.121) · production 4.77 (£0.042) ·
GPT-6 Sol 4.73 (£0.054, fastest 23 s) · Argon 4.66 (£0.079, 8/8 revised, 1,362 words) · Astra 4.66 (£0.288, rubric 21/25)
· Phase 1 4.59 · Haiku 4.39. Deep Think (X, Opus) on 4 hardest: all 5/5 rubric, £0.23 avg, 79 s median (MD1 181 s).
Consistency: MD1 asked in 3 separate conversations under A2 — same conclusions/key facts each time (5/5 rubric x3).
*Judge limits: the judge repeatedly treated correct 2026 dates and the Employment Rights Act 2025 as "hallucinations"
(its knowledge is older), so some "critical" flags are judge errors; several rubric "forbidden" hits are negations
("not Money Claim Online") or quotes of the planted injection. Ceiling effect: most answers score 4.5–5. Differences
between top arms are within noise for n=8–24. No superiority claim is supported.
Measured cost by level (A2/A2X): S £0.031 · M £0.060 · C £0.181 · X £0.231; critic adds ≈ £0.01–0.02; research £0
(preview Tavily cap exhausted — production would add ≈ £0.006/search).

## Spend
Phase 3 total £14.37 of £18 (probes £0.13, case setup ≈ £0.2, answers + judge). Remaining £3.63 unspent.
Preview test account Deep Think counter reset 30→20 to run the X arm (test data only).

## Recommendation
Keep routing; free users must not stay on Haiku for M+ tasks (clearly weaker: 5 critical vs 1). S may use a cheap model
only after a focused S-only test. C: Sonnet 5.5 think 10k + critic (or GPT-6 Sol draft as a cheaper candidate — needs a
bigger sample). X: Opus 5.5. Do not adopt GPT-6 Astra or Gemini 4 Argon (cost/no gain; Argon price doubles 1 Dec).
Open issues: rewrite rate still ~85% in Phase 1+ arms (verification flags almost every draft) — biggest latency/cost
lever; C/X latency 80–180 s; judge needs a human-verified subset; confidence label wording unchanged (UI badge).
Projection (assumed real mix 40% S/45% M/13% C/2% X): ≈ £0.068 per answer. Light user (20/mo) ≈ £1.35/mo; typical
(60/mo) ≈ £4.05; heavy (200/mo, 30% C, 10% X) ≈ £21.5.
