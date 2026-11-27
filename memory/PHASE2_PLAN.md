# Lex 2.0 Phase 2 — Case & Document Intelligence: implementation plan

**Status 27 Nov 2026 (preview):** built — validation, extraction (PDF/DOCX/TXT/images), page refs, per-document encryption +
crypto-shredding, duplicate/relink/versioning, retrieval, case memory (AI, switched off), Lex case context + honesty guard,
documents status API, deletion cascade, mocked tests (tests/test_case_intel.py) and synthetic 15-document acceptance kit
(tests/phase2_acceptance; dry run passed, live run awaiting storage approval). Original-file storage NOT provisioned.

## Confirmed starting point (26 Nov 2026)
- Case Files `upload-file` stores metadata + SHA-256 only; file bytes are discarded, so no tool can read case documents.
- Ask Lex uploads: text extracted (max 5 files × 60,000 chars), encrypted at rest, no page markers, no OCR for scans.
- One-Tap Case Review: 3,500 chars per document. Letter Reader / Document Helper: Gemini reads the file per request.
- Case context sent to Lex: titles + 250-char descriptions of the 6 newest items (now explicitly labelled as such).
- Legal Vault: client-side encryption + PIN; the server never holds keys. Must stay that way.

## Architecture
1. **Encrypted document store** — Emergent Object Storage, one object per upload, encrypted with the app's server key
   (Fernet/AES, same app_crypto) before upload; Mongo `case_documents` holds metadata only (case_id, owner, sha256, mime,
   pages, status, extracted_at, retention). Duplicate detection by sha256 per user → "already uploaded" instead of re-upload.
2. **Extraction pipeline** (background task, status: queued → extracting → ready / partial / unreadable):
   PDF text layer per page (pypdf) → if a page has <30 chars, OCR that page with Gemini 2.5 Flash (existing provider);
   images (JPG/PNG/HEIC) → Gemini OCR; DOCX via python-docx. Output: page-numbered text, encrypted at rest.
   Unreadable/password-protected/partial documents are labelled and Lex is told exactly which pages it has.
3. **Case index** — chunks of ~1,200 chars with doc/page ids, encrypted text + a keyword index (Mongo text index on
   hashed/normalised terms or in-memory BM25 per request after decrypt). Embeddings are optional and would need approval
   (new paid service); Phase 2 can ship without them.
4. **Structured case memory** — encrypted per-case record: parties, key dates, events (with doc/page refs), claims,
   amounts, facts labelled confirmed / alleged / assumed / contradicted, open questions, missing evidence. Updated after
   each upload and each Lex exchange on that case (Haiku-class model). Owner-controlled deletion with the case.
5. **Case reasoning tools** (reuse existing UI):
   - Ask Lex on a case: retrieve top passages for the question + case memory → answer cites "Document, p. N".
   - Timeline: built from events with page references; contradictions flagged (two dates / versions of the same event).
   - Missing evidence: compare claim elements (from the legal rules) with evidence present.
   - Case Review / Analyse: multi-document reasoning over retrieved passages, chunked to avoid output truncation.
6. **Sharing between tools** — one server-side `case_access(user, case_id)` check used by Case Files, Ask Lex, One-Tap
   Case Review and Document Helper; documents are only ever read for the owning user. Legal Vault stays separate; any
   Vault→Lex sharing (device-side decryption + explicit consent) is a separate proposal needing approval.
7. **Honesty guarantees** — Lex receives an explicit list: documents read in full / partially (pages) / unreadable /
   not yet processed; the existing honesty rule + a deterministic check stop "I reviewed your documents" claims when none
   were read.

## Estimates
- Development: about 5–7 working days of agent time (storage + extraction 2, index + memory 2, tool integration 1–2,
  testing 1).
- Running costs (estimates): OCR only for scanned pages, Gemini Flash ≈ £0.001–0.003 per page; text PDFs ≈ £0.
  Case memory updates ≈ £0.001–0.002 per exchange. Retrieval adds ≈ 2–6k input tokens per case answer
  (≈ £0.006–0.02 on Sonnet). Typical case of 40 pages, 30% scanned: ≈ £0.03–0.05 one-off.
- Storage: average 1–3 MB per document; 1,000 active case users × 15 documents ≈ 15–45 GB in Object Storage.
- Privacy: special-category data likely (health, criminal, family) → encryption at rest, per-user access checks, no
  training use, retention matching the plan's history limits, deletion with case/account, DPIA update, privacy notice
  wording for document processing by AI providers (needs owner approval).
- Security tests: cross-user access attempts, malicious/prompt-injection documents, oversized/zip-bomb files, password
  PDFs, duplicate uploads, OCR failure paths, encryption-at-rest verification, deletion verification.
- Functional tests: 10 synthetic case bundles (text PDFs, scans, photos, contradictory documents), page-reference
  accuracy, timeline correctness, missing-evidence detection, no false "reviewed" claims.

## Future model selection (no changes in Phase 1/2 without approval)
- Route by task (chat / document reading / timeline / checking) × complexity × legal risk, using measured benchmark
  results, not tier alone. Candidate roles: fast model for screening and memory updates; strong reasoning model for
  complex/high-risk analysis; selective second-model check of only high-risk claims against retrieved sources.
- Benchmark plan: extend the 15-scenario set to 60, add 10 document-bundle cases, compare 2–3 configurations per task,
  measure accuracy/citation validity/latency/cost; professional review of a sample. Estimated AI cost £8–20 per round.
- Free users: same verification pipeline for everyone; capacity managed by renewable daily allowances, task-based
  routing (cheaper models for simple/low-risk questions only where benchmarks show no quality loss), prompt caching
  (≈30–50% off repeated instructions), shared source cache, and the existing cost backstops.
