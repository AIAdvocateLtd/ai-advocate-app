# Encryption key recovery & post-restore deletion procedure (Case Files documents)

Scope: server-side keys for Case Files document intelligence (Phase 2) and existing field encryption. The Legal Vault is
separate (client-side keys + PIN; the server never has them) and is not covered or changed by this procedure.

## Keys
| Key | Where it lives | Protects |
|---|---|---|
| `AA_DATA_KEY` (server key) | Platform secret / backend environment only. Never in GitHub, logs, email, frontend or the database. | Wraps every per-document key; existing encrypted fields |
| Per-document key | Database, wrapped by AA_DATA_KEY (`case_documents.wrapped_key`) | Page text, filename, extracted facts (and an original file, if storage is ever approved) |
| Per-case memory key | Database, wrapped (`case_memory.wrapped_key`) | Structured case memory |

Losing AA_DATA_KEY = every document and encrypted field becomes permanently unreadable. Leaking it = anyone with a
database copy can read them.

## Escrow (owner action, once, and after any rotation)
1. The owner (only) copies AA_DATA_KEY from the platform secrets screen.
2. Store two offline copies: a password manager vault with 2FA owned by the business, plus a sealed paper copy in a safe.
   Never email it, paste it in chat/tickets, commit it, or store it next to database exports.
3. Record (without the key) where the copies are and who can access them.

## Recovery (key lost from the environment)
1. Owner retrieves the escrow copy and re-enters it as the `AA_DATA_KEY` secret through the platform secrets screen.
2. Restart the backend. Check `/api/health`, then open one synthetic test case to confirm documents decrypt.
3. If no escrow copy exists, the data cannot be recovered — tell affected customers to re-upload.

## Rotation (suspected exposure)
Requires a planned, owner-approved maintenance task (re-wrap every per-document key under a new key, then retire the old
one). Not implemented yet; do not attempt ad hoc.

## Deletion that survives a database restore
- Every permanent deletion (recycle-bin purge, 30-day sweeper, account erasure) shreds the document (pages, facts,
  filename and wrapped key removed; case memory dropped) and writes its id to `deletion_ledger` (ids only, no content).
- The 6-hourly sweeper re-applies the ledger, so if a backup that predates a deletion is restored, the restored wrapped
  keys and page text are removed again on the next sweep.
- If the restored backup predates the ledger entries themselves, replay from an off-database copy:
  1. Regularly (e.g. weekly) download `GET /api/admin/deletion-ledger` (admin only; ids only) and keep it with the
     backup records — not in GitHub.
  2. After any restore, before reopening to customers: `POST /api/admin/deletion-ledger/replay` with `{"ids": [...]}`
     from the latest saved copy.
- Limits: the backups themselves still contain the encrypted data until they expire; crypto-shredding does not by
  itself satisfy every data-protection deletion obligation (backup retention periods must be documented in the privacy
  notice, and the provider's backup deletion terms confirmed).
