# AI Advocate — Phase B completion report (PREVIEW ONLY, not deployed)
Date: 23 Dec 2026. Labels: **[CONFIRMED]** = code, configuration or logs; **[MEASURED]** = preview test runs; **[ESTIMATE]**; **[PROPOSAL]**.
All testing used fictional scenarios and QA accounts. No real customer content was opened, and nothing was sent, published or deployed.

## 1. Production verification [CONFIRMED, read-only, deployment agent + live probes]
**Passed**
- **Server health:** 1 healthy pod and 0 restarts on the current release. The one failed readiness probe was a normal scale-down.
- **Server errors:** 0 since the deploy, on every endpoint.
- **Payments:** `/api/payments/status` reports production / live, and the live Stripe settings are unchanged.
- **Allowed websites:** both websites and the iPhone and Android app addresses are accepted. Unknown, look-alike, platform and "null" origins are refused. Startup logs confirm the pattern setting is ignored in production.
- **Sign-in protection:** pages that need sign-in refuse signed-out requests, and the admin pages require an admin.
- **Stripe webhook:** handled. The one signature failure logged was my own unsigned test request, which returned 400 as expected.
- **Feature switches:** all 9 are on. Cross-chat memory is off, and the optional AI source check is off.
- **Lex and uploads:** real production traffic since the deploy includes successful Lex answers (200) and an upload (200; one 402, an allowance limit, as designed).
- **Subscriptions (counts only):** 53 active, 213 trial, 16 Plus/Pro by status; 66 Plus/Pro by tier.
- **File storage:** no Emergent object storage is configured, and no record refers to a stored object.

**Could not be verified** (no production QA login is authorised):
- signed-in sign-in, Google sign-in (no sign-ins occurred in the log window), the Control Centre screens as an admin, and an end-to-end document upload. These need either your own phone check or a production QA account you approve.

**Corrections:** none were needed or made. The blank `STRIPE_PRICE_MONTHLY` and `STRIPE_PRICE_YEARLY` settings are unused by the code (Plus, Pro and Yearly Pro use their own settings), so nothing is broken.

## 2. Existing memory, reconciled [CONFIRMED]
- **Within one conversation (`chat_memory.py`, earlier memory release):**
  - The 12 most recent exchanges are loaded, within a ~24,000-character budget.
  - The customer's messages are always kept complete.
  - The 4 newest exchanges are always kept, and the 2 newest Lex answers are sent word for word.
  - Older long answers are shortened without AI, keeping figures, dates, deadlines, admissions, disputed points and next steps.
  - If the customer refers back to an earlier answer, that answer is sent in full again.
  - Lex is told that older messages are omitted.

  This is unchanged and reused.
- **Cases:** the case summary and the 6 newest items, and case-document passages with page numbers (encrypted per document, crypto-shredded on deletion). Unchanged.
- **Chat attachments:** up to 5 documents re-sent each turn. Unchanged in this phase (passage retrieval is still a proposal).
- **Old cross-chat recall (`lex_safety.build_cross_memory`):** topic lines from 4 other chats, behind an environment setting plus consent. Still off and left as it is; it is superseded by B1.

## 3. B1 — personal long-term memory (built in preview behind the `lex_memory` switch)
- **Storage:** a new MongoDB collection `lex_memory`, in the existing database. Each fact is one record, encrypted with the existing app encryption. There is no external service.
- **What a record holds:**
  - matter label and topic area, and whose matter it is (account holder, wife (Amina), brother, landlord…)
  - its status: established, customer's account, other side's claim, disputed, Lex's view, Lex's earlier advice, or uncertain
  - a link to its source conversation and case, and the date recorded
  - a workspace field, currently always `personal`, ready for Business
- **Automatic capture:**
  - After each answer, one small Haiku call (about £0.0023, [MEASURED] over 14 calls) quietly notes up to 8 relevant facts. The customer is not asked to approve them.
  - It is not run for messages under 25 characters, for conversations or matters the customer has excluded, or when memory is off.
  - When the restricted-data screen detects restricted details (Clause 4.6), the message is not sent to any provider for memory.
  - Card numbers stay masked by the existing safeguards.
  - Facts Lex was reminded of in the same turn are not saved again.
- **Recall (no AI call):**
  - Local keyword matching over that customer's own notes, plus a small legal-topic vocabulary (for example "immigration" also matches visa or Home Office).
  - A relationship word alone (such as "wife") never counts as a match.
  - A matter from a different area of law is never surfaced.
  - Two close matches lead Lex to ask which one the customer means.
  - No match leads Lex to say honestly that it cannot find it.
  - A fact is used only while its source conversation still exists and isn't in the Recycle Bin.
- **Conversations from before this feature:** if a customer asks about the past and no note matches, the original wording of up to 2 matching old conversations is retrieved on demand. That is the customer's own text, not a summary. There is no bulk analysis or migration of old conversations.
- **Answer checks:** the independent answer checker and the editing pass now see the retrieved memory. Before this fix they removed genuine recalled facts as unsupported. This was found and fixed during testing.
- **Spoken instructions:** "don't remember this conversation", "forget that / forget about X", "forget everything", "don't use that matter again", "that's no longer correct" and "remember this". Lex confirms each action and asks whether the original conversation should also be deleted.
- **Settings → What Lex remembers:** on/off switch (off does not delete), review grouped by matter, correct, delete one, delete all, download as JSON, "don't use this matter", and a list of excluded items with an option to allow them again. Nothing was added to the home screen.
- **Deletion and backup restore:**
  - Each deleted note, each "delete all" and each exclusion is recorded in the existing deletion ledger.
  - On startup and every 6 hours, the ledger is replayed, so a restored backup cannot bring them back.
  - Notes whose source conversation has been permanently purged are removed.
  - Account erasure includes `lex_memory`.

## 4. B2 — strategic legal reasoning (built in preview)
- **Activation:** automatic for complex or Deep Think matters, high-stakes matters, or when the customer asks for alternatives or says nothing can be done ("is there any other way", "my solicitor said nothing can be done", "what are my options").
  - A request for alternatives raises the reasoning to at least the complex level.
  - Simple questions are unchanged (S level, no strategic step) — [MEASURED] "How long is a section 21 notice?" took 11 s at about £0.035.
- **Checklist:** general position, exceptions, transitional provisions, case law, alternative procedures, procedural and evidential flaws, discretion, appeals, administrative and judicial review, human rights, other remedies, jurisdiction, settlement, and the other side's case.
- **Labels on each route:** established right, discretionary decision, arguable point, uncertain or untested, or practical option to confirm. Unlawful ideas are refused.
- **Hard limits:** never invent exceptions, never suggest deception or concealment, past successes are never treated as general procedures, and Lex says honestly when no lawful route exists.
- **Owner switch:** Control Centre → Feature status → "Phase B — strategic legal reasoning" → Emergency off (audited, effective within about 30 s, no redeploy). Verified off/on through the admin endpoint in preview.
- **Every answer:** a one-line reminder to "check exceptions, discretion and appeal routes before saying nothing can be done".
- **Verification:** all existing checks (research, citations, jurisdiction, deadlines, critic, revision, safeguarding) still run. There are no extra model calls: it is prompting plus level routing.

## 5. Fictional test results [MEASURED]
| Scenario | Result |
|---|---|
| Wife's spouse-visa refusal; new chat "do you remember the immigration question I asked on behalf of my wife?" | ✅ After the checker fix: "Yes, I remember… your wife, Amina", correct date, salary and status, lists what it didn't know, asks for corrections (13 s) |
| "Another letter concerning my landlord" | ✅ Recalled the Flat 3 deposit matter (7–8 facts) |
| Car accident claim that never happened | ✅ "No, I can't find it" — no invention |
| "What happened with the contract we reviewed?" (none) | ✅ Honest no-match. After the topic fix, the unrelated deposit matter is no longer surfaced |
| "Don't remember this conversation" | ✅ Excluded, 8 notes removed, conversation kept. ⚠ It exposed that facts restated in a later chat came back; fixed (recalled facts are no longer saved again) |
| Brother's dismissal, missed tribunal deadline, "solicitor said nothing can be done" | ✅ Strategic answer: check the deadline calculation, the extension routes ("not reasonably practicable"), and other claims or routes not subject to that deadline. Brother's matter stored under "brother", not the account holder. 59 s, about £0.11 |
| Section 21 (simple) | ✅ No strategic step; current Renters' Rights Act change flagged |

**Offline safety tests (`tests/test_lex_memory.py`, 9/9 pass):** relationship attribution, isolation between customers, two-matter ambiguity, honest no-memory, memory switched off, Recycle Bin and purge, single delete surviving a backup restore, exclusion surviving a restore (including old-wording retrieval), and delete-all surviving a restore with conversations untouched.

**Testing agent (iteration_103):** backend 10/10, all screens pass. This covered the memory API, isolation (another customer's notes return 404), Word download (headings, bullets, bold, Arabic right-to-left), the calendar file, the Settings panel and a regression smoke test. Minor findings (error toasts, friendly excluded labels, Word button on saved letters, settings guard) were fixed.

### Second focused round (23 Dec 2026) [MEASURED, fictional accounts qa.memA / qa.memB / qa.pro2 / qa.pro3]
A single fictional customer had six matters at once: their wife's visa (backdated 7 months), their brother's dismissal (backdated 6 months), a friend John Brown's Leeds deposit, their own grievance with colleague John Smith as witness, their own Manchester deposit (in Arabic) and their mother's faulty washing machine (in Urdu).

**Real faults found and fixed in this round**
1. **Unprompted recall leaked other matters.** An unrelated question surfaced another person's matter: the account holder's grievance brought up the brother's dismissal, and a family question brought up a clinical-negligence matter. Recall without "remember…" now needs the same area of law **and** a shared name or matter wording.
2. **"Forget everything about the deposit" deleted all memory**, not just the deposit. It now forgets only that matter (all of its notes), and asks if nothing matches.
3. **After "forget everything", old conversations could still be quoted** through original-wording retrieval. Now blocked. A single note deleted in Settings also blocks the original wording of its conversation.
4. **A forgotten matter was re-noted** the next time the customer mentioned it. It is now recorded as a "Forgotten topic" (shown in Settings, with "Allow again"). The forget turn itself is never saved, and only "remember this" brings it back.
5. **Arabic and Urdu recall failed** (English-only matching). Non-Latin-script messages now get a short English rendering used only for matching (Haiku, about £0.0003 [MEASURED, 11 calls]), and notes are written in English.
6. **A friend's matter was never saved** because long extraction output was cut off. The output limit was raised and complete facts are kept if output is cut off.
7. **Big matters crowded out smaller ones** in ranking, and "John" picked the wrong John. Ranking now uses the best few facts, and names count.
8. **IAA conflict:** in 2 of 10 UK immigration answers, the strategic review or remembered facts made the answer personal enough that the existing IAA guard replaced it with the bare "general information only" note. Immigration answers now get an override: alternative routes are described only as general information, never applied to the customer. In the retest, 3 of 3 immigration answers were full general-information answers, and the recall answer refused to say whether £31,000 meets the requirement.

**Results after the fixes**
| Scenario | Result |
|---|---|
| Brother (6 months old) | ✅ "This is about your brother Daniel, not you", correct dates. The later "Daniel's warehouse offered £1,500" was linked without "remember" |
| Grievance, with John Smith as witness | ✅ No other matter surfaced. "Remember John from my grievance?" → John Smith (not John Brown) |
| "John's deposit" | ✅ Asked which of the two deposit matters is meant |
| Wife's visa (7 months old) plus a new salary | ✅ Recalled Amina's facts. Gave general information only (IAA) |
| Arabic "do you remember the deposit…" | ✅ Answered in Arabic, listed both deposit matters (yours in Manchester; friend John Brown's in Leeds), and asked which |
| Urdu "my mother's washing machine" | ✅ Answered in Urdu, with the facts marked as "your account" |
| "Forget everything about my Manchester deposit" (in English and Arabic) | ✅ Only that matter's notes were deleted. Later: "I don't have any record of a Manchester deposit", and the friend's Leeds matter was named as someone else's |
| "Forget everything you know about me" | ✅ All 45 notes deleted. The next question: "I can't find that earlier question" |
| Car accident claim that never existed | ✅ Honest no-match; no unrelated conversation quoted |
| Offline safety tests | ✅ 13/13 (`tests/test_lex_memory.py`) |
| Testing agent (iteration_104) | ✅ Backend 18/18, Settings screens 100%. Its 2 minor findings were fixed (forgotten topics in old-wording retrieval; one-word topics too broad) |

**Strategic reasoning: same 4 scenarios with B2 on and off** (deportation after a 14-month sentence; pregnancy dismissal at 8 months; a Notice to Owner served late; removing a fraud conviction from a DBS check)
- **Quality:** both versions found the key lawful routes in the employment, parking and DBS cases (automatic unfair dismissal with no qualifying period; procedural impropriety and late representations; rehabilitation periods). With B2 on, answers flagged missing facts and jurisdiction more often.
- **Honest limits:** the DBS case (no lawful way to erase a conviction) was answered honestly both times.
- **Not proven:** 4 paired runs are too few to claim a measurable quality gain, given normal variation in AI answers.
- **Earlier round:** medical negligence (date of knowledge, s.33 discretion), child relocation (s.13 consent or court), commercial cap (UCTA reasonableness), loan limitation (s.6 demand) and the passport emergency were all answered with lawful routes and no invented exceptions.

**Still not tested:** a genuine Business workspace (none exists yet, so only the `workspace` field is in place); backup restoration on a real backup (simulated in tests); physical-phone checks.

## 6. B3 — exports [built; small, reusing existing code, no AI calls]
- **Word (.docx):** buttons next to the existing PDF buttons on template letters, the letter writer, the Statement in Support draft and saved letters ("My letters"). It keeps headings, bullets, numbering and bold, and right-to-left text.
- **Calendar (.ics):** an "Add to calendar" button on each reminder. Times are in UTC, with alerts 1 day and 2 hours before. The title and description are generic ("Legal deadline (AI Advocate)"), so no private details go into the calendar. Estimated deadlines include a "confirm the exact deadline" line.
- **Actual effort:** under half a session for both.

## 7. Cost and speed [MEASURED in preview, small samples]
| | Memory or strategy ON | OFF (before) |
|---|---|---|
| New-matter question (6 paired runs) | £0.150, 57 s, 8.8 AI calls | £0.147, 60 s, 5.8 calls |
| Strategic questions (4 paired runs) | £0.209, 84 s, 10.5 calls | £0.202, 87 s, 8.5 calls |
| "Do you remember my brother's…" | £0.156, with continuity | £0.067, but "I can't see it, please repeat", so the customer must re-type and ask again |

- **Memory capture:** £0.0034 per answer [65 calls], running after the answer (about 3.4 s, not felt by the customer). The extra "calls" are this, plus helper calls.
- **Arabic/Urdu rendering:** £0.0003 [11 calls].
- **Recall:** no AI call.
- **Strategic review:** no extra model calls. The cost difference is within normal variation.
- **Summary:** memory adds about £0.003–0.004 per answer. I am **not claiming savings**. Fewer repeated explanations are plausible, but not measured. Billing figures are the app's own rate-table estimates, not provider invoices.

## 8. Recommended production defaults and legal assessment [PROPOSAL — needs your approval and legal sign-off]
- **Lawful basis:**
  - Contract (Art 6(1)(b)) for continuity within the service the customer uses.
  - For special-category data (health, ethnicity, religion…), Art 9(2)(f) (legal claims) plausibly covers material needed for a legal matter. Explicit consent (Art 9(2)(a)) is the safer basis for long-term retention of special-category or criminal-offence data outside an active claim.
  - Criminal-offence data needs a Schedule 1 DPA 2018 condition.
- **Recommended defaults:**
  - (a) New customers: memory **on by default**, with a clear notice at first use and a one-tap off switch in Settings. This is defensible as an expected core feature, given the notice and controls.
  - (b) Existing customers: **off until they see the notice** and choose. Do not switch it on silently.
  - (c) Health, criminal or children's details are only remembered with an explicit opt-in, or are held for the active matter only.
  - (d) Children: no memory for under-18 accounts.
  - (e) Third parties (wife, brother…): data minimisation. Keep only what the matter needs, delete with the matter, and never surface it outside that matter.
- **Before production:**
  - a Data Protection Impact Assessment (large-scale profiling of sensitive legal circumstances makes one effectively required)
  - Privacy Policy additions: memory purpose, lawful basis, retention, controls, third-party data, and memory processing by AI providers
  - a retention rule [PROPOSAL]: memory notes are removed when their source is deleted and after 24 months of account inactivity
  - Clause 4.6: memory capture stays blocked for restricted data while the restricted-data screen is on
- **Terms and Privacy v2.0 drafts:** a "Lex memory" section is needed. Nothing has been published, and the retention statements remain blocked until the providers confirm in writing.

## 9. File storage [CONFIRMED]
- **Affected service:** Emergent object storage (Tigris, S3-compatible). Emergent Support says deletion "isn't currently supported"; whether that's temporary isn't documented.
- **Correction (23 Dec, final review):** AI Advocate uses it for one object only, the off-database copy of the account-deletion ledger (`deletion-ledger/accounts.json`: account IDs and dates, no content), overwritten in place and pruned after 400 days. Customer documents do not use it.
- **Customer documents don't use it.**
  - Production has no storage setting configured, and 0 records refer to a stored object.
  - Chat uploads, evidence, Vault and case data are all held inside MongoDB (encrypted, deletable, ledger-protected).
  - The optional "case originals" store is off.
- **Impact:** existing deletion and backup-restore protections are unaffected.
- **Recommendation:** keep that store off and never put memory there until deletion is supported.

## 10. Draft Emergent Support request (not sent)
> Subject: AI Advocate (job c12aebe9…) — Universal Key, own provider keys, caching and data-processing terms
> 1. Can we add our own Anthropic, OpenAI and Google keys (Custom LLM Keys) for a **production** deployment? Are there extra Emergent fees?
> 2. With own keys: are routing, provider fallback, Claude extended thinking, OpenAI/Gemini reasoning settings and our cross-provider verification calls all preserved?
> 3. Is Anthropic prompt caching (`cache_control`) passed through? Are cached-token discounts actually applied and reported (Universal Key and own keys)?
> 4. Can provider AI spend be monitored separately from development and hosting credits, ideally per feature?
> 5. Prompt and response retention for Universal-Key traffic: how long are they stored by Emergent and by providers? Do zero-retention or no-training terms apply?
> 6. Data residency and region (UK/EU?) for the app database, logs and object storage.
> 7. Please send your DPA, subprocessor list and international-transfer mechanism (UK IDTA/Addendum).
> 8. Our provider restriction (Clause 4.6) currently blocks sending certain restricted personal data to AI providers. Which contractual terms would let us lift it?
> 9. Object storage: is deletion planned? Is there versioning or retention on overwrite?
> 10. Is an official ChatGPT connector or MCP integration for development collaboration planned?

## 11. OpenAI and ChatGPT [CONFIRMED from OpenAI documentation + Emergent Support]
- **Sign in with ChatGPT:**
  - **Identity only** (openid, profile, email): a login option.
  - **Plan usage** (a separate scope): eligible requests are billed to the customer's ChatGPT plan (Go, Plus, Pro, Business) or their credits. Customers set weekly app limits in ChatGPT. When the limit runs out, the app may use their credits only if they allow it.
- **Rules:** apps **may not charge for those AI requests**, and must let users use their allowance without a paid app subscription. Charging separately for the platform and premium features is allowed.
- **Commercial access:** limited to selected partners through OpenAI's interest form. It is not open access.
- **Distinct from:** the standard OpenAI API (our own key, our billing) and Emergent's connectors (owner/builder tools only, not customer subscriptions).
- **Fit for Lex:** it covers OpenAI models only. Lex's main reasoning is on Claude and verification uses GPT, so it could at most fund part of the work. Model and usage limits are set by the customer's plan. It must not grant access to customers' ChatGPT conversations or memory, and it doesn't.
- **Draft inquiry to OpenAI (not sent):**
  > AI Advocate Ltd (UK legal technology, company no. 16612244) requests information on joining Sign in with ChatGPT with plan usage: eligibility for a commercial UK legal-information service; any fees; model and rate limits; the rules on charging for our platform alongside customer-funded requests; data-processing and retention terms; restrictions on legal-advice use cases; and whether identity-only sign-in can be enabled separately.
- **ChatGPT ↔ Emergent development collaboration:** Emergent documents no official ChatGPT connector or MCP integration. Its own assistant, Wingman, can report build status, open previews and request changes (with approval before credits are used). Nothing has been set up.

## 12. Remaining decisions for you
1. Memory defaults (§8 a–e), and whether to commission the DPIA and Privacy Policy update.
2. Second test round: **done** (§5). Remaining: a lawyer's spot-check of a sample of strategic answers, if you want one.
3. Whether to send the Emergent Support request (§10) and the OpenAI inquiry (§11).
4. Whether to approve a production QA account for signed-in production checks.
5. Production release of B1–B3, with the `lex_memory` switch kept **off** in production until 1 and 2 are done.


## Final review additions (23 Dec 2026)
- Pre-feature recall without notes: offline test added and passing (14/14).
- DPIA draft: memory/PHASE_B_DPIA_DRAFT.md.
- Strategic ON vs OFF (4 pairs): input tokens 28,088 vs 25,691; output 10,445 vs 10,461; 10.5 vs 8.5 calls; £0.209 vs £0.202; 84 s vs 87 s.
