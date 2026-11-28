# Phase 4 — accessibility & shared allowances (28 Nov 2026, PREVIEW ONLY, nothing deployed)
Flag: app_flags.phase4 (preview ON; apply_paid=false). Restricted-data guard: app_flags.restricted_data_guard (preview OFF
after testing). Code: backend/phase4.py, restricted_data.py, stage3.py hooks, server.py, frontend restrictedData.js.

## Implemented (preview)
- Free: 2 lifetime actions → 30 renewable units/month (UK calendar month, server-side; logout/reinstall cannot reset).
- Units: Lex S1/M2/C4/X12 (task level from Phase 3 router, never tier); letters 2, document analysis 3, translation 1,
  voice transcription 1, Courtroom Trainer turn 1, outcome 2, contract analysis 3, case review 4, Will 4, hearing 1/5 min.
  Tool weights are estimates (not measured in Phase 3 except document reading ≈ £0.007/document).
- Atomic charge (single conditional update) — 25 concurrent requests cannot pass 30 units; failed/refused answers refunded
  once via existing stage3 refund; dropped connections still save the answer and charge once (Phase 3 producer task);
  existing duplicate/retry/burst/one-at-a-time guards unchanged (duplicate blocks now counted for reporting).
- Free £1.50/month estimated-cost backstop (internal; estimate, not billing).
- Deep Think button, badge and counter hidden when Phase 4 is on; Lex picks depth automatically. Free can reach X with
  12 units; if X unaffordable → complex analysis with an honest note; if nothing affordable → no AI run, refund, plain
  message with units left and renewal date. Never charged above the units the customer confirmed.
- Existing confirm pop-up before tasks ≥ 4 units (no AI call: /api/usage/estimate). Existing usage notice shows units left.
- Free opens all dashboard tiles/categories and formerly paid-only tools within units (Live Assist stays paid).
- Paid plans: unchanged (legacy quotas incl. Deep Think quota, auto Deep Think within quota). 300/600/600 configured but
  inactive (apply_paid=false).
- Emergency rights: cached/static verified scripts always free; new AI scripts 3/day, 10/month, then the verified
  non-AI script + official contacts. With the guard on, a personal note is not sent (general script still served).
- Duplicate accounts: owner review list (same sign-up device + supporting signals: same sign-up network, similar email
  name); nothing automatic; household/VPN/shared network alone never listed. Owner can link (one shared allowance,
  conversations/cases/documents untouched) and unlink (own allowance restored). Customer sees notice + appeal route in the
  existing usage notice.
- Hardship: owner grants 1–300 extra units for the current month to an account/group (no documents collected).
- BCC backend reports: GET /api/admin/phase4/report, /duplicates; POST /link, /unlink, /hardship-units (admin only).
  No BCC screen added — needs your approval for where to show them.
- Restricted data: approved wording; screening on the device first (Ask Lex + every AI JSON tool via one shared rule
  set) and again on the server (middleware for all AI JSON pathways; Ask Lex stream; emergency note). Uploads (documents,
  audio, video, images: Case Files, document/evidence/contract analysis, voice/hearing transcription, OCR) fail closed
  with an approved-style message because they cannot be screened before an AI reads them.
- Scotland simple procedure (Form 3A, Civil Online, SSI 2016/200, claimant/respondent) and NI small claims (NICTS,
  no English/Scottish routes) official rules added to the existing guidance/source layer.

## Tests
tests/test_phase4.py 12/12 (local test DB, no AI). Phase 3/guidance/stage3 suites pass per file; remaining failures are
pre-existing live-server tests blocked by the no-paid guard; stage3_release 1 pre-existing failure. Browser
(iteration_70/71, no AI calls): all checks pass after fixing Free tile locks and hiding answer actions on held replies.
AI spend in Phase 4: £0.

## Not done / needs approval
Clause 4.6 unresolved (server screening still receives text on Emergent's backend; device screening is best-effort for
the official app only); Phase 2 off in production; BCC UI placement; paid allowances + grandfathering; Turnstile is skipped
for native apps via a client header and the device limit trusts a client-sent device id (both spoofable); confirm pop-up
only on Ask Lex (tools show cost via units notice only); typing/units text English only.
