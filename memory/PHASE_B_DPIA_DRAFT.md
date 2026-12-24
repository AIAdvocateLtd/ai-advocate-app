# DRAFT Data Protection Impact Assessment — Lex long-term memory (B1)
Status: DRAFT for director review and legal sign-off. Not published. Memory is NOT active in production.
Controller: AI Advocate Ltd (company no. 16612244). Date: 23 Dec 2026.

## 1. Why a DPIA
- **Systematic processing:** the feature builds a lasting record of individuals' legal circumstances, which may include health, criminal, immigration and family details, and data about third parties (spouses, relatives, opposing parties, witnesses).
- **Novel technology:** an AI model extracts the facts automatically.
- **ICO criteria:** together these meet several criteria (innovative technology, sensitive data at scale, data about vulnerable people, invisible processing of third parties). A DPIA is therefore **legally required** before launch (UK GDPR Art 35).

## 2. Description of the processing
- **Capture:** after each Lex answer, a small AI model (Anthropic Claude Haiku, through Emergent) notes up to 8 relevant facts.
- **What a note holds:** whose matter it is, the matter label, area of law, its status (established, customer's account, other side's claim, disputed, Lex's view, earlier advice, uncertain), and a link to its source conversation.
- **Storage:** encrypted in the existing app database. No new external service.
- **Recall:** local matching, with no AI call. Arabic or Urdu messages get a short English rendering by AI, used only for matching.
- **Not processed:**
  - restricted data blocked by the Clause 4.6 screen
  - excluded conversations or matters
  - forgotten topics
  - messages under 25 characters
  - any account where memory is off
- **Card numbers** are masked before storage.

## 3. Lawful basis (proposal — needs legal confirmation)
| Purpose | Art 6 basis | Art 9 / Art 10 condition | Type |
|---|---|---|---|
| Continuity of the customer's own legal matters | 6(1)(b) contract: continuity is a described, core part of the service | — | Legal requirement to have a basis; choice of 6(1)(b) is a proposal |
| Special-category data needed for a legal claim | 6(1)(b) | 9(2)(f) establishment, exercise or defence of legal claims, plausible while a matter is active | Legal requirement; applicability needs legal advice |
| Special-category or criminal data kept long term, outside an active claim | 6(1)(b) | 9(2)(a) explicit consent; criminal data: DPA 2018 Sch 1 condition (e.g. para 33 legal claims, or consent) | Recommended safeguard (safer route) |
| Third parties' data (wife, brother, landlord) | 6(1)(f) legitimate interests: the customer's need for help with a matter involving them | 9(2)(f) only where it is part of a legal claim | Legal requirement (LIA needed); minimisation is a recommended safeguard |
| Arabic/Urdu matching rendering | same as the underlying purpose | same | — |

- **No blanket authority:** none of these bases authorises all memory processing. Each one covers only its own purpose and only what is necessary for it, and each needs its own documented test (necessity for contract, a legitimate interests assessment, or a claim actually in prospect for Art 9(2)(f)).
- **Not blanket consent:** accepting the Terms is not treated as consent to unrestricted processing.
- **Not consent for others:** a customer's memory setting is not treated as permission to process other people's data. Third-party processing rests on legitimate interests, with minimisation.

## 4. Necessity and proportionality
- **Minimisation:** only facts relevant to a legal matter are captured (prompt rule). There is no bulk processing of historical conversations; pre-feature conversations are retrieved on demand only when the customer asks about the past.
- **Customer controls:** on/off, review, correct, delete one, delete all, download, exclude, spoken "forget" instructions, and forgotten topics with "Allow again".
- **Retention (proposal):** a note is removed when its source conversation is deleted. Proposed: also removed after 24 months of account inactivity.
- **Transparency:** this needs Privacy Policy additions (purpose, basis, retention, controls, third parties, AI provider processing) and a first-use notice.

## 5. Risks and mitigations
| Risk | Mitigation | Residual |
|---|---|---|
| Recall shown in an unrelated chat (exposure of a third party) | Unprompted recall needs the same area of law plus a shared name or matter wording (fault 1 fixed) | Low |
| Wrong attribution (brother's matter treated as the customer's) | Subject is recorded on each note; prompt rule never attributes another person's situation; ambiguity leads to a question | Low–medium (AI-dependent) |
| Allegation treated as fact | Status labels on every note; the checker sees the memory | Low–medium |
| Deleted data reappearing (re-extraction, old wording, backup restore) | Forgotten topics; noexcerpt / wiped_at; deletion ledger replayed at startup and every 6 h | Low |
| Cross-customer leakage | Every query is scoped to user_id and workspace; tested | Low |
| Special-category data retained beyond need | Recommended opt-in or active-matter-only rule (not yet built) | Medium until built |
| Children | Recommended: no memory for under-18 accounts (age signal needed) | Medium until built |
| Provider processing (Anthropic via Emergent) | Clause 4.6 screen; written retention and DPA confirmations still outstanding from Emergent | Medium until confirmed |

## 6. Recommended production defaults (proposal)
- **New customers:** on by default, with a first-use notice and a one-tap off switch. *Product preference; lawful if transparency and controls are in place.*
- **Existing customers:** off until they have seen the notice. *Recommended safeguard. Not strictly required, but the fair-processing expectation is weaker for customers who joined before the feature.*
- **Health, criminal and children's details:** explicit opt-in, or kept for the active matter only. *Recommended safeguard; the Art 9/10 conditions are the legal requirement.*
- **Under-18 accounts:** no memory. *Recommended safeguard (Children's Code).*
- **Clause 4.6:** restricted data stays excluded from memory capture. *Provider/contract restriction.*

## 7. Sign-off required
- Director approval of the defaults.
- Legal review of §3.
- Emergent written confirmations (retention, DPA, subprocessors).
- Privacy Policy update.
- DPO/advisor consultation.
- Prior consultation with the ICO only if high residual risk remains (not currently expected).
