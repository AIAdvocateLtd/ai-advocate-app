# Phase 2 — Security & privacy architecture for case documents (preview only)

Status 27 Nov 2026: provider-independent components are BUILT in preview behind `app_flags.case_intel_phase2`
(enabled=true, ai_enabled=false). Original-file storage is NOT provisioned (awaiting owner approval). Production has no
flag record → everything is off there. Code: `backend/case_intel.py`, `server.py::_case_intel_upload`, `GET /api/cases/{id}/documents`.

## A. Storage
A1. Original files — candidate: Emergent Managed Object Storage (Tigris S3-compatible). Adapter `EmergentObjectStore`
    exists but is only used when env `CASE_DOC_ORIGINALS=emergent_object_storage` (NOT set). Ciphertext only.
    Documented facts (Emergent support/playbook, unverified summary): 2 GB included (Standard/Pro), then 0.03 credits/GB/day;
    no upload/download/transfer charges documented; 100 GB max (support can raise); NO delete API; no presigned URLs;
    AES-256 at rest, HTTPS in transit. NOT documented: regions/residency, key management, provider/admin access,
    backup/recovery, SLA, DPA; Emergent states it is not yet GDPR compliant. Must be confirmed before customer documents.
A2. Derived data (page text, per-document facts, case memory): MongoDB, encrypted.

## B. Encryption & deletion (crypto-shredding)
- Each document has its own Fernet key, wrapped with the server key `AA_DATA_KEY` (never in DB plain, never in frontend).
- Filename, page text, extracted facts (and the original, once stored) are encrypted with the document key; case memory has
  its own key. Plain fields: ids, sha256, mime, size, page numbers, status, timestamps, version.
- Permanent deletion (recycle-bin purge, 30-day sweeper, account erasure) removes page rows and the wrapped key → any stored
  ciphertext (including objects in a store without a delete API) becomes unreadable. Soft delete hides the document from Lex
  immediately; memory built with a removed document is never shown.
- AA_DATA_KEY loss = loss of all documents → owner must keep an offline escrow copy of the key.

## C. Access control
- Every read filters by user_id + case_id and requires the case and its Case Files item to be live. Other accounts → 404.
- Admins have no document-content endpoint.

## D. Untrusted content
- File allow-list by magic bytes (PDF, PNG, JPEG, HEIC, WEBP, DOCX, TXT), 20 MB read limit, 200-page cap (excess = partial),
  password-protected / damaged / zip-bomb DOCX rejected with a reason.
- Document text is fenced as untrusted evidence (content_guard), injection patterns are flagged and trigger the existing
  customer security note; the fact extractor records `embedded_instructions`.

## E. Honesty
- Lex receives an app-checked list: read in full / read in part (pages) / still processing / could not be read (reason) /
  contents not available (legacy metadata-only uploads). Deterministic `honesty_fix` removes "I reviewed your documents"
  claims when none were readable. Missing documents are never treated as proof.
- Hashes, upload times and versions are recorded; Lex is told they do not prove authenticity or admissibility.

## F. Logging
- No document text or filenames in logs; only error class names, counts and statuses.

## G. Legal Vault
- Untouched: client-side encryption + PIN; no server access; no "Share with Lex".

## H. Earlier uploads
- Metadata-only items stay. Re-uploading the same file (same sha256) links it to the existing item (`relinked: true`); an
  identical file already read returns `duplicate: true`. Nothing is invented for unrecoverable files.
