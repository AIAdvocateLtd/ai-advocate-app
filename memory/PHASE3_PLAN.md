# Lex 2.0 — Phase 3 plan & investigation report (27 Nov 2026) — PLANNING ONLY, nothing implemented

Labels: [C] confirmed from code/tests/measurements · [P] provider-published (web, unverified against Emergent billing) ·
[E] estimate · [T] needs testing.

## 1. Current state (confirmed in code)
- Routing is by subscription tier only (`server.py::lex_model_for_tier`) [C]:
  Free → claude-haiku-5-5 (thinking disabled, 2,000 output tokens) · Plus → gpt-5.2 (1,400 tokens, no reasoning setting) ·
  Pro/Yearly → claude-sonnet-5-5 (thinking budget 1,024, 2,600 max) · Pro Deep Think → same model, budget 1,500, 4,000 max
  (`lex_output.py`). So Deep Think = +476 thinking tokens [C]. Free users get a weaker model *and* no reasoning [C].
- Deep Think auto-router: a Haiku yes/no classifier, Pro only [C]. Deep Think quota: Pro 30/month, Yearly 50, trial 5 [C].
- Free Ask Lex: 5/day [C]. Research: Tavily (shared monthly cap; preview cap hit 23 Nov) + free official sources [C].
- No real multi-model collaboration; secondary models only for small tasks (immigration scope, deadlines, discovery) [C].
- ~60 other feature calls still use claude-sonnet-4-5-20250929, which costs more than Sonnet 5.5 per app rate table [C].
- Prompt caching through the Emergent proxy: not working (27 Nov test) → no caching savings assumed anywhere [C].

## 2. Models available through the existing Emergent key (integration catalogue) [C catalogue / T availability]
OpenAI: gpt-6-astra, gpt-6-sol, gpt-6-luna, gpt-5.6-sol/terra/luna, gpt-5.5, gpt-5.4(-mini), gpt-5.2, o3, o3-pro, o4-mini …
Anthropic: claude-opus-5-5, claude-sonnet-5-5, claude-haiku-5-5, claude-fable-5(-1), claude-opus-5, claude-opus-4-8/4-7 …
Gemini: gemini-4-argon, gemini-3.8/3.7/3.6/3.5-flash, gemini-3.1-pro-preview, gemini-2.5-pro/flash(-lite).
No new credentials or paid services are needed for any of these (same EMERGENT_LLM_KEY). Each needs a one-call probe
(~£0.005) to confirm it actually answers through our proxy and what it bills — included in the benchmark budget.

Candidate list prices per 1M tokens [P] (USD → £ at the app's 0.88):
| Model | In | Out | Notes |
|---|---|---|---|
| claude-opus-5-5 | $4 (£3.52) | $20 (£17.60) | 1M context, adaptive thinking, effort low→max |
| claude-sonnet-5-5 | $2 (£1.76) | $10 (£8.80) | current Pro model; matches app table [C] |
| claude-haiku-5-5 | "from" $0.10 | $0.50 | app table charges £0.90/£4.40 → measure [T] |
| gpt-6-astra | $10 (£8.80) | $50 (£44) | strongest OpenAI tier listed |
| gpt-6-sol | $2 (£1.76) | $10 (£8.80) | |
| gpt-6-luna | $0.10 | $0.50 | high-volume |
| gemini-4-argon | $2 → $4 from 1 Dec 2026 | $10 → $20 | thinking billed as output |
| gpt-5.2 (current Plus) | app table £2.65 | £13.20 | |
No provider is assumed superior; selection must come from the benchmark (section 9).

## 3. Recommended Phase 3 architecture ("one Lex, many minds")
1. **Triage (every message, ~£0.0003)**: extend the existing Haiku router to return JSON: complexity S/M/C/X, legal-risk
   flags (deadline, eviction, dismissal, children, criminal, immigration, health), jurisdiction certainty, needs-research,
   documents in play, conflicting facts. Combine with deterministic signals (number of case documents read, amounts,
   dates, prior turns). Route by *task*, not tier.
2. **Research planner (C/X)**: build 2–4 queries from the whole conversation + case memory (not only the last message);
   official sources first (legislation.gov.uk incl. "not yet in force"/prospective flags, GOV.UK, tribunal/court
   judgments, HMCTS fees/forms); flag conflicts and transitional dates.
3. **Single drafting model per tier of complexity** (section 4) with the unchanged Lex core instructions, so personality,
   format and safeguards are identical whichever model drafts.
4. **Selective critic (C/X only, or high-risk M)**: a *different-provider* model gets the draft + sources and returns only
   structured findings (wrong law, missed issue, missing counter-argument, unsupported citation, jurisdiction slip). The
   drafting model integrates them silently. Agreement between models is never treated as proof; sources decide.
5. **Existing Phase 1 release gate** (citation checks, reference removal, honesty guards, one final answer) — unchanged.
6. **Fallback**: same-quality cross-provider fallback (e.g. Sonnet 5.5 ⇄ GPT-6 Sol) instead of dropping to a weaker model.

## 4. Adaptive reasoning configurations (proposal) [E]
Token assumptions: system+context ≈ 6k in (≈ 20k with case documents); costs per answer include one Phase 1 check.
| Level | Typical task | Drafting config | Research | Critic | Est. cost | Est. time |
|---|---|---|---|---|---|---|
| S straightforward | definition, single rule | Sonnet 5.5 effort low (or Haiku 5.5/GPT-6 Luna if benchmark shows equal accuracy), ≤1.5k out | cache/official lookup | no | £0.005–0.02 | 5–10 s |
| M moderate | one issue applied to user facts | Sonnet 5.5 effort medium, thinking ≈4k, ≤3k out | 1–2 searches | only if high-risk | £0.03–0.06 | 12–25 s |
| C complex | several issues, documents, deadlines | Sonnet 5.5 high or Opus 5.5 medium, thinking 8–16k, ≤6k out | 2–4 searches | yes | £0.12–0.30 | 30–60 s |
| X exceptional (new Deep Think) | multi-document dispute, strategy, drafting | Opus 5.5 high (or GPT-6 Astra if it wins), thinking 24–32k, ≤8k out, staged: issues → law → evidence → counter-arguments → options → draft | 3–6 searches + judgments | yes + final source check | £0.40–1.20 | 60–150 s |
Current Pro answer measured ≈ £0.05 [C]; current Free ≈ £0.01–0.02 [E].

## 5. Genuine Deep Think
- Auto-activates at level X (and offered at C); the existing button stays and forces X. No counter/allowance changes now.
- Staged reasoning inside one hidden run (issue map, timeline, evidence matrix fact/allegation/assumption, competing
  readings, opposing case, procedural risks, options with costs/deadlines), then one coherent answer.
- Phase 4 proposal (not now): replace the separate Deep Think quota with one renewable "complex analysis" fair-use
  allowance shared across tiers, sized from measured X-level costs, with existing spend guards and abuse limits.

## 6. Multi-model collaboration options [E]
| Method | When | Extra cost | Expected benefit (to measure) |
|---|---|---|---|
| Cross-provider critic | C/X, high-risk M | +£0.02–0.08 | fewer missed issues / wrong law |
| Counter-argument specialist | X, disputes | +£0.03–0.10 | stronger opposing analysis |
| Source-grounded fact check (cheap model vs retrieved text) | all with citations | +£0.002–0.01 | fewer unsupported claims |
| Specialist document model (Gemini Flash OCR/extraction — already used in Phase 2) | uploads | £0.003–0.01/doc [C] | — |
| Independent second draft + judge | not recommended by default | ×2 cost | only for benchmark |

## 7. Research improvements [E]
Conversation-aware query building, official-source priority, commencement/"not yet in force" checks (legislation.gov.uk
already parsed [C]), HMCTS fee/form lookups, judgment search (National Archives Find Case Law), conflict flagging,
public-source cache (allowed; public law only). Cost: Tavily ≈ £0.006/search [E]; +3–15 s per C/X answer.

## 8. Rewrite reduction (first-draft quality)
Rewrite rate 67% [C, Phase 1 run]. Levers: stronger drafting at C/X; research before drafting; critic findings fed in
once; deterministic fixes instead of rewrites for formatting/citation issues; remove the fixed [CONFIDENCE] label in
favour of in-text calibrated wording (to test). Known Phase 2 issues to fix/test: "an earlier note" leaking from the
revision step; "(Building Contract, s. 12)" instead of "p. 2" (validate refs against passage labels); Housing Act 2004
amended-section false "unverified" (fixed, unit-tested [C], live retest [T]); one answer missing its confidence wording;
read/partly-read/unreadable distinctions (passed [C]).

## 9. Benchmark programme (fictional scenarios only) — budget needs approval
Arms: (1) production Lex, (2) Phase 1+2 preview, (3) adaptive configs S–X on Sonnet 5.5, (4) model shoot-out at C/X:
Opus 5.5, GPT-6 Sol, GPT-6 Astra, Gemini 4 Argon, (5) + cross-provider critic, (6) full routing.
Scenarios: 24 (housing/property 4, employment 3, consumer 3, family 3, contract 3, debt/small claims 3, ombudsman 2,
multi-document cases 3 incl. the Phase 2 case) — with ambiguous facts, conflicting evidence, timelines, jurisdiction traps,
outdated/misleading premises, and 3 multi-conversation consistency checks.
Scoring: reference answers verified against official sources; rubric (must/must-not facts, citations validated
automatically, jurisdiction, evidence use, contradictions, opposing arguments, practical steps, calibrated
uncertainty); blind LLM judge only as a secondary signal; length-neutral; time, cost, rewrite rate recorded.
| Stage | Calls | Est. cost |
|---|---|---|
| Model probes (12 models) | 12 | £0.10 |
| Arms 1–3 on 24 scenarios | ~96 | £4.50 |
| Arm 4 on 10 hardest | 40 | £6.00 |
| Arms 5–6 on 10 hardest | 20 | £3.00 |
| Consistency (3 × 3 turns) | 9 | £0.60 |
| Judge + research | — | £1.80 |
| **Total** | | **≈ £16 (hard cap £18)**; reduced version (12 scenarios, 2 models) ≈ £7 |

## 10. Operating cost outlook [E]
Assumed mix 50% S, 35% M, 13% C, 2% X → ≈ £0.045 per question (vs ≈ £0.05 Pro today, ≈ £0.015 Free today).
Per 10,000 questions/month ≈ £450 (range £300–700). Free users get the same S/M quality; C/X for free users via
renewable fair-use allowance in Phase 4. Savings: route S to cheap models only if benchmark shows equal accuracy;
avoid repeated analysis (case memory reuse — Phase 2), fewer rewrites, public-source caching, existing spend guards.
Gemini 4 Argon doubles price on 1 Dec 2026 [P].

## 11. Storage investigation
### Platform facts
- The existing upload button (`<input type=file>`) already opens the OS picker: iPhone/iPad Files app (iCloud Drive and,
  if installed, Google Drive/OneDrive/Dropbox providers), Android document picker (same), Mac/Windows/desktop file
  dialogs [C behaviour of OS pickers]. This is a **one-time copy**, not an integration; no new UI needed.
- iCloud Drive: no public web API for a third-party web app to read a user's iCloud Drive (CloudKit JS covers the app's
  own container only). Persistent access only in a native iOS/macOS app via security-scoped bookmarks — device-side only.
- Google Drive: Google Picker + `drive.file` scope = access only to files the user picks; refresh tokens persist access;
  changes detectable (modifiedTime, md5Checksum, trashed). Needs a Google Cloud project + OAuth consent verification (free).
- OneDrive: File Picker v8 + Microsoft Entra app (free). Personal accounts have no per-file consent equivalent — picker
  needs broad file-read scope → weaker least-privilege.
- Dropbox: Chooser needs only an app key; "direct" links expire after ~4 h (good for temporary processing); persistent
  access needs OAuth (app-folder scope is the least-privilege option).
- Local device: one-time pick everywhere; persistent handles only in Chrome desktop (File System Access API) or native
  Android (persistable URIs).
### Key data-protection point
Whatever stores the original, document **content still passes through Emergent's backend and Emergent's LLM proxy to
US-based AI providers** for OCR, extraction and reasoning, and derived text/facts/memory would sit in MongoDB.
Customer-controlled storage therefore reduces *where originals live*, not AI Advocate's controller duties nor the
Emergent DPA Clause 4.6 issue. Local processing possible: PDF text extraction (pdf.js) and basic OCR (Tesseract.js) in
the browser; legal reasoning cannot be local.
### Options compared
| | A Customer-controlled | B AI Advocate UK S3 (owner-managed AWS eu-west-2) | C Hybrid |
|---|---|---|---|
| Ownership/control | customer | AI Advocate | both |
| Deletion | customer deletes; we must delete derived data on change/revoke | true object deletion + lifecycle rules | both paths |
| Residency | wherever customer's provider is | UK region | mixed |
| Encryption/keys | provider's + ours for derived data | SSE-KMS (UK) + our per-doc keys | both |
| Backup/recovery | provider's | versioning/replication (configurable) | both |
| Reanalysis | only while permission lasts | always | both |
| Convenience | high for picking; connectors need consent UI | highest | highest |
| Dev complexity | Google/Dropbox connectors 2–3 weeks each; iCloud not possible on web | 1–2 weeks | 3–5 weeks |
| Running cost | API free (quotas) | see below | both |
| Law firms | weaker (evidence held by client) | strong (audit, retention) | strong |
AWS S3 London [P/E]: storage ≈ $0.024/GB-month; requests negligible; egress ≈ $0.09/GB; KMS $1/key/month.
Monthly (storage + 20% read out + KMS): 10 GB ≈ £1.20 · 50 GB ≈ £2.70 · 100 GB ≈ £4.60 · 500 GB ≈ £19 · 1 TB ≈ £37.
AI processing on upload is the bigger cost (£0.005–0.02 per document [C/E]).
**Recommendation**: C (hybrid) long term, built in this order: (1) now: keep using the existing button as one-time
pick from any cloud, keep only encrypted extracted text/index/memory (no originals) — needs owner approval of the
processing arrangements first; (2) Option B UK S3 for retained originals once an AWS account + DPA are approved;
(3) Google Drive `drive.file` connector as the first optional persistent integration (needs consent UI approval).
Change handling for connectors: re-check file metadata before use; changed → new version + re-extract, old version
facts marked superseded; moved/renamed → keep id, update title; deleted/revoked/disconnected → stop using, delete
derived text/index/facts and rebuild case memory; account deletion → existing shred + ledger.

## 12. Existing data-processing review (code only, no customer data viewed)
Special category / criminal data can enter through: Ask Lex (all categories, free text), medical negligence checker,
employment (health, disability, union), immigration, family (children, abuse), criminal/police content, Courtroom
Trainer transcripts, Document Helper/Letter Reader uploads, Case Files (chat, video/audio transcripts, documents),
Evidence recorder, Legal Vault (client-side encrypted — server cannot read [C]).
| Flow | Processing/sharing | Storage |
|---|---|---|
| AI calls | Emergent integration proxy → OpenAI, Anthropic, Google (all US) [C] | — |
| Research | Tavily (US): queries built from user text [C] | — |
| Speech | OpenAI Whisper/TTS via proxy [C] | — |
| Conversations, letters, uploads' extracted text, notes | — | MongoDB, Fernet-encrypted [C] |
| Case Files previews | first 300 chars of chat / 400 of transcripts copied **in plain text** into case_items (`server.py` ~7346, ~8642) [C] | MongoDB plaintext |
| Case names, item titles/descriptions, reminders | — | plaintext [C] |
| Errors | Sentry (EU/DE) with `send_default_pii=True` backend + frontend; request bodies may be attached to error events [C/T] | Sentry |
| Analytics | consent-gated PostHog EU in `analytics.js` [C] **plus an unconditional PostHog snippet in `public/index.html` to us.i.posthog.com with session-recording config, loaded before consent, also present in the live build cf0100b** [C] | PostHog US |
| Email | Resend (notifications) [C] | — |
| Payments | Stripe [C] | — |
Sub-processors to list in the privacy notice: Emergent (hosting, DB, LLM proxy), OpenAI, Anthropic, Google, Tavily,
Sentry, PostHog, Resend, Stripe, Google Places, Cloudflare Turnstile, Apple/Google sign-in.

### URGENT for owner review (production)
1. Unconditional PostHog snippet (US, pre-consent, session-recording config) in `frontend/public/index.html` — likely
   PECR/UK GDPR consent issue and possible capture of on-screen legal text. Proposed fix: remove the snippet (the
   consent-gated EU analytics remains). Needs approval + deploy.
2. Sentry PII: set `send_default_pii=False`, `max_request_body_size="never"` (backend) and `sendDefaultPii: false`
   (frontend). Needs approval.
3. Plain-text previews of encrypted conversations/transcripts in case_items — encrypt or drop. Needs approval.
4. All AI content (including health/criminal data in Ask Lex today) flows through Emergent's proxy — Clause 4.6 must be
   resolved for the *existing* service, not only Phase 2. Alternative to evaluate: direct provider accounts (own keys,
   direct DPAs, zero-data-retention options) — new paid accounts, needs approval.
Minimum temporary safeguards (proposals, need approval because they change customer experience): short notice in
the existing chat/upload helper text asking customers not to include unnecessary health/criminal details; keep Phase 2
off in production; strip names/addresses from Tavily queries; no new sensitive features until Clause 4.6 is resolved.
Encryption alone does not establish GDPR compliance.

## 13. Implementation sequence (after approval)
1. Urgent privacy fixes (section 12) — separate approval + release.
2. Benchmark harness extension + model probes (budget approval).
3. Triage + routing behind a new preview flag `lex_phase3` (no tier/allowance changes).
4. Adaptive reasoning configs S–X; new Deep Think pipeline (button unchanged).
5. Research planner; cross-provider critic for C/X.
6. Phase 2 quality fixes (section 8).
7. Benchmark run → choose models from results → owner review → Phase 4 allowances.

## 14. Approvals needed
Benchmark budget (≈ £16, cap £18; or reduced ≈ £7) · any model change · urgent privacy fixes · storage route (AWS
account/DPA or connectors) · any UI (consent, connectors, read-status label) · direct provider accounts (if chosen).
