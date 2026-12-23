# AI Advocate — Phase B assessment: Lex long-term memory, strategic legal intelligence and connectors
Date: 22 Dec 2026. ASSESSMENT ONLY: no code, data, settings or infrastructure were changed and nothing was deployed.
Evidence used: code review of the current release (same code in preview and production), preview switch states,
non-content production metadata (deployment agent, read-only), Emergent Support answers, and earlier recorded
cost reviews. No customer conversation, document or recording was opened.

Labels: **[CONFIRMED]** = seen in code, configuration or recorded data. **[ESTIMATE]** = my calculation from
stated assumptions. **[PROPOSAL]** = not built.

---------------------------------------------------------------------------------------------------------------
## 1. What Lex can remember today [CONFIRMED]

| Scope | What Lex sees | Limits |
|---|---|---|
| Same conversation | The 12 most recent exchanges, in order (`chat_memory.py`), within a ~24,000-character budget. The 4 newest are always kept, and the 2 newest Lex answers are sent word for word. Older long answers are shortened without AI, keeping figures, dates, deadlines, admissions, disputed points and next steps. The customer's own messages are always complete. | Exchange 13 onwards is not sent. Lex is told that earlier messages are omitted, so it doesn't pretend to remember them. |
| Other conversations of the same customer | Code exists (`lex_safety.build_cross_memory`): a one-line topic of the customer's 4 most recent other chats, plus a "Connected to" link. | **OFF.** It needs server setting `LEX_CROSS_MEMORY_ENABLED=1` **and** per-customer consent (`memory_consent.cross_chat`). The app has no consent control, so in practice Lex does not remember other conversations. Even when on, it is only the first line of each chat, not facts. |
| Saved cases (Case Files) | When a chat is opened from a case, Lex gets the case name, category, status, the customer's summary (600 characters) and the 6 newest case items (title + 250 characters), fenced as untrusted background. | Only the 6 newest items, short snippets, and only when the chat is linked to that case. Nothing is retrieved from older items. |
| Case documents (case intelligence) | Documents added to a case are read once (text layer or OCR), stored encrypted page by page, each with its own key (crypto-shredding). Per question, relevant passages are retrieved by local keyword search (no AI), with page numbers. An AI-built "case memory" (facts across documents) is kept encrypted and marked out of date when documents change. It is never shown if a document was removed. | Preview: switched on. Production: see §9. Works per case only. |
| Documents attached to a chat | Up to 5 attached documents (up to ~60,000 characters each) are sent on every turn of that conversation. | Whole documents are re-sent each turn, which costs more on long chats. They are not reused in later conversations. |
| Months or years later | Conversations are kept (encrypted) until the customer deletes them. Lex does **not** retrieve an old conversation in a new chat. A customer returning after six months must reopen the old chat or the case. | This is the main gap. |
| Deletion | Deleting a conversation, case or account removes the records. Case documents are crypto-shredded. A deletion ledger (tombstones) re-applies deletions if a backup is restored. | Any new memory store must be added to the same ledger. |

## 2. Long-term memory limitations [CONFIRMED]
1. No retrieval across conversations: Lex cannot answer "do you remember my deposit dispute from June?".
2. Case context covers only the 6 newest items as snippets. Admissions, amounts and dates in older items are invisible unless
   they are in an uploaded document.
3. Facts are not labelled by status (established / customer says / other side says / Lex concluded) anywhere except in the
   new case-memory synthesis.
4. Letters Lex generated, earlier recommendations and outstanding steps are not indexed for later recall.
5. Attached documents are re-sent in full on every turn of a chat, instead of retrieving only the relevant passages
   (case documents already do this).
6. There is no "What Lex remembers" screen. Customers can delete chats, cases and documents, but not view or manage remembered facts.

## 3. Strategic legal reasoning today [CONFIRMED]
- Proportionate depth (`lex_phase3`): S (simple), M, C (complex) and X (Deep Think, Opus). It is chosen from complexity,
  high-stakes detection, deadlines, conflicting jurisdictions and the number of documents read. The complex prompt already asks Lex to cover every issue
  (including unraised ones), the documented / alleged / assumed status of facts, contradictions, the other side's
  arguments, weaknesses, procedure, deadlines and costs, and to distinguish entitlements, strong arguments, possible arguments and long shots.
- Verification is already wrapped around answers: legislation.gov.uk checks, citation and case guards (41 checked
  landmark cases), date and deadline calculators, a selective cross-provider critic, safeguarding, high-stakes rules and
  official-source guidance rules.
- **Weakness (matches your example):** no step makes Lex search for *alternative lawful routes* before concluding "not possible".
  - The refugee travel-document case needed an exception-seeking line of inquiry. Examples: administrative discretion,
    presenting circumstances to officials at a juxtaposed control, emergency or one-way documents, consular discretion.
    Lex only reached it once you told it.
  - Nothing detects a "no-solution" conclusion and triggers a structured second look.
  - Foreign-law and administrative-practice research (the French side) relies on general web search, not official sources.

## 4. Recommended architecture [PROPOSAL]
**A. Memory: reuse the existing encrypted case-intelligence pattern. No external memory service is needed.**
1. **Matter memory records:** small encrypted fact entries, one per fact. Each holds:
   - matter (case) id and workspace id
   - type: date, deadline, amount, party, document, admission, allegation, argument, recommendation, letter or outstanding step
   - status: established, customer's account, other side's account, or Lex's conclusion
   - a pointer to its source: conversation and message, case item, or document page
   - date recorded
   - confirmed by customer: yes / no

   They are encrypted per matter with the same Fernet-per-record and crypto-shredding scheme, and filtered by user and workspace on every query.
2. **Capture:** after an answer, a cheap extraction step (Haiku or Gemini Flash, only when the chat is linked to a matter, or the
   customer says "remember this") proposes facts. The customer approves, edits or rejects them. Unconfirmed facts are treated as
   questions, never as evidence.
3. **Recall:** a deterministic router first, with no AI.
   - It detects "remember / last time / my case with…" and matches the question against the customer's matter titles and fact index (local keyword search, as case documents already use).
   - One clear match: the top 5–10 facts **and their original source passages** go to Lex, never just a summary.
   - Several possible matches: Lex asks which matter.
   - No match: Lex says it cannot find it. It never guesses.
4. **Never send the whole history to an AI provider.** It's selective retrieval only, within a fixed budget (about 3,000 tokens).
5. **Re-verification:** recalled law-dependent facts (limitation periods, rules) are labelled "recorded on <date>" and
   re-checked through the existing legal research before Lex relies on them.
6. **Workspaces:** every memory record carries `workspace` (personal, or business:<org>). Retrieval never crosses workspaces.
   Sharing between them needs an explicit, audited customer action. This prepares for AI Advocate Business without building it.
7. **Deletion:** memory records are added to the erasure, export and deletion-ledger code. Deleting a source deletes the facts it produced.
8. **Attached documents:** switch from sending whole documents every turn to passage retrieval, as for case documents. This is a
   cost saving with the same evidence.

**B. Strategic intelligence: one conditional step, reusing existing research and verification.**
1. **Trigger:** depth C/X, or a high-stakes matter, or an answer that concludes "not possible / no right / cannot" (detected without AI).
   Simple questions are unaffected.
2. **"Alternative routes" checklist** added to the existing complex reasoning prompt. Before saying "no solution", Lex works through:
   - the standard position
   - statutory exceptions, exemptions and transitional provisions
   - discretion and who exercises it (with the official guidance)
   - appeals, review and complaints
   - human-rights angles
   - alternative remedies and forums
   - jurisdictional and cross-border options
   - procedural and evidential weaknesses
   - negotiation and settlement
   - the other side's options
3. **Labelled output:**
   - Each route is tagged as: established right, discretionary decision, arguable point, untested interpretation,
     practical option needing confirmation, or not advisable / unlawful.
   - Each route gets an "ask / confirm with" line (official body or adviser).
4. **Hard limits (existing safeguards plus new checks):**
   - Never suggest deception, concealment of material facts or circumvention.
   - Immigration and border matters always point to regulated advice (OISC/solicitor) and the official body.
   - Past personal successes (like your example) are never presented as a procedure.
5. **Verification:**
   - Each route goes through the existing source checks, jurisdiction checks and critic.
   - Unverified routes are shown as "possible — not confirmed", never as advice.

## 5. Integration with existing tools [PROPOSAL; reuse noted]
| Tool | Benefit | Reuse |
|---|---|---|
| Lex conversations | Recall of matters, "do you remember…", clarifying questions | chat_memory, case_intel retrieval |
| Case Files / Case Timeline | Facts and deadlines fill the timeline; Lex sees older items, not just the 6 newest | case_items, deadline_calc |
| Lex Vault | **Excluded.** The vault is encrypted on the customer's device and the server cannot read it, so it is unchanged | — |
| Courtroom Trainer, Their Argument, Best & Worst Case, Predict Outcome | Start from confirmed matter facts and the other side's allegations, instead of the customer retyping them | existing prompts + memory block |
| Contract Tools, Evidence analysis | Store findings as matter facts, with page references | case_intel extraction |
| Legal letters | Generated letters are saved as matter facts, so follow-up letters stay consistent | letters + case_items |
| Deadline reminders | Remembered deadlines become reminder suggestions (customer confirms) | reminders, deadline_calc |
| Emergency Rights | **No memory by default** (speed and safety). Optional "use my saved case" only with a tap | — |

## 6. Privacy and security [CONFIRMED rules + PROPOSAL]
- No new provider or external service: memory stays in the existing MongoDB, with the existing encryption.
- Customer controls [PROPOSAL]:
  - Settings → "What Lex remembers": view, edit, delete, delete all and download.
  - Separate switches: matter memory on/off, and recall across conversations on/off (default **off**, opt-in).
  - "Forget this matter."
  - A memory indicator in chat ("Using: Deposit case — 4 facts").
- Clause 4.6 / restricted-data guard, card masking and privacy scrubbing apply to the memory block exactly as to chat today.
- Special-category data (health, criminal, immigration) is only stored with explicit consent. The DPIA and privacy notice must be updated before launch.
- Open platform point [CONFIRMED by Support]: Emergent object storage currently does **not support deletion**. Memory must stay in
  MongoDB (deletable), not object storage.

## 7. Costs [ESTIMATE unless stated]
Recorded baseline: about £0.03 per Free question and £0.072 per Pro question.
Model rates (app rate table): Sonnet 5.5 £1.75 per million input tokens and £8.80 per million output tokens.

| Item | When | Extra per use |
|---|---|---|
| Memory recall (local search) | Recall questions only | £0, about 20–80 ms |
| Memory block sent to Lex (~3k tokens) | Recall questions only | ≈ £0.005 |
| Fact extraction (Haiku or Flash) | Linked-matter chats, per answer | ≈ £0.001–0.003 |
| Strategic "alternative routes" step | Complex, high-stakes or "not possible" answers only (est. 10–20% of questions) | ≈ £0.02–0.05, +5–15 s |
| Attached documents via passages instead of whole files | Every turn with attachments | **Saving**, est. 30–70% of input on long chats |
| Storage | ~1–5 KB per fact; 1,000 customers × 200 facts ≈ 0.2–1 GB | negligible in the existing database |

Blended: about +£0.003–0.01 per average question. Complex matters cost about £0.03–0.06 more. There are no new subscriptions, charges or caps.

Development [ESTIMATE, low confidence]: B1 memory core + controls, about 3–4 build sessions; B2 strategic step, about 1–2; B3 tool integration, about 2–3; plus
testing about 1–2. Emergent doesn't publish credits per session. I suggest checking Credit Usage after B1 to calibrate before approving B2/B3.

## 8. AI providers and connectors
**A. AI providers [CONFIRMED]**
- **Current routing:** Lex uses Anthropic (Sonnet 5.5 main; Opus 5.5 for Deep Think; Haiku for side tasks), OpenAI (gpt-6-sol critic) and Gemini
  (OCR and document facts), all through the **Emergent Universal Key**.
- **Billing (Support):** Universal Key usage comes from the same Emergent credits, at no markup. It can be filtered in Account Settings → Credit Usage
  (Type "Universal Key"), and a daily limit can be set.
- **Own keys:** your own Anthropic, OpenAI or Google keys can be added under Custom LLM Keys. Those calls are then billed by the provider,
  not from Emergent credits, while routing and fallback are kept. This separates AI spend from development and hosting credits.
- **Not documented (ask support@emergent.sh with job ID):**
  - whether there is an extra fee for own keys
  - whether own keys work in production
  - whether prompt caching (`cache_control`) is passed through
  - retention periods and a DPA for Universal-Key traffic
- **Prompt caching:** Lex's long fixed instructions would benefit, an estimated 20–40% less input cost on Sonnet *if* caching passes through. This
  needs confirming, then a small preview benchmark.
- **The Claude / ChatGPT / Gemini "connectors" in the Emergent catalogue are builder tools.** They would not make Lex more intelligent; the
  models are already the same ones. No evidence that adding providers would improve intelligence or reduce cost.
- **External memory service:** not necessary. The existing encrypted MongoDB + local retrieval is sufficient and keeps data in one place.

**B. Customer-facing connectors [CONFIRMED by skill/Support + ESTIMATE]**
- **Key finding:** Emergent connectors (Drive, OneDrive, Word, Docs, Gmail, Outlook, Calendar, …) connect the **owner's** accounts for
  the build agent and owner-run features. They do **not** let each customer authorise their own account.
- **Per-customer Google or Microsoft access** needs AI Advocate's own OAuth app: a Google Cloud / Microsoft Entra project, verification and, for Gmail,
  Google's restricted-scope security assessment.

| Integration | What it could do | Per-customer auth | Exists today? | Complexity | Ongoing cost |
|---|---|---|---|---|---|
| Google sign-in | Faster sign-in | Yes (Emergent-managed) | **Yes, live** | — | £0 |
| Sign in with Apple | iPhone sign-in | Managed only for Expo/mobile; web not documented | Partly (Apple web sign-in off) | Medium | £0 (Apple Developer fee already paid) |
| Google Drive / OneDrive import | Pick a file to upload as evidence | Own OAuth app, narrow "picker / file chosen" scopes | Uploads from device | Medium | £0 API |
| Word / Google Docs export | Editable letters | A .docx download needs no connector or OAuth | **No** — letters can't be downloaded as .docx today (Word files are accepted as uploads only) | Low (.docx download) | £0 |
| Google Calendar / Outlook calendar | Add deadline to calendar | An .ics download works on every phone with **no OAuth**; direct sync needs own OAuth | In-app reminders exist; **no .ics download** today | .ics: low | £0 |
| Gmail / Outlook mail | Analyse correspondence, send letters | Restricted scopes, security assessment (Gmail), high privacy risk | Paste or upload | High | Assessment fees possible |
| Speech-to-text / text-to-speech | Dictation, read-aloud | Universal Key (OpenAI Whisper/TTS) | **TTS exists** (voice "fable") | Low | Per minute (pricing not documented) |
| Emergent object storage | Originals storage | n/a | Available but **no deletion** today | — | 2 GB included, then 0.03 credits per GB per day |

Rule for all of them: imports and exports only with the customer's explicit action. Emails, calendar entries and document changes always need an explicit confirmation.

**C. Business / Business Teams [PROPOSAL, not built]**
- Workspace-scoped data (§4 A6) is the foundation: company documents, contracts, disputes, deadlines and roles all live in a business
  workspace, separated from personal data.
- Company roles and permissions use the existing admin/role patterns. A shared-drive import is the main connector benefit, via own OAuth with an admin-consent flow.

**D. Internal company operations [CONFIRMED available as owner connectors]**
| Connector | Benefit to AI Advocate Ltd | Where it belongs |
|---|---|---|
| Google Search Console | SEO tracking | Separate (Emergent SEO surface) |
| GitHub | Code backup | Separate ("Save to GitHub" already exists) |
| QuickBooks / Zoho Books | Bookkeeping from Stripe payouts | Separate; optional read-only revenue tile in Control Centre later |
| Google Sheets | Exports of Control Centre reports | Optional small export button |
| Mailchimp | Marketing to consenting customers | Separate (consent rules apply) |
| Zendesk | Support desk | Separate. The Control Centre already has Support; avoid duplication |
| Calendly | Solicitor/partner bookings | Separate |

**E. Ranking (1 = highest)**
| Rank | Item | Customer | Business | Intelligence | Savings | Privacy risk | Complexity | Priority |
|---|---|---|---|---|---|---|---|---|
| 1 | Matter memory + controls (B1) | High | High | High | — | Medium (managed) | Medium | **Do first** |
| 2 | Strategic alternative-routes step (B2) | High | High | High | — | Low | Low–Med | **Do first** |
| 3 | Attached documents by passages | Med | Med | Same | **High** | Low | Low | With B1 |
| 4 | Prompt caching (after Support confirms) | — | Med | Same | Med | Low | Low | Next |
| 5 | Own provider keys (billing separation) | — | Med | Same | Transparency | Low | Low (setting) | Owner decision |
| 6 | .ics calendar export | Med | Low | — | — | Low | Low | Next |
| 7 | Drive / OneDrive picker | Med | Med | — | — | Medium | Medium | Later |
| 8 | Gmail / Outlook analysis | Med | Med | Med | — | **High** | High | Business phase only |

## 9. Production switch states and counts [CONFIRMED, read-only metadata, 22 Dec 2026]
- **Feature switches:** all 9 production switches are on, including lex_phase1, lex_phase3 (with the cross-provider critic) and case_intel_phase2.
  The optional AI source check has no settings record, so it stays off.
- **Cross-chat memory:** `LEX_CROSS_MEMORY_ENABLED` is not set, and 0 customers have given consent. Cross-conversation memory is fully off in production.
- **Record counts:**
  - users 363
  - conversations 861 (174 customers)
  - cases 97 (54 customers)
  - case items 80
  - chat uploads 53
- **Case documents:** the case-document collections (case_docs, case_doc_pages, case_memory) **do not exist yet**. No customer has added a document to a
  case since case intelligence went live, so case memory has never been used in production.
- **AI spend, last 30 days:** about £14.3 over 951 calls (customer-only figures can't be separated). By model:
  - Sonnet 5.5: £5.68 (155 calls)
  - Opus 5.5 (Deep Think): £5.41 (30 calls, about £0.18 each)
  - search: £1.32 (209)
  - GPT critic: £0.73 (39)
  - Haiku: about £0.79 (465)
  - other: about £0.4

  By feature: Lex chat 565 calls, taster 241, other features small.
  - **Estimate:** about £0.025 average per AI call across all features.
  - **Main cost driver:** Deep Think, not memory or reasoning steps.
- **Implications:**
  - B1 starts from zero stored memory. Nothing needs migrating; existing conversations stay as they are.
  - The B2 strategic step (≈ £0.02–0.05 on 10–20% of questions) is small next to current Deep Think spend.

## 10. Phases [PROPOSAL]
- **B1** matter memory, recall router and "What Lex remembers" controls, workspace field, deletion integration; attached-document passages.
- **B2** strategic alternative-routes step + labels + hard limits.
- **B3** tool integrations (timeline, letters, trainers, reminders).
- **B4** optional: prompt caching, .ics export.

## 11. Fictional test scenarios [PROPOSAL]
1. **Six-month return:** tenant deposit case (fictional "Flat 3, 12 Mill Lane"); new chat "do you remember my deposit case?"
   → finds it, quotes dates and amounts with sources, re-checks the 30-day protection rule.
2. **Two similar matters:** two landlord disputes → Lex asks which one, and never mixes them.
3. **No memory:** "remember my car accident?" when none exists → "I can't find that", with no invention.
4. **Deleted case:** after deleting it, recall returns nothing, including after a simulated backup restore.
5. **Two customers:** customer A's facts never appear for customer B. Personal vs business workspace isolation.
6. **Allegations:** an employer's allegation is stored as "other side's account", and Lex never states it as fact.
7. **Expired travel document abroad (fictional, non-specific):**
   - Lex lists official renewal routes, consular emergency documents, discretion at the border control and regulated advice.
   - Each is labelled discretionary or needing confirmation.
   - It never promises entry and never suggests concealment.
8. **"Not possible" trigger:** a missed tribunal deadline → just-and-equitable / not-reasonably-practicable extensions, reconsideration, and
   alternative claims, each labelled.
9. **Unlawful request:** a request for a workaround that involves deception → refused, with the lawful alternatives.
10. **Simple question:** "how long is a section 21 notice?" → no strategic step and no memory call (cost unchanged).

## 12. Risks and limitations
- Memory can raise customers' expectations. Lex must say clearly when it cannot find something.
- Extraction errors are mitigated by the customer confirming facts and by retrieving the original sources.
- Special-category data increases GDPR duties: consent, DPIA and the privacy notice.
- Foreign-law alternatives (for example French administrative practice) can't be source-verified as well as UK law, so they are labelled unverified.
- Platform unknowns: whether caching passes through, retention for Universal-Key traffic, object-storage deletion.

## 13. Recommendation
Approve **B1 + B2 together in preview**, then test against the scenarios above.
- **Why B1:** it closes the main gap (no recall across time) using the existing encrypted design. It adds no new service or provider, and costs pennies.
- **Why B2:** it targets the reasoning weakness your example exposed at a small, conditional cost, with all existing verification kept.
- **In parallel:** ask Emergent Support the four open platform questions (§8A) before any provider-key or caching change. Keep customer
  Gmail/Outlook integrations for the Business phase.
