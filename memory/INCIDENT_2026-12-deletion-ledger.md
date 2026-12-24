# Potential privacy incident: shared deletion-record copy (preview ↔ production)
Status: CONTAINED IN PREVIEW. Production containment requires a deployment (awaiting director approval). Drafted 24 Dec 2026.

## Timeline (UTC)
- **About 22 Dec 2026:** off-database copy of the account-deletion record added, at the single object path `deletion-ledger/accounts.json`, opened with the app's Emergent key. The preview environment starts reading and writing it.
- **23 Dec 11:50:** release published. Production starts merging the same object at startup and every 6 h. It imports 46 preview records (dated 25 Nov to 22 Dec) and writes its own records into the shared object.
- **24 Dec, about 12:20:** read-only production check identifies 46 production records with no production account. Recognised as a potential incident (date of awareness).
- **24 Dec 13:42:** preview fix applied:
  - preview stops reading and writing the shared object
  - its 2 copied production IDs are removed from preview
  - preview now uses its own encrypted, environment-labelled copy

## Affected information
- **What:** random account IDs (pseudonymous) and deletion dates only. No names, emails, conversations or documents.
- **Preview → production:** 46 preview test-account IDs were imported into production's deletion record.
- **Production → preview:** 2 production deleted-customer IDs were copied into preview, and the shared object.

## Possible access
- **Who could see the 2 production IDs:** anyone with access to the preview environment or its database (the company's development environment and Emergent as processor), plus the shared storage object.
- **Third parties:** no third-party disclosure was identified.

## Confirmed impact
- **No wrongful erasure:** none of the 46 imported IDs matches any production account (0 of 46), so no production account was erased wrongly.
- **Production's own records:** both genuine production records are intact.

## Containment
- **Done (preview):** the shared object is no longer used; production IDs removed; a per-environment key held only in each environment's own database; any copy labelled with, or encrypted by, another environment is rejected.
- **Ready for production (needs approval):**
  - quarantine the 46 as "Other environment — ignored" (kept, never applied)
  - switch to its own encrypted copy
  - empty the old shared object
  - status indicator in the Control Centre

## Remaining risks
1. Until production runs the fix, production keeps writing its 2 IDs to the shared object, and could import new entries if anything else writes there. Preview no longer does.
2. The storage credential is shared, so preview could still overwrite production's object (availability only). Encryption prevents it being read or forged. Separate credentials need Emergent (Support Q8).
3. Older versions of the shared object may remain at Emergent (Support Q9).
4. The 400-day retention is only adequate if Emergent's backup retention is 12 months or less (Support Q7).

## Regulatory assessment (needs director / DPO decision)
- **Is it a breach?** Possibly a personal data breach under UK GDPR: unauthorised transfer of pseudonymous identifiers between environments, and an integrity risk.
- **Art 33 deadline:** notify the ICO within **72 hours of awareness**, i.e. by **about 27 Dec 2026, 12:20 UTC**, unless the breach is "unlikely to result in a risk to individuals".
- **Recommendation:** likely not notifiable. The data is pseudonymous IDs of already-deleted accounts, it stayed within the controller's own systems and processor, and there was no wrongful erasure. **Record it in the breach register regardless (Art 33(5)).**
- **Individuals:** no notification to individuals (Art 34) is indicated.

## Update 24 Dec — ownership of the 2 genuine production records (read-only, IDs withheld)
- **Record A:** deleted 25 Nov 2026. **Record B:** deleted 10 Dec 2026. Both erasures are complete, and both ledger entries were backfilled from the deletion record.
- **What the deleted accounts still hold:** id, deleted flag and date, deletion status, a placeholder email, and the email-verified flags, including "grandfathered". Grandfathered means the account existed before email verification was introduced, so it is an older account.
- **What is not held:** class, creation date, plan, complimentary access, sign-in method, admin flag, or any Stripe customer or subscription.
- **Other collections:** none of the 17 checked collections holds anything linked to either ID. So there are no masked emails, and no usage months or plan to report.
- **Ownership: cannot be established** for either record, whether founder, internal, Emergent test or independent customer. The erasure removed the identifying information, as designed. No Stripe IDs remain; whether either account ever paid can only be checked in live Stripe for those dates.
- **Risk assessment (updated):**
  - The 2 IDs that reached preview and the shared copy are random identifiers of fully erased accounts.
  - No linked personal data remains anywhere checked, so the IDs cannot practically be tied to a person by anyone who saw them.
  - This supports "unlikely to result in a risk to individuals". It cannot be ruled out that one belonged to an independent customer.
  - The reporting decision remains with the director. Breach-register entry recommended either way.
- **24 Dec, director query:** the two `deleted-<id>@ai-advocate.local` addresses are the system-generated placeholders on these two deleted accounts. Every account deletion creates one, not only test accounts. The shared copy held only ID and deletion date. The placeholder is built from the ID alone and adds no information. The assessment above is unchanged.

## Production containment (24 Dec 2026, release deployed)
- **Old shared object:** emptied by production at 15:59 UTC. It is marked retired and now holds 0 entries, checked from preview.
- **Production's own copy:** production now writes its own encrypted, environment-labelled copy. Preview cannot decrypt it (InvalidToken, checked). Preview reads and writes only its own copy.
- **Cross-environment sync:** none remains.
- **Remaining limits:**
  - The storage credential is still shared, so either environment could overwrite the other's object. That would affect availability only: it would be detected as an error and the database stays the master copy. Separate credentials need Emergent.
  - Earlier versions of the shared object may persist at Emergent.
  - The 400-day retention vs backup retention is still unconfirmed. These questions are in the Support draft.
- **24 Dec, post-deploy (read-only, deployment agent):**
  - isolation migration ran at 15:59 UTC
  - 46 records quarantined, 2 live production records intact
  - sync status ok
  - legacy object retired (0 entries, confirmed from preview)
  - production copy unreadable by preview
  - no sync or retire errors
- **Still open:** shared storage credential (Emergent), possible old object versions, and backup retention (Support questions). The ICO decision and breach-register entry are for the director. The incident is NOT closed until Emergent confirms these points.
