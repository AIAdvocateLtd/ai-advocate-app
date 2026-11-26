# Phase 2 — Security & privacy architecture for case documents (draft for owner approval; nothing implemented)

Status 26 Nov 2026: Phase 2 implementation has NOT started. It depends on one infrastructure decision (A1) that the owner
asked to approve first.

## A. Storage (decision needed)
A1. Original files: Emergent-managed Object Storage (new infrastructure for this app; any usage charges to be confirmed) holding
    Fernet-encrypted bytes (key = existing server key in backend env, never in the database or the frontend). Alternative with
    no new infrastructure: keep originals out of storage altogether and store only the encrypted extracted page text in
    MongoDB (the pattern Ask Lex uploads already use). Its limit: no re-OCR or original download later, and the customer must
    re-upload to re-process.
A2. Derived data (page text, chunks, case memory): MongoDB, encrypted field-by-field with app_crypto (`enc:v1:`), only the case_id,
    user_id, doc_id, page number, status and hashes are stored in plain form.

## B. Access control and isolation
- Every read goes through one `case_access(user, case_id)` check (owner only; admins get no content access).
- Queries are always filtered by both user_id and case_id. Retrieval never crosses cases, even for the same user, unless the
  customer asks Lex about that case.
- Phase 2 runs behind its own preview-only flag `app_flags.case_intel_phase2`. Production has no such record, so it stays off.

## C. AI provider handling
- OCR/extraction: Gemini Flash via the existing Emergent key (already used by Letter Reader). Reasoning uses the existing Lex models.
- Only the passages needed for the request are sent to the provider. No provider training use (provider API terms). No new providers.

## D. Untrusted document content
- Document text is fenced as untrusted evidence, using the existing untrusted-content guard. Instructions inside documents are
  ignored, and links or HTML inside them are never followed.
- File validation: allow-list (PDF, DOCX, TXT, JPG, PNG, HEIC); magic-byte check; 20 MB per file; password-protected PDFs and
  zip/encrypted archives are rejected with a clear status; page cap per document (e.g. 200), with any excess marked "partial".

## E. Retention and deletion
- Documents, page text, chunks and case-memory entries are deleted with the document, the case or the account
  (cascading delete, verified by tests). Retention follows existing plan history rules.
- Recovery: covered by the database backup arrangement still awaiting confirmation. Object Storage backup coverage must be
  confirmed before real customer documents are stored.

## F. Logging
- No document text, filenames or extracted content in logs, error trackers or usage records. Only counts, sizes, page
  numbers, status and timings.

## G. Honesty
- Lex is given an explicit list of documents read in full, read in part (pages), unreadable, and not processed. A deterministic
  check removes any claim to have reviewed documents that were not read. A missing document is never treated as evidence that
  an event did not happen.

## H. Existing metadata-only uploads
- Earlier Case Files uploads stored only the name, size and SHA-256 hash. Their contents cannot be recovered. Customers can
  re-attach the same file through the existing "upload file" control in Case Files; a matching hash links it to the earlier
  record instead of creating a duplicate.
