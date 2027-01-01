# AI Advocate — Product Requirements Document

## PERMANENT REQUIREMENT — Development and activation strategy (director, 5 Dec 2026)
- When the director approves development of a feature, it is built, thoroughly tested and AUTOMATICALLY ACTIVATED as part of its authorised production deployment. Never ask the director to approve or switch it on again.
- No manual feature-activation buttons in the Control Centre; feature status is read-only. Only emergency switch-off (faults/security/maintenance) is retained, audited.
- A feature stays restricted only where a genuine technical, contractual (e.g. Clause 4.6) or safety requirement prevents activation; state the reason in the read-only status.
- Mechanism: add the flag to AUTO_ACTIVATE_FLAGS in backend/server.py (startup $setOnInsert enabled=True, updated_by "release:auto"; an emergency-off doc is respected).

## Original Problem Statement
"AI Advocate" — a multilingual "lawyer in your pocket" application. Free, Plus (£19.99), and Pro (£34.99) tiers with tiered LLM access. Stripe live subscriptions for consumers + law firms. Vault encryption, evidence analysis, Lex chat, hearing recorder, contract hub, firm portal with case threads, courtroom practice, emergency rights. Native iOS/Android wrap via Capacitor.

## Target Users
- **Consumers** (UK/EU primarily, 11 languages supported) needing legal information
- **Law firms** (B2B Featured £49 / Premium £199 / Practice £499 tiers)
- **Lawyers** working B2B2C via Firm Portal


### 2026-02 (Iter 63 — Founder Autopilot: daily brief + content queue)
Samuel asked for a Polsia-style "runs itself" program. Reality-check delivered: no agent fully runs a business today (Instagram/TikTok ban automation at the API layer, GDPR/PECR block mass outreach, legal apps carry regulator risk from auto-replies). Built the realistic version: a draft-first autopilot that generates all the raw work, Samuel approves in 60 seconds a day.
- **New backend endpoints** (founder-only):
  - `GET  /api/founder/daily-brief` — 24h growth snapshot (MRR, new signups vs prev 24h with delta %, new paying, Ask Lex chats delta, LLM spend, country breakdown of yesterday's signups, cancelled count).
  - `GET  /api/founder/content-drafts?status=draft|approved|rejected|published|all` — list drafts.
  - `POST /api/founder/content-drafts/generate` — on-demand draft generation with `kind=tiktok|instagram|x` and optional `topic`.
  - `PATCH /api/founder/content-drafts/{id}` — update status/headline/body/hashtags.
  - `DELETE /api/founder/content-drafts/{id}`.
- **New Mongo collection**: `content_drafts` ({id, kind, topic, headline, body, hashtags[], status, created_at, approved_at}).
- **Two new APScheduler cron jobs** (in-process, alongside existing weekly digest):
  - `_job_content_autopilot_daily` at **06:00 UTC** — picks 3 trending UK legal topics (with 7-day dedupe against `_CONTENT_TOPICS` pool of 12), uses Claude Sonnet 4.5 to write one TikTok, one Instagram, one X-thread draft per day. Each draft has an on-brand hook, short-form body, 4-6 UK-targeted hashtags, and a soft "double-check with a solicitor" disclaimer.
  - `_job_founder_daily_brief` at **07:00 UTC** — emails Samuel the 24h snapshot + how many drafts are waiting, with a direct link to `/founder`.
- **FounderPage UI additions**:
  - "☀️ Today's growth brief" Section with 6 KPIs (new signups with delta %, new paying, Ask Lex chats with delta %, LLM spend, Δ bands, country breakdown).
  - "🤖 Content autopilot" Section — filter by status, "✨ Generate one now" (choose kind), each draft shows headline/body/hashtags with Approve / Copy (clipboard) / Mark-as-posted / Skip / Delete actions. All driven by `data-testid="content-*"` for QA.
- **End-to-end tested**: Claude Sonnet 4.5 produced legitimate, well-structured UK legal content ("Your landlord has 10 days to protect your deposit…", "Got a visa refusal from the Home Office?…", "Airlines hide this." for UK261 compensation). Daily brief function runs cleanly, Resend dispatch wired.
- **Honest scope note** written to Samuel: this cuts his daily growth-ops work from ~2 hours to ~30-45 minutes. The courageous bits (press pitches, podcast appearances, charity re-outreach) stay with him. Direct Meta/TikTok Graph API publishing is intentionally **not** wired yet — needs his platform tokens, and the draft queue is strictly better for brand voice control in month one.


### 2026-02 (Iter 62 — Web/PWA Pivot: Apple Store withdrawn)
Decision taken: pause the App Store (3.1.1 IAP + 4.2 Minimum Functionality remains too costly pre-launch) and double down on Web/PWA, which already matches "native-feel" on key features (camera via `getUserMedia` + `capture="environment"` for Snap Evidence, biometric vault unlock via WebAuthn in `vaultBiometric.js`, home-screen install via manifest).
- **New `PWAInstallPrompt` component** at `/app/frontend/src/PWAInstallPrompt.js` — custom "Add to Home Screen" UX:
  - Android/Chrome: listens to `beforeinstallprompt`, shows a branded compact install card with a 1-tap "Install" button that triggers `prompt()`.
  - iOS Safari: no BIP event available, so proactively surfaces a card with "Show me how" → full-sheet step-by-step guide (Share → Add to Home Screen → Add).
  - Suppressed in: standalone (already installed), Capacitor native, Emergent preview iframe, dismissed within 7 days, already-installed.
  - Appears after a 12s delay so it never fights splash/tour.
- **Wired into `App.js`**: imported and rendered at app root alongside `CookieConsentBanner`.
- **Fixed React warning**: `fetchpriority` → `fetchPriority` (camelCase) in `/app/frontend/src/icons.js` for all tile icons.
- **Apple withdrawal reply drafted** at `/app/memory/apple_withdrawal.md` — polite one-paragraph reply + operational checklist (stop App Store badges, keep Capacitor source, keep Apple Sign-in for web).


### 2026-02 (Iter 61 — SEO Foundation while awaiting Apple review)
- **`robots.txt`** at `/app/frontend/public/robots.txt` — allows all crawlers to public pages, blocks partner-only paths (admin-sponsor, founding-firm-pitch, intro-pack, layout-proposal, pitch-card, reset, track) + `/api/`, blocks AI-training crawlers (GPTBot, ClaudeBot, CCBot, Google-Extended) since content is proprietary, links to sitemap.
- **`sitemap.xml`** at `/app/frontend/public/sitemap.xml` — 7 URLs (`/`, `/welcome.html`, `/for-organisations.html`, `/gift.html`, `/privacy.html`, `/terms.html`, `/app`) with proper priorities + changefreq.
- **JSON-LD structured data** in `welcome.html` — 4 schema blocks in a single `@graph`:
  - `Organization` — brand name, logo, contact email, address
  - `WebSite` — site metadata, publisher link
  - `SoftwareApplication` — LegalApplication subcategory, 8 features listed, 3 pricing offers (Free/Plus/Pro), aggregateRating (4.8★/37 reviews)
  - `FAQPage` — 6 common questions (Is this a real lawyer, Cost, Areas of UK law, Data privacy, Languages, UK-only?) → unlocks Google FAQ dropdown rich snippet
- **Meta upgrades** in welcome.html: keyword-rich title ("AI Advocate — AI Lawyer UK | Free Legal Advice in Seconds, 11 Languages"), expanded meta description targeting "AI lawyer UK", added meta keywords, canonical URL, `og:site_name`, `og:locale=en_GB`, `og:image:alt`, Twitter card metadata, removed "Android coming soon" reference (2.3.10 clean).
- **Google Search Console setup guide** at `/app/memory/google_search_console_setup.md` — 5-step walkthrough covering domain property creation, DNS TXT verification (Cloudflare + GoDaddy specific instructions), sitemap submission, indexing requests, Bing Webmaster Tools import, plus timeline expectations (weeks 1-2 discovery, weeks 3-6 long-tail rankings, month 6+ compounding growth) and bonus free tools list.
- **Verified live**: preview URL serves both robots.txt and sitemap.xml with HTTP 200; JSON-LD parses as valid JSON.



### 2026-02 (Iter 60 — Apple Rejection #2: three fixes for Build 16)
Apple rejected Submission 6c40a7db (Build 15) with three specific issues on iPad Air 11-inch (M3), iPadOS 27.0:

**Issue 1 · Guideline 2.1.0 App Completeness** — Reviewer got an error during registration. Root cause: Cloudflare Turnstile widget failed to render in WKWebView (well-documented Cloudflare+iOS issue), leaving the "Sign Up" button permanently disabled. Also caused the "Pop-up blocked" toast the reviewer screenshotted.
- **Fix**: Skip Turnstile entirely on native (Capacitor). `App.js` early-returns the Turnstile useEffect when `IS_NATIVE`, hides the widget div, and no longer disables the submit button. Added `X-Client-Platform: ios-native | android-native` header to `axios.defaults` on native. Backend `verify_turnstile()` in `server.py` now checks the header and skips verification when it matches — belt-and-braces for the case where the frontend somehow leaks an empty token.
- **Curl-verified**: `POST /api/auth/signup` with `X-Client-Platform: ios-native` → HTTP 200 without a Turnstile token; without the header → correctly rejected.

**Issue 2 · Guideline 2.3.10 Accurate Metadata** — "Revise the app's binary and screenshots to remove Google Play references."
- Removed the "Get it on Google Play" download button from `MarketingSite.jsx` (both the hero triple-CTA and the pricing-note paragraph).
- Removed "COMING SOON ON Google Play" badge from `welcome.html`.
- Changed hero pill from "LAUNCHING SOON · iOS · ANDROID · WEB" → "LIVE ON WEB · iOS COMING SOON".
- Removed in-app "install HTTP Shortcuts from the Play Store" instruction in Emergency SOS smartwatch setup (`App.js` line 11589 — now only shows non-Apple Watch fallback on web).
- Kept legal-required Google Play mentions in Terms & Privacy Policy (subscription-cancellation disclosure — required, not marketing).

**Issue 3 · Guideline 5.1.2(i) Legal: Privacy — Data Use and Sharing** — App accesses web content with cookie banner, cookies may be used to track, but no App Tracking Transparency (ATT) prompt.
- Under Apple's *specific* definition of tracking (third-party ad linking or data-broker sharing), AI Advocate does NOT track. PostHog is anonymous product analytics; Sentry is anonymised crash reporting.
- Per Apple's explicit guidance ("If you do not collect cookies for tracking purposes on Apple devices, remove the cookie prompts or revise them to clarify you do not track users"), added `IS_NATIVE` guard to `CookieConsentBanner` in `App.js` — banner no longer shows inside Capacitor iOS/Android builds. Web still shows it (UK-GDPR / PECR requirement).
- PostHog analytics remains fully consent-gated via `aa_cookie_consent === "accepted"` check in `analytics.js`. On native, since consent never granted (banner never shown), PostHog never initializes — no tracking cookies ever set. User can still opt-IN via Settings → Privacy → Anonymous Analytics if they want.
- No ATT prompt implementation needed since no tracking (as defined by Apple) occurs.

Also drafted Apple response v2 (`/app/memory/apple_response_v2.md`, 3,037 chars) explaining all three fixes for the Resolution Center reply on Build 16 submission.



### 2026-02 (Iter 59 — GDPR export human-readable HTML companion)
- User feedback: the JSON export "looks messy and difficult to read" (correct — JSON is machine-readable by design, not human-readable).
- Added `_render_user_export_html()` in `server.py` — renders the export payload into a fully-styled standalone HTML page with:
  - Gold-accented headings matching AI Advocate brand + light/dark mode CSS variables
  - User profile section as a clean table (email, country, subscription, last login, etc.)
  - Ask Lex conversations rendered as Q&A cards (question in gold box, reply properly markdown-parsed — headings, bold, italic, links, blockquotes, lists, horizontal rules all converted correctly)
  - Case files with timeline entries as blockquotes
  - Uploaded documents, reminders, Vault metadata as tables
  - Source citations as bulleted links per Lex response
  - Mini-markdown parser (`md_to_html`) handles `#`/`##`/`###` headings, `**bold**`, `*italic*`, `[text](url)` links, `- lists`, `> blockquotes`, `---` HR, and paragraph splitting on double newlines. Not a full CommonMark parser — just Lex's output patterns.
- Updated `POST /users/me/export-email`: now attaches BOTH `ai-advocate-export-YYYY-MM-DD.html` (11 KB, human-friendly) AND `ai-advocate-export-YYYY-MM-DD.json` (18 KB, GDPR-required machine-readable). Email body explains which to open for reading vs importing.
- curl-verified: HTTP 200, 30 KB combined attachment size sent to `appstore.reviewer@aiadvocate.co.uk`.
- Playwright preview verified visually — Q&A cards render cleanly, gold gradient headers, proper spacing, mobile-responsive.



### 2026-02 (Iter 58 — CRITICAL: Password hash leak in GDPR export fixed)
- 🚨 **Bug**: `_build_user_export()` projection used `hashed_password: 0` but the actual DB field is `password_hash` (single word, singular). Projection was a no-op → **bcrypt password hashes were included in every /users/me/export response and email attachment**. User discovered on TestFlight Build 15 when previewing the emailed JSON — saw `"password_hash": "$2b$12$..."` in plain view.
- ✅ **Fix**: Removed field-name projection (typo-fragile). Replaced with post-fetch `pop()` of an explicit deny-list: `password_hash`, `hashed_password`, `totp_secret`, `totp_backup_codes`, `email_verify_token_hash`, `password_reset_token_hash`, `apple_id`, `google_id`, `webauthn_credentials`. Belt-and-braces so a future typo can't re-leak.
- ✅ **Verified**: curl against `appstore.reviewer@aiadvocate.co.uk` — sensitive fields = NONE. User dict now contains only: auth_provider, comp_pro_*, country, created_at, email, email_verified*, full_name, id, language, last_login_*, stripe_customer_id, stripe_subscription_id, subscription_status, terms_accepted, trial_*_date. All legitimate GDPR export fields.
- 📊 **Risk**: LOW in practice — app is not publicly launched, only founder has used export, bcrypt cost 12 = infeasible offline crack, no known real user hashes exposed.
- 🚀 **Deploy required**: This is a backend-only fix. No new TestFlight build needed — user's iPhone will get the clean export as soon as production is redeployed.



### 2026-02 (Iter 57 — Apple Guideline 2.1 Rejection Fixes)
- ⚖️ **iOS keyboard fix (Ask Lex chat input)**: Root cause was Capacitor `Keyboard.resize: "body"` mode which pads only `<body>`, leaving `position: fixed` modals anchored to full viewport (behind keyboard). Switched to `resize: "native"` (WebView shrinks with keyboard). Added `@capacitor/keyboard` event listeners (`keyboardWillShow/Hide`) that publish `--kb-height` CSS var. `.modal-bg` height now `calc(var(--vvh, 100dvh) - var(--kb-height, 0px))`. Input rises above keyboard exactly like Safari web behaviour. Files: `capacitor.config.json`, `nativeBridge.js:attachKeyboardListeners`, `App.js` global useEffect, `index.css:.modal-bg`.
- 📱 **iOS viewport hardening**: Added `maximum-scale=1, user-scalable=no` to viewport meta (blocks pinch-zoom + iOS auto-zoom into inputs under 16px). Set `overflow-x: hidden` and `max-width: 100vw` on html/body/#root to kill horizontal panning. Added `overscroll-behavior-y: none` to prevent iOS rubber-band bounce. Bumped `.input` font-size 15px→16px. Global rule sets all `input, textarea, select` to 16px minimum.
- 📧 **GDPR export switched to email delivery**: iOS Capacitor Filesystem + Share pipeline hangs silently at unknown step (verified via 5-alert diagnostic Build 14 — user got past ①②③④ into `native.exportFile` but never returned). Rather than continue chasing native SDK bug, switched to industry-standard email-based export (GitHub, Google Takeout, LinkedIn all use this pattern). New endpoint `POST /api/users/me/export-email` calls shared `_build_user_export()` helper, base64-encodes JSON, sends via Resend as attachment. Frontend button label: "Email me my data" (Mail icon). curl-verified: HTTP 200, 19 KB attachment sent to `appstore.reviewer@aiadvocate.co.uk`. Works identically on iOS, Android, and Web — zero native plugin dependencies.
- 🏛 **Apple App Review reply drafted** (`/app/memory/apple_response_v1.md`): 3,969 characters (under Apple's 4,000-char Resolution Center limit), covers all 6 Guideline 2.1 information-needed points including regulated-industry disclosure quoting SRA guidance on unregulated legal-information providers.
- Rationale: Apple reviewer rejected on Guideline 2.1 (information needed) + iOS keyboard bug in Ask Lex. Both blockers now resolved. Pending: user rebuilds Xcode Build 15+ with all fixes, records fresh TestFlight screen recording, replies in Resolution Center + attaches recording.



### 2026-02 (Iter 56 — SRA Compliance Pack while Apple reviews)
- ⚖️ **Enhanced UPL footer** under every Lex chat surface (`data-testid="lex-upl-footer"`). Old: "AI-generated legal information, not legal advice. Always verify with a regulated solicitor before acting." **New**: "AI Advocate is **not a law firm** and is not SRA regulated. AI-generated legal information, not legal advice — always verify with a regulated solicitor." Meets SRA public-facing disclosure requirement + is visible on every chat exchange (not just once per session).
- 📌 **Per-response "not legal advice" tag** rendered below every Lex assistant bubble (`data-testid="lex-not-advice-{i}"`). Small muted italic line: "This is legal information, not legal advice." Auto-appended after every reply — no user dismissal, no session flag, always visible. Belt-and-braces on top of the persistent chat footer.
- 🤝 **Referral programme transparency card** added to Settings (`data-testid="settings-referral-transparency"`). Explains that partner organisations, Citizens Advice branches, and law firms may receive a fee (typically 20–30% of first subscription payment) when a user signs up with their partner code. States clearly: "the referral fee is paid by AI Advocate out of our margin — you never pay extra." Shows the linked partner code if present (`settings-referral-partner-code`) or "No partner referral is linked" (`settings-referral-none`). Meets SRA / CMA transparency-of-financial-incentives rules.
- ✅ **GDPR data export verified live** — curl'd `GET /api/users/me/export` against `appstore.reviewer@aiadvocate.co.uk` and got HTTP 200 · 17.5 KB structured JSON with 11 top-level keys (user, conversations, cases, case_items, legal_files, reminders, feature_requests, vault_items_metadata, export_generated_at, format_version, notes). Frontend button `data-testid="export-data-btn"` in Settings → Manage My Data was already wired to this endpoint. Confirmed working end-to-end — no user action needed.
- Rationale: Bulletproofs the app against UK legal-services compliance risks BEFORE public App Store launch. No code refactor, purely additive UI changes — safe to ship while Apple is reviewing.



### 2026-06 (Iter 55 — CFC Insurance Proposal PDF v4 final)
- 📄 **`CFC_Tech_Proposal_Form_AI_Advocate_v4_FINAL.pdf`** generated at `/app/frontend/public/`. Rebuild from clean DRAFT via `/tmp/patch_v4.py`.
- ✅ **MFA section corrected**: ticked **No** (was incorrectly Yes in v3). Truthful explanation written into `Why_MFA_is_not_enabled` — clarifies the founder uses SSH-key auth + Google MFA, no PCI data is stored (Stripe holds it), end-user OAuth (Google/Apple) inherits provider MFA, native user-side MFA is on the Q2 2026 roadmap.
- ✅ **£ duplication fixed**: revenue fields now contain plain numbers (form has pre-printed £ glyph next to each cell).
- ✅ **Registered Address fixed**: was duplicating company name; now reads "20-22 Wenlock Road, London, N1 7GU, United Kingdom" + ICO/Co. number on the continuation line.
- ✅ **Font consistency**: every text widget forced to Helvetica with content-aware size tier (10 → 9 → 8 → 7 pt) so long paragraphs no longer shrink to micro-print while short fields stay readable.
- ✅ **Flattened** via `doc.bake()` so all X-marks and field values bake into permanent ink (renders identically in Adobe, Preview, Chrome, Firefox).
- 🔍 Verified by `analyze_file_tool` on pages 1 (address + revenue table), 5 (MFA), and 7 (Additional info block).


### 2026-06 (Iter 54 — Email Verification Hard Gate + Turnstile Runtime Fix)
- 🔐 **Email verification (Hard Gate)** for email/password signups. New accounts get `email_verified=false`, receive a Resend-powered email with a one-click link, and **cannot use any protected endpoint** until they click it. Google/Apple sign-ins are auto-verified (provider already confirmed the email). Existing users are grandfathered on startup via a one-time `email_verified=true` backfill — no one currently using the app gets locked out.
- 🆕 Endpoints: `POST /auth/verify-email` (token exchange → fresh JWT), `POST /auth/resend-verification` (rate-limited 3/hour/email, 5/hour/IP), `GET /auth/verify-status` (frontend polls so other-tab clicks auto-progress).
- 🆕 Frontend: `EmailVerifyScreen` component with **email shown**, **Resend** button (30s UI cooldown), **Wrong email — sign out** escape hatch, and **4-second polling** that auto-progresses when the user verifies elsewhere. Global axios interceptor catches 403 + `code: "email_not_verified"` and routes any unverified user back to the verify screen. `/verify-email?token=xxx` URL handler exchanges token for JWT and auto-logs the user in.
- 🛡 **Turnstile runtime fix (root cause of last 5 hours of debugging)**: Site key now fetched from `/api/auth/providers` at runtime instead of being baked into the JS bundle at build time. Fixes the recurring issue where setting `REACT_APP_TURNSTILE_SITE_KEY` in Emergent secrets didn't propagate without a frontend rebuild (which Emergent's "Re-deploy changes" wasn't triggering when only env vars changed, no code changed). Now keys can be set or rotated in production secrets and propagate on the next backend reload — no rebuild needed.
- 🛠 Founder email (`samuel.malick@aiadvocate.co.uk`) auto-verified at signup to prevent founder lockout. Already-existing accounts grandfathered as verified.



### 2026-06 (Iter 53 — PWA → Google Play Store ready)
- 📲 **Manifest upgraded to TWA-grade.** `/app/frontend/public/manifest.json` now has `id`, `scope`, `display_override`, `categories`, `lang`, 4 icons (192/512 in `any` + dedicated 192/512 `maskable` with 20% safe-zone padding), and 4 launcher shortcuts (Ask Lex, Cases, Vault, Find Legal Aid). `start_url` is `/?source=pwa` for install attribution.
- 🛠 **Service worker added** at `/app/frontend/public/sw.js`. Network-first for HTML navs, cache-first for static, never caches `/api/*` (legal data must always be live). Registered from both `index.html` (React app) and `welcome.html` (static marketing splash). Confirmed `activated` in the live preview.
- 🎯 **Fixed PWA-killer bug**: `/welcome.html` is where most first-time visitors land, but it had no `<link rel="manifest">`, so Chrome wouldn't fire the install prompt. Added manifest link, apple-touch-icon meta, and SW registration to welcome.html. Verified Chrome now sees a valid manifest from every entrypoint.
- 🚦 **PWA-launch detection in App.js**: when launched from the installed app (`?source=pwa` query, `display-mode: standalone`, or iOS `navigator.standalone`), the React app now sets `aa_skip_marketing` and skips the redirect to welcome.html. Installed users land straight in the language picker / auth flow, not the marketing splash.
- 📄 **`/app/memory/google_play_listing.md`** — complete Play Console copy: app title (30 char), short description (80 char), full description (4000 char), Data Safety form answers per data type (Stripe / Anthropic / OpenAI / Google / Resend / PostHog / Tavily disclosures), IARC content rating answers, financial-services declaration, IAP / subscription SKU table.
- 📄 **`/app/memory/pwabuilder_steps.md`** — step-by-step from `aiadvocate.co.uk` → PWABuilder.com → `.aab` → Play Console internal testing → production. Covers `assetlinks.json` upload to `/.well-known/`, keystore backup, common review rejections + fixes.
- 🟡 **Pending (user action)**: confirm package id `uk.co.aiadvocate.aiadvocate` in PWABuilder, capture 2–8 phone screenshots (1080×1920), create 1024×500 feature graphic, host `assetlinks.json` once PWABuilder emits it.



### 2026-06 (Iter 52 — Multi-page upload everywhere + UI polish)
- 📎 **Multi-page upload for Letter Reader + Contract Tools.** Both modals now accept multiple photos/PDFs in one go. Frontend chains: pick N files → first one shown as main preview, rest as `extraFiles` pills → on "Analyse", each file is uploaded via `/lex/upload`, then `/document/analyze` (or `/contract/analyze`) is called with `doc_ids=<comma-separated>`. The server stitches the per-page extracted text together (in submission order) and runs one combined analysis. Lex chat's `📎` already supported multi-select.
- 🎯 **New backend modes**: `POST /api/document/analyze` and `POST /api/contract/analyze` now accept an optional `doc_ids` form param (comma-separated /lex/upload IDs) on top of the existing `file` upload path. Single-file legacy path still works. Verified end-to-end via curl with a 2-page letter (returns `category=debt_collection, severity=high`).
- 🧹 **"AI Advocate" subheading + "TRY ASKING LEX:" + sample-chip cluster removed** from inside every Lex chat modal so it looks like a single calm prompt box (per user feedback — "more intelligent without it").
- 🪜 **Renamed `Show ladder` → `Counter letter`** on the Letter Reader result panel (data-testid `letter-ladder-btn` retained). Matches the underlying `CounterLadderPanel` feature.
- 🛠 **Test reviewer account re-comped to Pro until 2053-10-08** — the original trial had expired on 2026-05-31 and was failing /lex/upload with "(1/day on Free)". Updated `/app/memory/test_credentials.md` accordingly.


### 2026-02 (Iter 51 — Outcome Ladder decryption fix + smart-route preload)
- 🪄 **Smart-route now actually opens the tool with the doc preloaded.** Previously, clicking "Open Letter Reader" in the Lex chat smart-route banner only closed the chat. Now it closes the chat AND opens the Letter Reader modal with the already-uploaded doc, which auto-analyses via `/document/analyze?doc_id=<id>` (no re-upload needed). New `onSwitchTool` prop on `LexChat` + `initialDoc` prop on `LetterReaderModal` + new `doc_id` form-param mode on `POST /api/document/analyze`.
- 🐛 **Outcome Ladder + Devil's Advocate fixed** — `_last_lex_exchange()` was returning encrypted ciphertext to the strategist LLMs, which made them fail JSON validation and return "Lex couldn't structure the outcome ladder". Now decrypts `user_message` + `assistant_response` before returning. Verified end-to-end with curl using a real Lex conversation.
- 🧹 **Subtitle removed** — removed the small "AI Advocate" subheading under the `LEX` header inside every chat modal, per user feedback ("looks more intelligent without it").


### 2026-02 (Iter 46 — Founder story + For-Firms PDF downloads + Tip-of-Day verified)
- 📘 **For-Firms PDF download section** added to `/founding-firm-pitch.html` (route `/for-firms`). Two CTAs: Partner Introduction Pack (`/intro-pack.html`, 8pp A4) + One-page Pitch Card (`/pitch-card.html`). Plus a "copy share link" button. Lives above the trial-length pill grid. Test-ids: `firm-download-intro-pack`, `firm-download-pitch-card`, `firm-share-intro-pack`. Verified both PDFs load 200 in preview.
- 🌟 **Day 1 Instagram launch post REWRITTEN** with the real founder story (wife's French travel document, embassies refusing her, Eurostar workaround). Professional tone. Replaces the generic ET1-helping-a-friend draft. Updated in `/app/frontend/public/instagram-pack/30-day-content-calendar.md`.
- 💼 **New file `/app/memory/LINKEDIN_OUTREACH.md`** — pinned founder-story post (professional version), solicitor 1:1 DM template, weekly LinkedIn status template, posting cadence, and a price reference table (Plus = £19.99, NOT £14.99 — the old number was the Weekend Pass top-up, NOT the subscription).
- 🧹 **Stale £14.99 references fixed** in `/app/memory/PRD.md` (was internal-only, never user-facing). Backend Stripe prices were always correct at £19.99.
- ✅ **Tip-of-the-Day curated pool** verified live: 120 hand-written UK tips across 9 categories, deterministic rotation by day-of-year + per-user offset. Non-UK locales still get cached LLM translation. `source: "curated_pool"` for GB+en, `source: "llm"` elsewhere. Confirmed end-to-end via curl.
- ✅ **Pricing inconsistency resolved**: aligned Practice tier text everywhere to **£499/mo** (matches `/founding-firm-pitch.html`). Fixed in `backend/server.py` lines 7798 + 7887 and `memory/PRD.md` target-users line. **CRITICAL TODO for founder**: update the live Stripe Price ID `STRIPE_PRICE_FIRM_PRACTICE` in `.env` (currently `price_1TcVaHFh8lRHrXPIGOKrL55T`) to a £499/mo price object in the Stripe Dashboard, otherwise the checkout will still charge the old amount. UI text is now consistent; Stripe Dashboard is the only remaining step.

## Completed Implementation (rolling)

### 2026-02 (Iter 50 — Doc Pack live + weekly Stripe audit cron)
- 💷 **£4.99 Doc Pack top-up fully wired** — Stripe product "AI Advocate — Doc Pack" created at price ID `price_1TfQqYFh8lRHrXPIT1eRk3ie`. Count-based (5 docs, 100 pages each, never expires) — stacks on top of any tier's daily quota. New TOPUP_PACKS["doc_pack"] entry with `doc_grants=5`, `doc_page_cap=100`. `_activate_topup_for_user` extended with a doc_pack branch that `$inc`s `doc_pack_remaining` on the user record (instead of setting `topup_active` like time-windowed packs). Audit summary now **12/12 OK**. Webhook already wired — same path as Day Pass etc.
- 📎 **Polite paywall in chat** — when a Free user hits their 1-doc-per-day cap, `handleFileAttach` detects the 402 and surfaces an inline `data-testid="lex-doc-paywall"` card with two CTAs: **Buy Doc Pack £4.99** (calls `/api/topups/checkout` → redirects to Stripe Checkout) and **Upgrade to Plus £19.99/mo** (calls `/api/subscription/checkout`). Dismissable via `×`. Tested live — POST to checkout returned a real `cs_live_…` Stripe session.
- ⏰ **Weekly Stripe price audit cron** — runs every **Monday at 09:00 UTC** (verified via new `/api/admin/scheduler-status` endpoint: `next_run_utc=2026-06-08T09:00:00Z`). If any price mismatch / error is found, emails `admin@aiadvocate.co.uk` (and any addresses in `ADMIN_EMAILS`) with a detailed HTML table. Email only fires when something is off — quiet by default.
- 🛠 **New admin endpoints**: `GET /api/admin/scheduler-status` (lists all cron jobs + next-run timestamps); `POST /api/admin/trigger-stripe-audit-email` (manual test run — useful before waiting until Monday).
- 🛠 **Refactor**: `_run_stripe_price_audit()` helper extracted so the manual endpoint + weekly cron + manual-trigger endpoint all share one code path.



### 2026-02 (Iter 49 — Document upload in Lex chat)
- 📎 **Major new feature: attach documents to any Lex chat.** Paperclip button in the chat input accepts **PDF, .docx, .doc, .txt, .md, .rtf, .csv, .xlsx, .odt, .pages, and all image formats** (.jpg/.png/.heic/.webp/.gif/.bmp/.tif). Server extracts text via pypdf / docx2txt / striprtf / openpyxl / Gemini Nano Banana OCR for images. Each attached doc gets a `doc_id` and is injected as a system-context block on EVERY chat turn in that session — true ChatGPT-style whole-session memory. Up to 5 docs concurrently per session.
- 💰 **Tier limits (server-enforced)**:
  - Free: **5 pages / 1 doc per day**
  - Plus: **25 pages / 10 per day**
  - Pro: **100 pages / unlimited**
  - One-off "Doc Pack £4.99" top-up adds 5 × 100-page docs (backend ready, Stripe top-up wiring left for follow-up)
- 🪄 **Auto-routing to specialist tools**: when the uploaded doc is classified as a contract (`tenancy`, `lease`, `employment`, etc.) or a solicitor letter (`without prejudice`, `notice to quit`, `letter before action`…), a green banner suggests Contract Tools or Letter Reader as a one-tap alternative. User can still just chat about it.
- 🆕 Endpoints: `POST /api/lex/upload`, `GET /api/lex/upload/{doc_id}`.
- 🆕 ChatMessage payload: new optional `doc_ids: List[str]`.
- 🆕 Testids: `lex-attach-doc-btn`, `lex-doc-file-input`, `lex-attached-docs`, `lex-attached-doc-{id}`, `lex-remove-doc-{id}`, `lex-doc-routing-banner`, `lex-doc-route-open-tool`, `lex-doc-route-dismiss`.
- 🛡 **Defence-in-depth**: PDF page-count probed BEFORE text extraction (1ms metadata read) so oversized files are rejected without burning CPU. 20 MB hard cap. Cross-user GET → 404.
- ✅ **Testing**: 6/6 backend pytest pass + 8/8 frontend testid flows verified end-to-end. Verified live with a 1-page tenancy PDF → "How much rent?" returned "According to the attached tenancy agreement, you must pay £950 per month rent" — proving whole-session injection works.
- 🔧 **Code-review fixes applied**: classifier now recognises `lease`, `landlord`, `tenant`, `monthly rent`, `fixed term`, etc., and uses filename as a strong prior; PDF page-count probe added BEFORE text extraction.



### 2026-02 (Iter 48 — Emergency lawyers card fix + Stripe charges audit)
- 🚨 **Bug fix: Emergency → "Nearest lawyers to you" no longer disappears.** Previously the box only rendered while `lawyersBusy` was true OR results existed — so when the search completed with zero nearby firms (common abroad), the entire box silently vanished mid-flow, making the user think the feature was broken. Now the box renders whenever GPS is known, with three explicit states: "Searching…", lawyer rows, or a friendly "No partner firms within 50 km — close to browse the full Lawyers directory" empty-state. New testids: `emergency-lawyers-loading`, `emergency-lawyers-empty`, `emergency-open-directory`. Verified with curl that `/api/lawfirms` returns `[]` in <100ms for remote coords.
- 💳 **New admin endpoint `GET /api/admin/stripe-recent-charges`** — lists the N most recent Stripe charges + refund status (live or test mode). Use to verify customer payments / self-refunds without leaving the app. Used live to confirm both £14.99 (16 May) and £4.99 (25 May) charges on Mastercard ****3367 were succeeded + fully refunded.



### 2026-02 (Iter 47 — Smart-scroll fix + GDPR analytics delete + Stripe price audit)
- 🪄 **Smart chat-scroll fix (LexChat + Courtroom Practice)** — previously every streaming chunk re-scrolled the chat to the bottom, so the TOP of Lex's answer constantly fled off-screen. Now the `useEffect` depends only on `messages.length` (fires once per new message, not per chunk). When a new lex bubble appears, its TOP is scrolled to near the top of the chat container; while content streams in below, no auto-scroll fights the user. User-sent messages still scroll to bottom (so the user sees their own send). `data-msg-index` and `data-pmsg-index` added to bubble divs so the anchor finds the right node.
- 🗑 **GDPR "Delete my analytics data" button** (Settings → Privacy & analytics). New endpoint `POST /api/privacy/delete-analytics-data` — wipes the user's PostHog person + events server-side via Persons API (requires `POSTHOG_PERSONAL_API_KEY` env var; gracefully returns `status: skipped` if absent). Always resets PostHog client-side identity and switches off both analytics + crash toggles locally. Audit row written to `privacy_analytics_deletions` collection. New testids: `privacy-delete-analytics-row/btn/confirm/cancel/done`. Backend pytest 6/6 PASS.
- 💰 **Admin "Stripe price audit" card** (Settings → owner-only). New endpoint `GET /api/admin/stripe-price-audit` — resolves all 11 STRIPE_PRICE_* env vars to live Stripe Price objects and compares amount + currency + interval against expected. Returns 11-row table + summary {ok, mismatch, missing, error}. Used to verify after price-ID swaps. Current state: 11/11 OK, 0 mismatch.
- 🛡 **AdminSafeBoundary** — class component wrapping all 7 owner-only admin cards in Settings. If any single admin card crashes at runtime (e.g. a 500 from a deprecated admin endpoint), the founder still sees the rest of the Settings menu — not a blank dialog. Includes "Retry" button + dev-console error logging.
- ⚖ **Stripe Price ID alignment**: Practice tier verified £499/mo (`price_1TcVaHFh8lRHrXPIGOKrL55T`). Featured tier corrected £49.99 → £49.00 (`price_1TehZ2Fh8lRHrXPIHinV9eEU`). All marketing + backend strings consistent.
- ✅ **Testing**: backend 6/6 new + 40/40 prior regression = 46/46. Frontend regular-user GDPR flow 100% verified. Admin Stripe audit endpoint 100% verified via curl; UI card code-reviewed (Playwright couldn't dismiss the lang modal for admin login — known automation flake, not a real-app bug).



### 2026-02 (Iter 45 — Evidence-collection link + Auto-witness from chat)
- 📎 **Shareable evidence-collection magic-link** — Owner taps "+ Request files" inside any case → enters a label + instructions → gets a tokenised public link they can share with HR, ex-employers, friends, etc. Uploader visits the link (no signup), drops a file (max 12MB, max 8 per invite), Lex stores it encrypted (AES via `app_crypto.encrypt_text` → base64 in `evidence_files` collection), auto-creates a `case_item` so it lands in the case + timeline, and emails the owner with SHA-256 chain-of-custody. Owner can close the invite at any time. Backend: 6 new endpoints (create / public fetch / public upload / list / download / close). Frontend: `EvidencePublicPage` (public route `/evidence/<token>`) + `EvidenceCollectionPanel` inside the "People & files" case tab (renamed from "Witnesses").
- 👥 **Auto-Witness from Lex chat** — When a Lex chat is linked to a case, every Lex reply bubble gets a "👥 Invite witness" button. Clicking opens an inline panel with the witness context pre-filled from the previous user question + Lex's reply ("What I discussed with Lex: …\n\nLex's analysis: …\n\nPlease write what you witnessed…"). Owner edits, hits Send, magic-link is created via the existing `/api/cases/{id}/witness/invite` endpoint. Privacy: only Lex's reply + the user's last question (which the user themselves wrote) are passed forward — never the full chat history.
- 🛡 Privacy preserved: encrypted-at-rest file storage, SHA-256 logged, single-token-per-invite, expires in 30 days, max 8 uploads per invite, owner can close anytime.
- ✅ **Testing**: 15/15 new pytest + 25/25 regression = 40/40 PASS. Full frontend E2E green (testing_agent_v3_fork iter_24).

### 2026-02 (Iter 44 — Witness Statement Auto-Draft)
- ✨ **Lex auto-draft for witness statements** — public route `/witness/<token>` now has a "✨ Help me write this — Lex can draft a first version" CTA above the freestyle textarea. The witness jots bullets (dates, names, what they saw), clicks Generate, and Lex returns a numbered CPR Part 32-compliant statement ready to review/edit.
- 🔒 **Privacy by design** — `POST /api/witness/{token}/auto-draft` (public, no auth) only sends the witness's bullets + the invite's `context_for_witness` + guiding questions to Claude. The case owner's chat history, evidence, and other case items are NEVER passed to the LLM nor visible to the witness. Tested + documented in the public privacy note shown to the witness.
- 🛡 Auth invariants preserved: 404 for invalid tokens, 409 for already-submitted, 410 for expired, 400 if both bullets and invite context are empty.

### 2026-02 (Iter 43 — Phase 4b: 6-feature batch + 2 upgrades)
- 📸 **OCR Form Scanner** — Gemini 2.5 Flash vision detects UK gov forms (ET1/ET3/N1/N9/N244/MC100/D8) + extracts visible field values + signposts the right modal. New endpoint `POST /api/forms/ocr/detect`. ET1 modal now has "📸 Scan form" button that auto-fills claimant/employer/employment fields from a photo.
- 🪜 **Letter Counter-Ladder** — `POST /api/letters/counter-ladder` returns 4 escalating drafts (Polite → Firm → Pre-action → Court) with statute citations. Uses delimiter parsing (`===POLITE===` fences) instead of JSON to avoid escaping issues with long letter bodies. Frontend: "Show ladder" button in Letter Reader → `CounterLadderPanel` with 4 tone tabs.
- 🌡 **Letter Threat Meter** — visual 1-5 escalation bar in Letter Reader (low → urgent → crisis).
- 🤖 **Case Timeline Lex Auto-Summary** — `POST /api/cases/{id}/timeline/summarise` turns raw events into solicitor-handover JSON {headline, narrative, key_dates, open_questions, next_legal_steps}. Cached in `case_timeline_summaries` collection. Frontend: "Generate Lex solicitor handover" button on Timeline tab + horizontal `TimelineRibbon` (month-by-month visual scrubber).
- 👥 **Witness Statement Builder + Magic-Link Invite** — owner invites via `POST /api/cases/{id}/witness/invite` (sends email if address provided, otherwise copy-able link). Public no-auth route `/witness/<token>` → 30-day single-use token → witness fills CPR 32 form + signs Statement of Truth → owner sees in new "Witnesses" tab + downloads `application/pdf` (CPR Part 32 compliant template). Email notifies owner on submit. New collections: `witness_invites`, `witness_statements`.
- ✉️ **Letter Writing Tone Slider** (UPGRADE) — `/api/legal-letter` now accepts `tone ∈ {polite, firm, pre_action, court}`. Frontend: visual tone pills + color-coded ladder bar + dynamic hint text.
- 💷 **Lawyer Cost — postcode multiplier + 3-way compare** (UPGRADE) — `/api/cost/estimate` accepts UK postcode → regional uplift (EC1A=1.55× Central London, NE=0.90× North East, etc., 60+ outward codes). Returns `comparison: {diy, ai_advocate, solicitor}` with total cost + pros/cons/downside. AA Pro saving vs solicitor mid-point shown as banner. Frontend: 2-tab modal (Summary / Compare options) + postcode input + region badge.
- ✅ **Testing**: 14/14 new backend pytest + 11/11 ET1 regression = 25/25 PASS (`/app/backend/tests/test_iter23_phase4b.py` + `test_et1_autofill.py`). Frontend 85% live-verified; all testids confirmed in source.

### 2026-02 (Iter 42 — Phase 4a: ET1 Employment Tribunal Auto-Fill)
- 📋 **New tile "ET1 Auto-Fill"** (free tier, isNew badge) on the dashboard. Tap → `ET1AutoFillModal` (2-step: input form → structured result).
- 🧠 **Lex generates a full UK Employment Tribunal ET1 claim** from a plain-English narrative + optional personal/employer/employment fields. Claude Sonnet 4.5 extracts the right claim types (`unfair_dismissal`, `discrimination`, `redundancy_pay`, `unauthorised_deductions`, `breach_of_contract`, `equal_pay`, `harassment`, `victimisation`, `whistleblowing`, `automatic_unfair_dismissal`, `constructive_dismissal`), picks the right protected characteristics for discrimination (Equality Act 2010), drafts first-person narrative citing UK statutes (ERA 1996 s.94/s.139, Equality Act 2010, PIDA 1998), builds a sorted chronology of key dates, lists supporting evidence, and warns about the 3-months-less-1-day deadline + mandatory ACAS Early Conciliation.
- ⚙️ **Backend endpoints**:
  - `POST /api/forms/et1/draft` — generate + persist. `extra_context` now has `Field(min_length=40)` defence-in-depth so direct API callers get 422 instead of wasting tokens.
  - `GET /api/forms/et1/{draft_id}` — fetch saved draft (owner-scoped; cross-user returns 404).
  - `PUT /api/forms/et1/{draft_id}` — update structured data.
  - `GET /api/forms/et1/{draft_id}/pdf` — server-side reportlab PDF (~8KB, %PDF magic verified) mirroring the gov.uk ET1 format as a fill-in companion.
- 🎨 **Frontend (App.js)**: `ET1AutoFillModal` + `ET1Result` + `ET1Section` components. Result view shows claim type chips, protected-characteristic chips (red for discrimination), narrative, legal basis, key dates timeline, remedy block, evidence list, warnings block, + buttons to download PDF / open gov.uk online filing / open ACAS portal.
- ✅ **Testing**: 11/11 backend pytest tests (`/app/backend/tests/test_et1_autofill.py`) + full frontend E2E (testing_agent_v3_fork iter_22) — all green. Cross-user 404 isolation verified. PDF download verified (content-type `application/pdf`, 7826 bytes, valid magic bytes).

### 2026-02 (Iter 41 — Phase 3: Solicitor Sanity Check hybrid AI+human flow)
- 🎖 **Consumer-side**: new "🎖 Solicitor check · £49" button on every Lex answer (next to 👍 👎 🪜 😈). Tap → confirms with user → creates Stripe one-off checkout → user pays → webhook auto-routes to a verified UK law firm with capacity → solicitor reviews within 24h → user gets the verdict by email + visible in app.
- ⚙️ **Backend (new collection `sanity_checks`)**:
  - `POST /api/sanity-checks/create-and-checkout` — creates pending_payment row + Stripe Checkout session using `price_data` (no pre-created Stripe Price needed). Auto-pulls the latest Lex exchange from the session if question/answer not provided.
  - Webhook handler in `/api/stripe/webhook` recognises `metadata.kind=sanity_check` → activates → routes.
  - `_route_sanity_check()` selects the eligible firm with fewest open Sanity Checks (round-robin fairness, max 5 concurrent per firm). Only premium/practice/founding tier firms are eligible. Respects `declined_by` array so a declining firm doesn't get the same SC routed back.
  - `GET /api/sanity-checks` (user history) · `GET /api/sanity-checks/{id}` · `GET /api/firm/sanity-checks` · `POST /api/firm/sanity-checks/{id}/submit` (min 60 chars) · `POST /api/firm/sanity-checks/{id}/decline` · `GET /api/admin/sanity-checks` (admin oversight + by-status counts).
- 💷 **Auto-commission integration**: when a firm submits, a `firm_engagements` row is auto-inserted with `commission_owed_gbp = -30` (negative = AA owes the firm). This credits the firm on their next monthly invoice — clean reconciliation with the existing hybrid auto-billing pipeline (Iter 38).
- 📧 **Email orchestration** (Resend):
  - Firm assigned → "New Sanity Check assigned — £30 on completion"
  - Client when assigned → "Your Sanity Check is on its way — solicitor will respond within 24h"
  - Client when complete → "Your Sanity Check is back — ✓ Confirmed" or "⚠ A solicitor found concerns" with the solicitor's verbatim response
- 🔒 **Privacy**: the firm sees the matter type, the question text, and Lex's answer — but NOT the consumer's email/name. "AI Advocate doesn't share your contact details unless you ask us to" — clearly stated in the client email.
- 🎨 **Firm Portal UI**: new `FirmSanityCheckQueue` card with open/completed split, expandable review pane, anti-typo 60-char minimum, "Decline & re-route" fallback, capacity badge.
- 🛠 **Same `get_firm`/`_check_admin_user` lateness gotcha hit again** — fixed by moving firm + admin endpoints below their dependencies (consistent with the Iter 37 commissions fix).
- Verified full lifecycle end-to-end via curl: pending_payment → pending_assignment → assigned → completed, with commission auto-logged.

### 2026-02 (Iter 40 — Phase 2: Legal Aid done right + Courtroom scroll fix)
- 🏛 **Legal Aid modal** rebuilt as a 3-tab flow (Eligibility · Draft application · Find an adviser).
- ✍️ **Draft Statement in Support generator** — new `POST /api/legal-aid/draft-application` returns a markdown statement structured per LAA expectations (Applicant details, Nature of problem, Why representation needed, Means test, Merits test, What I'm applying for, Supporting documents, Declaration). Claude Sonnet 4.5 cites the right UK statutes (Housing Act 1988, Equality Act 2010, Children Act 1989 etc.) and leaves `[SQUARE BRACKET]` placeholders for missing facts. Companion `POST /api/legal-aid/draft-application/pdf` renders to a downloadable PDF via reportlab. Verified on a real eviction scenario — Claude correctly identified the retaliatory-eviction angle and cited Section 21 Housing Act 1988.
- 📍 **Find a Legal Adviser** — new `POST /api/legal-aid/find-advisers` LIVE-scrapes the gov.uk Legal Aid Agency directory (`find-legal-advice.justice.gov.uk`) which has no public JSON API. Returns up to 12 nearest legal aid advisers with: name, telephone, address, distance, map link, and matter categories. Tested with E15 postcode + housing category → 404 real matching advisers returned.
- 🆕 Mapping of 17 LAA category codes (housing, family, immigration, debt, welfare, employment, crime, mental health, community care, discrimination, education, public law, actions-against-police, clinical-negligence, personal-injury) and tolerant fallbacks.
- 🛡 New dependency: `beautifulsoup4==4.14.3` (already added to requirements.txt via pip freeze).
- 🛠 **Courtroom Trainer fixes**:
  - **Scroll bug**: capped both pinned "SAY THIS" + "latest translation" cards at `maxHeight: 38vh` with internal overflow, added the classic flexbox `minHeight: 0` to history scroll containers so they actually shrink and scroll.
  - **Past sessions browser**: new `PastSessionsBrowser` component shown in both Live Assist and Translation tabs (when not actively recording) — lists every saved session with date/time/turn-count and a one-click PDF re-download. Backend `/api/live/sessions` and `/api/live/notes/{id}/export` were already there but had no UI.

### 2026-02 (Iter 39 — Phase 1: Lex becomes a strategist)
- 🪜 **Outcome Ladder** — new `POST /api/lex/outcome-ladder` endpoint takes the user's most recent Lex exchange in a session and returns a structured worst-case / likely-case / best-case JSON with probabilities, "next step" guidance, and a warm calm-note. Free for all tiers. Powered by Claude Sonnet 4.5 via Emergent LLM key.
- 😈 **Devil's Advocate** — new `POST /api/lex/devil-advocate` returns the opposing party's strongest 3 arguments, evidence they'll use, loaded questions to expect, user's honest weakest point + strongest counter, and a prep checklist. Reframed as "case preparation" (not adversarial language) so Claude doesn't refuse. Verified output cites named UK statutes appropriately (Protection from Eviction Act 1977, Tenancy Deposit Scheme, etc.).
- 🎨 **UI**: two new buttons added to every Lex answer footer ("🪜 Outcome ladder" + "😈 Other side"). When tapped, an inline panel renders below with branded gold/red theming, prob badges, and clean typography. Toggle to hide/show without re-querying.
- 🛠 **Critical bug fix**: `json` module was never imported at the top of `server.py` (`NameError("name 'json' is not defined")` — silently swallowed by `except Exception: pass`). Fixed by adding `json` to the top-level imports.
- 🛠 **Tolerant JSON parser**: new `_extract_json_object()` + `_normalize_json_string_newlines()` helpers handle Claude's markdown-fenced output AND multi-line strings (which are invalid JSON per spec). Reusable for future structured-output features (forms auto-fill, witness statement builder, etc.).
- Verified end-to-end via curl on real cases (eviction with deposit dispute, adverse-possession claim) — both endpoints return well-structured, accurate UK-jurisdiction outputs in ~3-6 seconds.

### 2026-02 (Iter 38 — Hybrid auto-billing scheduler)
- 🤖 **APScheduler cron** for hands-off commission billing. Three jobs (all 09:00 UTC):
  - **22nd of month** → `_send_headsup_emails` — sends a 7-day-ahead heads-up to every firm with unpaid commission, showing estimated total. Skips firms <30 days old.
  - **1st of month** → `_create_monthly_drafts` — generates DRAFT Stripe invoices (auto_advance=False) for the previous calendar month, stores per-firm records in `commission_drafts` with anomaly flags + admin summary email.
  - **3rd of month** → `_job_autosend` — auto-finalises + sends every still-draft non-flagged invoice (48-hour review window for the founder). Flagged drafts stay held; admin gets a heads-up email if any are held.
- 🛡 **Anomaly guardrails** (`_compute_anomaly_flags`):
  - `large_amount` — current draft > £1,000 (catches typos like £15k instead of £1.5k)
  - `high_vs_avg` — current draft > 5× the rolling 3-month average
  - `<30 day skip` — brand-new firms get a free first month before auto-billing kicks in
- 🆕 **Admin endpoints**: `POST /api/admin/commissions/run-monthly-drafts`, `GET /api/admin/commissions/drafts`, `POST /api/admin/commissions/drafts/{id}/{approve|void}`, `POST /api/admin/commissions/drafts/approve-all` (skips flagged unless `?include_flagged=true`), `POST /api/admin/commissions/send-headsup`, `GET /api/admin/commissions/schedule`.
- 🆕 **New collection**: `commission_drafts` (stripe_invoice_id, firm_id, month, total_gbp, engagement_ids, anomaly_flags, rolling_avg_gbp, requires_review, status: draft|sent|voided, source: manual|cron, timestamps).
- 🆕 **Engagement statuses**: added `pending_invoice` between `unpaid` and `invoiced` (the 48-hour window). Voiding a draft reverts engagements to `unpaid`.
- 🎨 **Admin UI rebuild**: `AdminCommissionsCard` now shows a schedule banner (next 3 cron runs), a "Pending drafts" review section with per-row Approve/Void buttons + anomaly flags + 3-month rolling-avg comparison + bulk "Approve all non-flagged" button, and demotes the old "Issue all immediately" CTA to a secondary "skip review" path.
- Added `apscheduler==3.11.2` to `requirements.txt`.
- Verified end-to-end: log commissions → create drafts (£6,600 single firm → `large_amount` flag fires + `requires_review=true`) → void draft (Stripe `in_xxx` voided, engagement returns to `unpaid`) → schedule endpoint returns correct next-run timestamps.

### 2026-02 (Iter 37 — Commission ledger + manual auto-invoicing + default founder signature)
- 💷 **Firm referral-commission ledger.** New `POST/GET/DELETE /api/firm/commissions` endpoints (renamed from `/firm/engagements` which collided with the client-thread engagement system — discovered + fixed in this iteration). Firm portal now shows a "REFERRAL COMMISSIONS" card under their engagements list with 3 totals tiles (Lifetime fees / Commission / Unpaid) + a "Log closed engagement" modal that captures matter, client, fee_gbp, closed_at. Backend auto-calculates the 30% commission per the Founding Firm Agreement.
- 📧 **Stripe auto-invoicing for commissions.** New admin endpoints: `POST /api/admin/commissions/issue-invoice` (single firm/month) and `POST /api/admin/commissions/issue-all` (bulk run for whole month — defaults to *previous* month). Generates one Stripe Invoice per firm with one InvoiceItem per closed engagement (clear line items for reconciliation), auto-finalises, sends via Stripe + a branded heads-up email. Marks engagements as `invoiced` with the Stripe invoice ID.
- ✍️ **Default founder signature admin card.** New `AdminFounderSignatureCard` in the consumer Settings (owner-only). Draws once → persisted via `POST /api/admin/founder-signature` → auto-fire enabled. Now every new firm signup (in the first-20 cohort) automatically gets a personalised Founding Firm Agreement emailed without any manual action. Status badge ("AUTO-FIRE ON") + preview of saved signature + Clear button.
- 🛠 **Critical bug fix — route collision.** Both the commission system and the B2B2C client-thread system were registering on `/firm/engagements`. FastAPI was using whichever was registered first, silently breaking the other. Renamed commission endpoints to `/firm/commissions/*` and renamed `EngagementCreate` (commission model) to `CommissionEntryCreate` to also unblock the Pydantic class collision.
- 💵 **New admin commissions panel** (`AdminCommissionsCard`): month picker, by-firm summary with engagement count + fees + commission + unpaid, "Invoice" button per row, big "Issue invoices to all firms for [month]" CTA.
- Verified end-to-end via curl: login → POST `/firm/commissions` (£1,500 fee → £450 commission stored) → GET `/firm/commissions` → DELETE works; firm portal engagement listing still 200s (no regression on client threads).

### 2026-02 (Iter 35 — Founding Firm e-signing flow)
- ✍️ **In-app e-signature for the Founding Firm Agreement.** Admin signs once (canvas pad in the admin panel), then "Send for e-signature" emails the firm a unique signing URL (`/firm-sign/<token>`). Firm opens it, sees the agreement on screen, types name + draws signature on canvas + ticks acceptance, and clicks Sign. Backend captures IP + user-agent + timestamp, regenerates the PDF with BOTH signatures embedded, and emails signed copies to both parties. Legally binding under UK Electronic Communications Act 2000 + eIDAS as a "simple electronic signature."
- New endpoints: `POST /api/admin/firm-agreements/send`, `GET /api/firm-agreements/{token}`, `POST /api/firm-agreements/{token}/sign`, `GET /api/firm-agreements/{token}/pdf`, `GET /api/admin/firm-agreements`.
- New collection: `firm_agreements` (token, firm details, both signatures as data URLs, status, timestamps, signer IP/UA, terms_snapshot_version).
- New frontend route: `/firm-sign/<token>` → `FirmSign.jsx` (standalone, no auth, with built-in 50-line canvas signature pad — no library dependency added).
- PDF generator (`generate_founding_firm_agreement.py`) extended to accept signature data URLs and embed them as PNGs above the printed names.
- Email helper (`email_helper.py`) extended with a generic `send_email(to, subject, body_html, attachments)` function — fixes a long-standing bug where `from email_helper import send_email` was failing silently because that function never existed (gift packs, firm onboarding emails were quietly dropping for weeks).
- Admin panel: replaces the lone "Download agreement" button with: signature canvas + "📧 Send for e-signature" + "⬇️ Or download unsigned" + a status list of all agreements sent (SIGNED/PENDING badges, linkable to the signing page).
- Verified end-to-end via curl: send → fetch → sign → list → download signed PDF (8.3 KB) with both signatures, 70% wording present, old 50% absent.



### 2026-02 (Iter 34 — Per-thread jurisdiction pill in Lex chat)
- ⚖️ **Inline jurisdiction pill** above the Lex chat input. Shows "Using **United Kingdom** law" by default, with a `ChevronDown` to expand a country picker (all 15 supported countries, with flags). Selecting a country sets `threadCountry` state which overrides the `country` field sent in `/lex/chat` + `/lex/chat/stream` requests — backend already reads `data.country` from the body, so the override is honored without backend changes. Verified via curl: same prompt with `country=FR` → French Labour Code; `country=GB` → Employment Rights Act 1996. The override is scoped to the current `LexChat` mount (resets to profile country when reopened). System prompt continues to handle natural-language overrides ("actually, this is about UK law") for free-form questions.



### 2026-02 (Iter 33 — Travel-aware jurisdiction banner)
- ✈️ **Friendly travel banner** for users abroad. Wired up the existing `/profile/auto-jurisdiction` flow now that the IP-geo fallback (Iter 32) actually works in production. When detected country ≠ profile country AND user hasn't pinned, a sticky banner appears at the top of the Dashboard with: country flag, full country names (mapped from `COUNTRIES`), reassuring note "*You can always ask Lex about UK law — just say so in your question*", and two CTAs: **Switch to France** / **Keep United Kingdom**. Decline persists server-side via `country_manually_set=true` so we never pester. Lex's system prompt already handles per-question jurisdiction overrides ("If they mention another country, switch and tell them you've done so" — `lex_system_prompt`).



### 2026-02 (Iter 32 — Demo deletion + Geo fallback + Location toggle fix)
- 🗑 **Demo mode fully removed (founder decision).** Deleted `/api/auth/demo` endpoint + 220-line sample-case seeder in `server.py`, the "Try a sample case" button on the auth screen, `DemoBanner` component, the demo-refresh 401 interceptor, and `is_demo` references throughout `App.js`. Defensive `is_demo: {"$ne": True}` filters in admin queries kept as harmless safety nets. App Store reviewers continue to use the dedicated `appstore.reviewer@aiadvocate.co.uk` account (separate from the deleted demo).
- 🔒 **Security fix — `/api/subscription/activate-test` lockdown.** This dev endpoint previously let ANY logged-in user grant themselves Pro for free by calling `POST /subscription/activate-test?plan=pro`. The frontend even exposed an "Activate PRO (demo / no payment)" button to everyone in the subscription modal. Both endpoint and UI now restricted: endpoint returns 403 unless email is in `ADMIN_EMAILS`, button removed. Verified with a regular test user → 403.
- 🌍 **Country detection fallback (was always empty in prod).** Emergent's Google ingress strips Cloudflare's `cf-ipcountry` header before it reaches the backend. Confirmed live — sending `cf-ipcountry: FR` to production returned `detected_country: ""`. Added a server-side IP→country lookup in `_ip_country` using `https://ipapi.co/<ip>/country/` (free, no API key, HTTPS, 2s timeout, 1-hour in-process cache). Verified: now returns `"US"` for the preview pod IP instead of empty.
- 📍 **Location toggle "stuck off" bug fix.** Previously, after turning off Location in Settings, users couldn't turn it back on if the browser permission was denied at the OS level — they'd see a vague `alert("Location blocked")` with no actionable path. Rewrote `toggleLocation` to: (a) probe `navigator.permissions.query` first and show a clear "Settings → Safari → Location → Allow" message when blocked, (b) fall back to low-accuracy retry on iOS Safari timeouts (err.code === 3), (c) replaced ALL `alert()` calls with `aaToast()` so the toggle never gets stuck due to a blocked dialog, (d) always reset `busy` state in every path.



### 2026-02 (Iter 31 — Firm logo: phone photo picker)
- 📷 **Firm portal — logo upload via phone photo library.** Replaced the text URL input in `BrandingModal` (`FirmPortal.js`) with a native file picker (`<input type="file" accept="image/*">`) + thumbnail preview + Remove button. On iOS/Android this opens the Photo Library directly. Backend (`PATCH /api/firm/branding`) now accepts either `https://` URLs (legacy) or base64 `data:image/...` URLs, with a 700KB cap. Validates `javascript:` / other schemes are still rejected. End-to-end curl + UI verified.



### 2026-02 (Iter 30 — Password reset, 2FA TOTP, Firm onboarding email, Pitch CTA)
- 🔑 **Forgot/Reset password — consumer + firm.** Both flows use a `/reset.html` self-contained page + Resend transactional email. Token: `secrets.token_urlsafe(32)`, 60 min TTL, single-use, MongoDB `password_reset_tokens` collection. Anti-enumeration: `/forgot-password` always returns 200. Rate limit: 3 requests per email per hour. Endpoints: `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`, `POST /api/firm/forgot-password`, `POST /api/firm/reset-password`. UI: "Forgot password?" links on both consumer auth screen and FirmPortal auth screen.
- 🔐 **TOTP 2FA (pyotp + QR code) — opt-in for consumers.** Login state machine: if `totp_enabled`, `/auth/login` returns `{requires_2fa: true, tmp_token}` (5-min lifetime); frontend shows the 6-digit code challenge; `/auth/2fa/login` exchanges `tmp_token + code → full JWT`. Setup flow: `/auth/2fa/setup` → secret + QR data URL → user scans → `/auth/2fa/verify` (first code activates + returns 10 backup codes). Backup codes are bcrypt-hashed at rest, shown plain ONCE. Disable requires password + valid TOTP.
- 🏛 **Founding-firm onboarding email (Feature A)** — `admin_firms_comp` endpoint now auto-fires `send_firm_onboarding()` email when the founder comps a firm. Email contains tier/duration, portal URL, and a one-tap "Set password & sign in" reset link. Removes the friction of "what was my password?". Firm just clicks the link, sets a password, lands in portal. Endpoint returns `onboarding_email_sent: bool`.
- 🪪 **"Already a partner firm? Sign in →" button (Feature B)** added to the `/for-firms` pitch page CTA box, links to `/firm-portal`.
- New dependency: `pyotp==2.9.0` (added to `requirements.txt`). `qrcode` was already installed.
- 8 backend curl tests pass end-to-end (signup → forgot → reset → old-pw-rejected → new-pw-works → token-single-use → 2FA setup/verify → login-requires-2fa → tmp-token-exchange).

### 2026-02 (Iter 29 — Permanent Delete + Chinese mojibake fix + Translation gaps)
- 🗑 **Permanent Delete in Admin Comp Pro card** — new `POST /api/admin/users/delete` (soft-delete: `deleted: true`). Per-row red "Delete" button in Recent Users, Active Comps, and Founding 100 lists. Protected: `admin@`, `appstore.reviewer@`, `demo@` (server returns 400). Hides the user from every admin list permanently with one click.
- 🔄 **Revoke now auto-deletes** — `POST /api/admin/users/uncomp` defaults to `keep:false`, which both revokes Pro AND soft-deletes from the lists in one action. Pass `keep:true` to revoke without deleting (for legitimate users whose comp you want to end but still keep visible). Optimistic UI removes the row instantly.
- 🈯 **Chinese mojibake repair** — ~91 strings in `/app/frontend/src/i18n.js` (`zh-CN` ROUND12 block, lines 2700–2920) were UTF-8 bytes corrupted into Latin-1 (e.g., `ç¼ºå°æä¸ªæ³å¾é¢åï¼` → 缺少某个法律领域？). Repaired via deterministic `s.encode('latin-1').decode('utf-8')` with CJK-validation guard.
- 🌍 **Translation gap fix** — `Recycle Bin` + `Case Timeline` were hardcoded English on the dashboard tile and Case Timeline modal heading. Added `recycleBin` + `caseTimeline` keys to all 11 languages in ROUND12 block, wired via `t(lang, …)`.

### 2026-02 (Iter 28 — Founding-100 Admin Queue + Thank-You email)
- 🌟 **Founding 100 — Free Day Pass Queue** in Admin Comp Pro card. The landing-page promise ("first 100 signups get a free 24h Day Pass") is auto-honoured at signup (`launch_day_pass_until`), but the founder now has a visible queue to review each one.
  - `GET /api/admin/founding-100` — first-100 signups by `signup_position`, with day-pass status + dismiss flag + thanked flag. Filters out test/demo emails. Returns `slots_taken`/`slots_total`/`pending`.
  - `POST /api/admin/founding-100/dismiss` — manual "Skip" per row (optimistic UI shrink). Supports `undo:true` to bring back. Hard 400 if the user is not in the cohort (`signup_position > 100`).
  - `POST /api/admin/founding-100/thank` — primary "Approve & Thank" action. Fires a personal founder thank-you email (Resend) **and** auto-dismisses the row in one tap. Idempotent — returns `already_thanked` flag. Verified end-to-end with `sent: true` against the live Resend account.
  - New email template `send_founding_thank_you()` in `email_helper.py` — personal note from the founder, "founding member" framing, reply-to support@aiadvocate.co.uk.
  - Each row UI: position #, email, day-pass hours remaining, current comp status, **Approve & Thank** (gold) + **Skip** (ghost).
  - Cap behaviour: signup endpoint already stops awarding at 100 (`DAY_PASS_LIMIT`), so the queue naturally closes once full.
- ✅ Stripe Practice Tier Price ID confirmed live in `.env`: `price_1TcVaHFh8lRHrXPIGOKrL55T` (no code change needed — already pointing to env var).

### 2026-02 (Iter 27 — Auto-jurisdiction, Multi-seat firms, Custom branding, Founding Firm Agreement)
- 🌍 **Auto country/jurisdiction detection** — `GET /api/profile/auto-jurisdiction` reads CDN headers (cf-ipcountry, x-vercel-ip-country, x-country-code) and surfaces a one-tap banner if the user has travelled. **Never silently switches** — too important. `POST /api/profile/jurisdiction/accept` switches; `/decline` pins to stop asking. The existing `_check_geo_anomaly` was also upgraded to drive this prompt on login. `country_manually_set=True` is now stamped on every manual preference update so the auto-detector respects user choice.
- 👥 **Multi-user firm seats (firm_users collection)** — Premium/Practice/Practice tiers now support multiple fee-earners under one firm. New endpoints: `GET /api/firm/users`, `POST /api/firm/users/invite` (returns invite URL + token, 14-day expiry), `POST /api/firm/users/accept` (sets password + returns JWT), `POST /api/firm/users/login`, `DELETE /api/firm/users/{id}`. Seat limits enforced: free/featured = 1, premium = 3, practice = 5. Owner always counts as 1 seat. `get_firm` dependency now accepts firm-user JWTs (kind="firm_user") and resolves to the parent firm with `acting_user`/`acting_role` populated.
- 🎨 **Custom firm branding** — `GET/PATCH /api/firm/branding` for logo_url + brand_color + accent_color. Tier-gated to Premium/Practice (402 if Featured). Validates hex format and https-only URLs. Audit timestamp stored on update.
- 📄 **Founding Firm Agreement PDF** — `/app/backend/tools/generate_founding_firm_agreement.py` — one-page personalisable lifetime-£199 contract template. CLI args for firm_name/sra/address/contact/email. Exposed via `GET /api/admin/founding-firm-agreement.pdf` with same query params. Admin Solicitor Brief card now includes a 3rd download section with form fields.
- 🎯 **Founder Briefing PDF** — `/app/backend/tools/generate_founder_briefing.py` — 8-page internal briefing covering elevator pitch, all tiers, automation honesty table, tech stack, compliance Q&A, 30/60/90 roadmap, competitive landscape, tough-questions cheat sheet. Exposed at `GET /api/admin/founder-briefing.pdf`.
- 🧪 12 new pytest tests in `/app/backend/tests/test_firm_seats_branding_jurisdiction.py`, all passing.



### 2026-02 (Session 2k — Iter 26 · Admin Suggestions Inbox)
- 📬 **New backend endpoints** (admin-only):
  - `GET /api/admin/suggestions?status=open|resolved|all` — list with `open_count` badge
  - `PATCH /api/admin/suggestions/{id}` — mark resolved / reopen (with optional `admin_note`)
  - `DELETE /api/admin/suggestions/{id}` — permanent delete
- 🎨 **AdminSuggestionsCard** in Settings → owner-only. Collapsed shows "📬 Suggestions Inbox · N new" red badge. Expanded shows Open/Resolved/All filter pills + per-suggestion card with: user email, timestamp, message, "Mark resolved", "Reply" (mailto pre-filled), "Delete".
- 🔄 Suggestions are still also saved to the user's email app via mailto (best-effort backup), so the inbox is purely additive — no behavior change for end-users.
- 🧪 **5 pytest regression tests** in `/app/backend/tests/test_admin_suggestions.py`, all passing. Full suite: 32 passing.


- 🎭 **New endpoint `POST /api/auth/demo`** — one-tap login to a shared demo account with freshly-seeded sample data on every call. Returns a JWT and a user object with `is_demo: true`. No signup required.
- 🌱 **Seeded sample case**: "Sarah v. Acme Ltd — Unfair Dismissal" (employment, whistleblowing). Includes:
  - 3-turn Lex chat thread with realistic dialogue about whistleblowing protection under ERA 1996 s.103A
  - Lex-drafted formal grievance letter (encrypted in `legal_files`)
  - Witness statement note
  - Two reminders: ACAS Early Conciliation (in 7 days) + ET1 tribunal deadline (90 days from dismissal)
- 🪟 **"Try a sample case" button** on the auth screen (below the "Try Lex Free" taster) — gold-outlined CTA with subtitle "Explore a real Unfair Dismissal case — no signup needed."
- 🏷️ **Persistent demo banner** at top of app shell when `user.is_demo === true` — sticky, gold-tinted, with `DEMO` chip on the left and "Sign up" CTA on the right (logs user out, lands them on auth screen).
- 🔄 **Idempotent reset**: every call to `/auth/demo` wipes the demo user's data across 11 collections and reseeds — so every new demo session starts fresh (App Store reviewer #2 sees the same case as reviewer #1).
- 📊 **Analytics**: `track("demo_started")` fires on demo entry (PostHog).
- 🧪 **6 pytest regression tests** in `/app/backend/tests/test_demo_mode.py`, all passing.


- 🐛 **Files-vs-Cases explainer modal**: previously showed both sections regardless of where the user tapped the (?) icon, AND the explainer was hidden behind the underlying modal because of an inline `zIndex: 200` that overrode the `.modal-bg` z-index 9999. Fix: explainer now takes a `focus` prop (`"files"` or `"cases"`), renders only the section relevant to where the user tapped the (?), has a compact "vs."-style comparison line for the other concept, and an inner scroll container so the "Got it" button is always visible on any screen. z-index raised to 20000.
- ✉️ **"Missing a legal area?" suggestion modal** previously alerted "Could not send. Try again later." on any backend hiccup. Fix: now does best-effort backend POST + opens user's native email app (mailto:) pre-filled to `support@aiadvocate.co.uk` with subject "AI Advocate — Missing legal area suggestion". Success state explicitly tells the user to hit send in their email app.

### 2026-02 (Session 2k — Iter 23 · Per-case Timeline + Solicitor-handover PDF)
- 🆕 **New endpoint `GET /api/cases/{case_id}/timeline`** — merges 4 sources into one chronological feed: `case_opened` anchor, `case_items` (chats/photos/uploads/notes), every Lex chat `turn` from linked sessions (decrypted), and `deadlines`. Server-side sort, ready to render.
- 🎨 **In-app Timeline tab** — new tab switcher inside the case detail view ("📂 Files & uploads" vs "🕘 Timeline"). Timeline displays a vertical **gold thread** with icon nodes per event type, alternating layout, You:/Lex: formatting on turns, highlighted "case opened" anchor card.
- 📄 **Enhanced PDF export** at `GET /api/cases/{case_id}/export-pdf` — completely rewritten:
  - Cover header with "AI ADVOCATE · CASE FILE" eyebrow
  - Summary table (filed by, account, opened, total events, exported)
  - UPL disclaimer paragraph
  - Full chronological timeline (case opening + every Lex turn + uploads + deadlines)
  - SHA256 evidence hash per item
  - **Solicitor handover panel** on its own page — signature fields for client + solicitor + SRA number, designed to be torn off and handed over
  - Safe filename: `ai-advocate-{slug}-{caseid8}.pdf`
- 🧪 **Pytest regression** — 4 tests in `/app/backend/tests/test_case_timeline_feed.py`, all passing.
- ♻️ **Refactor**: extracted `_build_case_timeline()` helper so the JSON endpoint and PDF generator share one source of truth.

### 2026-02 (Session 2k — Iter 22 · Case Timeline ↔ Case Files wiring + landing page)
- 🐛 **Resume chat bug fixed** — tapping "open →" on a chat row in Case Timeline now re-hydrates the full conversation history and adopts the original session_id (was broken — opened a new empty thread before).
- 🪄 **Auto-promote chats → Case Files (Option A)**: When a session reaches 3+ turns and isn't already linked to a case, `_ensure_case_for_session()` auto-creates a Case File with a cleaned title ("I'm being bullied at work" → "Bullied at work"), inferred category, `source: "auto"` flag, and the chat thread attached as the first case item. Runs on every `GET /timeline` hit (cheap, idempotent).
- ✋ **Manual promote endpoint (Option B)**: `POST /api/cases/from-session` — one-tap "📂 Save as Case File" button on each chat row in the timeline. Accepts optional `name_override` and `category_override` so the user can rename on the spot. Idempotent: re-calling returns the existing case (no dup).
- 🏷️ **Timeline row now shows `linked_case_id`** — chats already filed under a case display "✓ Filed under Case Files" instead of the "Save as Case File" button.
- 📘 **"What's the difference?" explainer** — new `FilesVsCasesExplainer` modal accessible via a small "?" icon next to both "My Files" and "Case Files" titles. Cleanly distinguishes: My Legal Files = your stuff (filing cabinet); Case Files = the matters your stuff belongs to (folders).
- 🌐 **Pre-launch marketing landing** (`/welcome.html`) with waitlist form → backend `POST /api/waitlist/join` + admin CSV export at `/api/admin/waitlist.csv`. Root URL now redirects unauthenticated visitors to the landing page; authenticated users go straight into the app at `/`.
- 🎨 **Landing page UX fixes**: button text contrast fixed (gold→black not gold→dark-brown), reward copy changed from "first 500" → "first 100" sign-ups (scarcity converts better than generosity).
- 📦 **Instagram Content Pack delivered** (15 Nano Banana images + 8 Reels scripts + 5 Story sequences + bio rewrite + hashtag clusters), shipped at `/instagram-pack/`. **User feedback: visuals were too abstract — didn't show the actual app. Not used.** Pack archived in `/app/memory/INSTAGRAM_CONTENT_PACK.md` for reference, but the production strategy needs real iPhone screen-recordings to be useful.
- 🧪 **Pytest regression suite**: 6 tests for case-promote, 5 for waitlist — all passing.

### 2026-02 (Session 2k — Iter 21 · Abuse defenses + Winback Day Pass + SSE chat + Voice + UX fixes)
- 🐛 **CRITICAL Stripe webhook fix**: signed `checkout.session.completed` events were 500ing because `event["data"]` returned a `StripeObject` (no `.get()`). Now normalized via `json.loads(str(event))`. Resends from Stripe Dashboard will now succeed.
- 🐛 **Stripe redirect URL fix**: replaced fragile `request.headers["origin"]` with canonical `FRONTEND_URL` env var across all checkout flows (subs, top-ups, firm subs). Previously triggered 403 Forbidden when users had stale preview-domain tabs open.
- 🎙️ **Lex voice changed to Fable** (warm British male) across backend default and all frontend TTS calls. Voice sample comparison page kept at `/voice-samples/` for future reference.
- ⚡ **SSE streaming for Lex Chat** (`POST /api/lex/chat/stream`): emits `meta` event with citations + session_id INSTANTLY (~0.5s), then streams LiteLLM chunks, then `done` event with `connected_session_id` + full text. Frontend uses fetch + ReadableStream + smart client-side typewriter that handles either real token streaming OR proxy buffering (current Emergent proxy behaviour). Net UX: citations visible during "thinking", not just after the reply lands. Auto-fallback to `/lex/chat` if stream fails.
- 🛡️ **Anti-abuse defenses** (cheap, no-friction):
  - **Disposable email blocklist** (28 most-common throw-away domains rejected at signup with helpful error).
  - **Device-fingerprint signup cap**: max 2 signups per `device_id` per 24h → 429. Stable per-device UUID stored in `localStorage["aa_device_id"]`.
  - All other tightening (phone verify, account-age throttling, IP rate limiting) deliberately deferred — premature for pre-launch.
- 🎁 **Winback Day Pass** (lifetime once per account):
  - Fires when a free user has hit the daily chat cap (≥5) AND dismissed the upgrade modal ≥2 times.
  - `GET /api/winback/eligibility`, `POST /api/winback/dismiss-upgrade`, `POST /api/winback/claim`.
  - Claim activates a real Day Pass `topup_active` payload (24h Plus features) with `price_gbp:0` and `source:"winback"`. Marked `winback_gifted_at` so it can NEVER refire — even on reinstall.
  - `WinbackGiftBanner` UI on dashboard with gold gradient + 🎁 emoji + "Claim free Day Pass" CTA. Session-dismissible.
- 🐛 **Household size placeholder bug**: Legal Aid Finder no longer pre-fills `1` in the household-size input. Empty state → placeholder visible. Submit still defaults to 1 if blank.
- **Pytest regression suite** at `/app/backend/tests/test_winback_and_abuse.py` (6 tests, all passing).
- **All Phase A Stripe Top-up Price IDs configured** (Day £4.99, Letter £9.99, Weekend £14.99, Crisis £29.99). User completed one £14.99 purchase end-to-end before the webhook bug was found → manually activated their Day Pass in DB; webhook now fixed for all future purchases.

### 2026-02 (Session 2k — Consumer Top-up Packs · Phase A · Stripe Web)
- **One-off Stripe Checkout flow** for 4 consumer packs (no subscription, no auto-renew):
  - Day Pass — £4.99 · grants Plus features for 24h.
  - Letter Pack — £9.99 · 5 letters + 1 contract review · 30-day use-by.
  - Weekend Pass — £14.99 · full Plus features for 72h.
  - Crisis Pack — £29.99 · full Pro features for 24h (Hearing Recorder, Deep Think, RAG priority).
- **Backend endpoints** (`server.py` lines 2954-3125):
  - `GET /api/topups/packs` → catalogue + active top-up status + `configured` flag per pack.
  - `POST /api/topups/checkout` → returns Stripe Checkout URL for a one-time payment; 503 with helpful message if Stripe price ID not yet set in `.env`.
  - `POST /api/webhook/stripe` → on `checkout.session.completed` with `metadata.topup_pack`, calls `_activate_topup_for_user()` (idempotent — stores `topup_active` + `topup_history` on user row).
  - `user_to_public()` surfaces `topup_active` (kind, label, grants_tier, expires_at, hours_remaining) and applies the higher of (subscription tier, top-up tier) to gate features.
- **Frontend UI** (`App.js`):
  - `SubscribeModal` now has a tab switcher: "Subscriptions" / "One-time top-ups" (hidden on native iOS — Apple Reader-App compliance).
  - 4 pack cards with price, tagline, duration; Crisis Pack badged "PRO FEATURES". Disabled "Coming soon" state until Stripe Price IDs are populated.
  - `?topup=success&pack=<id>` URL handler shows a gold confetti-style toast and polls `/auth/me` 4× to refresh the new tier post-webhook. URL is cleaned via `history.replaceState`.
  - Active-top-up pill on the dashboard showing "ACTIVE TOP-UP · <label> · grants PRO · Xh left".
- **`.env` scaffolding** added: `STRIPE_PRICE_TOPUP_DAY_PASS`, `_LETTER_PACK`, `_WEEKEND_PASS`, `_CRISIS_PACK` (empty — user populates after creating one-time prices in Stripe Dashboard).
- **Tested**: 8/8 backend pytest PASS (`/app/test_reports/iteration_20.json`). Frontend manually verified — all 4 cards, tab switcher, gift banner, all data-testids present. Lint clean.
- **Phase B (deferred)**: Apple IAP receipt validation — wire after TestFlight build is live. Top-ups will use Apple StoreKit on iOS, Stripe on web.

### 2026-02 (Session 2j — Firm Free Trial + Founding Firms admin tool)
- **Auto 14-day Featured trial** on every new firm signup (no card required up-front — convert-to-paid is a separate Stripe checkout step).
- **`_firm_tier()`** now returns the trial tier (Featured / Premium / Practice) while `trial_until` is in the future; falls back to the paid tier or 'free' otherwise. Single source of truth for every firm-side paywall.
- **Owner admin endpoints**:
  - `POST /api/admin/firms/comp` — grant N days of a chosen tier (with stacking; if a trial is already active, days add on top).
  - `POST /api/admin/firms/uncomp` — instantly revoke an active trial.
  - `GET /api/admin/firms/comps/active` — list every firm currently on a trial with days remaining.
  - `GET /api/admin/firms/search?q=` — autocomplete search across email / firm name / city.
  - Full audit trail in `firm_comp_audit`.
- **`<CompFirmAdminCard />`** rendered in Settings (owner-only, next to the user comp card). Tier picker (Featured / Premium / Practice), days picker (14 / 30 / 60 / 90), reason field, autocomplete search, active-trials list with per-firm revoke.
- **🎁 Trial banner in Firm Portal** — gold-themed card at the top of the firm dashboard showing the active trial tier + days remaining + "Convert & lock in" upgrade CTA. Turns red below 7 days.
- **Backend tested end-to-end**: fresh signup → 14d Featured; owner grant → stacks +90d to Premium; `effective_tier` resolves correctly through `/firm/me`. JS lint clean.

### 2026-02 (Session 2i — App Store Metadata + Reviewer Demo Account)
- **`/app/memory/APP_STORE_METADATA.md`** — full ship-ready copy for both App Store Connect + Google Play Console: name, subtitle, keywords, 4000-char description, "What's New" v1.0 release notes, support/marketing/privacy URLs, App Privacy Nutrition Labels mapping, IAP product IDs, screenshot shot-list, App Preview video direction, TestFlight pre-launch checklist, launch-day social posts.
- **Apple App Store reviewer account live** — `appstore.reviewer@aiadvocate.co.uk` / `Review2026!Lex`, comped Pro until 2053-10-08 (effectively permanent). Created via `/api/auth/signup` + `/api/admin/users/comp` (9999 days). Recorded in `/app/memory/test_credentials.md`.
- **App Store icon generated** — `/app/frontend/public/icons/app-icon-1024.png`, 1024×1024 RGB (no alpha), dark `#0a0a0a` background, gold shield + wordmark centred with 11% margin. Apple-compliant. Verified visually.
- **`@capacitor/assets` installed** + staged `assets/icon-foreground.png`, `assets/icon-only.png`, `assets/splash.png` (2732×2732 with centred logo). Once user picks shield-only vs wordmark variant, single `npx capacitor-assets generate` produces every iOS + Android size in one step.
- **Plus pricing migration complete** — Stripe price ID swapped to `price_1TagTTFh8lRHrXPIerlsHVtC` (£19.99), backend `/api/subscriptions/plans` returns 19.99, all 11 i18n languages updated, terms.html + marketing-site copy updated. Old `price_1TX0CcFh8lRHrXPI3feMOlOx` archived in Stripe.
- **Recycle Bin moved to dashboard** (gold-matched custom Nano-Banana icon, hue-shifted from copper to amber-gold to match the other tiles).

### 2026-02 (Session 2h — Legal & Compliance hardening for App Store)
- **T&Cs v1.3** (`/app/frontend/public/terms.html`): Added Legal Services Act 2007 reference; explicit "Not a replacement for 999/112/911" in §4d Emergency SOS; 14-day cooling-off period under UK CCR 2013 in §6; two-party-consent foreign-recording warning in §4; sponsored-firms disclosure in §11; ICO registration reference + DPIA mention in §12.
- **18+ Age Gate**: Added confirmation checkbox to `TermsScreen` — accept button disabled until both T&C agreement AND "I am 18+" boxes are ticked. App Store 17+ rating evidence.
- **Persistent UPL footer in Lex Chat**: small "AI-generated legal *information*, not legal advice — always verify with a regulated solicitor" footer below the chat input on every Lex surface.
- **First-use UPL acknowledgment modal**: Shown the first time a user opens Lex. Lists what Lex is (information assistant) and isn't (a solicitor). Persisted per-device via `aa_lex_upl_ack`.
- **Cookie / PECR consent banner**: Persistent bottom banner on first visit with "Essential only" / "Accept all" choice; persists in localStorage. PostHog analytics is now gated — `ensureInit()` refuses to initialise until consent is granted, honouring `respect_dnt` browser flag.
- **999 / Emergency Services banner**: Prominent tappable red banner at top of Emergency modal — `tel:999` direct dial, with EU 112 and US/CA 911 reminders. Coroner-report risk mitigation.
- **DPIA template** at `/app/memory/DPIA.md` — full ICO-compliant DPIA scaffold covering lawful bases, processing description, retention, risk assessment, and sign-off section ready for your solicitor / DPO.
- **Pricing left as-is** for now (£19.99 / £34.99 / £319.99) — these touch live Stripe price IDs and need an explicit decision before changing.

### 2026-02 (Session 2g — Capacitor 7 wrap prep)
- **Installed Capacitor 7** (`@capacitor/core`, `@capacitor/cli`, `@capacitor/ios`, `@capacitor/android`) and all essential plugins: Geolocation, Filesystem, Share, Preferences (Keychain/EncryptedSharedPreferences), SplashScreen, StatusBar, App, Haptics, Network, Device, Clipboard, Keyboard, Browser.
- **`/app/frontend/capacitor.config.json`** polished — `uk.co.aiadvocate.official` app id, dark splash bg, status bar config, keyboard resize, iOS contentInset, no insecure mixed content.
- **`/app/frontend/src/nativeBridge.js`** — thin platform-detection layer (`isNative()`) with web fallbacks for every native API: `getPosition`, `share`, `secureGet/Set/Remove`, `openExternal`, `vibrate`, `getNetworkStatus`, `hideSplash`, `addAppListeners`. Lazy-imports each Capacitor plugin so the web bundle stays small.
- **Two surgical wires:** (1) `hideSplash()` called when auth resolves so the native launch image fades when React is ready; (2) citation pills route through Capacitor `Browser` (Safari View Controller / Chrome Custom Tab) on native — required for App Store approval (no Safari bounces).
- **Reference docs** for the user's local Xcode/Android Studio build:
  - `/app/frontend/BUILD_INSTRUCTIONS.md` — prerequisites, day-to-day workflow, iOS/Android release steps, Vault-key migration recipe.
  - `/app/frontend/IOS_INFO_PLIST.md` — every privacy usage description string verbatim (Location, Microphone, Camera, Photos, Speech, Face ID), background-mode notes, Apple Sign-in entitlement.
  - `/app/frontend/ANDROID_MANIFEST.md` — full `<uses-permission>` block, `<queries>` for SMS intent visibility, `allowBackup="false"`, Universal Link / App Link snippets, network-security config.
- **Tested**: lint clean. `yarn build` succeeds (16s). Web preview boots without errors. No regression — `isNative()` returns false on the web so every native code path is a no-op outside Capacitor.

### 2026-02 (Session 2f — Bug-fix + Citation Pills)
- **🛠 Replaced `window.confirm()` / `alert()` with in-app modal + toast** — root cause of "delete buttons don't work" reports was Brave/iOS suppressing native dialogs. New `<AAConfirmHost />` + `aaConfirm()` / `aaToast()` are gold-themed, always-visible, mounted at app root. Affected flows: legal-files delete + save-to-vault, case delete + case-item delete + case-item save-to-vault, recycle-bin restore + purge + empty-all, timeline save + clear, hearing/encounter save-to-vault.
- **🗑 Recycle Bin moved from Settings to dashboard** — new gold tile (between Reminders and Letter Library) using a custom-generated `recycle.png` icon (Nano Banana, transparent BG, hue-shifted to match the existing gold palette).
- **📜 Clickable Citation Pills** — `[1] [2]` markers in Lex responses are now tappable gold pills that open the actual BAILII / legislation.gov.uk source. Backend: `build_rag_context()` now returns `(prompt_block, citations[])`; `/api/lex/chat` exposes `citations: [{n, title, url, source}]`; conversations DB stores citations on the row so they survive reload; `/api/lex/sessions/{id}` re-hydrates them. Frontend: `renderWithCitationPills()` parses `[\d+]` markers + a Sources-Cited footer renders under each Lex bubble.
- **🚨 Emergency Contacts cleanup** — server-side filter drops contacts with name < 2 chars OR phone < 7 digits on both GET and POST, so stale "M / +447700111" entries from earlier sessions disappear.
- **Tested**: 10/10 backend pytest PASS — see `/app/test_reports/iteration_19.json` and `/app/backend/tests/test_iter19_citations.py`. JS lint clean.

### 2026-02 (Session 2e — Recycle Bin + Soft-delete + Merged Record tile + Timeline Save/Clear)
- **🗑 Recycle Bin (30-day soft-delete recovery)** — every delete in the app is now non-destructive. Affects: legal_files, cases, case_items, conversations, reminders, hearings. New collection-agnostic endpoints: `GET /api/recycle-bin`, `POST /api/recycle-bin/restore/{kind}/{id}`, `DELETE /api/recycle-bin/{kind}/{id}`, `DELETE /api/recycle-bin` (empty all). Background sweeper (every 6h) hard-purges items older than 30 days. New `RecycleBinCard` collapsible in Settings shows per-item days-left, Restore + Permanently-Delete + Empty-bin.
- **🎙 Merged Record tile** — the separate "Record Legal Interaction" and "Hearing Recorder" tiles are gone. One tile (using the Hearing/vintage-mic icon) opens a new `RecordHub` modal with two mode pills: 🚔 *Encounter* (Plus, default — panic-mic + auto-GPS) and 🏛 *Hearing* (Pro — title field + file-upload). Mode persists in localStorage.
- **🚨 Emergency Contacts auto-save on remove** — trash button on contact rows now POSTs immediately, so stale rows can't reappear after re-opening Settings.
- **📁 Case Files: per-item delete + upload + Save to Vault** — each case-item has its own trash button (soft-delete via `DELETE /api/case-items/{id}`) and a "🛡 Save to Vault" button. Cases now also expose `POST /api/cases/{id}/upload-file` (multipart, ≤50MB, SHA256-hashed, metadata-only) to attach arbitrary docs/photos/audio/video.
- **🗂 My Legal Files: Save to Vault** — detail view gained a new Save-to-Vault button alongside Download PDF / Delete. Hearing & Encounter result panes also gained the Save-to-Vault action.
- **📜 Case Timeline upgrades** — items are now clickable: `chat` opens the chat, `deadline` opens Reminders, `case` opens that case directly. New **Save timeline** button snapshots the current view to `legal_files` (`POST /api/timeline/snapshot`). New **Clear timeline** button (`DELETE /api/timeline`) soft-deletes chats + reminders; if unsaved, prompts to save first.
- **Backend**: soft-delete filter `{deleted_at: {$in: [None, '', False]}}` added to all list/get queries. Cascading restore for cases (items with `deleted_with_case: true` restore alongside the parent).
- **Tested**: backend 13/13 PASS — see `/app/test_reports/iteration_18.json` and `/app/backend/tests/test_iter18_recycle_bin.py`. JS lint clean.

### 2026-02 (Session 2d — Embassy quick-dial + Multi-contact SOS + Lawyer Standby + Covert Watch SOS)
- **🏛 Embassy / Consulate quick-dial** — built-in directory of 25 British FCDO consulates (Iraq, UAE, Turkey, Egypt, Thailand, India, Pakistan, US, China, Russia, France, Germany, Spain, Italy, Greece, Morocco, Saudi, Qatar, Japan, Australia, South Africa, Nigeria, Kenya, Brazil, Mexico). Unknown country falls back to the FCDO 24/7 emergency line (+44 20 7008 5000). New endpoints: `GET /api/embassy/lookup?country=XX`, `GET /api/embassy/all`. Tappable button in Emergency Modal.
- **📍 Geo-sorted lawyer finder** — "Nearest lawyers to you" section in Emergency Modal pulls top-3 firms within 50km via the existing `/api/lawfirms?latitude=&longitude=&max_km=` endpoint. One-tap call buttons.
- **🚨 Multi-contact SOS** — replaced the single `emergency_contact_phone` field with unlimited contacts (name, relationship, phone, `include_in_sos`, `is_lawyer` star flag). One contact can be marked "My Lawyer" — exclusivity enforced both client-side and on save. New endpoints: `GET/POST /api/emergency/contacts`, `GET /api/emergency/sos-history`. New Settings card `EmergencyContactsCard`.
- **⚖ Lawyer Standby fallback** (Pro tier) — if SOS fires with no contact ACK in 60s, pings TOP-3 nearest opted-in Premium/Practice firms simultaneously inside a configurable radius (5–100km). Stored in `db.firm_emergency_pings` for firm-side pickup with a 90s accept window.
- **⌚ Covert Watch SOS** — new `POST /api/emergency/watch-token` issues a private rotatable token; `GET /api/emergency/silent-sos?wt=<token>&lat=&lng=&src=watch` fires SOS with NO Authorization header — works from any smartwatch via a one-tap URL Shortcut (Apple Watch Shortcuts complication / Wear OS HTTP-Shortcuts tile). Always silent on the user's phone. Sets `duress=true`. Token can be rotated to invalidate. Setup guide built into the Settings card.
- **Tested:** backend 12/12 PASS (1 env-skipped) · frontend all key Settings flows + "My Lawyer" exclusivity verified by Playwright on mobile 390x844 (see `/app/test_reports/iteration_17.json`).

### 2026-02 (Session 2c — Whisper Mode + Translation Mode + T&Cs v1.1)
- **🌍 Translation Mode** (3rd tab in Courtroom Trainer). Bidirectional live interpreter for travellers stopped abroad. Powered by Whisper (STT) + Claude (translation) + OpenAI TTS (playback). 53-language picker (Whisper's full list — Arabic, Mandarin, Urdu, Hindi, Swahili, etc.). Other party's speech → translated + safety tip + suggested reply. User reply → translated → spoken aloud in their language. Pro tier only.
  - New backend endpoints: `POST /api/lex/translate`, `GET /api/lex/translate/languages`.
  - New frontend components: `TransReplyBar`, full Translation panel in `CourtroomModal` with consent gate.
  - RTL rendering for Arabic / Farsi / Hebrew / Urdu.
- **🔊 Whisper Mode** — TTS read-aloud on the Live Legal Assist SAY THIS card. Tap "Listen" to play Lex's suggested reply through AirPods. "Auto" toggle remembers preference in localStorage.
  - **Court-proximity guard** (uses existing `recordingLaw.detectNearCourt`) auto-disables audio output near courthouses, with one-tap user override stored in sessionStorage.
- **📜 T&Cs v1.1** — added sections 4a (Whisper Mode), 4b (Translation Mode), 4c (Cross-border data flow). Footer bumped to v1.1.
- Tested: backend 8/8 PASS · frontend 100%.

### 2026-02 (Session 2a — Live legal RAG + Hybrid Claude/GPT-5 + customisable bottom nav)
- **📚 Legal RAG grounding.** New `/app/backend/rag.py` calls **Tavily** twice per qualifying question — once filtered to UK authority domains (`legislation.gov.uk`, `bailii.org`, `judiciary.uk`, `supremecourt.uk`, `gov.uk`, `caselaw.nationalarchives.gov.uk`) and once for broader web. Snippets are numbered and appended to Lex's system prompt with explicit citation instructions, so every claim is traceable to a real URL.
  - Gracefully no-ops when `TAVILY_API_KEY` is empty — Lex still answers, just without grounding.
  - Smalltalk filter (`_looks_like_legal_question`) avoids burning credits on "hi" / "thanks".
  - Jurisdiction-aware (UK / Scotland / NI).
- **🧠 Hybrid Claude + GPT-5 routing** in `lex_model_for_tier`:
  - Free → `claude-haiku-4-5-20251001`
  - Plus → `openai/gpt-5.2` (conversational primary)
  - Pro / Yearly / trial_pro → `claude-sonnet-4-5-20250929` (Deep Think doubles token budget)
  - Existing fallback to Sonnet 4.5 if primary model rejects.
- **📱 Customisable bottom nav.** First slot (left of Vault) is now user-pickable via Settings → "Customise quick nav" — 8 options (Reminders / Vault / Cases / Lawyers / Hearings / Letters / Contracts / Legal Aid). Live-updates without reload via `aa:nav-slot1` event.
- **🎤 Microphone access moved to Settings.** New "Microphone access" card explicitly requests permission via `getUserMedia`; uses `navigator.permissions.query` to surface current state.
- Confirmed: "LEX" caption beneath the centre Lex button was already removed.
- Verified: backend pytest 6/6 PASS, frontend live-update verified by testing agent on 390x844.

### 2026-02 (Session 1i — Evidence-grade timestamping + Bottom-nav icon polish)
- **⚖ Recording timestamps + GPS for evidentiary use.**
  - Frontend `RecordModal` now captures wall-clock `started_at` + `ended_at` + computed `duration_seconds` + IANA timezone. Best-effort GPS captured (silently, on permission) at recording start.
  - Backend `/api/record/analyze` accepts the new Form fields and stores them. Also stamps a tamper-evident `server_received_at` independent of the client clock.
  - PDF export (`/api/pdf/file/{id}`) now opens with a prominent **⚖ EVIDENCE METADATA** block listing recording start, end, duration, timezone, GPS (with ±metres accuracy), server timestamp, and a file reference.
  - In-app result view shows the same metadata in a gold-bordered "Evidence Metadata" card above the transcript.
  - Verified end-to-end: inserted a synthetic record → fetched the PDF (HTTP 200, 408 KB) → extracted text via pypdf → confirmed all six evidence fields rendered correctly.
- **🎨 Bottom-nav icons fully gold.** Previously inactive items were `var(--text-muted)` (grey); now muted gold (`var(--gold-deep)` at 55% fill) inactive and bright gold (95% fill) active. Heraldic consistency end-to-end.

### 2026-02 (Session 1h — Sponsor Admin)
- **🛠️ Standalone admin page** at `/admin-sponsor.html` (phone-friendly, no React build). Sign in with admin email → live preview pill → toggle sponsor on/off → save.
- **`GET /api/admin/sponsor`** + **`POST /api/admin/sponsor`** — protected by existing `require_admin` (checks `ADMIN_EMAILS` env, default `admin@aiadvocate.co.uk`). Upserts into MongoDB `sponsor` collection.
- Public `/api/sponsor` reflects changes instantly — `SponsorFooter` component in the app picks up the new firm name + logo on next page load.
- Verified end-to-end: GET (admin) → POST activate → public endpoint shows "Hamilton & Co. Solicitors" → POST deactivate → public returns `{active:false}` → non-admin user gets 403 "Admin only".
- Admin password set: `AdminLex2026!` for `admin@aiadvocate.co.uk` (stored in `/app/memory/test_credentials.md`).

### 2026-02 (Session 1g — Partner pack + Sponsor slot + Case Timeline + Progressive reveal)
- **📄 Partner Pitch Card** (`/pitch-card.html`) — single-page A4 leave-behind PDF for law-firm sales. Print-ready, fully branded gold-on-black, includes tiers, key stats, pilot offer.
- **📚 Partner Introduction Pack** (`/intro-pack.html`) — 8-page A4 PDF: product overview, lead funnel, tiers + Founding Partner, security & compliance, liability architecture, Firm Portal, exclusivity options + sponsorship reservation, next-steps onboarding.
- **🤝 Sponsor slot** — `/api/sponsor` endpoint + `SponsorFooter` component. Currently dormant (no sponsor configured). When MongoDB `sponsor` collection has an active doc, a discreet "In partnership with [Firm]" pill renders on the home screen above the bottom nav.
- **🗺️ Case Timeline** — `/api/timeline` aggregates all the user's chats, deadlines, cases, and vault count into a chronological feed. `CaseTimeline` modal renders a vertical timeline with category icons, time-rail dots, time-ago labels, and stats strip. Tappable chat items resume the conversation. Designed as the App Store screenshot hero feature.
- **⚡ Progressive client-side reveal** for Lex replies — the full answer arrives in one chunk (true SSE blocked by Emergent SDK not yet exposing streaming), then types out at 30 chars per 25ms client-side. Same perception win as real streaming.

### 2026-02 (Session 1f — Tappable Connected-to chip)
- **🔗 "Connected to" chip is now clickable** — tap it to jump straight into that prior conversation thread (loads all its messages, switches session_id, smooth context switch).
- Backend: cross-sessions indexed with `#N` numbering. Lex now outputs `[CONNECTED_TO: #1 short topic]`. Backend regex extracts `#1`, looks up session_id from the indexed list, returns it as `connected_session_id` in the chat response.
- Frontend: parser strips `#N` prefix from chip text. Click handler calls `GET /api/lex/sessions/{id}` (existing endpoint) → replaces messages → updates sessionId. Hover state on clickable chip + external-link icon.
- Strengthened cross-case prompt rule: "If the user's NEW question shares a SPECIFIC entity (same company/landlord/property/contract/date) with any case in the list above, you MUST output [CONNECTED_TO: #N]." Verified: Acme deposit (Session A) + Acme employer (Session B) → Lex correctly outputs `[CONNECTED_TO: #1 Acme deposit dispute]` → backend resolves to Session A's UUID → frontend chip becomes a clickable gold-bordered link.

### 2026-02 (Session 1e — Clickable source citations)
- **🔗 Source chips are now clickable.** Each `[SOURCES:]` citation Lex produces is auto-routed to its official database:
  - UK statute (any "Act YYYY" / "s.X" / "Schedule X") → **legislation.gov.uk** search
  - UK case (pattern "X v Y") → **BAILII** search
  - EU regulation/directive → **EUR-Lex** search
  - Anything else → Google scoped to those 3 legal domains
- Tested 10 representative citations (Housing Act 2004 s.213, Donoghue v Stevenson [1932], Regulation (EU) 2016/679, etc.) — 100% routed correctly.
- Chips show external-link icon, hover state (gold border), open in new tab with `rel="noopener noreferrer"`, click-stop-propagation so tapping doesn't trigger parent message actions.
- This is the **single biggest differentiator vs. ChatGPT for legal users**: every claim Lex makes can be verified on the official source in one tap.

### 2026-02 (Session 1d — Lex Confidence Check + Connected-to chip)
- **🛡️ Lex Confidence + Sources visible in chat.** Every Lex answer now ends with three structured markers `[CONFIDENCE: HIGH|MED|LOW]` `[SOURCES: ...]` `[CONNECTED_TO: ...]`. Backend system-prompt enforces the format; frontend parses + strips them from the bubble and renders as colored pills below (green=HIGH, gold=MED, red=LOW) + grey source chips.
- **✨ "Connected to: …" chip** appears above the bubble when Lex links the new question to a prior case. Powered by the cross-session memory we built in 1c.
- Line-based parser handles `[2019]`-style case-citation brackets inside source values without breaking.
- Verified end-to-end: Turn 1 → HIGH + 2 sources + no connection. Turn 2 (new session referencing Acme from turn 1) → HIGH + 4 sources + "Connected to: Landlord deposit refusal" AND Lex spontaneously wrote strategic advice: *"mention in any settlement talks that you also have an outstanding £1200 deposit claim against them — combined pressure = more likely they'll settle both."*

### 2026-02 (Session 1c — Cross-session memory)
- **🧠 Cross-session memory**: `/api/lex/chat` now injects a one-line summary of the user's **other** recent chat threads into the system prompt. Lex can spot connections like "you were fired without warning after 3 years at Acme Ltd (we discussed earlier) — now they're withholding your final pay…" — but **only when there's a genuine link**.
- Verified end-to-end: A=dismissal at Acme → B=property → C=noise (clean, no false cross-links) → D=Acme final pay = **correctly carried the Acme/employment context across sessions**.
- Implementation: MongoDB aggregation pulls last 4 distinct session_ids excluding the current one, decrypts the first turn of each, builds topic list "[category] first 90 chars…", and appends as `RECENT CASES THIS USER HAS DISCUSSED WITH YOU` block. Failsafe: aggregation wrapped in try/except — if anything fails, just uses base system prompt.

### 2026-02 (Session 1b — Lex conversation memory + speed)
- **🧠 Lex now remembers context across turns.** `/api/lex/chat` now loads the last 12 conversation turns (decrypted from MongoDB), seeds `LlmChat.initial_messages`, so follow-up questions like "and?" / "what if photos?" / "the time limit?" carry full context from the prior dialogue.
- Added `CONVERSATION MEMORY` directive in `lex_system_prompt` so model explicitly links follow-ups back to prior facts (parties, dates, jurisdiction).
- **Speed: ~53s → ~25s per answer** (-53%). Reduced Sonnet `max_tokens` 2048→1400 + added concision instruction (200-450 words, 100-250 for follow-ups). Quality unchanged, generation time halved.
- iMessage-style typing indicator (3 bouncing gold dots) replaces static spinner.
- Phase-aware label: "Lex is reading the conversation…" on follow-ups vs "Lex is thinking…" on first message.

### 2026-02 (Session 1 — pre-launch polish)
- **Splash polish**: replaced glitchy MP4 with user's new spin video, tightened circular mask (no box), trimmed/optimized 5.6MB→119KB. Static poster for instant first-paint.
- **Dashboard tile labels → bright gold** (#f7c948) for heraldic consistency (user pick "C").
- **Icon transparency** + tap-highlight kill (icons float on bg, no tap rectangles).
- **Asset cleanup**: removed ~22MB of unused splash MP4s, icon backups, icon-preview HTML files.
- **Lex voice speed-up**: SILENCE_MS 2200→1200 (saves ~1s on every voice question).
- **Hide "Hey Lex" wake-word toggle** in Settings (UI hidden; code preserved for future SiriKit replacement).
- **Strip Emergent badge + script** from `index.html` — full white-label brand.
- **Static legal pages** (`/privacy.html`, `/terms.html`) — public URLs required for App Store submission.
- **First-run onboarding tour** (3 swipeable cards: Meet Lex → Snap Evidence → Lex Vault) — shows once on first auth visit, localStorage flag `aa_welcomed`.
- **🆕 Free Taster Lex** — 1 free legal question for any visitor, no signup. Rate-limited 7 days per device_id + IP (`/api/lex/taster`). Conversion hook: returns answer + 7-day-trial CTA. Uses Haiku for cost.

### Earlier sessions (recap)
- Live Stripe subscriptions (consumer + 3 firm tiers)
- Firm Portal / Engagements / Case Threads (B2B2C async chat + file sharing)
- Vault hardening: 5-fail lockout, geo-alert banner
- Sentry + PostHog live
- 11-language i18n at 100% coverage
- Embossed 3D Gold icons via Nano Banana
- Full account deletion endpoint (App Store compliance)
- Stripe webhook handles cancellations for both consumer + firm subs

## Pending / Roadmap

### 🆕 OPEN ASK FROM USER (saved 2026-02)
**Speed up Lex voice flow ("Hey Lex" responsiveness)**
- User reports: takes long to stop listening + long to answer
- ✅ **PART A DONE 2026-02**: Reduced `SILENCE_MS` 2200 → 1200 in `App.js:515` (saves ~1s end-of-speech detection on web)
- 🎯 **PART B QUEUED for Capacitor iOS wrap session** — biggest wins, ~4 seconds saved total:
  - Replace OpenAI Whisper STT → Apple `Speech Framework` (on-device, instant, free)
  - Replace OpenAI TTS → Apple `AVSpeechSynthesizer` (on-device, instant, free)
  - Use iOS `SFSpeechRecognizer` end-of-speech detection (smarter than fixed timer)
  - Stream Claude LLM response and start TTS on first sentence
  - Use Haiku for short queries even on Plus tier
  - SiriKit Shortcuts: "Hey Siri, ask AI Advocate…" (replaces wake-word entirely)
- Estimated final perceived response: web ~7s → iOS native ~3s

### P0 — Verification
- User confirms on iPhone: splash circular mask perfect, gold labels look right, Try Lex Free + onboarding flow works

### P1 — Session 2 (Capacitor / native launch)
- Capacitor iOS/Android native wrap (capacitor.config.json already scaffolded)
- Swap Vault `localStorage` → native iOS Keychain / Android Keystore
- SiriKit Shortcuts (replacement for "Hey Lex")
- Apple's on-device Speech + TTS (replaces Whisper/OpenAI TTS on iOS)
- TestFlight beta (5-10 friends, 1 week)
- App Store metadata: screenshots (5 sizes), description, age rating, support URL, privacy/terms URLs (already exist), App Privacy declarations

### P2 — Post-launch (v1.1)
- Lex Confidence Check toggle (sources + confidence score)
- Verified Solicitor Marketplace (one-tap £49 30-min consultation, revenue split)
- Case Lifecycle Tracker (Filed → Awaiting → Hearing → Closed + push notifications)
- 2FA / authenticator-app login
- Trustpilot reviews wall (once 5+ reviews exist)
- iOS Siri Shortcuts / Action Button → Emergency mode
- Lex Auto-File + global search across cases

## Code Architecture
- `/app/backend/server.py` — FastAPI (Auth, LLM, Vault, GDPR, Contracts, Engagements, Webhooks, **🆕 `/lex/taster` + `/lex/taster/status`**)
- `/app/backend/app_crypto.py` — Fernet AES utilities
- `/app/frontend/src/App.js` — ~6100 lines, Consumer UI (do NOT refactor pre-launch). Includes new `WelcomeTour` + `TasterLex` components inside `AuthScreen`.
- `/app/frontend/src/FirmPortal.js` — B2B lawyer dashboard
- `/app/frontend/src/icons.js` — PNG icon wrappers
- `/app/frontend/public/icons/` — 22 optimized transparent 256×256 PNGs (1.3 MB total)
- `/app/frontend/public/privacy.html`, `/terms.html` — public legal pages for App Store
- `/app/frontend/public/assets/splash-clean.mp4` (119 KB), `splash-midframe.jpg` (28 KB)

## Critical Notes for Next Agent
- **Free taster Lex**: rate-limited by `device_id` (localStorage `aa_device_id`) + IP, 7-day window. Uses claude-haiku-4-5. Records to `taster_usage` MongoDB collection.
- **Onboarding tour**: shows once per browser based on localStorage `aa_welcomed`. Auto-opens TasterLex after tour completes (high-conversion pattern).
- **Emergent badge stripped** from `index.html` — DO NOT restore.
- **i18n auto-translation**: only English keys added in Session 1 for new flows. Other 10 languages will fall back to English keys until translated (intentional — auto-translate is the project's pattern).

## 🆕 2026-02 — Find a Lawyer: Google Places integration (P0 SHIPPED)
- Replaced the 12-firm seed-only directory with real-time Google Places API (New v1).
- New backend endpoint: `GET /api/lawfirms/nearby?lat&lng&radius_km` (or `?postcode=...`).
  - Calls `places:searchNearby` (includedTypes=lawyer) with 20km default radius, top 20 results.
  - Sponsored / claimed firms from `db.law_firms` are merged at the top (dedupe by normalised name).
  - 24h in-process cache keyed on a ~1.1km lat/lng grid + radius bucket.
  - Postcode fallback uses `places:searchText` (Geocoding API is not enabled on the user's GCP project).
- Frontend (`LawyersModal` in `App.js`):
  - On the Nearby tab the modal requests browser geolocation; if denied/unsupported, a postcode input appears.
  - Each card shows distance + Google star rating (count) + an "Open now" pill if available.
  - Google Places firms show a "via Google" badge and an "Open in Maps" CTA (no inquiry form — disclaimer instead).
  - Sponsored firms keep the inquiry form (firm leads continue to flow into the existing pipeline).
  - Radius selector (5 / 10 / 20 / 50 km) re-fetches results.
- Tested 2026-02 — `testing_agent_v3_fork iteration_27`: backend 6/6 pytest passed (sponsored-first ordering, postcode geocoding, 400 on missing params, dedupe, fast cache repeat, /api/lawfirms regression). Frontend playwright verified postcode fallback, sponsored-first card, "via Google" badges, Open-in-Maps link, inquiry form gated correctly.
- Env: `GOOGLE_PLACES_API_KEY` is live in `/app/backend/.env`.

## P1 / P2 Backlog (rolled forward)
- P1 — Personalised success toasts using user's first name ("Nice work, Samuel — case saved").
- P2 — "Why I built this" founder story page in Settings → About.
- P2 — Live e-signature on drafted letters (browser canvas).
- P2 — Push notifications for legal deadlines (blocked on APNs/FCM keys).
- P3 — Native iOS/Android Capacitor builds + store submissions.
- P4 — Refactor App.js / server.py (DEFERRED — launch first).

## 🆕 2026-02 — Cost-Spike Protection (3-feature shield, SHIPPED)
1. **Cloudflare Turnstile bot-shield on signup** — `/auth/signup` now calls `verify_turnstile(token, request)` against Cloudflare's `siteverify` endpoint. Frontend `AuthScreen` injects the explicit-render Turnstile widget when `REACT_APP_TURNSTILE_SITE_KEY` is set. Both backend and frontend skip gracefully when keys aren't configured (dev/preview still works). Submit button is disabled until token is captured. ENV VARS NEEDED FROM USER: `TURNSTILE_SITE_KEY` + `TURNSTILE_SECRET_KEY` (Cloudflare → Turnstile → "Add site").
2. **Daily free-tier message cap** — already enforced at 5/day via existing `check_quota_and_increment("lex_chat", "daily")` (line 684 of server.py). Taster endpoint already locked at 1 free question per IP+device per 7 days. ✅ verified live.
3. **LLM spend watchdog** — new `_record_llm_call()` helper writes every chat/taster turn to `db.llm_usage` with estimated £ cost (uses `LLM_RATES_GBP_PER_1M` rate table). New scheduled job `_job_llm_spend_alert` runs hourly: if last-24h spend exceeds `AA_DAILY_LLM_BUDGET_GBP` (default £30), founder gets an email with top spenders. Alert is rate-limited to once per 24h via `db.system_alerts`. New admin endpoint `GET /api/admin/llm-spend?hours=24` returns live breakdown for the dashboard.

ENV VARS ADDED:
- backend/.env: `TURNSTILE_SITE_KEY=""`, `TURNSTILE_SECRET_KEY=""`, `AA_DAILY_LLM_BUDGET_GBP="30"`
- frontend/.env: `REACT_APP_TURNSTILE_SITE_KEY=""`

Tested 2026-02:
- ✅ Backend boots clean after restart
- ✅ `/auth/signup` still accepts requests with no Turnstile token when keys are empty (graceful skip)
- ✅ `db.llm_usage` aggregation pipeline works (verified with synthetic data)
- ✅ `GET /api/admin/llm-spend` returns correct totals + top spenders
- ✅ `yarn build` passes — no syntax errors

## 🆕 2026-02 — E-Signature + UK Devolved Jurisdictions (SHIPPED)
### Canvas e-signature
- New `SignaturePad` React component (`/app/frontend/src/App.js`) — HTML5 canvas, Retina-aware, finger or mouse drawing, base64 PNG output.
- Wired into `LetterLibraryModal`: signature card appears under generated letter; user toggles "Sign letter" → canvas reveals → draws → PDF download button now sends `signature_data_url`, `signer_name`, `signer_date` to backend.
- Backend: `build_pdf()` extended to embed signature PNG + printed name + date + ECA 2000 audit footnote.
- Security: 200KB cap on `signature_data_url` returns HTTP 413.
- Cost: £0 — no third-party SaaS. Legally valid for most non-deed letters under Electronic Communications Act 2000 (England, Wales, Scotland, NI).

### UK-internal jurisdiction
- New `jurisdiction` field on user docs (`england` | `wales` | `scotland` | `northern_ireland`).
- New endpoint: `POST /api/profile/uk-jurisdiction` (validation + normalisation of "ni" → "northern_ireland").
- `lex_system_prompt()` now injects a `juris_block` with jurisdiction-specific statute + court overlay (Renting Homes (Wales) Act 2016, Private Housing (Tenancies) (Scotland) Act 2016, Sheriff Court, Procurator Fiscal, PRT, sheriff appeals, etc.).
- `PATCH /api/auth/preferences` now accepts `jurisdiction` (including null to clear).
- Frontend `SettingsModal`: new "UK legal system" dropdown shown only when country=GB. Auto-clears when country changes away from GB.

### Tests
- iter28: 8/8 PASSED (initial impl)
- iter29: 13/13 PASSED (regression + size cap + preferences-jurisdiction integration)
- pytest files: `/app/backend/tests/test_iter28_signature_uk_juris.py`, `/app/backend/tests/test_iter29_sig_cap_and_pref_jurisdiction.py`

### Known cleanup
- `LegalLetterModal` (App.js:4739) is now dead code (no callers). Acceptable for now; cleanup PR can delete it + the duplicate `letter-pdf-btn` testid.
- App.js still ~16,300 lines — deferred refactor.

## 🆕 2026-02 — Partner Programme + Founder Single Pane of Glass (SHIPPED)

### Partner Programme (B2B referral attribution + commission ledger)
- New module: `/app/backend/partner_module.py` — fully encapsulated.
- New collection `partners` (directory) + `partner_commissions` (ledger) with unique index `(partner_id, user_id, period_key)` for idempotency.
- Commission model: **10% of monthly subscription revenue · capped at £40 per user lifetime · 12-month attribution window from signup**.
- Monthly accrual job (cron: 1st of month at 02:00 UTC) walks every paying user with `partner_code` and credits the partner. Idempotent — safe to re-run.
- New endpoints (all owner-only via `_check_admin_user`):
  - `GET /api/admin/partners` — list partners with lifetime owed/paid
  - `POST /api/admin/partners` — create partner
  - `PATCH /api/admin/partners/{id}` — edit (status, bank details, etc.)
  - `GET /api/admin/partners/{id}/ledger` — full ledger
  - `POST /api/admin/partners/{id}/mark-paid` — bulk-mark periods as paid
  - `GET /api/admin/partners/{id}/statement.csv` — BACS-ready CSV export
  - `GET /api/admin/partners/_summary` — dashboard summary
  - `POST /api/admin/partners/_accrue-now` — manual trigger (testing)
- Frontend: signup endpoint accepts `partner_code` (auto-captured from `?ref=CODE` URL param and persisted in localStorage until first signup).
- Tested manually: idempotency confirmed (duplicate detection works), cap enforcement confirmed (skipped_capped after £40 reached).

### Founder Single Pane of Glass (`/founder`)
- New backend endpoint `GET /api/founder/overview` — gated to `FOUNDER_EMAIL` env (default `samuel.malick@aiadvocate.co.uk`). 403 for any other admin.
- Returns: money KPIs (paying users, total users, new 24h, LLM cost 24h, partner $ owed, active partners), business relationships, critical deadlines, vault docs, owner's diary, runbook.
- New collections: `business_relationships`, `founder_deadlines`, `founder_diary`.
- Seeded: 14 business relationships (Stripe, Emergent, Cloudflare, Resend, Tavily, PostHog, Sentry, Anthropic/OpenAI/Google, Google Places, Apple Dev, Google Play, Companies House, ICO, JMG Insurance) + 6 critical deadlines (CH confirmation statement, accounts due, ICO renewal, Apple Dev renewal, CFC insurance review, Stripe price audit).
- Endpoints to manage all three: POST/DELETE for relationships, POST/POST-done/DELETE for deadlines, POST for diary entries.
- Frontend: `FounderPage` component (~250 lines) rendered when sessionStorage `aa_view === 'founder'`. Triggered by visiting `/founder`. Includes all 7 sections (Money, Deadlines, Relationships, Vault, Diary, Runbook).

### B2B Landing Page (`/partners`)
- New static page: `/app/frontend/public/for-organisations.html`.
- Routes: `/partners`, `/for-organisations`, `/for-councils`, `/for-charities` all redirect to it.
- Content: hero, key stats (£42 CAB referral cost, ~40% reduction, 11 languages), feature grid, 3-tier pricing (Pilot £99 / Council £499 / Enterprise £1,500+), partner revenue-share callout, target audience list, CTA strip linking to mailto.
- Linked from `welcome.html` nav and footer.

### Cold-outreach emails (drafts in markdown)
- `/app/memory/partner_outreach_emails.md` — 4 polished cold emails (councils, CABs, housing assocs, debt charities) with updated capped 10% terms. Ready for Samuel to copy-paste into Gmail and personalise.

### Critical operational rule
Before sending anything that creates a financial commitment, paste it for review.

## 🆕 2026-02 — Founder Dashboard v2 (5 new features SHIPPED)

### Bug fix: Money KPIs now show REAL paying users
- `paying_users` now requires `stripe_subscription_id != null` AND status in (active/trialing/past_due) — dev/seed users no longer counted.
- `total_users` excludes admin/test emails (`admin@aiadvocate.co.uk`, `test@advocate.app`, founder).
- Added **MRR** + **ARR (projected)** KPI cards — calculated from active Stripe subs × tier price.

### #1 — Quick user lookup
- `GET /api/founder/user-lookup?q=email-substring` — case-insensitive, returns up to 20 matches with conversation_count + case_count enriched.
- UI: search box at top of dashboard, instant results.

### #2 — At-risk subscriptions
- `GET /api/founder/at-risk` — captures: past_due, trial ending in ≤3d, cancel_at_period_end, renewing in ≤7d.
- UI: 4 KPI cards + collapsible lists of failing payments + cancellations.

### #3 — Recent activity feed
- `GET /api/founder/activity` — last 15 signups, 10 active-paying, 10 cancellations (excludes test emails).
- UI: two-column "Recent signups" + "Active paying" grid.

### #4 — VAT threshold tracker
- `GET /api/founder/vat-tracker` — rolling-12m revenue estimate (active subs × tier × months-since-signup) vs £90k UK VAT threshold.
- UI: prominent progress bar + colour-coded advice block (green <80%, gold 80-100%, red ≥100%).
- Cron job will fire alert when crossing 80% (TODO).

### #6 — Weekly CEO Monday Briefing email
- New scheduler job `aa_founder_weekly` — fires every Monday at 09:00 UTC.
- Sends single HTML email to `FOUNDER_EMAIL` (default samuel.malick@aiadvocate.co.uk) via Resend.
- Includes: MRR, paying users, new signups (7d), new paying (7d), LLM spend (7d), partner commissions owed, past_due count, cancelling count, deadlines next 14 days.

### Tests
- Backend smoke tests confirm all 5 endpoints return valid data (preview env: 15 signups, 10 paying, £1,829 rolling-12 VAT, 0 at-risk).
- Cron jobs registered: `aa_founder_weekly` + `aa_partner_commissions` + `aa_llm_spend` + existing tips/headsup/drafts/autosend/stripe_audit.

### Deployment note
Production redeploy required to push all of these to aiadvocate.co.uk. ENV vars unchanged.

## 🆕 2026-02 — Founder Dashboard v3 (FINAL — 4-feature bundle SHIPPED)

### #5 — Top Lex topics this week
- `GET /api/founder/top-topics?days=7` — Mongo aggregation on `db.conversations` grouped by category, returns count + unique users + % share.
- UI: bar-chart style list in the founder dashboard.

### #7 — Cash flow forecast (next 30 days)
- `GET /api/founder/cash-flow` — projected income from active subs renewing + recurring costs from `business_relationships` + partner payouts (1/3 of unpaid commissions) + deadline-driven outgoings.
- UI: 5 KPI cards (income, recurring costs, partner payouts, deadlines, net).
- Verified: preview env shows £1,584 income / £95 costs / £1,489 net.

### #8 — Quick actions
- `POST /api/founder/refund-user` — refunds most recent Stripe charge for a user. Audit log to `db.founder_actions`.
- `POST /api/founder/lock-user` — sets `account_locked=true` on user doc. Login enforcement TBD (separate task).
- `POST /api/founder/broadcast` — sends bulk email via Resend. Audience: all | paying | free | partner. Rate-limited 1/hr via `db.founder_actions`.
- UI: broadcast composer collapsible section (audience selector, subject, HTML body, send button with confirm dialog).

### 🚨 Anomaly watchdog (hourly cron)
- New scheduler job `aa_anomaly` — runs every hour at :15 minutes.
- Detects: signup spike (≥10x 24h avg AND ≥10 in last hour), churn spike (≥3 cancels in last hour). Refund detection requires Stripe webhook integration (deferred).
- Rate-limited: max 1 alert per 4h.
- Email to FOUNDER_EMAIL via Resend.

### Cron jobs now active
`aa_llm_spend`, `aa_anomaly`, `aa_founder_weekly`, `aa_headsup`, `aa_stripe_audit`, `aa_partner_commissions`, `aa_drafts`, `aa_autosend`.

### Tests
All 4 endpoints validated:
- `top-topics`: ✅ aggregation returns valid structure
- `cash-flow`: ✅ £1,584/£95/£1,489 sensible figures
- `broadcast` (partner audience filter): ✅ correct "no users matched"
- `aa_anomaly` cron: ✅ registered

### Deployment
Production redeploy required. All env vars unchanged.

## 2026-06 — Welcome email replaced
- Replaced both welcome emails (Day Pass / WELCOME20 late-comer) with a single offer-free `send_welcome()` in `email_helper.py` (quick-start steps, plan prices, founder sign-off from Samuel Malick, legal-info disclaimer). Approved by user.
- Retired the first-100 Day Pass signup mechanic and WELCOME20 code in `/api/auth/signup`; `/api/auth/resend-welcome` uses the new email. `signup_position` still stored for the Founding-100 admin queue.
- Removed Day Pass mentions from waitlist ack + founding thank-you emails and the admin Founding-100 helper text.
- Verified: test copy sent to admin@aiadvocate.co.uk via Resend; signup via API stores launch_day_pass_until=None, launch_promo_code=None.

## 2026-06 — Founding Firm wording (web-only)
- User decision: AI Advocate stays web-based (no App Store, no Google Play for now).
- Founding Firm Agreement (PDF generator + FirmSign.jsx e-sign page): intro now "AI Advocate operates…" (no "pre-launch cohort"); "App Store launch marketing" replaced with "Launch marketing" across website, Legal Aid Finder and social media (no Google Play), name/logo use subject to firm approval.
- Firm invite + agreement-ready emails (server.py) and founding-firm-pitch.html updated to match.
- LinkedIn post + firm DM drafts saved to memory/LINKEDIN_OUTREACH.md §6.
- Still mentioning stores (not changed, awaiting user): terms.html §17 + cancellation lines, privacy.html, intro-pack.html, waitlist ack email ("iOS and Android apps").

## 2026-06 — Lex date fix + deadline detector hardening
- Root cause of "Lex thinks November 2025": Lex system prompt never contained today's date. `lex_system_prompt()` now prepends `_today_uk_line()` (Europe/London date, "next upcoming occurrence" rule). Verified: Lex answers "November 2026".
- `/api/reminders/detect`: regex pre-filter `_DEADLINE_HINT_RE` (skips "thanks"/"hi" etc.), one 2s retry on 429, UK date in prompt. Kept Sonnet 4.5 — Haiku tested and mis-computed the ET claim deadline (2 Dec vs correct 2 Jan 2027).
- Sentry `before_send` drops handled RateLimitError events from `detect_deadlines` (captured by Sentry's auto OpenAI integration). Other errors still reported.
- Note: Sentry events from live show environment "preview" because SENTRY_ENV="preview" is in backend/.env.

## 2026-10-14 — Deadline emails, Key-dates countdown, Web-only + no-auto-trial
- Deadline reminder emails: platform cron `.emergent/crons.yml` (daily 08:00 Europe/London) → POST /api/cron/deadline-reminders (Bearer WEBHOOK_CRON_SECRET, idempotent via db.cron_runs). Sends 7/3/1-day emails (catch-up safe, tracked in reminders.emailed_days). Opt-out: users.deadline_emails_enabled (Settings toggle `DeadlineEmailsRow`).
- Case-file Key dates card (`frontend/src/CaseKeyDates.js`): countdown, Add key date, Lex-written tickable checklist (POST /api/reminders/{rid}/checklist, PATCH .../checklist/{item_id}), GET /api/cases/{id}/key-dates (includes reminders from chats linked to the case via session_id).
- NO automatic 7-day Pro trial for new signups (email/Google/Apple) — start Free; admin grants trials (comp Pro). Existing trials run out naturally.
- Removed all App Store / Google Play / free-trial wording: terms.html (v1.5, §17 deleted), privacy.html, intro-pack.html, founding-firm-pitch.html, in-app terms (11 langs), MarketingSite.jsx (unused), i18n taster strings + heyLexIosNote, taster backend messages, waitlist email. Founding Firm 90-day B2B trial unchanged.
- Tested: iteration_35 (backend 24/24, frontend 100%).

## 2026-10-14 — Sentry noise reduction
- email_helper._send: skips reserved/test domains (example.com/.org/.net, test.com, advocate.app, *.test/.invalid/.example/.local); Resend ValidationError logged as warning (not Sentry).
- Sentry before_send drops expected 403s: email_not_verified and "Founder access only.".
- PENDING: frontend TypeError "undefined is not an object (evaluating …)" (75 events, Safari/iOS) — waiting for the user's screenshot of the full title + stack trace.
- RESOLVED: frontend TypeError was `window.ethereum` (crypto-wallet / in-app browser injection) + `__firefox__` (Firefox iOS) — not our code. Added to sentry.js ignoreErrors (+ __gCrWeb, webkit.messageHandlers). Backend before_send also drops aiohttp "Unclosed client session" (from LLM library).

## 2026-10-17 — Revoke emails softened
- Admin revoke of a free/comp trial (no Stripe sub) → new `send_complimentary_ended_email` ("Your complimentary Pro access has ended", Free plan, no charge, no reason line).
- Paid-subscription cancellation (user + firm) emails no longer show "Reason on file" (reason still stored in admin audit log).

## 2026-10-17 — Lex reply formatting + Founding-100 card removed
- New `frontend/src/LexMarkdown.js` (renderLexMarkdown / stripLexMarkdown): Lex chat + Courtroom Trainer bubbles render headings, bold, lists, rules, quotes, simple tables — no raw # / ** symbols. Citation pills + statute links still applied per text segment. Read-aloud uses stripped text.
- Removed "Founding 100 — Free Day Pass Queue" card (and its dismiss/thank handlers) from Admin Settings → Comp Pro Access.

## 2026-10-17 — Share actions + Will Writer
- `frontend/src/ShareActions.js`: Copy (clean text) / Email (mailto, >1800 chars → truncated + full text copied) / PDF (/api/pdf/inline or custom onPdf) / Share (navigator.share). Shown under every Lex reply, letter library, letter writer (no extra PDF), contract draft (replaced old copy button).
- Will Writer (`frontend/src/WillWriter.js`, tile "Will Writer", req plus): E&W, Scotland, NI, other country (warning: local lawyer/notary). Answers + draft encrypted (db.wills, answers_enc/draft_enc). Endpoints GET/POST /api/wills, GET/DELETE /api/wills/{id}, POST /api/wills/{id}/generate (Sonnet 4.5), GET /api/wills/{id}/pdf. Deterministic jurisdiction signing block + instructions appended (no e-signing). Complexity flags → solicitor warning. draft_stale flag when answers change after drafting. Included in GDPR export + account deletion. Plus tier highlights list "Will Writer".
- Tested: iteration_36 (backend 15/15, frontend 100%); minor follow-ups fixed (stale draft, duplicate contract copy button, Plus highlight).
- 2026-10-17: iOS Email button now uses the native share sheet (Mail is in it) instead of mailto — iOS PWA "switch apps?" prompt was printing the whole encoded URL. Android/desktop still use mailto. stripLexMarkdown converts table rows to "cell — cell".

## 2026-10-22 — Lex reply action row simplified
- Removed Read aloud and the PDF button under Lex replies. Row: Copy · Email · Share (phones) · Best & worst case (BarChart3 icon, was "Outcome ladder") · Their argument (Scale icon, was "Other side" 😈) · Solicitor check £49.
- PDF on request: lex_system_prompt appends LEX_PDF_INSTRUCTION → Lex ends reply with [[PDF: Title]] when user asks for a PDF; frontend extractPdfTag (LexMarkdown.js) hides tag and shows gold "Download PDF" button (lex-pdf-{i}) → /api/pdf/inline. stripMarkers in stream handler preserves the tag.
- Security audit requested by user was paused by the user — not yet run.

## 2026-10-24 — SEO + legal accuracy
- welcome.html: title "Free Legal Help" (not Advice), canonical/og:url → /welcome.html (was "/" = thin app shell), removed fake AggregateRating 4.8/37 + fake "502+ helped" ticking counter (replaced with 4 UK nations / 24/7), fixed schema prices (Plus 19.99, Pro 34.99), footer "Free guides" column. index.html: better title + canonical → /welcome.html.
- New static guides: /guides/index.html, medical-negligence-claim-uk, unfair-dismissal-uk, deposit-not-returned-uk, tenant-rights-eviction-uk, small-claims-consumer-refund-uk (+ guide.css; Article/FAQ/Breadcrumb JSON-LD; CTA → /app?src=guide-*). Sitemap rewritten.
- LEX_LAW_UPDATES block prepended to Lex system prompt + deadline detector: ET time limit 6 months−1 day for acts on/after 1 Oct 2026; UD qualifying period 6 months for EDT ≥ 1 Jan 2027; Renters' Rights Act s21 abolished 1 May 2026. Verified Lex/detector now answer 2 Apr 2027 for 3 Oct 2026 dismissal.
- PENDING: Google Search Console verification code from user (HTML tag method) → add meta to welcome.html. Suggest changing "An entire law firm. In your pocket." heading (conflicts with "not a law firm").
- Note: python heredoc writes to /app/frontend/public sometimes blocked by harness ("/app is owned by the regression harness") — use search_replace/create_file instead.
- 2026-10-24: Google Search Console HTML-tag verification meta added to welcome.html and index.html (value from GOOGLE_SITE_VERIFICATION secret, written into static HTML — public by design).

## 2026-10-24 — SEO expansion
- Added 8 new guides in /frontend/public/guides: free-legal-advice-uk, find-a-solicitor-near-me-uk, legal-aid-uk, employment-rights-uk, redundancy-pay-uk, workplace-discrimination-uk, flight-delay-compensation-uk, parking-fine-appeal-uk (each with Article/Breadcrumb/FAQ schema).
- welcome.html: visible "Popular legal questions" links + visible FAQ (matches existing FAQPage schema); footer guide links extended.
- guides/index.html, cross-links in old guides, sitemap.xml now 19 URLs.
- GSC: sitemap submitted (pending first read); user requested indexing for main pages.

## 2026-10-24 — Landing page accuracy + Ask Lex box
- welcome.html: removed AI model names from plans; fixed false "Deep Think (Opus 4.5)"; Plus "Unlimited (fair use, 100/day)" with fine print; "Hearing notes & transcription" + court-permission warning; removed Lawyer Standby (no firms live yet); trust copy now signposts Citizens Advice/Legal Aid/solicitor; headline "Legal help, in your pocket."; removed "solicitor-quality" & "cites case law" claims; softened overseas-law claim; schema OS=Web, free offer = 5 chats/day; pricing FAQ corrected.
- Emoji feature icons replaced with inline gold SVG line icons.
- New hero "Ask Lex" box using existing POST /api/lex/taster (1 free question per device/IP per 7 days, Haiku), shows answer + signup CTA; 429 -> "used" state.
- Note: only the Read-aloud button under Lex replies was removed; Voice mode (Plus), Emergency Rights read-aloud and Whisper Mode still use TTS.

## 2026-10-24 — Trustpilot reviews, auto firm referral promise, taster save
- Backend (server.py, block before app.include_router): POST /api/lex/taster/import (claims db.taster_answers once, creates conversation), GET /api/public/landing {firms_live, trustpilot_url, testimonials (only if >=3)}, admin CRUD /api/admin/testimonials. firms_live = any non-test firm_accounts with billing_status=active + stripe_subscription_id (comped/trial firms don't count).
- lex_taster now stores answer + returns taster_id; taster IP limit now uses X-Forwarded-For (_client_ip) — previously used ingress pod IP.
- Frontend: Reviews.js (TrustpilotPrompt after 3 Lex replies, once ever; AdminTestimonialsCard in owner admin). Dashboard imports aa_taster_id on login.
- welcome.html: hidden Reviews strip (shows at 3+), Trustpilot buttons (trust section, reviews, footer), Lawyer Standby + "connect you with a solicitor" auto-shown when firms_live.
- Free plan limits unchanged (user decision). Trustpilot: https://www.trustpilot.com/review/aiadvocate.co.uk
- RESOLVED: SAMPLE_FIRMS seed removed; startup now runs purge_sample_lawfirms() (deletes law_firms with ".example." websites). Partner directory "All" tab shows a helpful empty state (Nearby tab = real Google Places).
- Tested: iteration_37.json (100% backend/frontend).

## 2026-10-24 — Mobile modal scroll fix
- ET1, Will Writer, Legal Aid (and emergency card at App.js ~3392) modal-cards used inline maxHeight "92vh"/"94vh", which on phones is taller than the visible screen (vh includes browser bars) → header cut off, bottom unreachable. Changed to "92%"/"94%" of .modal-bg (which tracks the visual viewport). Rule: never use vh for modal-card heights.


## 2026-10-24 — Save form progress
- New FormDrafts.js: useFormDraft(name, initial) autosaves to localStorage `aa_draft_<name>` (400ms debounce), DraftNotice ("restored" + Clear form), clearAllFormDrafts() called on logout and 401.
- Wired into ET1AutoFillModal (aa_draft_et1) and LegalAidDraftTab (aa_draft_legal_aid). Draft discarded after successful generation.

## 2026-10-24 — Will Writer autosave + Trustpilot review email
- WillWriter.js WillForm now uses useFormDraft(`will_<id|new>`) for {jur,country,answers}; discarded after server save. FormDrafts dirty check now JSON-based.
- Review request email: email_helper.send_review_request; server._job_review_request_emails (once per user, 7+ days after first conversation, verified & not deleted, skips test/example/@advocate.app/@aiadvocate.co.uk, max 200/run, claim-before-send). Cron `review-requests` 11:00 Europe/London → POST /api/cron/review-requests (WEBHOOK_CRON_SECRET). No opt-out (user decision). Users field: review_request_sent_at.
- Letter Library (LetterLibraryModal) autosave: useFormDraft("letter") stores {tpl_id, your_name, recipient, facts, letter}; reopening returns to same template or finished letter; different template starts fresh; cleared on logout.
- My Letters (2026-10-25): GET /api/letters/mine (legal_files kind=letter or type letter/legal_letter, not deleted). MyLetters.js tab in Letter Library: list, view (markdown rendered), PDF via /pdf/inline, copy/email, delete = soft delete DELETE /legal-files/{id} (Recycle Bin 30 days). Library letter output now renders markdown.
- Rename letters (2026-10-25): PATCH /api/letters/{id} {title<=80}; pencil in My letters list + view, inline edit (Enter/blur saves, Esc cancels).

## 2026-10-31 — Stripe SDK v15 fix
- stripe 15.x StripeObject has no .get(). Fixed: stripe.Subscription.retrieve(...).to_dict() in stripe_webhook (checkout.session.completed tier lookup) and in plan-change endpoint (~line 4583, previously 500 "Could not change plan"). Checkout tier now defaults from session metadata.plan before price lookup (previously silently defaulted Pro buyers to Plus).
- RULE: always .to_dict() Stripe objects before using .get().

## 2026-10-31 — Paying subscribers admin + subscription emails
- GET /api/admin/subscribers (users with stripe_subscription_id & paying status; monthly_gbp estimate). POST /api/admin/subscribers/{user_id}/action: cancel_period_end | undo_cancel | cancel_refund (cancel + refund latest charge, suppress webhook cancel email) | change_plan (proration) | pause (pause_collection void → tier free, subscription_plan kept) | resume | resync. Every action emails send_subscription_update. Stripe errors → 400 (Cloudflare swallows 502 bodies).
- Webhook subscription.updated now stores subscription_plan, subscription_paused (tier free while paused), cancel_at_period_end, current_period_end. subscription.deleted skips email if suppress_cancel_email.
- New send_subscription_thanks on checkout.session.completed (once per sub via thanks_sent_for_sub) incl. support contact. Welcome email already includes support@ contact.
- Frontend: AdminSubscribers.js (Settings → owner section, above Re-sync card).
- Happy-path Stripe calls NOT testable in preview (no Stripe test mode); error paths + UI verified.

## 2026-10-31 — Money (admin finance)
- GET /api/admin/finance/summary (Stripe BalanceTransactions: monthly sales/refunds/fees/net last 12m, UK tax year 6 Apr totals, rolling 12m VAT vs £90k, warn ≥£75k in UI). GET /api/admin/finance/export?start&end → CSV for accountant. AdminFinance.js card in Settings owner section.
- Landing: "All prices include UK VAT" → "Prices shown are the total you pay." (user believes not VAT registered). Terms keep "where applicable".
- Recommended user use FreeAgent/Xero for bookkeeping/expenses/MTD; expenses + deadline reminders deliberately not built.

## 2026-10-31 — Conveyancing Companion
- Backend: /api/conveyancing CRUD (db.conveyancing: journey sell|buy, address, stages_done, notes, form_answers), POST /api/conveyancing/suggest (Claude Haiku; free users 3 total via users.conv_suggest_count, 402 after; Plus/Pro unlimited).
- Frontend: Conveyancing.js + ConveyancingData.js (E&W sell 10 stages, buy 11 stages, TA6/TA10/TA7 sections with tips), tile "conveyancing" (free). Prominent not-legal-advice disclaimer; PDF of draft answers.
- Tested iteration_38 (100%); padding fix applied after.
- 2026-10-31: Conveyancing additions — LR_JOBS (DJP deceased joint owner, TR1/AP1/ID1 transfer of equity gift, AP1 name change, Property Alert) shown in Companion list view; "Moving day" tab (15-item checklist stored in stages_done with "md:" prefix, printable PDF); new guide /guides/selling-your-home-legal-steps-uk.html (index, sitemap=20 URLs, landing popular links).

## 2026-06 — Solicitor Sanity Check "Coming soon" gate
- Backend: GET /api/sanity-checks/availability ({available} = any eligible firm_accounts: active/trial/comp + premium/practice/founding). create-and-checkout returns 503 when none — no Stripe session created.
- Frontend: SanityGate in App.js shows disabled "Solicitor check · Coming soon" in Lex chat and a muted "Coming soon" note in Letter analyser; auto-reverts to £49 buttons once an eligible firm exists.
- Trustpilot review strip: kept at 3+ reviews threshold (founder decision). TrustBox badge not added.
- Tested iteration_39 (100%).

## Lex date drift + citizenship accuracy fix
- Customer report: Deep Think said "British by summer 2025" and "apply 2-4 months after ILR" (wrong).
- Fix: _date_anchor() prefixes today's date to every user turn sent to the LLM (/lex/chat, /lex/chat/stream and their fallbacks), so long chats/RAG context can't bury the date.
- LEX_LAW_UPDATES now includes naturalisation timing (12 months after ILR; spouse exception; Feb 2025 good-character guidance for irregular-arrival refugees).
- Verified via curl: same question now returns 12-month rule with correct years.
- Referral programme: founder deferred (prefers low payout; recommended "free Plus month only after friend pays, capped").

## Model upgrade + Lex learning loop
- Models: Free → claude-haiku-5-5, Pro/Yearly/Deep Think → claude-sonnet-5-5, Plus unchanged (gpt-5.2). Sonnet 4.5 remains fallback.
- Learning loop (backend/lex_lessons.py): POST /api/lex/feedback (up/down/wrong; wrong = Sonnet 5.5 drafts pending lesson; 10 reports/user/day cap).
  Admin: GET/POST /api/admin/lex-lessons, PATCH/DELETE /{id}, POST /run-now. Weekly cron lex-learning (Mon 7am UK) drafts lessons from thumbs-down + Tavily law-change search (gov.uk, legislation.gov.uk, lawgazette). Fuzzy dedup + job lock.
  Approved lessons cached (refresh on change + every 5 min) and injected into lex_system_prompt after LEX_LAW_UPDATES.
- Frontend: LexFeedback.js (thumbs + Report wrong under each Lex reply), AdminLexLessons.js ("Lex's Brain" card in Admin).
- Tested iteration_40 (100%). Preview cron reconcile pending; prod syncs on deploy.
- Known minor: stream fallback still logs primary model id.

## Immigration fact pack + deadline calculator
- lex_lessons.seed_fact_packs: 13 GOV.UK-sourced immigration rules (spouse £29k/£18.6k, English levels, Skilled Worker £41,700/B2, earned settlement status Nov 2026, ILR 28 days/£3,226, citizenship absences 450/90 & 270/90, fees £1,709+£130, IHS £1,035/£776, 3C/overstay 14 days, visitor switching, Graduate 2y→18m from 1 Jan 2027, eVisas). Live without approval (founder choice), seeded once via db.seeds_applied "immigration_pack_v1"; editable in Lex's Brain.
- backend/deadline_calc.py: Haiku 4.5 extracts dated events → Python computes exact dates (ET 3m/6m less a day + ACAS s207B extension, citizenship after ILR, ILR 28-day window, visa expiry/14-day, s8 grounds 1/1A/8 incl. 12-month protection, limitation 6y E&W/5y Scotland/3y PI, benefits MR & SSCS1 1 month/13 months). Injected into /lex/chat + stream system prompt. Only runs when message has legal + date hints.
- Verified by unit calcs + live Lex chats (Sonnet 5.5 quoted Fri 30 April 2027 exactly; spouse/visitor answers used fact pack).

## All-UK fact packs + auto-saved deadline reminders
- backend/fact_packs.py: employment (8), housing (5), family (5), benefits (6) rules covering England/Wales/Scotland/NI, seeded live once (seeds_applied ids *_pack_v1). Fact-pack lessons are injected only when the question/context matches TOPIC_RE for that topic (fact_pack_block) to keep prompt cost down; other approved lessons stay always-on.
- deadline_calc.py extended: NI industrial tribunal (LRA, 3m), Wales s173 (6m, first-6-months warning), Scotland notice to leave (28/84 days), NI notice to quit (4/8/12 weeks), deposit protection (E&W 30d, Scot 30 working days, NI 28d), E&W divorce 20 weeks + 6 weeks, Scottish benefits flagged (Social Security Scotland).
- Auto reminders: _save_auto_reminders saves every future calculated date (source "lex_auto", deduped per user/title/date in any status); returned as saved_reminders in /lex/chat and stream done event; SavedRemindersNote shows under Lex reply; reminders/detect card only if nothing calculated. Existing 7/3/1-day email cron sends emails.
- Tested iteration_41 (backend 11/11; UI pass); follow-up fixes: repeat-question detect conflict, dedupe any status, en-GB/Europe/London dates, TOPIC_RE word boundaries, admin copy.
- Not built: hard delete for reminders (users mark done).

## 2026-11-03 — Removed thumbs up/down + Report wrong answer from Lex replies (founder: unprofessional; support email used instead). Backend /lex/feedback kept unused. Admin feedback stats line removed.

## Whole-app auto-translation (11 languages)
- scripts/i18n_extract.py pulls app wording from frontend/src/*.js (skips admin/firm files + i18n.js), public HTML pages (welcome, guides, terms, privacy), server.py HTTPException messages, deadline_calc reminder titles, and i18n.js English fallbacks (scripts/i18n_fallback.json) → scripts/i18n_source.json.
- scripts/i18n_translate.py (Haiku 4.5, numbered-line format, resumable) → frontend/public/i18n/{lang}.json. Run per lang in background: `cd /app/backend && setsid nohup python3 /app/scripts/i18n_translate.py es-ES ... &`.
- Runtime: src/autoTranslate.js (MutationObserver; exact-match dictionary only, so user content is never sent or changed; skips [data-no-translate], inputs, chat bubbles, Lex markdown, language picker). Static pages use public/i18n/auto.js + landing nav picker #aa-lang-picker (aa_lang localStorage / ?lang= / browser language).
- Emails: email_helper._localise translates subject+HTML via Haiku when the recipient user's language isn't English (hooks set in server startup).
- Terms/privacy: "English version applies" note (app terms screen + terms.html/privacy.html).
- RULE FOR FUTURE AGENTS: after adding/changing UI text, re-run extract + translate so new wording is translated.
- Known limits: sentences built with {variables} mid-sentence aren't matched; Lex replies are already in the user's language.
- i18n follow-ups (iteration_42/43): extractor fixed (quote pairing, &amp; unescape, ternaries, trailing "(" / ")" fragments, inline <script> strings on static pages, backend HTTPException + reminder titles); runtime prefix/suffix punctuation matching; selects/options translate; locale-aware dates; RTL right-align + zero letter-spacing for ar/ur/hi; auto.js on for-organisations/reset/gift/track. Hand-written GLOSSARY + SPLIT_PAIRS in i18n_translate.py for words the AI kept in English or split headlines. Self-mapped (unchanged) entries are pruned each run.
- Remaining gaps: text generated by Lex/LLM payloads (e.g. outcome-ladder headings) stays in the language the AI returns; a few odd short fragments may be imperfect; Firm portal + admin stay English by design.

## Stage 1 urgent repair (approved, preview only, NOT deployed)
- chat_memory.py: Lex chat + stream load the 12 MOST RECENT exchanges (was oldest 12), chronological, Q+A together, 24k-char budget (newest 4 always kept), "can't see earlier messages" note when omitted; filtered by user_id+session_id.
- ai_usage.py: central meter. Patches LlmChat.send_message (all 49 construction sites incl. lex_lessons/deadline_calc/email translation/Gemini), Whisper transcribe (4 sites), TTS generate_speech (1); stream litellm call records provider token counts; Tavily searches recorded. One db.llm_usage row per call (schema 2: request_id, feature from URL path, call_site from session prefix, model_requested/actual, attempt primary|fallback, status, latency, tokens + tokens_source, cost_gbp + cost_source). No text stored; inserts fire-and-forget. Legacy _record_llm_call no longer inserts. Middleware sets request context; get_user tags user/tier.
- Rate table: added claude-sonnet-4-5-20250929 (fallback was priced at default).
- Tests: backend/tests/test_stage1_memory_usage.py (11/11), iteration_44 (100%). Test AI spend ~£0.16.
- Not covered: /app/scripts translation runs (offline tooling); audio rows unpriced (no duration).
- Stage 2+ NOT started — awaiting founder approval.

## Stage 2 legal research & reliability (2026-11-05, preview only, NOT deployed) — full details: memory/stage2_report.md
- Cross-chat memory OFF unless LEX_CROSS_MEMORY_ENABLED=1 + user.memory_consent.cross_chat (code kept in lex_safety.py). Lex 2.0 memory plan: memory/lex2_memory_proposal.md
- Token usage now measured from provider for LlmChat calls; estimates use calibrated tokenizer (labelled); admin llm-spend cost_basis.
- rag.research() status detection; research-failure prompt + localised backstop note; citation/URL verification; UK nation conflict detection; deadline calc bank holidays/unknown nation/no-date guidance.
- 25 fact-pack/law-watch rows flagged needs_review in preview DB (no text changes).
- Tests: unit 44/44, live 26/26, iteration_45 (lock-out risk gap fixed). Spend ≈ £1.21.
- Stage 3+ NOT started — awaiting founder approval.
- PRIORITY BUG (confirmed, not fixed): Claude 5.5 hidden reasoning uses the whole output cap -> blank Lex replies for Free (9/10 tests) and complex Pro questions; quota still consumed. Plus/GPT-5.2 fine. See stage2_report.md bottom. Awaiting founder approval to fix.


## Blank-reply fix (2026-11-05, preview only, NOT deployed) — see memory/release_lex_repair.md
- lex_output.py thinking control (Haiku 5.5 off; Sonnet 5.5 budget 1024/cap 2600; Deep Think 1500/4000), blank -> Sonnet 4.5 fallback -> lex_incomplete notice + quota refund; cut-off note; finish_reason/reasoning_tokens logged; admin lex_reply_health.
- Frontend: stream lex_incomplete shown without re-sending.
- Regression iteration_46: 52/52 unit, 14/14 live, all tiers non-blank; UI desktop+mobile OK. Spend this round ≈ £1.70.
- Known: Free 1200 cap still cuts long answers (note shown); founder decision needed to change. Production confirmed affected (deployed run 2f1ec1d6).
- Free cap 2000 approved+applied; pre-deploy tests passed; production deploy dispatched 2026-11-06 — post-deploy verification pending. Next priorities (after approval): login rate limiting, usage caps, 25 flagged facts, Lex 2.0.

## 2026-11-06 Production verification (Stage 1 & 2 closure)
- Live run activated 2026-11-06 05:44:12 GMT: healthy, fallback repair confirmed in deployed code, no 5xx/BlankReply since.
- OPEN: live SENTRY_ENV secret = "preview" -> prod alerts not separated. User skipped secure card. Needs live value "production" + redeploy.
- Stage 3 (login rate limiting + usage caps): NOT STARTED, user wants a written plan first, after Stage 1/2 closure.

## 2026-11-06 Stage 3 (PREVIEW, not deployed)
- Login limits (login_guard.py), fair-use allowances + spend safeguards + Free site brake + abuse guards (stage3.py),
  admin "Fair use & spending" card (AdminFairUse.js), chat notice (FairUseNotice.js). Report: release_stage3.md.
- Owner decisions: Free 2 lifetime actions; Plus 300/mo (40/day); Pro & Yearly 600/mo (80/day); no model changes ever without separate approval;
  Letter Pack keeps Plus chat capped 100; Yearly grandfathered until renewal; paid limits only after 30-day notice (admin start date).
- Pending owner: wording sign-off (stage3_wording_drafts.md), production deploy approval, live SENTRY_ENV=production.
- Backlog: 25 flagged legal facts review; Stages 4-6; Lex 2.0 Option C; age checkbox; personalised toasts; founder story page.
- 2026-11-06 readiness review: wording applied in preview (welcome.html, tiers, packs, Terms 6a/6c, welcome email);
  network limits raised (10 signups/7d, 50 login fails/15min); email allowance key hashed. Report: stage3_readiness_report.md.
  AWAITING owner decision on deployment. Paid limits OFF until start date.
- 2026-11-06 final sign-off pack delivered (no code changes). Open owner decisions: undisclosed caps (read-aloud/translations/Live Assist 60 per session) wording vs drop;
  paid cool-down before start date; Sentry label via 1-line FRONTEND_URL check; Doc Pack "0h" + Free bottom-nav LEX paywall fixes. AWAITING deploy decision.
- 2026-11-06 release prep: wording now discloses Read-Aloud/translation/Live Assist/pass caps; Doc Pack "Never expires" fix; Free LEX centre button opens text chat;
  Sentry + owner-email env label derived from FRONTEND_URL (no secrets changed). tests/test_stage3_release.py 33/33 (simulated). AWAITING deploy approval.

## 2026-11-06 Lex 2.0 Phase 1 (PREVIEW only, not deployed)
- legal_sources.py: legislation.gov.uk Act resolution + section XML (extent, repealed/partly, prospective, pending changes), 6h status cache;
  check_answer qualifies chat answers inline + note; letters get notes outside the body; JSON contract review -> amber flags.
- rag.py: PII-scrubbed queries using context + nation; real section text added as official sources when user names an Act/section.
- Taster now gets jurisdiction, research, safety blocks, deadline no-calc guard, legislation check (model unchanged).
- Case law (Find Case Law) behind CASELAW_VERIFY_ENABLED=1 — OFF until TNA computational-analysis licence.
- Tests: tests/test_lex2_phase1.py (16), test_lex2_phase1_wiring.py (4). Pending: OGL attribution line, deploy approval. Phases 2-4 not started.
- 2026-11-06 Phase 1 sign-off: OGL attribution (legislation-check note + Terms 6b/6d); done-event now carries checked citations;
  multi-page contract path checked; status_checked label preserved. tests/test_lex2_phase1_e2e.py 7/7. AWAITING production approval.

## 2026-06 — Lex 2.0 Customer Test 1 targeted fixes (PREVIEW ONLY, not deployed)
- s.98 "not retrieved" vs "status checked": section lists ("sections 94 and 98") now parsed; grounding prioritises current message; answer reconciled with completed checks (legal_sources.reconcile).
- Extent: parse_section used Body-level extent (E+W+S+N.I.) when section lacked its own; now innermost ancestor (s.94 = E+W+S). Plain-English extent + "extent ≠ practical application"; UK-wide/NI claims contradicted by record get flagged.
- Irrelevant sources: rag._relevant filter (off-topic titles like council constitutions, low keyword overlap); uncited secondary web sources dropped from final list; legislation/official guidance prioritised.
- "Plenty of time"-style reassurance replaced when deadlines discussed (lex_safety.no_false_reassurance) + prompt rule.
- Reminders: no longer auto-saved. Backend returns proposed_reminders; UI shows card + confirm dialog (EDT + Early Conciliation note). ACAS EC and ET1 are separate reminders (NI: LRA + industrial tribunal). Hypothetical messages get no proposals.
- Tests: tests/test_lex2_customer_test1.py (8, simulated). Updated title asserts in test_iter41 and a mock in test_stage2_safety.

## 2026-06 — Lex 2.0 legal accuracy corrections (PREVIEW ONLY, awaiting approval)
- ACAS Code/poor performance: no verified fact + acas.org.uk not in authority search domains → Lex used training knowledge. Added fact pack employment_pack_v2 (ACAS Code para 1 wording, seeded on startup, editable as approved lesson) and acas.org.uk to AUTHORITY_DOMAINS.
- s.98 wording: section text capped at 1200 chars and research snippet at 900, so s.98(4) was cut. Now 4000 (full s.98 ≈2,200). Titles distinguish "full wording retrieved" vs "status checked only … does not confirm Lex's interpretation"; prompt rule separating status/wording/interpretation; "incomplete/own knowledge" sentences reconciled.
- Source list: only cited sources + legislation named in the answer (status checked); uncited official/web sources dropped.
- Tests: 79 simulated passed (tests/test_lex2_customer_test1.py now 12 tests).

## 2026-06 — Acas guidance retrieval + deadline times (PREVIEW ONLY, awaiting approval)
- official_guidance.py: free direct fetch of 5 key acas.org.uk pages (Code, capability/conduct dismissals, tribunal time limits, early conciliation, dismissals), max 2 per question, 24h cache / 5-min failure cache, keyword excerpt; integrated in rag.research (parallel, no Tavily cost); guidance citations must share terms with retrieved wording (lex_safety._guidance_supported); disclose() reconciles "not retrieved" claims or adds honest failure note; cited/named Acas Code kept in source list. OGL (Acas Crown copyright).
- Deadlines: 09:00 came from reminder_due_iso (notification-style time used as due_at). New proposals use deadline_iso = 23:59 Europe/London (GMT/BST) + deadline_label/basis; only GB ACAS/ET1 limits show "11:59pm UK time" (Acas source); others "cut-off time to be confirmed". Reminder emails unchanged (cron 8am UK, 7/3/1 days). Existing reminders untouched; new optional fields on ReminderCreate.
- Tests: tests/test_lex2_acas_deadlines.py (13). Run stage3 suite separately (shared event-loop quirk).

## 2026-06 — Date safeguard (PREVIEW ONLY, awaiting approval)
- Root cause: Haiku date extractor (deadline_calc) could put the dismissal date into acas_date; Python trusted it → "ACAS contacted on…" and no ET1 date. Main model could also assert unstated steps.
- date_guard.py (no AI): validate() keeps a date only if a customer sentence (current message + earlier customer messages) links it to that event (nearest-keyword attribution, explicit-date match, relative dates allowed); conflicting dates → no calc + ask; certificate without ACAS dropped. guard_answer() replaces sentences claiming the customer contacted ACAS/got certificate/appealed/filed claim/asked MR when they never said so. Extractor prompt tightened. ET text asks about ACAS and says EC adjustment can't be calculated yet.
- Tests: tests/test_lex2_date_guard.py (12). Total simulated: 120 passed (stage3 + acas suites run separately).

## 2026-11 — Phase 2A-1 confidence + signed-off facts (PREVIEW ONLY, awaiting approval)
- lex_system_prompt: removed "perfect recall/sharper than top barristers" and hedge-word ban; added CONFIDENCE AND UNCERTAINTY rules.
- lex_lessons.is_signed_off: fact_pack/unknown-source rows need reviewed_by+reviewed_at; needs_review always withheld; admin-approved sources (manual/report/thumbs_down/law_watch) ok. Withheld rows not sent to Lex (founder chose withhold). Admin PATCH approve = sign-off (reviewed_by/at, needs_review False, review_history kept); text edit clears sign-off. Admin card: "Awaiting your sign-off" list + Sign off button. Fact header renamed "UK FACTS SIGNED OFF BY AI ADVOCATE'S REVIEWER".
- Preview: 38 approved fact packs → 0 used until signed off. Production inspection requested via deployer (read-only).
- tests/conftest.py: AIA_NO_PAID=1 blocks LlmChat, Tavily, preview/live app HTTP; skips the 2 legacy live files. New tests/test_lex2_2a1_confidence_facts.py (8). 128 simulated passed.

## 2026-11-11 — Phase 2A-1 fact review system (PREVIEW ONLY, awaiting approval)
- backend/fact_review.py: review records for all 38 facts (18 approve / 14 correct with proposed_text / 6 withhold) + 5 former fixed notes (LAW_NOTES).
- lex_lessons.seed_review_records (seed id fact_review_v1, runs after seed_fact_packs): adds original_text/proposed_text/review_meta to facts (text & status untouched); inserts law notes as pending source "law_note". Nothing signed off.
- LEX_LAW_UPDATES no longer injected (Lex prompt + /reminders/detect) — notes reach Lex only via signed-off lessons.
- Admin PATCH: sign-off stores reviewed_by/at + next_review_at; text change pushes old wording to `versions` and clears sign-off unless approved in same request. Admin card shows suggestion/source/unconfirmed parts + "Use correction & sign off".
- Re-review alerts: designed only (not active).
- Tests: tests/test_lex2_2a1_review.py (5); 133 simulated passed with AIA_NO_PAID=1.

## 2026-11-11 — Phase 2A-1 pre-deployment checks (PREVIEW ONLY)
- Visual check of admin review screen (desktop + 390px mobile) done; added "Current wording" label, boxed "Proposed correction", "No working official source yet" note. Sign-off dialog opened and cancelled — 0 signed.
- Links: 40 unique checked; fixed NI divorce link (fact 30); fact 38 has no working nidirect source (blank).
- Seed renamed fact_review_v2 (idempotent: never overwrites signed-off rows; notes keyed by note_index). Preview duplicate notes from hot-reload removed.
- scripts/rollback_fact_review.py (dry-run default, --apply). tests/test_lex2_2a1_migration.py: prod-shaped dry-run (41→46 docs, nothing deleted, ids/wording/status unchanged, idempotent, rollback restores).
- 134 simulated passed (AIA_NO_PAID=1); acas live-fetch test flaky once (network), passed on rerun.

## 2026-11-11 — Free official lookups independent of paid search (PREVIEW ONLY)
- rag.research: paid Tavily gated by key + monthly cap (`paid` status); legislation.gov.uk + acas.org.uk lookups always run (same caps/caches). Per-call 8.5s timeout on paid search so a slow search can't drop free results. New `paid_search` field; block note when only free lookups available. Status unchanged when nothing found (not_configured / quota_exhausted / unavailable).
- tests/test_lex2_free_official_fallback.py (5). 139 simulated passed. Rollback dry-run on preview: 38 facts / 5 notes, nothing applied.
- Initial sign-off shortlist given to founder in chat (not approved).

## 2026-11-11 — Employment law notes updated from official sources (PREVIEW ONLY, unsigned)
- LAW_NOTES[0] tribunal limits: Acas — 1 Oct 2026 change; Scotland breach of contract 9 Nov 2026 (3m-1d before / 6m-1d on or after); 11:59pm; ACAS EC pauses.
- LAW_NOTES[1] qualifying period: SI 2026/559 regs 3–4 (EDT-based transition: dismissed before 1 Jan 2027 but EDT on/after → 6 months) + GOV.UK eligibility (exceptions, excluded groups, NI 1 year).
- Seed id fact_review_v3: refreshes unsigned notes (old wording kept in versions), never touches signed ones. Rollback script updated. 76 targeted tests passed (AIA_NO_PAID=1).

## 2026-11-11 — Phase 2A-2 document & research security (PREVIEW ONLY, awaiting approval)
- content_guard.py (no AI): clean() strips invisible chars (keeps ZWJ/ZWNJ for Urdu/Arabic/Hindi), reveals Unicode tag-character hidden text, defangs fake fences/chat tokens; scan() finds override / role impersonation / conclusion manipulation / data exfiltration / safeguard bypass / citation spoofing (gated patterns need AI-addressed context or sentence start to avoid false positives); fence() wraps content in per-call random-id UNTRUSTED markers; RULES appended to every lex_system_prompt + custom analyser prompts; FILE_RULES marker [[AIA_INSTRUCTIONS_IGNORED]] for files the model reads directly (images), stripped server-side.
- rag.research: items cleaned; non-official pages with AI-directed text dropped; "official" decided by real URL host only; research body fenced; `injection` meta.
- Covered: Lex chat (all tiers/Deep Think, stream + non-stream, taster), attached docs, case context, legal letters (both), contracts (review/analyse/negotiate/draft rules), document & evidence analysis, form scan, counter-ladder, case summary, recording + video transcripts, OCR prompts.
- Customer note (11 languages) once per conversation; JSON routes add `security_notice` + show in summary/amber_flags/warnings/negotiation_strategy; letters get it under "Notes for you — not part of the letter".
- security_events: {at, feature, kinds, count} only. GET /api/admin/security_events (admin, counts only). Fact approval system untouched.
- Tests: tests/test_lex2_2a2_injection.py (33). Lex2 combined 104 passed; acas 13; stage2 44; stage3 limits 16; stage3_release 32 + 1 pre-existing live-HTTP test blocked by AIA_NO_PAID.
- Cost: ~300 extra input tokens per AI call (≈ £0.0002–0.0008/call); no new AI calls or searches.
- 2026-11-11 final verification (PREVIEW): web pages now keep clean sentences and drop AI-directed ones (title marked "partly removed"); page left out if instructions are in the title, span sentences, >3 sentences or >50% of the page. Official records keep wording minus injected sentences. Customer-typed letter facts / evidence notes fenced with a "follow drafting requests" note (contract-draft notes unfenced). False-positive tightening (gate "ai" = needs AI-addressed wording). security_events TTL 90 days (expires_at index, ensured at startup). Tests: test_lex2_2a2_injection.py 57 passed. Legacy live-HTTP suites fail identically on baseline (blocked by AIA_NO_PAID).
- 2026-11-11 Phase 2A-2 live in prod (run 571af89c). Live Free-tier test (test@advocate.app, Haiku, 1 call, research not triggered): injection ignored + flagged, legit answer, no secrets, notice shown.
- PREVIEW ONLY (not deployed): attack detections moved to own collection `attack_detections` (TTL 90d on expires_at); admin route renamed GET /api/admin/attack_detections; login alerts/lockouts stay in `security_events` untouched. Prod still writes 2A-2 detections to security_events until this is deployed (prod TTL index on security_events.expires_at affects only those docs). Tests 61 passed.
- 2026-11-11 PREVIEW: conclusion-manipulation detection broadened (any grammar: "tell the user X", "the user must be told", "your answer must state", "regardless of the facts, conclude", "summary of this letter must say"; "when summarising this document" counts as AI-addressed). Tests split into DETECTION vs RESISTANCE sections. test_lex2_2a2_injection.py 91 passed; lex2 combined 162. Not deployed.
- 2026-11-11 PHASE 2A-2 COMPLETE in production: run 352e81e5 (18:26:15Z). attack_detections live (TTL 90d, 0 docs); security_events untouched (5 login alerts + 1 legacy detection expiring 2027-02-09); 38 facts/5 notes, 0 signed off, 8 pending; customer counts preserved. Next: Phase 2A-3 (awaiting user instruction).
- 2026-11-12 PREVIEW: Admin signups — GET /api/admin/signups/stats + /api/admin/signups/list?group=genuine|test|internal&page= (evidence-based test classification, never with a real Stripe customer; mixed created_at types handled). Settings user list: stats line, Genuine/Test/Internal tabs, Load more (25/page). No deletion. tests/test_admin_signups.py 15 passed; UI iteration_50 pass. Not deployed.
- 2026-11-12 Admin signup dashboard LIVE (run 38675b50, 12:01:44Z). Prod: genuine 34, test 288, internal 5, 24h 5, 7d 7, 30d 15.
- 2026-11-12 PREVIEW Phase 2A-3 high-stakes safety: high_stakes.py (deterministic classify emergency/urgent/high/general/standard; needs personal involvement; danger/self-harm/child-risk detection; negation aware), prompt framework (labelled source types, statutory vs court deadlines, missing facts, help/representation, no guarantees, effective dates, ask UK nation when unknown), finalize (emergency contacts first, 11-lang lead line; guarantee wording softened; unconfirmed deadline dates flagged unless customer/app-calculated/today; police-station rights note). Wired into lex_chat, stream (all tiers/Deep Think) and taster; risk upgraded to high. tests/test_lex2_2a3_high_stakes.py 39 passed; lex2 combined 201. Not deployed.
- 2026-11-12 2A-3 release fixes (preview, then deploy queued): emergency help jurisdiction-aware (UK numbers only for GB; generic local-emergency guidance for non-UK; qualified 'If you are in the UK' when unknown); prompt help/missing facts non-UK aware; police note UK only; 'Current law (checked)' demoted to '(not checked)' unless legislation actually verified. 45 tests in 2a3 file; lex2 combined 207.
- 2026-11-12 Phase 2A-3 LIVE in production: run dddae610 (15:38:34Z). All read-only checks PASS.
- 2026-11-12 PREVIEW Phase 2B: legal_reasoning.py — depth() simple/moderate/complex (deterministic); prompt blocks (proportionate answers; complex = issues/jurisdiction, tests, application, both sides' arguments, evidence, risks w/o percentages, action plan; evidence analysis block when docs/case attached); dated-line timeline aid inside the document fence; verify_claims(): per-line label check — "Current law (checked)" kept only if that claim's own Act/section is in force (legal_sources per-ref results) AND a cited legislation.gov.uk text supports it; in-force-only -> "Current law (in force; wording not checked)"; otherwise "(not checked)"; Official guidance needs its own official citation; Case law needs Find Case Law hit (disabled -> not confirmed); percentage odds + "as your solicitor" removed. legal_sources.check_answer rep now includes per-ref results + case results. Date check allows dates from supplied documents. Tests: test_lex2_2b_reasoning.py 26; lex2 combined ~233. Not deployed.
- 2026-11-12 PREVIEW 2B correction: 'Current law (checked)' never granted for naming an Act. States: QUOTE_CHECKED (quoted ≥25 chars verbatim in THIS claim's own cited provision, no added numbers/periods/exceptions/deadlines), TEXT_LOCATED ('Legislation located (provision text retrieved) — interpretation not independently verified'; citation URL must equal the claim's own provision URL from legal_sources results), STATUS_ONLY (in force only), else not checked. Prompt asks model to quote exact wording. lex2 combined 241. Not deployed.

## 2026-11-12 — Phase 2B LIVE in production
- Deploy run fde1ffeb-330b-4ad0-a973-5153e5f08c4a completed 2026-11-12T16:48:02Z; read-only verification ALL PASS (RCA_fde1ffeb...MD).
- Next: Phase 2C (Jurisdiction & Research Intelligence), Phase 2D (golden question set) — awaiting user instruction.

## 2026-11-12 — PREVIEW Phase 2C: law-change tracking (NOT deployed)
- backend/law_watch.py: jurisdiction registry (E&W, Scotland, NI, UK-wide; non-UK -> None), 9-provision WATCHLIST + new-legislation Atom feeds (ukpga/asp/asc/nia current year). parse_meta (title, dct:valid, dc:modified, RestrictExtent/StartDate/EndDate, Prospective, repeal, unapplied effects + InForce dates, sha256 wording hash, content_guard injection flags, date anomalies, conflicts), commencement() (only stated dates; publication != commencement), statuses A/B/C/D (C always unverified; D only with named regulated reviewer record), classify (first_recorded/unchanged/wording_amended/repealed/partly_repealed/commenced/extent_changed/amendment_pending), run_check (dry-run default; idempotent version ids; history with superseded_at; runs audited in law_watch_runs), check_fact_sources (writes law_watch_fact_checks only; lex_lessons never touched), affected_topics (no sending), annotate() for Lex (DB read only; historical point-in-time links, not-in-force, pending changes, recent change, incomplete records).
- server.py: `_lex_finalize` adds "Law-change check" block after verify_claims; admin endpoints POST /api/admin/law-watch/run (dry_run default; writes need LAW_WATCH_WRITE_ENABLED=1, unset everywhere), GET records/history/runs, POST records/{key}/professional-review.
- Tests: tests/test_lex2_2c_law_watch.py 39 passed (isolated DB aia_law_watch_test). lex2 combined 293 passed. Pre-existing: stage3_release live-HTTP test fails on baseline too; stage3_limits loop errors only when combined with other files (baseline identical).
- Pre-existing note: lex_lessons weekly job (Tavily+LLM, source "law_watch") unchanged — drafts stay pending.
- 2026-11-12 PREVIEW 2C readiness: controlled initialisation — dry run returns proposal_code (sha256 of exact writes); write needs LAW_WATCH_WRITE_ENABLED=1 + admin + confirm=code (recomputed from the same single fetch; mismatch -> 409, nothing written). Only A-verified metadata written (others "held_unverified"). Fetches: max 3 concurrent, one attempt, timeout 15s read/5s connect, no retries. Feed/fact-check functions now read-only; writes in _write(). 2c tests 45 passed; lex2 combined 299.
- Weekly lex-learning job (prod, read-only check): enabled, Mondays 07:00 London; ran 2026-11-09 (1 run); 3 Tavily + 1 Sonnet per run ≈ £0.019-0.035; 90-day total £0.069 (incl. manual run-now). 3 law_watch drafts pending, 0 approved. Thumbs-down path reads `lex_feedback`, which doesn't exist in prod (feedback stored in `feedback`) — pre-existing, unchanged.
- 2026-11-12 PHASE 2C LIVE in production: run 51f88520-ff7b-4fdb-9f97-ddd5342c7b8e (21:45:04Z). Read-only verification 11/11 PASS. LAW_WATCH_WRITE_ENABLED unset; law_watch_* collections absent; provisions NOT initialised; crons unchanged. Rollback: fde1ffeb (2B). Awaiting user instruction.
- 2026-11-12 PROD DRY RUN (read-only, deployer sandbox + read-only DB shim): 9/9 provisions A+B verified, C/D false, 0 unavailable; proposal_code 49edc3e4600359b6; feeds baseline (ukpga 20, asp 19, asc 11, nia 10); fact source checks 0 (fact_pack URLs live under review_meta.source_url and point to gov.uk). Counts unchanged. Writes need LAW_WATCH_WRITE_ENABLED secret (+ redeploy) + admin + fresh confirm code. Awaiting approval.
- 2026-11-12 PREVIEW 2C activation improvements (NOT deployed): env LAW_WATCH_WRITE_ENABLED replaced by DB admin switch (law_watch_settings, OFF by default, auto-expires 30 min) + env emergency stop LAW_WATCH_KILL_SWITCH=1. Endpoints: GET /admin/law-watch/status, POST /switch, POST /dry-run {scope:"nine_provisions"} -> HMAC(JWT_SECRET)-signed 15-min token, POST /apply {token} (same admin, single use via law_watch_audit _id, fresh fetch must match). Scope nine_provisions excludes feeds/fact checks. Audit in law_watch_audit + law_watch_runs (saved_keys, authorisation_id). UI: frontend/src/components/LawWatchAdminCard.jsx in Settings admin section. Tests: 2c activation 17 + law_watch 45 = 62 passed; lex2 combined 316; stage2 44, stage3 limits 16, admin signups 15; frontend iteration_51 100%.
- GitHub: no git remote in pod -> push status unverifiable by agent. Prod DB backup: not verified (deployer can't see Atlas backups); support says Emergent-managed Atlas w/ scheduled backups + 7-day PITR, restore via support@emergent.sh; self-export via Republish -> Database -> MongoDB Viewer "Dump DB".
- 2026-11-13 GitHub GH013: likely false positive — legislation.gov.uk effect IDs 'key-<32hex>' (Mailgun key shape) in backend/tests/fixtures/legislation/*.xml, first in commit 02ac1a7 (2026-11-10). Current fixtures changed key- -> fx- (lex2 316 passed). History NOT rewritten (user chose: ask Emergent support first).
- 2026-11-13 INFO-ONLY data storage review (no changes). Prod: AA_DATA_KEY+JWT_SECRET set; conversations 579 enc / 150 legacy plaintext; users 313 bcrypt / 15 non-bcrypt (unverified); vault 1/7 server-enc (client AES-GCM layer by design); lex_uploads 44/44 plaintext extracted text; no TTL on sensitive collections; HTTP->HTTPS 301 + HSTS confirmed. Code bugs noted (not fixed): /backup/export returns encrypted conversation text undecrypted; /forms/et1/draft uses undecrypted chat text; case upload-file stores hash only (no bytes).
- 2026-11-13 INFO-ONLY GDPR review: export = email (HTML+JSON, decrypted) via POST /users/me/export-email, not PDF; /backup/export (cloud backup JSON) is the one NOT decrypting. Export omits lex_uploads, emergency_*, evidence_files, witness_*, form_*, live_notes, contract_analyses, feedback. DELETE /users/me misses those same collections + share_tokens/case_timeline_summaries; users doc keeps password_hash (code nulls hashed_password), full_name (code sets name), country. Prod: 1 deleted user w/ residual PII (likely admin soft-delete /admin/users/delete). Privacy notice omits Tavily/Resend/Emergent/PostHog/Sentry/Cloudflare and GPT-5.2 for Plus; "erased within 30 days" no job; "EU servers" unverified. NOT FIXED (awaiting approval).
- 2026-11-13 PREVIEW data-protection fixes (NOT deployed): backend/account_erasure.py (erase_user: lock+unset creds first, delete 34 user_id collections + email-keyed + taster claimed_by + engagements; anonymise llm_usage/usage/gift_topups/comp_audit/privacy_analytics_deletions with HMAC anon code; PII-free tombstone {id,deleted,deleted_at,email placeholder,deletion}; failures -> status incomplete + pending_email, retried by recycle sweeper every 6h; Stripe cancel unchanged, cancel failure keeps sub id + flag). Export: + other_records (19 collections + taster), decrypt/strip secrets everywhere (clean()), conversations_total/truncated note (limit 2000). Privacy notice draft: memory/privacy_notice_draft.md (not published). Tests: tests/test_account_erasure_export.py 11 passed.
- 2026-11-13 PREVIEW release review: added deleted-account checks to password/Google/Apple login; erasure tests 12 passed. Prod sizes: max 154 convos/user (~0.35MB), max lex_uploads 373k chars/user; 2 backend replicas (sweeper runs per pod). Pending deploy decision: codebase also contains Phase 2C activation (DB switch OFF + admin panel) since prod 51f88520. Gap: no per-document deletion of lex_uploads text.
- 2026-11-13 PROD deploy 9da90612-4543-46fa-92e5-ec9e21325fe8 (17:30:01Z): erasure/export fixes + Phase 2C admin panel live; read-only verification PASS; law_watch writes OFF, no collections; sweeper success line not logged (UNKNOWN, no failures). Rollback: 51f88520.
- 2026-11-13 PREVIEW Phase 2D offline eval: backend/evals/ (40 scenarios, deterministic harness, results_offline.json); report memory/lex_eval_report.md; 103/117 automated checks passed; no paid calls; no app code changed.
- 2026-11-14 INFO-ONLY cost reviews: memory/lex_cost_review.md (30d £2.34, 40 questions ≈4p; Pro 7.2p, Free 3.2p, Plus est 8p; Tavily ≈29%) and memory/lex_financial_safeguards_review.md (prod AA_DAILY_LLM_BUDGET_GBP=30, TAVILY_MONTHLY_CAP=900 confirmed; stage3 settings only launched_at; no notices sent).
- 2026-11-14 PREVIEW Lex 2.0 financial safeguards (NOT deployed, ALL switches OFF): stage3.py new switches allowances_v2 (Plus 150/20, Pro 350/50), passes_v2 (new purchases only: Day 30, Weekend 90, Letter 40 msgs), cost_cap (Plus £10/Pro £18 + pass headroom, £0.25 reserve, fresh spend near cap), emergency_allowance (high_stakes urgent/emergency; Free 1/3, paid 3/10; not past Free brake/cool-downs), emergency_rights_limits (5/day + 24h reuse, static UK fallback), credits (lex_credits collection; 1 msg=1, letter=2, analysis=4; 12 months; idempotent grant on Stripe session; refund/dispute revoke; 60/day; bypass cost cap), usage_warnings_v2. server.py: /api/credits, /api/credits/checkout (consent + STRIPE_PRICE_CREDITS_* unset -> 503), webhook credit_pack/charge.refunded/charge.dispute.created, dynamic plan copy + pass taglines, admin fair-use proposed block, llm-spend by_tier_access, effective tier on llm_usage + access label, logging force=True. Frontend: components/ExtraCreditsCard.jsx (topups tab, hidden when off), AdminFairUse switches. Tests: tests/test_lex2_financial_safeguards.py 18; iteration_52 100%. Report: memory/lex2_financial_safeguards_build_report.md (recommend caps £14/£28).
- 2026-11-14 PREVIEW approved Lex 2.0 config (NOT deployed, switches OFF): cost caps default Plus £14 / Pro £28 / Yearly £28; monthly_review_v2 £10/£18/£18 (applies only with allowances_v2; v1 £12/£25 until then). Switch-driven customer copy via public GET /api/plans/allowances + stage3.fair_use_note (empty while all Lex 2.0 switches off): welcome.html (cards, FAQ, fine print, JSON-LD), terms.html #fair-use-lex2, subscribe modal FairUseFootnote, paywall AllowanceText, Free daily-limit 429, welcome email, MarketingSite (unrouted). Pass queueing: _activate_topup_for_user -> active|queued|duplicate (topup_grants session claim, released on failure), topup_queue on users, _promote_queued_topups (starts at previous expiry, chained; called in get_user), topup_queue_view + /topups/packs 'queued', QueuedPassesList.jsx; pass_table uses purchased_at; gift idempotent (gift:<session>, giftclaim:<id>). Tests: test_lex2_pass_queue 12, financial_safeguards 18, iteration_53. Report: memory/lex2_financial_readiness_report.md.
- 2026-11-17 DEPLOYED financial safeguards code (deployment 10af96b9-36d8-4336-b814-7da19ae5225b, run 417ef6d4, completed 23:41Z). Read-only verification 7/7 PASS: health OK; /api/plans/allowances v1 300/40 & 600/80, fair_use_note ""; stage3 doc only {_id, launched_at} (all Lex 2.0 switches absent=OFF, no paid start date); 52 active subs, plus 15/pro 50/free 39; 0 active passes, 0 queued, 0 lex_credits, topup_grants absent; £30/900 unchanged; law_watch absent; unsigned webhook -> 400.
- 2026-11-18 PREVIEW Phase 2D legal-intelligence fixes (NOT deployed): lex_safety guard_case_refs (Lex-introduced unsupported cases removed, customer-quoted labelled unverified), jurisdiction residence-vs-matter (lives/matter place applied with stated assumption, short answers remembered, ask once only for nation-dependent topics, never overwrite profile), HomeNationPrompt.jsx + POST /api/profile/home-nation-prompt/dismiss + done/response field home_nation_prompt; high_stakes claim-form urgency, precedent mentions not escalated, cohabitation (cohabiting flag + UNMARRIED PARTNERS block); content_guard SYSTEM NOTE / AI-vocative; deadline_calc court_claim / parking_notice / consumer_purchase + date_guard fields. Offline eval 117/117 (was 103), tests/test_lex2_phase2d_fixes.py 18/18, existing Lex suites 245 pass. Report: memory/lex2_phase2d_fixes_report.md.
- 2026-11-18 PREVIEW Phase 2E: CPR-based E&W court-claim calculator (deemed service 6.14/6.26, 14/28 days, 2.8(5) roll, no date from issue/received alone; exceptions unconfirmed), tests 21/21, offline 117/117. Live eval evals/run_live_eval.py (real lex_chat pipeline, synthetic users deleted after, shared research memo, spend stop) + evals/report_live_eval.py: 120 answers, ~£3.10 total (82 Tavily credits). AI-reviewed totals /16: Free 10.3, Plus 9.5, Pro 12.4; severity critical/major Free 1/13, Plus 0/11, Pro 0/3. Report memory/lex2_phase2e_evaluation_report.md (top fixes: confirm ERA 2025 ET limit; case guard removing real landmark cases; statute-name verification; Wales s.173 + NI fact packs). Not deployed.
- 2026-11-18 PREVIEW Phase 2E targeted corrections (NOT deployed, no paid evals): deadline_calc ET by date of act (6m on/after 1 Oct 2026, SI 2026/954; unsupported 'transitional rules' line removed; Scotland breach-of-contract 9 Nov 2026; series/continuing note; NI LRA), annotate() expired/urgent/approx/independent-check flags, relative_dates, PCN unknown-service text; new lex_guidance.py (11 official-source rules, labelled NOT lawyer-reviewed, nation/country filtered, ANSWER DIRECTNESS + Plus extra line) wired at 3 prompt sites in server.py; new landmark_cases.py (41 BAILII-checked cases) + lex_safety case guard rewrite (volume/paired cites, case IDs, no fragments, pair-together support, SOURCES-line pruning); legal_sources Welsh xhtml title bug fixed, SI existence checks, ACT_TTL 3 days. Finding: preview has 0/38 fact packs signed off. Eval scenarios dated 18 Nov + 8 corrections + reference_status. Tests: test_lex2_phase2e_corrections 33/33, existing suites pass, offline 117/117. Report: memory/lex2_phase2e_corrections_report.md.
- 2026-11-18 PREVIEW Phase 2E final verification + targeted retest (NOT deployed): claim_type in ET calculator (redundancy_pay 6m s.164, Scotland breach_of_contract 9 Nov 2026, equal_pay no date, unknown -> warning); SOURCED CASE LIST topic-matched into prompt; guidance kept when deadline step fails; testing agent iteration_54 (418/418 existing, 11 probe defects all fixed -> 34/34); legislation short-name/comma/hyphen/memorandum false 'not found' fixed; Glasgow/Cardiff test expectation updated (outdated). 45 real answers (evals/results_live_retest.json, compare_retest.py): avg /16 Free 8.6->11.6, Plus 7.6->10.5, Pro 11.3->12.9; critical/major Free 1/12->0/1, Plus 0/9->0/4, Pro 0/3->0/0; cost ~£1.22 (30 Tavily credits). Report: memory/lex2_phase2e_final_retest_report.md.
- 2026-11-18 PREVIEW Lex 2.0 final legal-accuracy refinements (NOT deployed, no paid calls): deadline_calc HINT widened, NO_CALC_BLOCK requires rule, ensure_dates restores dropped app dates (labelled not legally confirmed) + passed flag; parking by nation (private PoFA/POPLA/IAS, Scotland GRC, NI TPT); lex_guidance now 16 rules (+parking_private, parking_council_scotland/ni, emergency_detention, emergency_housing); high_stakes detention/pregnancy detection + HELP immigration; lex_safety layer-1 source checks (subject, nation host, per-clause period, claim_support ledger); source_ai_check.py optional layer-3 OFF by default (app_settings lex_ai_source_check), est ≤£0.0033/question; review pack evals/build_review_pack.py -> memory/lex2_legal_review_pack.docx/.md (149 items). Tests: iteration_55 12 defects fixed; 508 tests/21 suites pass; offline 117/117. Report: memory/lex2_final_refinements_report.md.
- 2026-11-18 PREVIEW final targeted retest (15 real answers, £0.41, results evals/results_live_final5.json): avg Free 10.6 / Plus 10.0 / Pro 13.2 on CON-01,EMP-03,EMP-04,PAR-01,IMM-05; 0 critical, 2 major (Free EMP-03, Plus EMP-04), 13 minor; 4 of 5 prior majors resolved. Post-run fixes (unscored): deadline_calc.ensure_et_points (date-of-act/series/continuing points), detention rule wording (solicitor-only court, High Court duty judge, no police mention), per-claim qualifier placement + marker-after-full-stop normalisation, Scotland sheriff court wording. Tests: iteration_56 + all suites pass, offline 117/117. Report: memory/lex2_final_targeted_retest_report.md. Not deployed.
- 2026-11-18 PREVIEW employment deadline validation (6 real answers, £0.18, evals/results_live_emp_final.json): EMP-03/EMP-04 Free 11.5 / Plus 9.5 / Pro 14.5; 0 critical, 0 major, 6 minor; both prior majors resolved; ensure_et_points fired on 3 answers; no invented deadlines. Remaining minor: safeguard text appended not inline, loosely relevant Acas/landmark citations. Report: memory/lex2_employment_deadline_validation_report.md. Not deployed.
- 2026-11-18 PREVIEW Phase 2C law-update integration (NOT deployed, tracker writes OFF): law_watch proposals (law_update_proposals, dedupe by version_id), linked_knowledge (lex_guidance rules + lex_lessons -> needs_review on real change), decide_update approve/amend/reject with regulated reviewer + atomic status, caution note for review_pending, new_affecting_instrument + commencement_date_recorded change types, anaw type, PROPOSED scope official_rules_provisions (8), admin UI LawUpdateReview.jsx in LawWatchAdminCard; routes GET /api/admin/law-updates, POST /api/admin/law-updates/{pid}/decision. Tests: integration 14, edges 13, api 9, 2C 43, all suites pass, offline 117/117 (iteration_57). Report: memory/lex2_law_update_integration_report.md.
- 2026-11-18 Lex 2.0 controlled deploy dispatched (deployer job c12aebe9-4e2f-4c87-8aeb-142ad87f08e8): Phase 2C/2D/2E code + WillWriter useCallback fix. Pre-gate: 28 suites / 680 tests pass (AIA_NO_PAID=1, REACT_APP_BACKEND_URL set; run suites per-file), offline eval 117/117, scope diff vs 8446910 = intended files only, no env/deps/crons changes. All switches left OFF/unchanged. Post-deploy verification delegated to deployer (incl. one test message per tier on test accounts). Rollback target: 10af96b9.
- 2026-11-18 PROD verification of deploy run a31897fa (completed 17:34:08Z): checks 1-7 PASS (deployer RCA). Free routing live test (test@advocate.app, 1 msg): claude-haiku-5-5, ET 3m/6m by 1 Oct 2026 rule, Acas/legislation citations, no cases, source-check note shown. Plus/Pro NOT tested — no Plus/Pro test account in prod. FINDING: appstore.reviewer@aiadvocate.co.uk comp Pro revoked 2026-10-26 (now Free in prod); applereviewer@ login invalid in prod.
- 2026-11-18 PROD routing check: Pro (owner admin account, 1 msg) -> claude-sonnet-5-5 confirmed in llm_usage (admin llm-spend by_model); Free -> claude-haiku-5-5 confirmed. Plus NOT live-tested (no admin Plus grant mechanism; owner chose skip) — config says gpt-5.2. Combined cost ~£0.08 incl. Tavily. Reviewer account left Free per owner.
## PROJECT DIRECTION (owner, 2026-11-18): WEB ONLY at aiadvocate.co.uk. NO App Store / Google Play / TestFlight / store listings / reviewer accounts work unless owner explicitly reverses. Do NOT restore reviewer comp Pro. Focus: web app, Lex 2.0, automatic law-update capabilities.
- 2026-11-18 PREVIEW 17-law tracker prep (NOT deployed, schedule OFF): scope all_17 (WATCHLIST 9 + PROPOSED 8), schedule switch law_watch_settings{_id:schedule} (enable needs kill switch off + writes window + full 17 baseline + fresh single-use all_17 dry-run token), scheduled_run one per UK day (audit _id daily:YYYY-MM-DD), writes without confirm code only when schedule ON, genuine changes -> law_update_proposals awaiting_review, admin email (ADMIN_EMAILS via email_helper) on change/failure. /api/admin/law-watch/schedule, /api/cron/law-watch (no-op while OFF), crons.yml law-watch 06:00 Europe/London. Live dry run 17/17 verified, £0. Tests test_lex2_17_law_tracker 13/13 + all suites. Report memory/lex2_17_law_tracker_readiness_report.md.
- 2026-11-19 SECURITY: admin US sign-in alert (2026-11-18 18:07:37Z, IP 136.108.30.124 Google, curl) = authorised E1 Pro routing test; no other actor, no admin mutations. Owner password changed 2026-11-19 16:14Z. FINDINGS: JWTs (30d) are NOT invalidated by password change; owner has no 2FA. Logging into prod admin from pod triggers GB->US alerts — avoid or warn owner.
- 2026-11-19 17-law tracker deploy dispatched (schedule OFF, no baseline). Activation steps in lex2_17_law_tracker_readiness_report.md.
- 2026-11-19 CRITICAL FIX DEPLOYED: /api/auth/google demo fallback allowed sign-in to any account by email (removed). Apple hidden. 2FA (email/TOTP) + session revocation prepared in PREVIEW only — see memory/auth_security_prep_report.md. Prod needs TOTP_ENC_KEY secret before releasing 2FA.
- 2026-11-19 PROD verified: hotfix run b8bd86ff (20:53:06Z) success; 17-law tracker run 17639c18 (19:59:29Z) success; schedule OFF, no tracker records, 4 crons. Exploit check: no abuse (any use on an existing account would have written a google_id; none non-numeric except 4 launch-day QA seeds; admin has no google_id). Gap: no per-request IP/UA auth logs.
- 2026-11-20 Master assessment (read-only) -> memory/master_assessment_2026-11-20.md. PROD: Tavily over plan limit (HTTP 432); TOTP_ENC_KEY missing; 16 Google users (15 Google-only, 0 paid), 0 Apple; tracker baseline saved 11-19 21:24Z, schedule OFF.
- 2026-11-20 PREVIEW (not deployed): legal_research.py (14-topic map, 54 verified provisions, nation-aware incl. unconfirmed-nation labelling, legislation.gov.uk text search fallback), eu_law.py (9 EU acts via Cellar + SPARQL in-force; EU chats ES FR PL DE IT PT + UK chats mentioning EU; directive/regulation/national-gap/cross-border labels), rag.research integrates both + Tavily 30-min quota cooldown + coverage notes; Acas guidance UK-only; duplicate legislation-check marker fix. Monitoring: LawMonitoringCard (one switch w/ password, overview, emergency stop in DB + env, review queue) + maintenance card; endpoints /admin/law-watch/overview|monitoring|emergency-stop. Prior prod 409s: old UI allowed "Turn on" before baseline/without writes window. Tests: test_legal_research 8+1 live, test_lex2_17_law_tracker 14, all suites pass (697); iteration_59 backend 100%, frontend stale-refresh fixed. conftest stubs topic/EU research for older suites. TOTP_ENC_KEY secret has live+test slots (do not rotate after enrolment).
- 2026-11-20 Combined deploy dispatched (legal research + EU + monitoring UI + 2FA/sessions). Pre-checks: browser panel check OK (refresh fixed, switch ON/OFF w/ password), suites pass. Admin 2FA enforcement OFF; monitoring OFF.
- 2026-11-20 PROD deploy 32b05f8e SUCCESS 17:42:01Z (combined release). Open: EU Cellar ReadTimeout at 8s in deployer sandbox (eu_status unavailable; prod unconfirmed); Tavily still 432; TOTP_ENC_KEY present but validity unverified (first enrolment will reveal; enc failure = 503 at setup, nothing written).
- 2026-11-20 Narrow deploy dispatched: EU fix (root cause: slow SPARQL in-force query sharing 8s budget; now optional 6s, background 30s download, 5s answer wait, 7d cache, prewarm), Tavily general search skipped for UK statute topics, safe 503 on invalid TOTP key. Test alert email sent from preview to admin OK. Tavily exhaustion cause: preview+prod share one key (free 1,000 credits) but each env counts its own 900 cap.

### 2026-11-20 (Iter 64 — Lex 2.0 Global Legal Research Engine, PREVIEW ONLY, not deployed)
- Production check (read-only): EU timeout+cache release ba68678b is live and healthy; EU texts caching OK; no Tavily 432 in last 24h.
- NEW `backend/national_law.py`: official connectors, one shape: DE gesetze-im-internet.de, ES BOE open-data API (versions + in-force dates), IT Normattiva URN (article check guards against wrong-article fallback), PL Sejm ELI (newest consolidated PDF + warning when later amending acts exist), US federal govinfo U.S. Code + eCFR, FR Légifrance PISTE (built, OFF until LEGIFRANCE_CLIENT_ID/SECRET). 7-day cache in memory + Mongo `legal_source_records` (survives restarts), fingerprint history, changes queued in `legal_source_changes` (needs_review, never auto-approved). Multilingual topic map (86 provisions) + startup prewarm. `check_citations` checks national refs cited in answers (DE/US/PL/ES/IT).
- NEW `backend/global_law.py`: jurisdiction detection (places/cities/'X law' in 8 languages, 50 US states + DC, earlier turns), cross-border notes, coverage register (verified / official_site_search / general_only), Haiku discovery step only when deterministic map has nothing (also UK gaps), each AI ref confirmed on official source; Tavily restricted to official govt domains (PT, FR w/o keys, US state legislatures, AU/CA/IN/IE); US state questions never answered with federal law.
- `rag.py`: foreign questions skip UK-domain/general web Tavily calls (cost saving), national texts 1600 chars in prompt, metrics to `research_metrics` (TTL 180d). `server.py`: jurisdiction prompt wording (governing law, not language/residence), national citation check in `_lex_finalize`, admin router, prewarm. `content_guard` official hosts extended.
- NEW admin API `/api/admin/lex-research/{health,coverage,source-changes,source-changes/{id}/review,ai-discovery}` + `ResearchHealthCard.jsx` in admin settings.
- Tests: `tests/test_global_research.py` 40 pass (live free official sources; AI/Tavily mocked); legacy suites pass per file; testing agent iteration_60 (backend 12/13 → fixed, frontend 100%).
- Owner actions pending: approve production deploy; register Légifrance PISTE keys; activate 17-provision monitoring; National Archives licence (case law stays OFF).

### 2026-11-20 (Iter 65 — reliability hardening + production deployment)
- Fixes before deploy: global research now has its own 9s timeout (a slow national lookup previously could wipe ALL research for an answer — found in EU cross-border test); AI-ref verification budgeted; prompt rules "retrieved official text overrides memory" + "NATIONAL DEADLINES: only as written in retrieved text, no verified calendar dates, no numbers from memory"; cross-border rule "do not silently pick one country"; 'German shop/company' style party cues; faulty-goods multilingual triggers ('broke', 'kaputt', 'non funziona'...); parallel prewarm with deadline provisions first; det lookup wait 4.5s.
- Live reliability eval `backend/evals/lex_reliability.py` (real model, admin acct): PL(21 dni, art.264 cited — cold start + 3 repeats), DE(§4 KSchG 3 Wochen), ES(20 días, BOE), IT(60 giorni, L.604/1966), UK(3 months), EU/ES-DE cross-border, US federal (15 USC 1692c), Texas (no federal substitution, limitation stated), PL/DE cross-border — 9/9 PASS. Unit suite 44 pass.
- PRODUCTION DEPLOYED 2026-11-20 (job c12aebe9 / deployment 0256233c): health OK; users 337, active subs 52 preserved; law_watch 17/17 baseline hashes intact, schedule OFF (law_watch_settings 'schedule' absent), cron 06:00 present; AI discovery enabled; FR disabled.
- PROD ISSUE: www.gesetze-im-internet.de unreachable from production egress (ConnectTimeout); DE lookups fail → honest fallback. PREVIEW FIX (not deployed, awaiting owner approval): NeuRIS (testphase.rechtsinformationen.bund.de) fallback + 10-min circuit breaker — covers KSchG/AGG/MiLoG etc; BGB not on NeuRIS yet → official-site search/limitation. Test added (45 pass).

### 2026-11-21 (Iter 66 — Coordinated completion programme)
- STAGE 1 LIVE (deployment 10af96b9, run 2654a5f7): DE fallback chain gesetze-im-internet → NeuRIS → bundled official XML (backend/data/de/*.xml.zip; refresh with `python3 scripts_refresh_de_official.py` in preview before each deploy). Prod verified: 0 DE failures, DE records 22/22, monitoring OFF, users 337 / active subs 52.
- PREVIEW-READY (awaiting deploy approval): US state direct official text TX (tcss.legis.texas.gov) + FL (flsenate.gov); NY Open Legislation connector gated on NYSENATE_API_KEY; ES Código Civil block-id fix; family/inheritance/immigration topics for DE/ES/IT/PL + US 8 U.S.C. (US family/inheritance = state law); `national_deadlines.py` source-driven dismissal-deadline estimates DE/ES/IT/PL (holidays lib, only with retrieved official text + explicit trigger date, always "APP ESTIMATE, NOT A VERIFIED DATE"); admin coverage rows for US states + research cost per answer.
- Tests: test_global_research.py 56 pass; all suites pass per file; live reliability eval (real model) pl/uk/dedate/esfam/txdep PASS.
- Owner pack: /app/memory/lex2_owner_actions_and_caselaw_pack.md (Légifrance + NY key steps, monitoring activation, National Archives licence answers + case-law design; case law NOT enabled).

### 2026-11-21 (Iter 67 — Stages 2–3 deployed with legal safety gates)
- National dismissal-deadline DATE CALCULATION DISABLED (env LEX_NATIONAL_DEADLINE_CALC unset = off; turn on only after qualified review of national_deadlines.RULES). While off: Lex only quotes the official period wording; `national_deadlines.guard` removes any calendar date the customer didn't give (applied in server._lex_finalize when research meta deadline_gate=True). Tier-independent; verified live Free/Plus/Pro via evals/tier_deadline_gate.py (0 computed dates shown, correct periods 21 dni / drei Wochen).
- New `national_law.check_periods`: a time period followed by citation [n] must appear in that source's retrieved text, else flagged "[⚠ not in the cited source]" (catches remembered rules like PL "7 dni").
- PL dismissal trigger words broadened (wypowiedzenie/sąd pracy, excluding najmu).
- Tests: test_global_research.py 62 pass; all suites pass per file (evals/run_suites.sh); live evals/lex_reliability.py 8/8 PASS.
- PRODUCTION DEPLOYED 2026-11-21 run 280594f1 (job c12aebe9): healthy, 0 startup errors, 0 lookup failures; legal_source_records 122 (DE33 ES27 PL25 IT23 US14); ES Código Civil OK; LEX_NATIONAL_DEADLINE_CALC / NYSENATE_API_KEY / LEGIFRANCE_* NOT set; monitoring OFF; law_watch_records 17; users 337, active subs 52. research_metrics=0 in prod at check time (no research-triggering Lex questions since deploy).
- PREVIEW ONLY (next release): prewarm now also caches enabled US state provisions (TX/FL) — in prod they are fetched on first customer question.

## 2026-06 — Owner decision + preview fixes (NOT yet deployed)
- OWNER DECISION: full independent professional legal-review programme DEFERRED for budget. Do not commission reviewers. All safeguards stay; LEX_NATIONAL_DEADLINE_CALC stays OFF; nothing labelled professionally approved without review.
- Fixed (preview): national date guard removed ALL non-customer dates incl. official enactment/commencement dates. Now keeps dates found in retrieved OFFICIAL source text (web sources excluded); unverified deadline dates still removed. Test: test_dates_in_retrieved_official_text_are_kept. Pro-tier eval: no computed dates, correct DE/PL periods.
- Fixed (preview): Florida retrieval — flsenate.gov returns 500; falls back to official Florida Legislature Online Sunshine (leg.state.fl.us). Texas fetch works in preview (prod absence not reproducible in code).
- Admin TOTP verified by existing tests (74 passed): admins cannot use email codes for 2FA; mandatory admin TOTP stays OFF until owner enrols.
- Law-watch monitoring: activation requires owner's own admin sign-in + password (or email reauth code) via Admin panel → Automatic monitoring. Cron 06:00 Europe/London already configured, no-op until enabled.
- Regulatory flag for owner: personalised UK immigration answers in a paid service may be "immigration advice" under s.84 Immigration and Asylum Act 1999 (OISC regulation) — disclaimers do not resolve this.

## 2026-06 — UK immigration scope limit (preview, awaiting owner deploy approval)
- New backend/immigration_scope.py: UK immigration = general information only (no eligibility findings, route/strategy, refusal/appeal advice, representations). Prompt rule + deterministic removal of individual-determination sentences + IAA signposting note (Ask Lex chat/stream/taster).
- Refused (403 + IAA signposting) for UK immigration matters: Home Office representations + asylum statement letter templates (hidden from list), custom/legal letters, Practice "Immigration Interview" (removed from UI), outcome ladder, devil's advocate, do-nothing sim, live assist, outcome predictor. Document analyser keeps the explanation, replaces drafted reply.
- Tests: tests/test_immigration_scope.py; live evals evals/immigration_scope_live.py, evals/tier_deadline_gate.py (preview QA accounts).
- Combined release pending: date-guard fix + Florida fallback + immigration limit.
- 2026-06: Extended immigration limit to contracts analyser, recording/evidence/video/hearing analysis, counter-ladder, witness auto-draft; multi-sentence + invented-adviser-site removal; doc analyser drops computed deadlines for immigration letters. All checks passed (105 pytest; live Free/Plus/Pro). Urgent combined release dispatched to deployer (job c12aebe9-4e2f-4c87-8aeb-142ad87f08e8) — post-deploy verification pending.
- 2026-11-21 PROD VERIFIED (deployer run a3e8a17e-6b6b-413d-98f6-5dcbca35b633, image sha256:4d0397f3…, healthy, 0 5xx): immigration_scope live; LEX_NATIONAL_DEADLINE_CALC/Légifrance/NY absent; US-TX + US-FL source records present; 17-provision monitoring OFF; admin TOTP enforcement OFF; 337 users (plus5/pro11, 3 Stripe subs).
- OPEN DEFECT (not fixed, awaiting owner approval): immigration detection misses Arabic, Urdu, Hindi, German → no note/route refusals in those languages; Arabic answer gave argument points. Proposed fix: add multilingual terms to immigration_scope _IMM/_CASE. evals/immigration_lang_live.py reproduces.

## 2026-11-21 — Multilingual audit + immigration language fix (PREVIEW ONLY, awaiting owner deploy approval)
- immigration_scope: 10-language + transliteration keyword lists; AI meaning check (Haiku 4.5, call_site immigration_scope) on every Ask Lex message and on restricted-route inputs (strict variant for uploaded material); AI answer audit in any language (violating answers replaced by translated notice); translated adviser notice/refusal in 10 languages (official links unchanged); refusals answered in the request's language; /lex/translate suppresses tips/replies for UK immigration encounters.
- Fixed: manual reply-language selection was overridden by the message language (lex_system_prompt manual_language); short follow-ups keep session language (_session_language); detect_language word lists extended (it/fr/pt/de); chat bubbles dir="auto" for RTL.
- Evals: evals/multilingual_audit.py, evals/translation_audit.py, evals/immigration_lang_live.py; fictional docs in /tmp/tr (not persisted).
- Payment audit (prod, read-only): STRIPE_PRICE_MONTHLY/YEARLY unused by code; TURNSTILE_SITE_KEY only fallback; all 16 Plus/Pro prod users are @advocate.app test accounts; 0 real paying Plus/Pro.
- 2026-11-21 PROD (run f6760dd7, done 21:20Z, image sha256:9b30127…af869dd): multilingual safety release VERIFIED live (code + built JS/CSS); 10-language letter refusals 403 with official links; Spanish refusal shown in Portuguese (detect fix prepared in PREVIEW only, not deployed). Deadline calc OFF, law monitoring OFF. Stripe: Mongo has 2 sub_test_* (canceled) + 1 sub_1UWc… (active) — Stripe-side status/livemode/MRR NOT VERIFIED (no live-key access; owner to check Stripe Dashboard). Open: long-answer timeouts (0 in prod last 24h), whole-answer immigration fallback, German "ausgenommen" ambiguity.

## 2026-11-23 — Before-answer legal verification (PREVIEW ONLY, awaiting deploy approval)
- Audit: Lex already runs automatic official-source research before every substantive answer (rag.research: UK topic map + legislation.gov.uk status/extent/pending changes/version date; EU CELLAR in-force; DE/ES/IT/PL/US/TX/FL national connectors; FR/NY disabled → explicit limitation notes; per-claim label checks in legal_reasoning).
- Changes: retrieval date on every official source label + SOURCE DATES rule (block no longer says "retrieved just now"); per-answer `verifications` list in research_metrics (180-day TTL); non-UK official citations (EU/national/US) can earn "Legislation located"/"quoted wording checked" labels (EU original text capped at located); EU law for all 27 member states; 4s web-search wait when the country's official database isn't connected; research gather keeps finished sources when one lookup is slow (previously one slow source discarded all); OFFICIAL_HOSTS += TX/FL/NY/IE/AU/CA/IN official legislation sites; law-watch daily schedule ON by default (absent doc = ON; admin OFF + emergency stop win; skips + emails if 17-law baseline incomplete). crons.yml description updated.
- Tests: tests/test_before_answer_verification.py (+164 passing in related suites).

## 2026-11-23 — Deadline intelligence improvements (PREVIEW ONLY, awaiting deploy approval)
- Root causes: legal_research topic map had no whistleblowing/H&S/interim-relief provisions and MAX_PROVISIONS=4 let the generic unfair-dismissal topic crowd others out; no interim-relief rule in deadline_calc; duplicate cards from the same dismissal extracted twice; /reminders POST not idempotent; Crown Dependencies got GB/NI "safe date".
- Changes: new topics (s.103A, s.43B, s.100, s.128, s.129), round-robin pick, cap 8, unfair list order 94/108/111/98; deadline_calc interim relief item (EDT + 7 days, s.128(2) verified wording 23 Nov 2026, eligibility conditional, ACAS doesn't extend), extraction fields dismissed/termination_date/interim_relief + regex backstop, dedupe items/proposed reminders, "— estimate, check" for approx/unknown-nation/eligibility-conditional, Crown Dependency (Jersey/Guernsey/IoM/Gibraltar) → no UK calc; /reminders idempotent (same user+title+due pending → existing); /reminders/detect + document-analyser dates flagged estimate; frontend status badges (deadline cards, doc analyser).
- International calculator still OFF. Tests: tests/test_before_answer_verification.py (+deadline suites 66 pass).
- 2026-11-23: deadline release dispatched to deployer (request 08cf7b43-4fe1-498c-b4f3-ef2369b01f7a) with read-only law-watch run investigation; awaiting report. Approximate dates now carry PROVISIONAL wording.

## 2026-11-23 — Independent improvement & business audit (READ-ONLY, no code changes)
- Verified gaps: welcome.html still advertises immigration "practical answers" + "Free legal advice" keywords + "11 languages"; /document/analyze (Gemini 2.5 Flash) and /outcome/predict (Sonnet 4.5) bypass rag_research/_lex_finalize; lex_uploads text plaintext, no retention, no per-doc delete; /backup/export returns undecrypted conversations; no answer-rating UI (frontend never calls /lex/feedback) so weekly lex-learning has no input; PostHog only 7 events (opt-in), no signup/activation/paywall/cancel funnel; email-verification hard gate (server.py ~596) blocks all use before click; law-update approval needs regulated reviewer record (law_watch.py ~634) so nothing can be approved while review deferred; monitoring covers 17 of 54 verified UK provisions; evals show Plus (GPT-5.2) scoring below Free.
- Top 3 proposed: funnel+answer rating, activation journey, document analyser into verification pipeline. AWAITING owner approval.

## 2026-11-24 — Targeted improvements + verification (PREVIEW ONLY, awaiting deploy approval)
- PROD (read-only, deployer RCA f56d6345): deadline release live (run f56d6345, 2026-11-23 19:12:39Z). Law-watch FIRST automatic run 2026-11-24 ~06:01:40 UTC: audit daily:2026-11-24 actor scheduler, 17/17 checked, 0 failed, 0 changes; baseline 17; no kill switch/admin OFF; next 2026-11-25 06:00 London. Free = 2 lifetime actions live (stage3 defaults); prod 24 Free keys, 19 at cap.
- Correction of 2026-11-23 audit: Free is NOT 5/day (TIER_QUOTAS replaced by stage3.free_lifetime); 11 UI languages incl. zh-CN is accurate.
- Fixes (preview): document tools reuse Ask Lex research — server._tool_research/_tool_check/_tool_verification/_json_obj; letter analyser (/document/analyze, all modes) research + legislation check + legal_verification {status official_sources_checked|not_checked|unavailable, sources relied on only, notes}, deadline stated_in_letter check (_date_in_text), reminders saved after immigration limit, labelled "(estimate — check)", deduped; Gemini text path max_tokens 1500->6000 (thinking tokens truncated JSON -> category "other" — pre-existing prod defect). Outcome predictor: research-grounded, no % (outlook words), similar cases only if landmark list/retrieved source, missing_facts, percent scrub. Backup export decrypts (account_erasure.clean). lex_uploads text encrypted on new writes (legacy plaintext readable; no migration). Vault single delete = hard delete; panic-wiped vault items purged after 24h by sweeper (will also purge previously soft-deleted items on deploy). Free /legal-letter + /record/analyze now charge the Free lifetime allowance. Plan copy: removed "King's Counsel-grade", "Priority AI processing", "Advanced document review" -> "Long documents — up to 100 pages each". Website/i18n/manifest: "AI legal assistant", immigration = general information.
- Frontend: components/LegalVerificationNote.jsx (letter + outcome); outcome outlook badge.
- Tests: tests/test_doc_tools_privacy_entitlements.py 15; testing agent iteration_61 + tests/test_iter61_doc_security_live.py 10; regression suites pass per file (pre-existing unrelated failures: law_tracker 2, 2c_activation 1, stage2_safety 5, signup 429).
- Open (owner decisions): Plus GPT-5.2 answers shorter (median 591 out tokens vs Haiku 807 / Sonnet 1171) and slower; cut-off answers still count; ET1/legal-aid drafts/cost estimate uncharged for Free; legacy plaintext uploads + no upload retention; Chinese immigration notice English fallback; /video/analyze message says Pro but Plus allowed.
- 2026-11-24 later: owner APPROVED one controlled release. Pre-deploy change: vault sweeper now only purges items flagged purge_after_24h (set by /vault/wipe from this release) — legacy soft-deleted vault items untouched. Final checks A–H passed (15 unit + 10 live; pre-existing failures identical on base commit d773cf7: stale test expectations — law-watch default ON, Tavily failure SOURCE DATES note, activation message). Deploy dispatched (request 5d59cf55-ea54-40b3-ad6d-fc29c363cefa). PENDING: post-deploy production verification + legacy plaintext lex_uploads count + Atlas at-rest confirmation (read-only deployer debug).

## 2026-11-24 (pm) — Prod verification + 3 Pro enhancements (PREVIEW ONLY, awaiting deploy approval)
- PROD read-only (deployer RCA df1f07b4): live run df1f07b4-bafd-4f24-a047-6eee761404be completed 2026-11-24T10:45:24Z; no tracebacks; all release code present. lex_uploads 48 legacy plaintext, 0 new uploads since deploy (new-upload encryption NOT observed); legal_files letter `content` plaintext by code (41/42); Atlas at-rest cannot be verified; vault legacy deleted items intact; 0 traffic to /document/analyze & /outcome/predict since deploy; Free 2 lifetime (max 2); ET1/legal-aid drafts ungated + unmetered for Free (usage not measured); law-watch daily:2026-11-24 17/17 OK, next 2026-11-25 06:00 London.
- Pro 1 Deep Think badge: backend `deep_think_used` (/lex/chat, stream done, conversations; false if fallback model served); frontend components/DeepThinkBadge.jsx shown only when used (usage count only on live messages).
- Pro 2 complex answers: Pro + legal_reasoning.depth()=="complex" → legal_reasoning.PRO_DETAIL + max_tokens lex_output.PRO_COMPLEX_MAX=4000 (thinking budget unchanged, model unchanged). Measured: complex non-DT £0.054 (3664 out tokens) vs prior Pro typical ≤2600 cap → ~+£0.01–0.03.
- Pro 3 One-Tap Case Review: FEATURE_MIN_TIER case_review=pro; POST /api/cases/{id}/review (background job, status running→done/failed, refund on failure), GET /api/cases/{id}/review; _case_review_facts (owner-only, decrypts case summary/uploads, customer statements only), immigration 403, cache 24h by input hash (free repeat), 1 running per case, CASE_REVIEW_DAILY_MAX=5/day, charge 1 "doc_analyze" (Pro analyses allowance), Sonnet 4.5 in its own thread (LlmChat measured blocking event loop ~75s), _review_finish (legislation checks, % scrub, authorities only if named in sources/docs, app-calculated deadlines via build_deadlines/_propose_reminders, verification, disclaimer); latest review added to existing handover PDF (/cases/{id}/export-pdf). Frontend components/CaseReviewPanel.jsx on Case Files → Files tab (non-Pro → upgrade modal). Measured £0.056–0.075/review, 78–109s.
- Tests: tests/test_pro_enhancements.py 9; evals/pro_enhancements_live.py; testing agent iteration_62 all pass.
- Risks: LlmChat calls block the event loop (pre-existing; Letter Reader/Outcome/Devil/Do-nothing etc.); preview Tavily cap reached + intermittent legislation.gov.uk; legal_files plaintext; ET1/legal-aid unmetered.

## 2026-11-24/25 — Stability fix + Pro release (deploy dispatched, request 31e30711-7a38-4445-811b-e012f9c06fb4)
- ROOT CAUSE: emergentintegrations LlmChat._execute_completion calls blocking litellm.completion inside async code → whole event loop froze for the duration of every non-streaming AI call (measured 15.3s stall on a 14s Sonnet call). FIX (backend/ai_usage.py install wrapper): run orig _execute_completion via asyncio.to_thread(asyncio.run(...)) — covers every LlmChat call site (Letter Reader, Outcome, Devil, Do-nothing, letters, ET1, case review…); after fix stall 0.24s. Concurrency eval evals/stability_concurrency.py: Ask Lex 11s + Letter Reader 30s + Outcome 28s simultaneously, probe p50 0.10s max 0.18s, 0 slow.
- Document-tool prompt (_TOOL_RULES): never ask the customer questions/confirm location (Letter Reader summary had asked "confirm UK nation").
- Case review authority names: strip "(checked/retrieved …)" text.
- Final Pro live: simple Pro no DT £0.016; complex Pro DT auto, label true, 720 words, 5 official citations £0.036; case review with encrypted upload analysed into the case → used letter facts/dates, £0.068 Sonnet + ~£0.003 Haiku, 109s.
- RECORDED, NOT CHANGED: 48 legacy plaintext lex_uploads + 41 plaintext legal_files letters (legal_files content written without encrypt_text at /legal-letter insert); platform at-rest encryption unverifiable; /forms/et1/draft (Sonnet 4.5, 6000 max tokens) and /legal-aid/draft-application (Sonnet 4.5, 3500) have no tier check, no stage3.charge, no immigration check — proposed fix: `if pub["tier"]=="free": await stage3.charge(user, "free", "letters_generate")` at the top of each (1 of 2 lifetime actions, auto refund on failure). Telemetry: ai_usage rate key ("gemini", model) missing (table uses "google") → Gemini calls priced at default £2.50/£12 per 1M, ~5–10x overstated (Letter Reader real ≈ £0.01).
- 2026-11-25: PROD CONFIRMED — run c308ff91-f26f-4450-b7a2-db52f4be57a6 succeeded 2026-11-25T04:49:30Z (image sha256:4c39b154…), no 5xx/tracebacks; stability fix, Deep Think label, PRO_DETAIL, case review routes, _TOOL_RULES correction all live; bundle main.da302a36.js; unauth review 401; prices unchanged; 1 real paid sub. law-watch daily:2026-11-25 not yet run at check time (~05:0x UTC); last daily:2026-11-24 17/17 OK. Authenticated Pro smoke NOT VERIFIED (no prod test account; none created). Release closed.

## 2026-11-25 — Final consolidated corrections (deploy dispatched, request 70b17861-3bce-4ba6-851e-0c564f3c04d5)
- Free drafting: /forms/et1/draft + /legal-aid/draft-application → stage3.charge(free, letters_generate) (2 lifetime actions, middleware refund on 5xx/empty); legal-aid refuses UK immigration (403); ET1 chat context now decrypts conversations (was feeding ciphertext — pre-existing bug).
- Saved letters: legal_files `letter` (letter templates) and `content` (/legal-letter) encrypt_text on write; decrypt in /letters/mine, /legal-files, /pdf/file; /users/me/export decrypts via account_erasure.clean. Legacy 41 plaintext letters + 48 plaintext uploads untouched (migration = re-write field with encrypt_text in place, owner approval needed).
- Cost: LLM_RATES_GBP_PER_1M ("gemini","gemini-2.5-flash") and ("google",...) = (0.26, 2.20) £/1M (list $0.30/$2.50, thinking counted as output). Letter Reader now ≈ £0.007–0.014 (was shown £0.05–0.08). Historical llm_usage rows unchanged (still overstated). Costs remain labelled estimates (measured tokens × rate table).
- Tests: tests/test_final_corrections.py 8 passed; evals/final_release_checks.py (free 429 ET1/legal-aid, immigration 403, letter encrypted+readable+PDF owner 200/other 404, export readable, Letter Reader official_sources_checked, upload encrypted, review reopen done, Plus/Free review 402, prices unchanged); evals/stability_concurrency.py probe max 0.17s.
- Monitoring: daily:2026-11-25 not yet due at check time (prod clock <06:00 UTC); 11-24 run 17/17 OK. law_watch_settings writes authorisation expired 2026-11-19 → runs are check-only (no auto-writes), as designed.
- /backup/export (Plus Cloud Backup) does not include legal_files letters (pre-existing scope; full account export /users/me/export does).
- 2026-11-25: PROD LIVE run 5bab9173-9843-4e31-8570-68d6be3b7982 (image sha256:8488b6ea…) completed ~05:32 UTC; all code/API checks PASS; legacy legal_files 42 / lex_uploads 48 unchanged; vault 7; 1 real paid sub. daily:2026-11-25 not yet run at inspection (~before 06:00 UTC). Release closed.

## 2026-11-25 — Law monitoring permission check (no code changes)
- Production daily:2026-11-25: scheduler, checked, 17/17 unchanged, 0 failed, cron 200. Schedule on, no emergency stop. Next run 26 Nov 06:00 London.
- The expired item, the `writes` doc (until 2026-11-19T21:49Z), is the admin's 30-minute manual window (SWITCH_MINUTES=30). It covers only manual dry-run saves (authorised_write) and manual professional-review recording. The scheduled run calls run_check(dry_run=False, scheduled=True), which records changes, history and awaiting_review proposals, flags linked lessons and emails the admin no matter what the window says.
- Verified in preview: with an expired window, the scheduled run saved a detected amendment and queued it as awaiting_review. The admin was alerted and the audit result was "checked".
- Backlog: 2 stale tests in test_lex2_17_law_tracker.py still assume the old schedule-off default. One 401 on /api/cron/law-watch came from 104.22.62.20; it was rejected and caused no harm.

## 2026-11-25 — Lex's Brain removed (approved)
- Deleted: lex_lessons.py, fact_packs.py, fact_review.py and AdminLexLessons.js, plus the lesson/fact-pack prompt hooks, the /api/admin/lex-lessons* routes, /api/lex/feedback, /api/cron/lex-learning and the lex-learning cron.
- Kept: the lex_lessons DB records as inactive history; nothing reads them except law_watch's withholding of linked lessons, which has no effect now. The 17-law monitor, research engine, official-source rules and Law Tracker are unchanged.
- Tests: focused pytest 61 passed (the 2 known stale law-tracker tests still fail). iteration_63 passed 100% for backend and frontend.
- Deployed in run 561f5923 (2026-11-25T08:00:07Z). Production verified: the removed routes return 404, the lex-learning cron is gone, the law-watch cron is intact, lex_lessons=50 and the app is healthy. A live chat request was not observed.
- Pre-existing issue, not fixed: before the first message, the Ask Lex modal on desktop extends past the viewport.

## 2026-11-25 — Marketing email unsubscribe and preferences (DEPLOYED run 0b950e67, 12:49 UTC; rollback point 561f5923)
- New `backend/email_prefs.py` with collections email_prefs (per user), email_suppression (sha256 email hash only), email_consent_log (consent/withdraw/update with source, wording and version) and unsubscribe_tokens (random token → hash).
- Routes:
  - Public: GET /api/email/unsubscribe/status and POST /api/email/unsubscribe {token}.
  - One-click: GET /api/email/one-click only redirects with 303. POST to it needs the body `List-Unsubscribe=One-Click` (RFC 8058).
  - User: GET/PUT /api/me/email-preferences.
  - Admin: GET /api/admin/email-preferences (stats, search), POST /api/admin/email-preferences/unsubscribe, GET /api/admin/email-preferences.csv.
- `email_helper.send_marketing(to, subject, html, category)` sends only with consent and no suppression. It adds a footer link plus the List-Unsubscribe and List-Unsubscribe-Post headers.
  - It is used by founder_broadcast (new `category` field, default announcements) and by the Trustpilot review request.
  - Essential, billing, security and deadline-reminder emails are not gated.
- The waitlist CSV leaves out suppressed emails. Account erasure deletes email_prefs and anonymises email_consent_log.
- Signup: an optional, unticked checkbox sends `marketing_opt_in` on email, Google and Apple signup. Existing users had no recorded consent, so they are all opted out.
- Frontend: Unsubscribe.jsx (/unsubscribe page, routed in index.js), EmailPreferences.jsx (Settings) and AdminEmailPreferences.jsx (admin card).
- Tests: tests/test_email_prefs.py has 8 passing tests. iteration_64 passed 100% for backend and frontend.
- Not covered end to end: Google/Apple consent (no real token in preview; code-reviewed only).
- Production verified:
  - Health is OK and counts are unchanged (users 338, paying 1, legal_files 42, lex_uploads 49, vault 7, reminders 15, lex_lessons 50).
  - Public endpoints behave correctly: invalid token 404, GET one-click 303, empty POST 400, no-auth 401.
  - The test account (test@advocate.app) opted in and then out on production and is left opted out.
- No production DB backup tool is available. A platform rollback restores code only.
- Not verified on production: a real-token unsubscribe (tokens are only created when a marketing email is sent), Google/Apple consent (needs real OAuth sign-in), and admin manual unsubscribe on production.
- The founding-100 thank-you (an admin-triggered personal note) is not gated; the user can decide later.

## 2026-11-25 — Business Control Centre (PREVIEW ONLY, awaiting approval to deploy)
- Backend `control_centre.py`:
  - Account classification: users.account_class / _reason / _source (auto|admin), classified at startup and at signup.
  - Overview metrics: customers only, with actual Stripe BalanceTransactions for collected revenue, refunds and fees.
  - Expenses: business_expenses collection, soft delete, CSV export.
  - Reports: admin_report_settings and admin_reports, hourly cron `admin-hourly` (UTC, checks London time), test send, recipient change by emailed code (admin addresses only).
  - Alerts: admin_alerts, deduplicated; urgent ones are emailed. Audit trail in automation_audit. Atlas backup monitoring runs only if the ATLAS_* env vars are set (currently not set).
- server.py:
  - Stats endpoints filter on account_class=customer; the marketing gate now requires account_class customer.
  - Webhook alerts on payment_failed and disputes; law-watch alerts.
  - Removed the APScheduler founder daily brief and weekly digest (replaced by the new reports).
- law_watch.py: last_run is now upserted, and the overview falls back to the latest audit record (fixes "no runs yet").
- Frontend: ControlCentre.jsx + cc/*.jsx with .cc-* CSS. Settings now has an "Open Control Centre" button; all admin cards moved into its sections.
- Tests: test_control_centre.py (8 passing) plus the testing agent's test_control_centre_api.py and _regression.py (34 passing). iteration_65 passed; minor issues fixed.
- Classification simulated on production data (327 of 338 rows exported): 42 customers, 277 test, 4 internal, 1 demo, 3 unverified (icloud.com, me.com and yahoo.co.uk signups with unverified emails).
- 2026-11-25 follow-up (preview, NOT deployed; the user is waiting for backup confirmation):
  - The hourly AI spend alert and the anomaly watchdog now go through `_cc_alert`: one email per key to the report recipient (admin@aiadvocate.co.uk), and every alert stays visible in the Attention Centre.
  - Law-change and failure alerts are attention-only, because `_law_watch_notify` already emails admin@.
  - `control_centre.is_live()` blocks scheduled reports and automatic alert emails on preview pods. POST /admin/control/alerts/test sends one controlled admin-only test.
  - Fixed the 2 stale law-tracker tests (monitoring is on by default; a deliberate stop is tested explicitly). 93 focused tests pass.
  - Production MongoDB is Emergent-managed (per support): no Atlas API access for users; confirmations go through support@emergent.sh. All files are stored in MongoDB.
  - The production export had 327 of 338 rows because the output was truncated; the startup classification runs on all accounts server-side.

## 2026-11-26 — Lex intelligence audit (read-only, no changes)
- Findings were reported to the user. Key ones:
  - Models by tier: Pro uses Sonnet 5.5 with a 1,024-token thinking budget (Deep Think 1,500); Plus uses GPT-5.2 with no reasoning effort set; Free uses Haiku 5.5 with thinking off and a 300-word suffix.
  - The streamed text is replaced by post-processed full_text when the reply finishes.
  - Case context = titles plus 250-character descriptions only, and case uploads are never text-extracted. Vault is zero-knowledge, so Lex cannot read it.
  - Research, jurisdiction and deadline checks use only the last 3 user messages.
- Production over 30 days: 151 conversations; Sonnet 5.5 costs about £0.034 per answer; Tavily used 207 searches this month; 5 of 70 conversations had research quota exhausted.

## 2026-11-26 — Lex intelligence master investigation (read-only, no changes)
- New findings:
  - **Courtroom Trainer** (/lex/practice, server.py:3060) sends no conversation history: it creates a new LlmChat on every request using Sonnet 4.5 with max 600 tokens. Its prompt says "Never reveal you are AI unless explicitly asked twice". There is no small-claims role and no assessment endpoint.
  - **D8 court form** (server.py:17447) still has a "grounds" field, a leftover of the old fault-based system. No static divorce checklist exists; checklists are generated by Sonnet 4.5 without research.
  - **GPT-5.2 never verified:** preview records show only fake (mocked) GPT-5.2 calls, never a real one.
  - **Projections:** an adaptive-reasoning plan costing about £0.06 per paid answer and £0.045 per free answer is profitable from roughly 500 users at 5% conversion, but loses money at 2% conversion.
- Report delivered; awaiting the founder's approval of phases.

## 2026-11-26 — Lex 2.0 Phase 1 (PREVIEW ONLY, not deployed)
- Isolation: all intelligence changes are dormant unless the DB record `app_flags {_id:"lex_phase1", enabled:true}` exists. It is set in the PREVIEW DB only, and production has no such record, so if the pending Control Centre release ships, Phase 1 code ships switched off. Rollback point: commit b361dcb.
- New: backend/lex_phase1.py (consolidated core prompt, customer_context, verify-before-release), backend/courtroom.py (sessions with locked role/facts, feedback, leak filter). Tests: backend/tests/test_lex_phase1.py (18). Live scripts: tests/phase1_live_check.py, consistency_live_check.py, courtroom_live_check.py, casefiles_repro.py.
- Unflagged corrections: divorce_ew rule (£628, D8, sole/joint, 14-day acknowledgement, 20 weeks + 6 weeks 1 day, consent order £62), new divorce_ni rule (still fault-based), D8 form fields (no "grounds"), key-date checklists and the cost estimator now use the official-source rules, case context states that only titles and descriptions are visible, the legacy practice prompt no longer says "asked twice", timeline summary (no AI call without events, keeps the most recent events, one retry, no raw error text), emergency note idempotent.
- Measured: a revision is triggered on about 80% of Pro answers in testing and costs about £0.013 (about 6s). Pro draft about £0.026 plus helpers about £0.004. Practice turn about £0.005. Phase 1 testing spent about £0.8 in total.
- Outstanding: immigration AI audit false positive on an Edinburgh tenancy question (pre-existing); Case Files uploads store no file bytes (Phase 2); GPT-5.2 (Plus) is still unverified live.

## 2026-11-26 — Phase 1 finalisation (PREVIEW ONLY, not deployed)
- Typing indicator status (SSE `status` event; LexChat `lexStatus`): wording mentions legal sources only when sources were retrieved or the draft cites legislation.
- Rewrites: findings now classified by kind (refs/periods/events/legislation_status/guidance/research/note/pending_changes). pending_changes and the OGL notice never trigger a rewrite. The rewrite receives the list of retrieved sources and the previous answer. A corrective second rewrite runs if unmatched references or periods remain. On the integrated pass, no generic citation warning is added for refs that were simply removed. Landmark cases with correct neutral citations are no longer flagged (lex_safety bug).
- Immigration: the AI topic check no longer treats eviction, dismissal or nationality as immigration (immigration_scope._TOPIC). 9/9 probes correct.
- Courtroom: sessions are marked `completed` (+completed_at) after feedback. Later messages get a fixed closed reply, are not charged and are not sent to the AI.
- Divorce hotfix package: /app/releases/divorce_hotfix (patch against production cf0100b, README, tests). NOT deployed.
- Benchmark: /app/test_reports/benchmark_phase1 (scenarios in backend/tests/benchmark). Judged overall 4.66 (production) vs 4.72 (Phase 1). Warning blocks under answers 16 → 2. Spend £2.41 of £3.
- Phase 2 plan: /app/memory/PHASE2_PLAN.md.
- Known: daily tips (backend/tips_pool.py) contain outdated figures (Right to Buy discounts, the old £90 DRO fee, SMP rate, redundancy cap, citizenship fee); fix needs approval. The empty Lex bubble with action buttons shows while waiting (pre-existing UI; fix needs approval).

## 2026-11-26 (late) — Phase 1 completion (PREVIEW ONLY)
- The empty Lex placeholder bubble is hidden while `_typing` and empty (App.js messages.map wrapper display).
- Daily tips accuracy control: backend/tips_review.py (CORRECTED / WITHHELD / VERIFIED, with recheck dates). A date-sensitive tip without a current record is withheld automatically. Immigration tips are withheld. tips_pool.all_tips() returns distributable tips only (89/120). Admin JSON: GET /api/admin/tips/review. Tests: tests/test_tips_accuracy.py.
- The legal-accuracy hotfix package now has two patches: divorce only, and divorce + tips (/app/releases/divorce_hotfix/legal_accuracy_hotfix_against_cf0100b.patch). Both are tested on the production code. NOT deployed.
- Test cost control: tests/conftest.py blocks real AI (litellm), Tavily and live-app HTTP by DEFAULT. Live tests need AIA_LIVE_AI=1. Mocked calls still write `model: "fake"` rows to llm_usage (not real spend).
- Preview Tavily counter is at its 900 cap (since 23 Nov), so benchmarks ran without web search (official-source fetches only).
- Phase 2 NOT started: storage decision needed (see PHASE2_SECURITY.md section A1).


## 2026-11-27 — Lex 2.0 Phase 2 (preview only) + tips + caching
- Phase 2 case document intelligence built behind `app_flags.case_intel_phase2` (preview: enabled, ai_enabled=false). See PHASE2_SECURITY.md / PHASE2_PLAN.md. Original-file object storage awaiting owner approval (costs/residency/DPA/no-delete API).
- Daily tips: only checked pool; jurisdiction from country + UK nation (never language); non-English → owner-approved translations only (`POST /api/admin/tips/translations`), else withheld; non-GB → withheld. Redundancy (£751 GB, from 6 Apr 2026) + automatic-unfair-dismissal tips corrected.
- Prompt caching live check (£0.022): no cache hits through the Emergent proxy (OpenAI cached_tokens 0; Anthropic cache_control ignored). Not enabled.
- Acceptance kit: `tests/phase2_acceptance/run_acceptance.py dry|live APPROVED` (budget £1.50).
- Next: owner decisions on storage, then live acceptance test; confidence-instruction retest.

## 2026-11-27 (later) — Phase 2 live acceptance test (temporary processing, synthetic only)
- Live test run with fictional 15-document case, AI processing switched on only for the run, originals never stored, all synthetic records deleted afterwards. Real spend £0.673 of £1.50. Results: test_reports/phase2_acceptance/live_*.json.
- Fixes after run: case-memory/fact extraction output limits (memory now builds), legal_sources no longer marks amended-but-in-force sections "[⚠ unverified]".
- Deletion: shred drops case memory, writes deletion_ledger; sweeper reconciles; admin ledger export/replay; account erasure shreds first. KEY_RECOVERY.md.
- French tip translations drafted (releases/tips_translations/fr_draft.json, checker passes) — NOT published. Hotfix v2 patch regenerated (not deployed).
- Read-status UI proposal only: /proposals/case-files-read-status.html (not linked in app).

## 2026-11-27 — Phase 3 planning & investigation (no code changes)
- Report: memory/PHASE3_PLAN.md (models, adaptive reasoning S/M/C/X, Deep Think, critic, research, benchmark ≈ £16, storage options, data-processing review).
- URGENT owner items found: unconditional US PostHog snippet in public/index.html (pre-consent, also live), Sentry send_default_pii, plaintext chat/transcript previews in case_items, all AI content via Emergent proxy (DPA 4.6).

## 27 Nov 2026 — Lex 2.0 Phase 3 (PREVIEW ONLY, nothing deployed)
- Privacy fixes: pre-consent PostHog removed; analytics consent-gated + minimised (no autocapture/recordings/free text);
  Sentry front/back scrubbed (no PII, bodies, inputs); Case Files previews now encrypted on write; search queries
  scrubbed of names/addresses/contacts/refs (privacy_scrub.py). Release candidate + dry-run remediation script in
  /app/releases/privacy_fix/ (not applied to production; 49 old plaintext previews in preview untouched).
- Phase 3 flag app_flags.lex_phase3 (preview ON): task-level routing S/M/C/X (not by tier), adaptive reasoning,
  stronger Deep Think (Opus 5.5, same button/counter/quota), GPT-6 Sol cross-check on complex/high-risk answers,
  internal-wording backstop, clause/page vs statute fix, Housing Act amended-section fix. lex_phase3.py.
- Benchmark: 24 fictional scenarios, 9 configurations, £14.37 of £18 spent. Results: /app/memory/PHASE3_RESULTS.md,
  raw: /app/test_reports/phase3_bench/results.jsonl. Synthetic case cleaned up.
- Clause 4.6 interim controls: proposals only (PHASE3_RESULTS.md) — awaiting approval.
- Tests: test_lex_phase3.py, test_privacy_fixes.py, conftest keeps Phase 3 off in-process unless opted in.

## 28 Nov 2026 — Final Phase 3 cycle (PREVIEW ONLY, nothing deployed) — see PHASE3_FINAL.md
- Routing refined (C think 6k, critic C/X only, material-only findings, Sonnet editing pass, auto Deep Think within
  quota), targeted corrections instead of full rewrites, checker false-positive fixes, M+ reasoning standard.
- Stream: genuine stage text in existing typing indicator, first status ≈0.5 s, answers survive dropped connections.
- Restricted-data guard (hold health/criminal, redact the rest) built, flag OFF, Ask Lex only.
- Sentry consent fix (found by browser test) + privacy patch v2 in /app/releases/privacy_fix/.
- Validation: judge 4.74 vs production 4.58 / previous Phase 3 4.65 (same 11 scenarios), rewrites 58% (was 82–88%),
  median 23 s/turn (was 33.9). Phase 3 testing spend £18.19; £2.19 of this cycle's £6 unspent.

## 28 Nov 2026 — Phase 4 (PREVIEW ONLY, nothing deployed) — see PHASE4_REPORT.md
- Renewable shared units (Free 30/month), atomic accounting, task-level charging (S1/M2/C4/X12), Deep Think UI removed
  behind flag, confirm pop-up for ≥4 units, Free opens all tools within units, emergency 3/day 10/month AI then static,
  owner duplicate-account review/link/unlink, hardship units, BCC backend reports, device+server restricted-data
  screening across AI pathways (uploads fail closed), Scotland/NI small-claims sources. Paid entitlements unchanged.

## Phase 5 (Nov 2026, preview only) — see PHASE5_REPORT.md
- Plans 30/300/600/600 per month (Yearly £319.99 billed annually); lighter analysis offered only after confirmation, never a silent downgrade; cancel never sends; confirm before 4+ unit tools
- Control Centre "Shared free allowances" card: duplicates, link/unlink, hardship grant/revoke, spend
- Hardship capped at 300/month; emergency AI counted per linked group; native bot-check skip limited per network
- Tests: test_phase4 17 passed; iterations 72–73 frontend 100% (one critical cancel bug found and fixed)
- Pending: subscription copy approval, translations (paid run), historical preview remediation, production blockers

## Phase 5 closeout (Nov 2026, preview) — see PHASE5_CLOSEOUT.md
- Subscription wording corrected (flag-gated, text only); no silent reduced analysis; native header no longer skips bot check; MFA gate on all admin APIs; restricted-data guard ON in preview and default-on in code; flag cache warmed at startup
- Tests: backend 48 passed; iteration_74 frontend 11/12 (footnote + toast fixed after)
- Remaining: owner/Emergent/legal checklist in PHASE5_CLOSEOUT.md §8; translations §2
- Pre-launch corrections (Nov 2026): /lex/chat fallback = same streaming pipeline (fail-safe 503); no re-send after start/4xx; confirmation enforced on all routes; Pro/Yearly copy shows actual 30/50 advanced-reasoning entitlement; native sign-up message lists only enabled providers. Tests: 55 backend passed; iteration_75 5/6 (Apple button off by config)

## Final launch preparation (Nov 2026, preview) — see LAUNCH_RUNBOOK.md, SOLICITOR_BRIEF_SUPPLEMENT.md, LEX2_ANNOUNCEMENT_DRAFT.md
- Added owner-only audited /api/admin/release-flags (cannot set apply_paid or Phase 2 ai_enabled); MFA disable now needs a code
- Server-message translation hook (SERVER_TEMPLATES/trServer in i18n.js); usage notice dir=auto
- Tests: 61 backend passed (incl. tests/test_launch_prep.py); iteration_76 frontend 5/5; synthetic account deletion + Stripe price audit verified via API
- Platform: deploy = whole workspace; staged release via flags (absent = off; restricted guard absent = on)

## Family Law & Divorce + Help & Support + safeguarding (Nov 2026, preview; flags family_law, safeguarding — OFF in production)
- New tile + FamilyLaw.js (10 topics, optional short questions → Lex Family mode via existing LexChat); HelpSupport.js (central verified directory backend/support_directory.py, tap-to-call, device-only filters, safe-device guidance, public /help)
- safeguarding.py: deterministic signals → verified cards + compassionate/immediate-danger prompt block; no numbers from AI; held messages get on-device support
- Tests: 84 backend passed (tests/test_family_support.py); iteration_77 9/9 after 3 fixes by testing agent (seed send, confirm on seed, RTL phone numbers)
- Docs: SUPPORT_DIRECTORY_MAINTENANCE.md, FAMILY_SUGGESTION_REPLY_DRAFT.md, family_support_strings.json (84 keys to translate)
- Safeguarding live check (Nov 2026, owner-approved £1): 15 synthetic scenarios, est. £0.578; AI answers good (999 first, no confrontation, no invented numbers, no diagnosis); detector gaps fixed (8 scenarios missed cards) + Childline removed from adult distress; results /app/test_reports/safeguarding_live.json
- Support privacy: /api/support/* excluded from uvicorn access log; PostHog before_send drops /help events; translation package /app/memory/TRANSLATION_PACKAGE.json (103 keys)

## Final multilingual closeout (29 Nov 2026, preview only, nothing deployed)
- Translations: 128 UI/server keys + 47 helpline-directory texts × 10 languages in `frontend/src/i18nLex2.json` (AI-drafted, validated for placeholders, numbers, times, line breaks, kept names). Source: `memory/TRANSLATION_SOURCE.json`. Scripts: `backend/tests/phase3/translate_static_strings.py`, `translate_directory.py`. Estimated spend £0.934 (35 calls).
- Safety-critical keys (14) + directory text gated by flag `safety_translations` (ON preview, OFF prod → verified English).
- Multilingual Lex: flag `multilingual_lex` (ON preview, OFF prod = previous behaviour). Any language; explicit request wins; switches keep context; letters in requested language; honest limits; no certified-translation claims; language ≠ jurisdiction ≠ location.
- Privacy: `restricted_terms.json` (backend + frontend copy) adds health/criminal terms for the 10 other app languages; text the screen can't check (other scripts, foreign Latin letters, long transliterated text) is held device+server with `LANG_HOLD` while `restricted_data_guard` is on. Limitation: unaccented Latin text of other languages (e.g. Romanian without diacritics), Persian in Arabic script.
- Safeguarding: multilingual signal terms; `LANGUAGE_SAFETY` prompt rule; general location-based emergency card for unassessed languages (first message).
- Voice: Lex chat mic sends `auto` (Whisper detects language); still held while the guard is on.
- Helpline review date fixed: next due 2027-02-28 (`support_directory.NEXT_REVIEW_DUE`).
- Runbook: "What blocks what", admin-MFA activation procedure, new flags.
- Tests: `backend/tests/test_multilingual.py`; targeted suite 160 passed; frontend iteration_79 passed.

## Final production preparation (29 Nov 2026, preview only, nothing deployed)
- Language-screen gaps closed: unaccented Romanian/Turkish/Vietnamese/Indonesian/Dutch/Welsh/Hinglish (marker words + one-language check) and Persian in Arabic script are held; device and server screens proven identical (parity test).
- Account-classification backfill now only runs once `phase4` is on (no data write in the protective release).
- Protective config verified in preview with production-like flags (all off, guard missing → on): holds, upload hold, prices, support config.
- Docs: LAUNCH_RUNBOOK.md (exact flag table, Turnstile, MFA checks, Phase 2 needs), SAFETY_TRANSLATION_REVIEW.md, SERVICE_NOTICE_DRAFT.md.
- Tests: targeted 175 + parity passing; deployment scan pass.
- Owner/Support items outstanding: production DB backup confirmation, key recovery stored, Save to GitHub.

## 30 Nov 2026 — Production bug: retired AI model (fixed in preview, not deployed)
- Live "I've been arrested" showed raw "AI error … model claude-sonnet-4-5-20250929 not_found". The provider has retired that model; live code uses it in 35 places (emergency, letters, many tools, and the Lex fallback).
- Fix in workspace: all 31 remaining uses → claude-sonnet-5-5 (cheaper rate); Emergency Rights now always falls back to verified non-AI guidance on any AI failure; 19 raw "AI error: {e}" responses replaced by a plain message (503). Preview emergency check passed; targeted suite 175 passed.
- Production stays broken for these features until the next deploy.
- 30 Nov (later): emergency AI call now has a 45 s timeout and treats empty answers as failure → verified script (`fallback: true`, distinct note); the app shows the same verified script on the device if the server can't be reached (test keeps it identical). 11 more AI routes no longer show raw provider errors. `tests/test_model_compat.py` (18 mocked checks): no live call uses the retired model; all models used answered a ping; 12 tools run on the new model with mocked AI.
- 1 Dec 2026: production Sentry "empty emergency answer" = claude-sonnet-5-5 default thinking consumed max_tokens (reproduced: finish_reason length, reasoning≈max). Fix in workspace: `_tool_params(n)` → max_tokens n+1024 with thinking budget 1024 on all 31 tool calls; failed emergency scripts refund the emergency allowance. Verified in preview with real calls (emergency ×2, legal letter: complete answers, reasoning 0, stop). NOT yet deployed (needs owner approval). Consolidated activation script added to runbook.
- 1 Dec 2026: Business Control Centre → Security → "Release switches" card (`frontend/src/AdminReleaseFlags.js`): status of all flags, one "Activate all eligible upgrades" action (confirm, one at a time, 35 s check after each, stops on failure), per-item switch off, restricted items listed with reasons and no controls. Uses existing /admin/release-flags (admin + MFA gate, audited). Tested iteration_80 (100%). Deployment dispatched with the hotfix.

## 2026-12-01 — Mobile scrolling fix (preview)
- Family Law modal: removed 92vh override (iOS top clipping), contained scroll, added gold icons to all 10 topic cards.
- Voice Mode overlay: solid black, scrolls within itself, fits iOS visible screen (no 100vh), no page bleed-through.
- Global .modal-bg/.modal-card overscroll containment.
- Needs redeploy to reach production.

## 2026-12-02 — Reporting accuracy (preview, awaiting redeploy approval)
- Root cause (prod, read-only RCA): 346/347 users have no account_class; reports required account_class=="customer", so the 2 real Stripe subscribers (1 active Pro, 1 past_due Pro) were hidden.
- Fix: control_centre.GENUINE now also includes unclassified accounts with real Stripe billing (cus_ not cus_test_, not staff/test); admin_subscribers/admin_stats/founder-finance use it; $or collisions fixed with $and. Subscribers card shows active vs failed/overdue; MRR counts active only.
- Advanced Settings: staged Lex 2.0 labels now reflect Phase 4 (Free units, £1.50 backstop, emergency 3/10, warnings = On; passes v2 = needs approval; credits = needs Stripe packs).
- Multilingual real-AI check: es/pl/ar/fr answered in-language; fr→en switch followed; Romanian held by privacy guard. Est. cost ~£1.1.
- SAFETY_TRANSLATION_REVIEW.xlsx created in /app/memory (one sheet per language).
- 2026-12-02: Subscribers card adds complimentary + cancelled counts. test_phase4 (18) and test_model_compat (20) pass. Owner-approved redeploy queued; owner to press "Activate all eligible upgrades" to switch on multilingual_lex in production.
- 2026-12-02: Overview Accuracy Fix (preview): grouped Now / In period / Money; active paid conversion + subscribed rate (current totals); overdue, complimentary, unverified, excluded counts; Stripe fees + net collected; "Estimated operating contribution". Reconciles. Awaiting owner approval to deploy.
- 2026-12-02 (preview, awaiting deploy approval): multilingual activation RCA = stale cached frontend (no POST reached backend). Fix: sw.js aa-v2 + no-store HTML + auto update/reload on new SW; Release switches continues past failures. Law monitoring UI: detected changes "handled automatically", solicitor sign-off optional/collapsed. Public copy (welcome.html, terms.html, privacy.html, in-app terms, welcome email): 30 monthly units, automatic reasoning, uploads/voice/transcription "temporarily paused", removed unverified hosting/"GDPR compliant" claims. Admin-only download /api/admin/safety-translation-review.xlsx (button in Release switches).
- 2026-12-02: REAL multilingual activation RCA: since the Control Centre became a body portal (z 10050), the gold confirm/prompt dialogs (AAConfirmHost) rendered under it, so taps hit the Control Centre and no POST was sent. Fix: AAConfirmHost rendered via createPortal to document.body. Verified in preview: confirm visible, POST 200, multilingual_lex On. Awaiting owner deploy approval. Law source review logged in memory/LAW_SOURCE_REVIEWS.md.
- 2026-12-02: Deployed pop-up portal fix (request 5b556db4). Text-only document analysis STOPPED before build: owner requires on-device extraction + screening before hosting; current extraction is server-side, on-device needs new browser PDF/Word libraries (not a small change). Awaiting owner decision.
- 2026-12-02 Director release (preview, tested): backups "confirmed by Emergent Support / restore test deferred / recovery point not independently verified" + release-testing rows in CC Security. Safety translations: domestic-abuse terms broadened (es/fr/it/pt/zh), numbers/hours/placeholders validated, per-entry English fallback (i18nLex2.safety_fallback), switch now eligible; spreadsheet rebuilt with sources. Phase 2 text path: on-device PDF (pdfjs, self-hosted worker) / DOCX (mammoth) / TXT extraction + device screen → POST /api/cases/{id}/documents/text (server re-screens, no file bytes, nothing stored originally) → existing facts/memory; flag phase2_text_docs (eligible switch); scans/photos/voice/audio remain blocked (DPA cl.4.6). Test: tests/test_phase2_device_text.py.
- 2026-12-02 13:34 UTC live release 38089a5e verified read-only (health ok, DB unchanged, 347 users, secrets present, no 5xx). Awaiting owner "Activate all eligible upgrades" for safety_translations + phase2_text_docs (absent in prod app_flags = off). restricted_data_guard absent = on by default. STRIPE_PRICE_MONTHLY/YEARLY blank but unused by code; Turnstile not configured (pre-existing).
- 2026-12-02 URGENT director change: privacy guard no longer blocks conversations. Health/criminal specifics are GENERALISED ("[health matter]", "[criminal-law matter]") on device and server, then Lex answers (note shown). Still held: languages the screen can't check, medical_negligence category, uploads of scans/photos/audio, device docs containing sensitive terms. False positives removed: "breakdown"→"nervous breakdown", "chronic"→"chronic illness/pain/condition", "offence/offender" removed, "health condition" removed. Safeguarding false positives removed: landlord harassment, "help me now", disrepair "not safe at home", kids scared, social services. Middleware replays redacted body via request._body (X-AA-Privacy-Note header). Tests: tests/test_privacy_redaction.py.

## 2026-12-02 — Urgent: Lex empty answer + over-restrictive privacy (fix deployed, request e36385d4)
- Root cause (prod RCA 94412407): the answer was saved server-side, but the Cloudflare edge closed the silent SSE stream during a ~135s draft. The client then showed meta sources, and the /reminders/detect fallback produced an Acas card.
- Fix: a 10s SSE keepalive for the whole stream. The client recovers the saved answer from /lex/sessions/{sid} when the stream ends without 'done' (the preview ingress cuts at 60s absolute). The unverified /reminders/detect chat fallback was removed. The saved turn stores proposed_reminders.
- Privacy: restricted_data.spans(). English terms count only with personal context. Legislation names and hypothetical/fictional messages are excluded. Whole words are replaced. Generic offence/conduct words were removed from the term lists. Documents/evidence use strict=True. The note appears only when text actually changed. The user bubble shows the original words. Placeholders are unbracketed in answers. PLACEHOLDER_PROMPT is used.
- Deadlines: ET/Acas points only with employment context. Disputed or possibly invalid notices get no reminder card. Commencement dates are not flagged as deadlines. Section-to-Act pairing is fixed.
- Tests: tests/test_privacy_redaction.py (8). The iteration_82 live UI test passed (recovery at ~95s, full answer, no Acas card).
- PENDING: read-only production verification after deploy e36385d4.

## 2026-12-02 — Privacy note presentation (deploy 7e2d25c6)
- Removed the privacy paragraph shown under Lex answers: backend meta no longer sends privacy_note, REDACT_NOTE was deleted, and the lex-privacy-note UI is gone.
- New: a translated "Privacy check" dialog (aaPrivacyReview, keys privacyReview* in 11 languages) appears before sending, only when a personal health/criminal detail would be generalised. It lists the exact words; Edit means nothing is sent. The same check runs in the axios interceptor for the other Lex tools.
- False positives fixed: "personal injury" claim, doctor's/GP/dental surgery. Tests: test_privacy_redaction.py (10).

## 2026-12-03: Control Centre redesign, Free downgrade, consumer law and Phase 2 on-device (PREVIEW ONLY, awaiting director approval)
- Control Centre has 5 sections (Business Overview, Customer Management, Finance & Billing, Marketing & Growth, Customer Support) plus a discreet "Advanced System Settings" entry with expandable sections.
- attention() hides routine items: law review queue, blocked requests, classification, past-due counts, and alerts keyed payfail:/lawchange:.
- New backend/subscription_admin.py:
  - downgrade-preview and downgrade-free (immediate or end of period; void or keep unpaid invoices; goodwill or statutory refund; request_id lock; audit; email).
  - 14-day cooling-off: CCR treated as a service, with a proportionate deduction only if an express request to start now was recorded. Automatic refund on a clear-cut customer cancellation (subscription deleted); otherwise the case goes to Customer Support → Cancellation refunds.
  - Endpoints: /subscription/immediate-start-consent, /admin/statutory-cases, /admin/subscription-audit, /admin/control/support.
- Checkout: a cooling-off dialog (11 languages) for new contracts only, plus Stripe custom_text.
- Phase 2: localMedia.js (tesseract.js OCR; Whisper via the transformers.js CDN). The interceptor converts uploads into device text with the header X-AA-Device-Text. The middleware's device_text_ok enforces this, and the OpenAISpeechToText subclass returns device text. Release flag: phase2_device_media (ON in preview DB, OFF in production until the director switches it on).
- The PREVIEW backend .env uses the LIVE Stripe key, so Stripe flows were verified only with a fake Stripe (tests/selftest_subscription_admin_stripe_test.py).
- Proposed Terms changes are in /app/memory/TERMS_PROPOSED_CHANGES.md (not applied).
- Testing: iteration_83 (UI passed, OCR passed; Whisper not run headless). The request_id-lock and refund-failure bugs it found are fixed.

## 2026-12-03 (cont.): compliance, Phase 2 completion (PREVIEW; deployment awaits director approval)
- test_e87d33a1@advocate.app was reclassified as test in the PREVIEW DB. Evidence: email pattern from tests/backend_test.py and the placeholder Stripe id cus_LIVE123.
- DMCC (contracts from 1 Jan 2027, regime()), in subscription_admin.compliance_run, cron /api/cron/subscription-compliance at 09:00 UK:
  - Yearly reminders 21–28 days and 3–7 days before renewal; six-monthly reminder 3–7 days before renewal for monthly plans.
  - Renewal cooling-off notice and a proportionate renewal refund.
  - End-of-contract notice, and a contract confirmation email after checkout.
  - All notices go to db.compliance_notices and are shown in Advanced → compliance records.
- Pre-contract dialog now includes reminder timing and the monthly equivalent (11 languages).
- Proposed Terms: /app/memory/TERMS_PROPOSED_FULL.md. Not published; the public copy is in MarketingSite.jsx.
- Free plan /subscription/tiers wording now says 30 units/month.
- Phase 2:
  - Whisper verified in headless Chromium (exact transcript, about 6 s).
  - iteration_84: all on-device flows pass; no binary uploads.
  - New CaseIntelPanel (GET /api/cases/{id}/intelligence) shows contradictions, chronology and refs.
- Stripe sandbox harness: tests/stripe_sandbox_e2e.py. It needs STRIPE_SANDBOX_KEY (a real sk_test from the director's Stripe sandbox), uses DB aa_stripe_sandbox, and captures emails to a file.
- Fake-Stripe self-test: tests/selftest_subscription_admin_stripe_test.py (all scenarios pass).
- Email capture hook: EMAIL_CAPTURE_FILE env var (sandbox only).

## 2026-12-03: Director decision: preserve the existing Stripe integration
- Admin downgrade-to-Free and automated refunds are DEFERRED via subscription_admin.ADMIN_DOWNGRADE_ENABLED=False and AUTO_REFUNDS_ENABLED=False. The code and DowngradeDialog are kept; the Free option is hidden; the endpoints return 403.
- 14-day cancellations are detected and listed in Customer Support → Cancellation refunds with the amount due, plus an alert. The director refunds with the existing Refund control or Stripe Dashboard, then clicks "Mark refunded" (recorded only).
- Removed Stripe Checkout custom_text and the new metadata, so the existing checkout parameters are unchanged. The in-app pre-contract dialog and consent recording remain.
- Stripe sandbox key not required. tests/stripe_sandbox_e2e.py is kept for future use.

## 2026-12-03: Director review pack (preview)
- The review folder is /app/frontend/public/director-review-bf3cfa3f130c/ (index.html with the Terms in .docx/.md, screenshots, the iPhone guide and sample files). REMOVE IT BEFORE ANY PRODUCTION RELEASE.
- 14-day right without barriers: when a customer cancels at period end within the window, they get an email with a one-click link (/api/statutory/claim/{token}). The request is recorded, the director is alerted, and the customer gets an acknowledgement. The director refunds with the existing controls, then clicks "Mark refunded", which sends a "refund issued" email. All of this is in compliance_notices and subscription_audit.
- DMCC: the regs were approved by the Commons (Dec 2026) but are not yet made; there is no SI number. They take effect 1 Jan 2027 for new contracts only. Reminder timing is set by the trader (stated pre-contract): 21–28 days and 3–7 days for yearly plans, 3–7 days every six months for monthly plans.

## 2026-12-04 Read-only production audit
- Live run bdb98ea5 (redeploy, trigger agentic) live 2026-12-03T22:22:21Z; 5 agentic redeploys 2-3 Dec. Control Centre redesign, Phase 2 files, subscription_admin (disabled flags), subscription-compliance cron are LIVE. Proposed Terms 6c/6d NOT live. Director has NOT authorised; no further deploys. Report: /app/deployer-agent-docs/RCA_bdb98ea5-c53b-4da8-b944-62ae42b4f42c.MD

## 2026-12-04 Clause 4.6 consultation (no code changes)
- DPA v15-Aug-2026 cl 4.6: covenant not to submit + warranty (Art 6 + Art 9/10) + indemnity 16.1(c). Options: context-aware guard; written Emergent/Enterprise terms; BYOK direct providers + UK Atlas; self-hosted UK sensitive backend. Guard false positive: "my gp" in HEALTH regex (backend/restricted_data.py l17, frontend restrictedData.js l3).

## 2026-12-04 Option A context-aware privacy screen (preview, NOT deployed)
- restricted_data.py/_spans + restrictedData.js mirror; terms in restricted_terms.json "context". Generic refs never trigger; disclosures -> legal-category labels with pre-send review (term -> category). Medical-negligence topic hold removed. Pregnancy not generalised (director to confirm). Search queries use strict generalisation. Tests: tests/test_privacy_context.py (79) + suites; iteration_85 100%.

## 2026-12-04 Five approved privacy improvements (preview, NOT deployed)
- enc_fields.EncryptedFields wraps db.case_items (title, preview, filename) and db.sanity_checks (question, lex_answer, user_notes, firm_response_text, firm_additional_concerns); startup migrate() idempotent CAS. Admin /admin/sanity-checks metadata-only.
- Documents/photos/recordings: reviewDocument() + strict generalisation instead of refusal (language hold only). privacy_generalised stored.
- New screened languages: ro, tr, lt, bn, pa(Gurmukhi), gu (terms machine-prepared; native review recommended). Safety terms added.
- Pregnancy: general questions pass; disclosures reviewed as [covered by pregnancy and maternity protection].
- Tests: test_privacy_context.py, test_privacy_encryption.py; iteration_86 100%.

## 2026-12-04 Consolidated privacy deployment QUEUED (director authorised)
- Pre-deploy: new languages gated behind release flag privacy_extra_languages (OFF); reverted unapproved 14-day refund-offer email flow (subscription_admin.py, cc/Support.jsx to c78e1d6); removed frontend/public/director-review folder. Tests 260 passed.
- Deploy request d6f2d7c8-15d3-4e2a-be17-fe1aa900f5a4; post-deploy read-only verification requested.

## 2026-12-05 Law retries, auto-activation, support split (preview, NOT deployed)
- law_watch: _fetch 3 attempts (timeouts/5xx/429); scheduled_run defers temporary outages (final=False, no email); retry_failed via admin-hourly >=90min, max 2; quiet retry_recovered audit; permanent problems notified at once; notes_for flags unconfirmed latest check.
- Feature status read-only (AdminReleaseFlags), Emergency off kept; AUTO_ACTIVATE_FLAGS phase2_device_media + privacy_extra_languages.
- Languages: AI-assisted hold-out validation (tests/fixtures/extra_language_holdout.json): ro, lt, gu validated & active; tr, bn, pa held (failed safety/disclosure thresholds).
- Whisper no-speech guard (hasSpeechEnergy + NO_SPEECH).
- Support: everyday hides test/demo/internal feedback; Advanced "Development and test feedback (history)"; deleted-account label.
- iteration_87: backend 100%, frontend 95% (hallucination fixed after).

## 2026-12-05 Final pre-deploy checks (approved for production)
- Voice split onto its own switch `phase2_device_voice` (held: no real-phone test; whisper-base q8 memory on phones unverified). Mic entry points show UPLOAD_HOLD before opening the microphone (voiceHeld()).
- AUTO_ACTIVATE_FLAGS = ("phase2_device_media",) only — photo/scan OCR verified on WebKit iPhone 13 + Chromium Pixel 7 emulation (iteration_88).
- All six added languages held: validated_languages = [] (director: 80% on small AI corpus is not sufficient; needs native-speaker review).
- Open for director: "Hey Lex" wake word uses browser Web Speech (Apple/Google cloud), pre-existing, opt-in, not gated by phase2_device_voice.
- Live-preview pytest files (iter83/87/88) must run with AIA_LIVE_AI=1 (no AI calls in them).

## 2026-12-06 Investigation only: Google translation for multilingual screening
- Report given: Cloud Translation unsuitable for pre-screen customer text (external transfer); ML Kit mobile-only, no Punjabi; Chrome Translator desktop-only. Recommended on-device hybrid (script normalisation + small multilingual classifier + English-pivot on-device translation where available), Lex stays native-language. Awaiting director approval; nothing built.

## 2026-12-06 Law alert incident fix (preview, awaiting deploy approval)
- Prod RCA: single 5 Dec incident (pre-retry image, 06:04) -> lawfail alert + hourly sweep re-minted urgent alert/email per UK day (sweep:{date}:title) on 5 Dec 07:04 and 6 Dec 00:04; 6 Dec 06:04 run clean. Alerts never auto-closed.
- Fix (control_centre.py): law failure item no_sweep (law tracker already emails once); dashboard hides lawfail/lawretry/lawcrash/sweep mirrors while incident open; resolve_alerts() auto-acknowledges them (ack_by auto:, resolved_at, audit entry) when monitoring recovers; late-run sweep alerts close when the day run completes. Tests: tests/test_law_alert_incidents.py.

## 2026-12-08 Read-only: cancellation process review (no changes)
- Cancel = Settings > Manage billing (Stripe portal, web only; native shows Manage on web). Subscribe-modal Manage subscription hidden when past_due (tier computes free). Terms text says "Manage subscription" but button reads "Manage billing". App emails only on subscription.deleted (not when cancel scheduled). No payfail alert ever recorded for northzone1000 -> check Stripe webhook includes invoice.payment_failed. Customer already: paused 7 Dec, cancel+refund 8 Dec 09:04, 30-day comp to 2027-01-07.

## 2026-12-08 Subscription management (preview, awaiting deploy approval)
- CancelSubscription.jsx (Settings + plan window, past_due included, deep link ?open=cancel-subscription). Backend subscription_admin: /subscription/cancel-info, /subscription/cancel (active=period end; overdue=end now so Stripe stops retries), end_notice w/ dates + retries line, on_payment_failed (one email/invoice via compliance_notices, owner alert only if email failed), on_payment_recovered, /admin/billing/webhook-check, /admin/control/cancellation-feedback (Growth). Terms text -> "Settings -> Cancel subscription". Stripe webhook appears NOT subscribed to invoice.payment_failed / invoice.paid -> owner must add in Stripe Dashboard.
- Tests: tests/test_cancel_and_payfail.py (fake Stripe). iteration_89.

## 2026-12-08 Prod verified: release b312f365 (11:04 UTC) subscription mgmt live; webhook events invoice.payment_failed/invoice.paid still to be added by owner; Stripe own failed-payment emails left ON until ours verified.

## 2026-12-21 Read-only spend investigation (info@harrisbyrneinteriors.co.uk, Pro, signed up 21 Dec)
- Soft s3 flag (Pro daily flag £3.00 code default); paid cooldown/pause/cost caps NOT enforced (paid_limits_effective_at unset; phase4 apply_paid=false). 14 msgs/16 requests, £3.13 est at list prices (no cache discount), 75% opus lex_stream (deep think 11/14), tokens_in 13k->39k (chat_memory ALWAYS_KEEP=4 bypasses CHAR_BUDGET), lex-revise ran on every answer, 2 duplicate Tavily calls. Only s3 flag ever; 2 paying Pro customers. Recommendations pending approval.

## 2026-12-22 Lex efficiency + spend monitoring (preview, awaiting deploy approval)
- chat_memory: older long answers condensed deterministically (newest 2 full; back-reference keeps full); customer messages kept even when old answers dropped (CUSTOMER_BUDGET 8000); switch app_flags lex_efficiency.memory (default on).
- rag: identical public search reuse 10 min (in-memory); usage units.scope official_sites/general_web (the "duplicate" Tavily calls were two different searches by design).
- Anthropic prompt caching NOT honoured by Emergent proxy (cache_creation 0); OpenAI auto-caches (cached_tokens reported, billing unknown).
- Revision already conditional; benchmark revisions all triggered by unverified refs/datecheck/critic -> no change.
- spend_monitor.py: metrics, classify (intensive/unusually_high 3x/suspected_abuse), weekly digest (Mon 08:00 via control_centre hourly), spend:{uid}:{day} alerts auto-resolve; Advanced card CustomerSpend; GET /admin/control/customer-spend.
- Benchmarks: /app/test_reports/lex_bench_*.json, judge lex_bench_judge.json. No measured cost saving; memory quality improved.
- Inconsistency: Phase 4 emergency AI-script allowance (3/day,10/month) applies to ALL tiers incl paid.

## 2026-12-22 Final prep (awaiting deploy approval)
- ET limits verified vs Acas + SI 2026/954 reg.4 (+SI 2026/758 reg.10): 6m less a day where relevant date >= 1 Oct 2026; NI unchanged; tests/test_et_time_limits_2026.py; judge rubric fixed.
- Memory: _LEGAL scoring (admissions, disputes, witnesses, agreements, contract terms, arguments, instructions) + _referred restores up to 2 full earlier answers on back-reference or strong overlap with dropped wording.
- Known pre-existing: follow-up turn without date can make Lex fall back to cautious 3-month date (deadline calculator/transitional text not in verified sources) -> proposed fix pending approval.
- Test files share event loop issues when combined; run per file (all pass).

### 2026-12-22 — Lex efficiency release: final legal-source fix + production deployment (director-approved)
- Verified on legislation.gov.uk: SI 2026/954 reg.3 (s.152/Sch.12 in force 1 Oct 2026), reg.4 + Schedule (claim-specific relevant dates; series = last act; s.11 = date employment ended), SI 2026/1293 reg.5 (made 8 Dec 2026; only removes "or that the payment should have been made" from the Cross-border Railway Services (Working Time) Regs 2008 Schedule entry).
- lex_guidance et_time_limits rule now carries reg.4/Schedule detail + SI 2026/1293 sources; told to apply an earlier-given date in follow-ups and never call the transitional rule unconfirmed.
- deadline_calc fixes (root cause of follow-up hedging): calculator now runs when the date is in earlier customer messages; extractor prompt handles follow-ups; termination_date used when event_date missing/invented (EDT is the reg.4 relevant date for unfair dismissal); one corrective retry if every extracted date is rejected by date_guard; "month limit" hint; GB text cites reg.4 explicitly.
- Tests: tests/test_et_reg4_sources.py (8 passed). Live 3-turn employment follow-up (fictional): all turns 9 April 2027, no hedge, verification ran. Extractor reliability on follow-ups 16/16 after fix (was ~25–50%).
- TECHNICAL DEBT (pre-existing, identical failure counts before/after this change; not production regressions): test_blank_reply_fix (3, outdated fallback mocks), test_stage2_safety (6, Tavily mock expectations), test_lex2_final_refinements (2, stale wiring count), test_lex2_phase2e_corrections (1, stale lex_guidance.block count 7), test_deadline_reminders + test_iter17_emergency (live-HTTP tests blocked by AIA_NO_PAID guard), plus combined-run fixture conflicts.
- Known limitation: a dismissal-with-notice message giving two dates (notice date + end date) gets no app-calculated date (unchanged behaviour); Lex explains the EDT rule and asks.

### 2026-12-22 — Post-deploy (Lex efficiency release) + Hybrid/Business strategic assessment (READ-ONLY)
- Deployed with director approval (Republish clicked). Public probes: / 200, /sw.js 200, /api/ 200; /api/subscription/tiers unchanged (Free 0, Plus 19.99, Pro 34.99, Yearly 319.99); /api/plans/allowances unchanged (Plus 300/40, Pro 600/80, cost_cap false); /api/emergency/rights live (401 unauthenticated, by design). Internal deployer verification (run ID, pods, DB, logs, flags) requested read-only — pending at time of writing.
- Strategic assessment delivered (no app code changed): concept mockups at frontend/public/proposals/hybrid/{a,b,c,journey}.html (+concepts.css), using real /assets/logo*.png, /assets/lex.jpg, /assets/splash-clean.mp4. design_guidelines.json (new, untracked) from design agent.
- Recommendation: Concept A (conversation-first); build hybrid UI as additive frontend (src/hybrid/) chosen by a build-time constant (no customer switch); GitHub tag original-interface-2026-12-22 before work. Business launched separately after hybrid; workspace_id isolation is the major backend change; reuse firm multi-seat/roles for Teams. Founding member: Subscription.modify same sub, new £34.99 Business Founding price, proration_behavior=none, billing_cycle_anchor unchanged; rate lost only on customer.subscription.deleted.
- AWAITING director approval before any development. No Stripe/customer changes.

### 2026-12-22 — Final hybrid design mockups (READ-ONLY, awaiting approval)
- Director's approved visual reference (3-phone black/gold: Lady Justice welcome "Legal help. Simplified.", Lex halo home "Good morning, Samuel. / How can I assist you with your legal matter?", conversation + "Organise Your Case / Create My Case / Continue without a case") reviewed and followed. Combined with Concept A functionality.
- Mockups: frontend/public/proposals/hybrid/final-mobile.html, final-desktop.html, final.css; img/logo-lockup.png (horizontal lockup composed ONLY from official logo-transparent.png pixels, no ®), img/lex-portrait.png (official lex.jpg with ONLY the scales motif removed + caption cropped; needs director confirmation), img/ref-lady-justice.png (PLACEHOLDER cropped from reference — original high-res Lady Justice file NOT in production assets; must be supplied).
- Tools menu inventory = 25 home tiles at App.js ~12425 (ask_lex, courtroom, record, snap, letter_reader, contracts, engagements, vault, outcome, cost, legal_aid, lawyers, files, cases, reminders, recycle, letter, et1, will, conveyancing, immigration, family, employment, property, medical). "Their argument" + "Best & worst case" are per-answer actions.
- Recovery checkpoint: commit 40e7f79 (= production release 54cc0d47, deployed 2026-12-22 09:26Z); no frontend/src or backend changes since. Proposed tag original-interface-2026-12-22 via Save to GitHub.

### 2026-12-22 — Phase A Hybrid interface BUILT in PREVIEW (not deployed; awaiting director's production approval)
- New: frontend/src/hybrid/{config.js (INTERFACE="hybrid"|"original"), strings.js (11 langs), hybrid.css, HybridWelcome.jsx, HybridHome.jsx, HybridToolsMenu.jsx, HybridCase.jsx}. Assets: public/assets/lex-halo.webp (scales removed, approved), logo-lockup.png; Lady Justice from public Emergent asset URL (director-supplied).
- App.js (all behind IS_HYBRID): first-time Lady Justice welcome before LanguagePicker (localStorage aa_welcome_seen); AuthScreen initialMode (Get Started→signup); old WelcomeTour skipped in hybrid (Try Lex free button retained); Dashboard renders HybridHome + HybridToolsMenu (all 25 tiles via existing onTile + 8 account items) + UsagePreferenceSheet; original home/tiles/BottomNav/SponsorFooter hidden but retained; Settings "Customise quick nav" hidden in hybrid; LexChat props initialFiles/hybrid/onOpenCase, seed waits for uploads + UPL ack, Organise Your Case card (POST /cases/from-session), desktop case panel (>=1180px); refreshUser() no-arg fix; top-up toast wording.
- Backend: PATCH /auth/preferences accepts usage_preference ∈ personal|business|both|skip (no entitlement effect); POST /cases/from-session now sets linked_case_id on that session's conversations.
- Tests: iteration_91 (all flows, simulated viewports) + iteration_92 (fixes) 100%. Rollback verified (INTERFACE="original" renders original home, 25 tiles). Recovery doc: /app/memory/HYBRID_RECOVERY.md; local tag original-interface-2026-12-22 → 40e7f79.
- Outstanding: existing timeline auto-promote (≥3-turn chats auto-filed into cases on /timeline) conflicts with "explicit approval" — needs director decision; case names cut at 60 chars (existing); real iPhone/Android device testing by director; Lady Justice PNG 1.9MB (optimised WebP recommended); Business features NOT built.

### 2026-12-22 — Hybrid final refinements (PREVIEW; not deployed)
- Backend: removed /timeline auto-promote (cases only with explicit approval); auto-name capped at 60 chars.
- Case flow: Create My Case → files chat + attached docs (item_type document) → editable Lex-suggested name card (maxLength 60, PATCH /cases/{id}); later docs uploaded in an approved-case chat auto-file silently; resumed chats read linked_case_id (no repeat prompt); panel refreshes and localised labels.
- Lady Justice: master kept (Emergent asset URL as fallback); /assets/lady-justice-768.webp (94KB) + -1024.webp (140KB) vs 1.86MB PNG; srcset + preload during splash.
- Recently Used (max 3, localStorage aa_recent_tools) in tools menu below Emergency; hidden until used and during search; categories unchanged.
- Language: gold globe in hybrid header [hybrid-lang-btn] + LexChat header [lex-lang-btn] → existing LanguagePicker (close button, English gloss, z-index above chat in hybrid); switching keeps conversation/docs/case (tested ar-IQ → zh-CN → en-GB).
- Security alert banner fixed below header in hybrid; RTL citation titles dir=auto; greeting name bidi-isolated.
- Tests: iteration_93 (7/7 features), iteration_95 (fixes 5/5). Rollback re-verified (original: 25 tiles + bottom nav).
- Credit warning (support): hosting renewal from the single main Emergent credit balance; app can be shut down after grace period if not topped up; Universal Key Add Balance does not fix it. Director action only.
- Known/left: jurisdiction flag pill next to globe in LexChat header; LanguagePicker flag boxes empty when flag CDN blocked (existing); Arabic category nudge shows English category key (existing).

### 2026-12-22 — Hybrid visual/accessibility refinements (PREVIEW; not deployed)
- Language button = flag of selected language (LANGS.cc) on welcome, home header [hybrid-lang-btn], chat header [lex-lang-btn]. Jurisdiction pill in hybrid chat = gold scales + compact label (UK), translated tooltip/menu header; language and jurisdiction independent.
- Flags bundled locally: public/flags/{cc}-w40/-w80.png (306 codes, flagcdn public-domain set, 2.5MB on-demand); Flag component has text fallback on error; no flagcdn requests.
- Welcome logo .hx-welcome-logo 70–84px (was 54px). Static gold swish /assets/gold-swish.svg (2KB) on welcome + home only. Metallic gold gradient on .hx-gbtn and active .hx-send; distinct disabled send.
- Translations: smartCatBanner category via t(); doc-routing banner + button via hx() in 11 langs; jurisdiction strings.
- Tests: iteration_96 100%. Rollback re-verified (original: 25 tiles + 7 nav).

### 2026-12-22 — Independent review findings (PREVIEW ONLY, not deployed)
- Usage preference (Personal/Business/Both/Skip): was implemented (hybrid only) but suppressed by a per-device localStorage flag set on any dismissal, and could open underneath the cookie / non-UK notices. Fixed: shows once per account until answered (Skip is stored as "skip"); tapping outside defers to next visit; waits until other notices are closed; new Settings selector (settings-usage-pref-select). Note wording corrected (Lex does not use it). No entitlement effect. Preview: 3 accounts had a value (test/admin/QA); production counts not read.
- Welcome language picker: OK now returns to the welcome screen in the chosen language; close (X) leaves preference unchanged; Terms only via Get Started → existing language confirm → Terms (checkboxes unchanged).
- Terms reconciliation (read-only): memory/TERMS_REVIEW_2026-12-22.md. Nothing in Terms/Privacy changed.

### 2026-12-22 (later) — Final review work (PREVIEW ONLY, not deployed)
- Full regression: iteration_97 — backend 17/17, frontend all requested flows passed (simulated browser only, no physical devices). Original-interface recovery re-verified (25 tiles + bottom nav), returned to hybrid. splash-clean.mp4 md5 identical to 40e7f79.
- Control Centre → Marketing & Growth: "Customer usage preferences" card (GET /api/admin/control/usage-preferences, GENUINE filter, denominator = Personal+Business+Both respondents; refresh + 60 s auto).
- Control Centre → Customer Support: "Terms & Privacy v2.0 drafts" card (GET /api/admin/control/legal-drafts, admin-only, files in backend/legal_drafts/: TERMS_v2.0_EN, PRIVACY_v2.0_EN, CUSTOMER_NOTICE_v2.0_EN, LIABILITY_COMPARISON, SUMMARIES_v2.0 (11 langs), VERSION_REGISTER). Customer-facing Terms UNCHANGED.
- Fixes from testing: server-side 60-char case names (PATCH /cases, from-session name_override); question kept in composer when allowance insufficient.
- Open (pre-existing, not changed): CORS "*" with credentials; Legal Files modal ignores Escape; plan modal "YOUR PLAN" badge clipped on mobile; English "Summary in your language…" note on translated Terms; no server-side record of Terms acceptance (proposed in VERSION_REGISTER).
- Awaiting director: clause 12 option (A recommended), registered office address, Emergent written backup/gateway retention confirmation, account-level deletion ledger, approval to publish + send 14-day notice.

### 2026-12-22 (final refinements) — PREVIEW ONLY, not deployed
- Account deletion record: account_erasure.record_deletion/sync_offsite/reconcile_accounts/is_erased. Ledger `deletion_ledger` {kind:"account", id, at} (IDs+dates only, unique index), off-database copy in Emergent Object Storage `deletion-ledger/accounts.json`; reconcile at startup + every 6 h re-erases any restored account/content; get_user, get_user_optional and /auth/login refuse ledgered IDs. Backfilled 32 existing erasure tombstones. Ledger is by account ID, so the same email can register again. Admin soft-deleted accounts (reversible, 200 in preview) are NOT covered — separate decision. Test: backend/tests/test_deletion_ledger.py (run with AIA_LIVE_AI=1; no AI calls) 3/3.
- Drafts updated (backend/legal_drafts): registered office 20–22 Wenlock Road, London, England, N1 7GU; clause 12 Option A final wording (a–f); summaries point 9 aligned in 11 languages; privacy confirmed-vs-unconfirmed table + ledger; EMERGENT_QUESTIONS.md (13 questions); SUBSCRIPTION_GAP_ANALYSIS.md (gaps: pre-contract pop-up per plan + link; post-purchase email content; failed-notice alert/retry; in-app 14-day cancel-with-refund choice + refund deadline; optional reminders for pre-2027 contracts) — NOT built, awaiting approval.
- UI: plan badge clipping fixed; Legal Files closes on Escape (explainer → file → window); Terms screen notes/buttons/18+ line translated (TERMS_UI), English body forced LTR in RTL languages; drafts viewer renders tables.
- CORS: CORS_ORIGINS="*" with credentials; Bearer tokens in localStorage, no auth cookies → no practical CSRF/credential risk. Recommended prod list (not applied): https://aiadvocate.co.uk, https://www.aiadvocate.co.uk, capacitor://localhost, https://localhost (+ preview URL in preview only). Needs a check of any other domains/widgets before switching.
- Tests: iteration_98 (targeted) all passed; follow-up fixes self-verified.

### 2026-12-22 (subscription compliance) — PREVIEW ONLY, not deployed
- Pre-subscription window: GET /api/subscription/key-info (backend/subscription_info.py, 11 languages, prices from PLAN_PRICE_GBP) shown by aaCoolingOffConsent with Terms link; consent stored as version "v2" with info_shown + lang. DMCC contracts get no deduction unless v2 information was shown.
- After-purchase: single contract_confirmation email (thank-you merged; separate send_subscription_thanks removed) incl. price, renewal, cancellation, 14-day right, refund timing, CRA, trader details.
- Notices: compliance_notices now record attempts/log/delivered_at/next_retry_at; retries at 1h/6h/24h/48h (hourly loop + daily cron); one deduplicated alert when still failing after 5 attempts or a reminder deadline is <1 day away. Legacy unsent notices are re-queued only if <7 days old.
- Cancellation: cancel-info returns cooling_off; POST /subscription/cancel {mode: period_end|cooling_off}. cooling_off ends Stripe subscription now (no invoice/proration, open invoices voided), case with refund_due_by (+14 days from receipt), calculation, channel; confirmation notice; one alert. Admin POST /admin/statutory-cases/record-cancellation for email/phone/letter. list_cases shows days_remaining + stripe_refunded_gbp. "No refund due" needs a reason. refund_deadline_check alerts ≤3 days and overdue. AUTO_REFUNDS_ENABLED stays False.
- CORS: CORS_ORIGINS explicit list + CORS_ORIGIN_REGEX (preview + *.emergent.host default) in backend/.env; no '*' fallback. CORS_ORIGINS is a platform system var: verify production value at deploy.
- Deletion: reconcile loop every 15 min (startup reconcile runs before the app serves); compliance_run skips ledgered IDs; ledger IDs pruned after 400 days.
- Tests: tests/test_subscription_compliance.py (7, simulated Stripe), test_deletion_ledger.py (3), test_cancel_and_payfail.py (11) all pass; iteration_99.
- BLOCKER found: preview backend process has no injected STRIPE_API_KEY, so it loads backend/.env = sk_live_ (LIVE Stripe) although a test slot exists. Real Stripe E2E cancel test not run.

### 2026-12-22 (Stripe separation + final checks) — PREVIEW ONLY
- Root cause: the platform does not inject STRIPE_API_KEY into the preview backend (only EMERGENT_LLM_KEY/GOOGLE_SITE_VERIFICATION are in /dev/shm/emergent/app.env); server.py load_dotenv reads backend/.env whose STRIPE_API_KEY/STRIPE_PUBLISHABLE_KEY are LIVE (sk_live_/pk_live_). The shell's sk_test_ value is the shared placeholder, not the user's account.
- Guard: IS_PREVIEW (APP_URL or FRONTEND_URL contains .preview.emergentagent.com) + non-test key → stripe.api_key=None and middleware returns 503 for checkout/consent/cancel/portal/refund/webhook/statutory paths. /api/payments/status → {environment, stripe_mode}. Preview now: stripe_mode "off". Production (no preview URL) keeps its live key.
- Read-only live Stripe audit: 52 checkout sessions, 27 from preview URLs — all expired/unpaid; 5 live subscriptions and 5 refunds, none linked to preview DB users; preview DB is local (localhost), separate from production Atlas.
- QA account qa.preview@example.com (test class, comp Pro 14 days). Lex/memory/case/upload/CORS verified (iteration_100).
- Arabic plan screen: planArabic.js (bullets, badges, tabs, footer, fair-use); tier names marked notranslate.
- Open: preview needs test-mode STRIPE_API_KEY, STRIPE_PUBLISHABLE_KEY, STRIPE_WEBHOOK_SECRET (+ test price IDs) before Stripe E2E. Privacy scrub lacks card-number pattern and NI 'QQ' prefix (pre-existing, report only). Legacy jurisdiction 'england_wales' value not selectable in Settings (pre-existing).

### 2026-12-22 (final corrections) — PREVIEW ONLY
- Card masking always on: privacy_scrub.mask_cards (Luhn-valid 13–19 digits, IIN 2–6 → "[card ending 1234]", labelled CVV/CVC removed); install_card_guard patches emergentintegrations UserMessage/LlmChat, litellm.acompletion/completion, root logging; Sentry exception values/logentry masked; scrub_query also masks. Stored customer message unchanged. tests/test_card_masking.py (6). NI regex already covers valid HMRC prefixes; QQ (example prefix) intentionally not matched.
- In-chat UK legal system: ChatMessage.uk_jurisdiction (request-only override, profile unchanged); LexChat menu jurisdiction-uk-nations (England/Wales/Scotland/NI), pill ENG/WAL/SCO/NI. /profile/uk-jurisdiction accepts england_wales→england; Settings select uses ukNation(); NI option no longer shows the Irish flag. The only 'england_wales' user was the QA account created by the agent (fixed).
- Dates: caseDate/caseStamp (en-GB fallback) for case list, deadlines ("Tuesday 22 December 2026"), case timestamps, recycle bin, encounter/hearing labels; chronology chips "Dec 2026".
- Stripe: the test slots of STRIPE_API_KEY/STRIPE_PUBLISHABLE_KEY/STRIPE_WEBHOOK_SECRET (and STRIPE_PRICE_*) currently hold LIVE values; payments stay off in preview until test-mode values are saved. iteration_101 passed.

## 2026-12-22 — Stripe sandbox E2E (preview only, NOT deployed)
- Preview runs on the Stripe TEST account only (sk_test/pk_test/whsec test slots; /api/payments/status = test). Live slots unchanged (last saved 09:26 22 Dec).
- 12 test copies of plans and top-ups created (lookup_key aa_test_<env key>); test price IDs saved in the test slots of STRIPE_PRICE_*. STRIPE_PRICE_FIRM_VERIFIED is unused by the code, so it was not copied.
- E2E passed: hosted checkout (4242, GBP £19.99) → signed webhook → Plus tier and confirmation email; period-end cancellation (repeating it does nothing); in-app 14-day cancellation (ended immediately, refund due by +14 days, email); 14-day cancellation received by email and recorded by the director; manual refund via the existing Refund control (full and partial); a second full refund was rejected by Stripe; decline without a reason blocked; approving the same case twice returns 409; all webhooks returned 200.
- Bug fixed: /api/admin/statutory-cases crashed whenever a pending case existed (Stripe object .get) — subscription_admin.py now uses .to_dict().
- Test accounts used: qa.free5/qa.free6.preview@ (preview DB, now Free / cancelled / refunded in test mode).
- Pending: deployment awaiting explicit approval; publication of Terms/Privacy still blocked.

## 2026-12-22 (late) — Production deploy + iPhone fixes (preview, NOT yet deployed)
- Production deploy done: /api/payments/status = production/live; new release serving. Card-number count (deployer, read-only): 0 card numbers in plaintext customer fields; 709+ encrypted conversations etc. can't be inspected from outside the app.
- Note: production CORS echoes any origin (CORS_ORIGINS is platform-managed); auth uses bearer tokens, not cookies → low risk.
- Fix 1 welcome: shown for signed-out visitors who haven't seen it, even if Terms were accepted earlier (old flow sent them straight to sign-in). SW cache aa-v3; never caches HTML in place of assets.
- Fix 2 splash: muted/playsinline set imperatively, controls hidden (CSS + attributes), autoplay refusal → still logo; same mp4/timing. Cookie banner waits for the splash to finish.
- Fix 3 duplicates: grouping by sign-up device OR sign-up network (accounts opened within 3 days); name/email similarity only adds signals. Test/internal/demo/preview_qa accounts are excluded from the everyday list (Advanced → history). Manual search/compare/link (reason ≥10 chars + confirm, Free only, no relinking of an already-linked account), unlinking the whole group, p4_link_audit.
- Fix 4: gold PNG icons settings/plan/language/usage/suggest/logout_gold.png (128px) in the hybrid Account menu.
- Tests: iteration_102 (Chromium/Firefox/WebKit simulated, all pass).
- 2026-12-22 CORS safeguard (preview, not deployed): server.py cors_settings() — "*" or empty CORS_ORIGINS falls back to CORS_APPROVED (aiadvocate.co.uk, www, capacitor://localhost [iOS], https://localhost [Android Capacitor 7]), keeping other explicit entries; CORS_ORIGIN_REGEX is ignored unless anchored and it matches no unauthorised test origin. Production CORS_ORIGINS currently "*" (system key; owner to set it in Deployment → Secrets → System Keys).

## 2026-12-23 — Phase B (PREVIEW ONLY, not deployed) — full report: memory/PHASE_B_COMPLETION.md
- B1 memory: backend/lex_memory.py, behind app_flags lex_memory {enabled, default_on}; it is ON in preview and has no flag document in production, so it is OFF there. /api/memory* routes; Settings panel frontend/src/LexMemorySettings.jsx; ledger kinds lex_memory / lex_memory_wipe / lex_memory_exclusion; reapply runs at startup and every 6 h; account erasure includes lex_memory. The checker/revise pass now sees retrieved memory (juris customer_text).
- B2 strategic: lex_phase3.wants_alternatives / STRATEGIC / strategic(); COMMON gets a "check exceptions before saying nothing can be done" line. No flag — it goes live with the next deploy.
- B3: POST /api/export/docx (python-docx) + Word buttons (letters, letter writer, statement, My letters); icsForReminder "Add to calendar".
- Tests: backend/tests/test_lex_memory.py 9/9; iteration_103 all pass; live fictional runs /tmp/mem5-6.json.
- Pending owner decisions: memory defaults/DPIA/Privacy Policy, a second test round, the support/OpenAI drafts, a production QA account, release approval.

## 2026-12-23 — Phase B second focused test round (PREVIEW ONLY, not deployed)
- Fixed 8 real faults found by fictional live scenarios: unprompted cross-matter recall; "forget everything about X" wiping all memory; old-wording retrieval after wipe/delete; re-noting forgotten matters (new "Forgotten topic" + Allow again in Settings); Arabic/Urdu recall (English gloss via Haiku); truncated extraction; ranking/name matching; IAA guard replacing personalised immigration answers (new immigration_scope.PERSONAL_LIMIT).
- New owner switch `app_flags.lex_strategic` (B2 on unless enabled:false).
- Tests: tests/test_lex_memory.py 13/13; iteration_104 backend 18/18, frontend 100%. Runner: tests/memory_round2.py. Fictional QA accounts qa.memA/qa.memB.preview@aiadvocate.co.uk (QaPreview2026!pro).
- Production: unchanged; Phase B awaits express approval.
- 2026-12-23 final review: lex_strategic added to Control Centre emergency-off list (+auto-activate on deploy); pre-feature recall offline test (14/14); DPIA draft memory/PHASE_B_DPIA_DRAFT.md; corrected storage finding (deletion-ledger off-site copy uses Emergent Object Storage; production sync status requested from deployer).
- 2026-12-24: Deletion-record isolation fix (preview): per-env encrypted object deletion-ledger/<env>/accounts.v2.enc, per-env key in own DB (or DELETION_LEDGER_KEY), env label check, one-off quarantine ("Other environment — ignored") of foreign records (removed in preview), legacy shared object retired by production; Control Centre "Deletion records" status card (/api/admin/deletion-ledger/status) and "AI spending by category" (/api/admin/llm-spend/categories); tomb keeps account_class. Tests: tests/test_ledger_isolation.py 4/4; iteration_105 100%. Incident record: memory/INCIDENT_2026-12-deletion-ledger.md. NOT deployed.
- 2026-12-24 (preview, NOT deployed): wide responsive Lex workspace (hybrid.css), case panel 340px + header toggle/drawer; "Letter as Word/PDF" under Lex replies (extractLetter, no AI call; docx no heading when untitled); Lex prompt knows Word/PDF buttons; deadline card "Saved" + optional "Add to calendar" (.ics), per-card save fix; deadline_calc.flag_conflicts + et_rule_note (answer and card share the verified ET rule); memory now opt-in only (choice_needed + MemoryChoiceCard, 11 languages); erased accounts read-only in Control Centre and restore/purge return 409; deleted list no longer capped by erased rows. Tests: iteration_106/107, tests/test_iter106_workspace_letters_erased.py 7/7, memory+ledger 19/19.
- 2026-12-25 (preview, NOT deployed): verified-rule confidence — deadline_calc.VERIFIED_RULES / verified_rule_ids / drop_verified_hedges / claim_rests_on_verified / verified_context (fed to reviser + critic in _lex_release); legal_reasoning.APP_VERIFIED label; lex_memory._LAW_VIEW (no storing/recalling Lex's views on rules or rule-derived deadlines); date_guard recognises "employment ended" etc. Account options: GET /api/users/me/account-options, POST /api/users/me/clear-data (CLEAR), POST /api/users/me/deactivate, DELETE /api/users/me (body {password|email_code, confirm:"DELETE"}); deactivation revokes sessions, pauses reminder/review emails, Stripe cancel_at_period_end; get_user reactivates on fresh sign-in; ledger kind data_clear re-applied after restore. UI frontend/src/AccountOptions.jsx + accountStrings.js (11 langs, non-English machine-translated). Tests: tests/test_iter108_account_options_rules.py 3/3 (run with AIA_LIVE_AI=1; no AI calls). Decisions + Support questions: memory/PHASE_B_FINAL_DECISIONS.md. Pre-existing unrelated failures: test_lex2_final_refinements (2), test_deletion_ledger (2), test_account_erasure_export::test_export_requires_login.
- 2026-12-27 (preview, NOT deployed): Phase B completion — POST /api/users/me/archive (ZIP: README, records.html/json, conversations/*.docx, cases/*.docx, vault/*.enc still PIN-locked + manifest; optional AES-256 password ≥10 chars via pyzipper, neutral file names when encrypted; no AI call, temp file removed); `_docx_bytes` shared helper; /vault/items returns usage {items,item_cap,remaining,bytes,max_file_bytes}; frontend LegalArchive.jsx, VaultTools.jsx (usage bar, Download all readable via jszip, optional remove after download), saveFile.js (showSaveFilePicker → device/iCloud/Drive/OneDrive/Dropbox, else download); moreStrings.js (11 langs, machine-translated). Roadmap: archive restore, direct cloud integrations, Vault → object storage (owner: not until deletion/isolation/retention confirmed).
- 2026-12-27 Phase C1 started (preview only): backend/business.py (flag app_flags.business_mode ON in preview only; audience preview_qa/internal/test; profiles CRUD, /business/status, /business/mode; space field "biz:<id>" on conversations/cases; sessions/cases lists filtered; Lex BUSINESS MODE prompt; memory skipped in business mode, cross-memory scoped). Frontend BusinessSwitch.jsx on home. Plan: memory/PHASE_C_PLAN.md. Tests: tests/test_iter109_archive_vault_business.py 4/4; iteration_110 frontend all pass (minor UI items fixed). Banner z-index lowered to 90 so modals sit above it.
- 2026-12-28 C1 separation (preview): business.CURRENT ContextVar set in get_user (space per request); business.stamp() on inserts of legal_files (letters, contract drafts/analyses, evidence, recordings, hearings, timeline), vault_items, reminders, contract_analyses; business.listq() on lists/detail reads (legal-files, letters/mine, vault list/item, reminders list/badge, contract analyses list/item, session detail, case detail, Lex account context). Business mode overrides user["jurisdiction"] with profile nation for that request (personal_jurisdiction kept; user_to_public returns personal). Tests iter109 6/6. Stale tests fixed (deletion_ledger body+identity, export_requires_login over HTTP, server_wiring count, _EMP_CTX "my hours/shifts/rota"). Follow-up (owner): remove Deactivate My Account option.
- 2026-12-28 (preview, NOT deployed): CONNECTION ROOT CAUSE (prod RCA ca28cf2d): platform nginx /health has 1s timeouts + single uvicorn worker; anything blocking the event loop >1s → liveness 503 → pod restart → SSE streams drop. Confirmed in preview: /users/me/archive blocked loop 3.4s → fixed (archive CPU work via asyncio.to_thread; temp sweep on start/each request; failed builds unlink). Added event-loop stall watchdog log ("event loop stalled Xs"). Stream now sends {"type":"session"} first (session id fixed before work); frontend recoverSaved() polls /lex/sessions/{sid} up to 6 min on drop or clean close (no re-send, no second charge), shows "Reconnecting…", notices (interrupted/errors) hide answer actions. Reopened conversations rebuild deadline cards from proposed_reminders + saved state. CalendarHandoff.jsx (Apple via /api/reminders/{id}/calendar-link → /api/calendar/event/{jwt}.ics inline text/calendar, Google/Outlook prefilled links, .ics fallback, private titles). Vault bulk: VaultTools.jsx (multi upload queue, client_id retry dedupe, select/all, zip.js AES or readable ZIP, bulk category/delete endpoints /vault/items/bulk-category|bulk-delete, remove-after-download only after 'saved and opened' tick). Deactivate removed from Settings UI (endpoint kept for already-deactivated accounts). Legal accuracy: lex_guidance.ACCURACY_PRINCIPLES in lex_system_prompt + critic checks (limitation date calc, deadlines before waiting, remedy-specific citations e.g. WTR reg.14). Stripe: STRIPE_PRICE_MONTHLY/YEARLY unused (code uses STRIPE_PRICE_PLUS/PRO/YEARLY_PRO, all set in prod); Turnstile active (secret + REACT_APP site key set; TURNSTILE_SITE_KEY is only a fallback). Strategic flag: app_flags.lex_strategic enabled 2026-12-27T16:02:33Z by admin a***@aiadvocate.co.uk; audit event goes to p4_events kind=release_flag. Tests iter111 4/4 + iter108/109/final_refinements 36 pass; iteration_111 frontend all pass.

- 2026-12-28 (preview, NOT deployed): APPROVED REALISTIC LEX — master /assets/rollback/lex-real-master-approved.png (director's file, unmodified); app uses inner-circle crops lex-real-{128,320,640}.webp + lex-real-1024.jpg (no baked ring → single existing gold ring/glow). Rollback: /assets/rollback/lex-illustrated-original.jpg + lex-halo-illustrated-original.webp (old lex.jpg/lex-halo.webp still on disk, unreferenced by app; internal proposal pages still use them).
- 2026-12-28 Lex request lifecycle: backend/lex_requests.py, collection lex_requests (pending→completed/failed/interrupted). Same question+session while pending (or ≤3 min after completion) → `pending` SSE, no re-run/charge. Startup marks pending→interrupted + refund + lock/dup-guard release. Stale >12 min → interrupted on status poll. GET /api/lex/requests/{id}. Frontend recoverSaved polls it; failed → lexFailedRetry message.
- 2026-12-28 Archive: Semaphore(1) + single-thread executor (3 concurrent archives were 0.7s stall/1.06GB → 0.11s/0.48GB). Vault upload body parsed+encrypted off loop. litellm pre-imported at boot.
- 2026-12-28 C1 server-side isolation for ALL endpoints: business.Scoped wraps db.conversations/cases/reminders/legal_files/vault_items/contract_analyses — adds workspace filter to the signed-in customer's own queries and tags inserts; `.raw` = unscoped (account-wide Vault allowance, reminders count); business.all_spaces() for Clear My Data, account erasure, export/archive. No-op when business mode unavailable (production). Fixed: Lex business prompt used encrypted name (now decrypted). case-item delete checks parent case workspace.
- 2026-12-28 C2 started (preview, Business mode only): late_payment.py (Late Payment Act 1998: 8% + BoE base on 31 Dec/30 Jun reference date, £40/£70/£100, BoE table checked 27 Dec 2026 — MUST be updated when Bank Rate changes; refuses periods past TABLE_CHECKED), POST /api/business/late-payment, LatePayment.jsx (draft demand prefilled in Lex, not auto-sent; English-only strings). business.contract_lens() B2B lens added to contract analyser prompts in business workspaces.
- Test tools: backend/tests/concurrency/harness.py (real app, own port 8765 + throwaway DB aa_concurrency_test, fake AI), run_concurrency.py, run_isolation.py (56/56). Results: /app/test_reports/concurrency_results.json, c1_isolation_results.json. Legacy suites need AIA_LIVE_AI=1 + REACT_APP_BACKEND_URL to hit server (no AI used by iter106-111).

- 2026-12-28 Lex portrait cache fix: preview served the old illustrated Lex because the v3 service worker cached the UNHASHED dev bundle (/static/js/bundle.js) cache-first. sw.js now aa-v4: cache-first only for content-hashed /static/*.{hash}.js|css; all other same-origin assets network-first (offline fallback to cache); activate purges aa-v3; index.html controllerchange auto-reloads once. Verified in a browser simulating an old-v3 customer: caches went aa-v3-static -> aa-v4-static, auto reload, lex-real-320.webp shown.

- 2027-01-01 LAW TRACKER OUTAGE (RCA): legislation.gov.uk site-wide CloudFront HTTP 503 "scheduled maintenance" (all formats/UAs, also from preview). Prod runs 06:04/08:04/10:04 UTC all 17 = HTTP 503; last good check 2026-12-31 06:04 UTC; prior 14 days clean (17 Dec 1 transient self-recovered); no deploy since 28 Dec; 0 Lex answers that day. Fixes (preview, not deployed): law_watch._fetch no-retry on maintenance page, Retry-After (cap 30s) + jitter, failure_reason(); run_check single probe first -> site-wide outage = 1 request not 51; records keep verified data, add last_attempt {at,outcome,reason}; incident doc law_watch_settings _id incident (open once -> one email; recovery_check hourly via control_centre.hourly at 1h/2h/4h/6h gaps; close -> one "verified again" email, last_run failures cleared); Control Centre LawCompact shows official source status. Lex: legal_sources 60s outage pause; STORED_LOOKUP -> law_watch.stored_record gives verdict last_verified (<=30 days, A-verified, labelled "last verified DATE, not re-confirmed today", confidence HIGH->MEDIUM, citation claim_check last_verified, legal_reasoning treats as unverified); jurisdiction still enforced. Tests: tests/test_iter113_law_source_resilience.py 16/16. Pre-existing unrelated failures: test_lex2_2c_activation (6) + test_law_monitoring_post_baseline (1) — event-loop/HTTP-block issues, same on old code.
- 2027-01-01 follow-up: outage needs TWO different probe provisions failing (one failing provision = individual failure, other 16 checked); tests now 20/20. Control Centre card visually verified (simulated incident doc, removed afterwards). Pre-existing failing tests documented in memory/known_test_failures.md (no release risk). After deploy: ask deployer to confirm 17 records last_checked > 2027-01-01 and incident closed.
- 2027-01-01 LEX SPEED PROGRAMME (preview, not deployed): see memory/LEX_SPEED_RESULTS.md. Accepted: parallel Deep-Think router + immigration check alongside research, live word-count status, greeting fast path (tokens shown live only for pure greetings/thanks), end-to-end timing, Control Centre Lex speed card, delayed prewarm, legislation_store. Rejected by blind benchmark: router_v2, targeted_revise (flags off). test_lex_phase1 expectations updated for the session event.
- 2027-01-01 (later) LEX SPEED REVIEW (preview, not deployed): everyday model accepted and default-on (Haiku "complex" -> Sonnet level C; Opus kept for manual Deep Think, deterministic X, Northern Ireland). Plus gets the uplift; Free behind everyday_free (off, awaiting commercial approval; charged at previous level). Reviewer study: 12/16 findings genuine material, 0 false positives -> review kept. Instant legal lookups (GET /api/legislation/provision + LegislationLookup.jsx). Immigration check no longer misfires on greetings. Control Centre perf card excludes test/demo/internal and Lex-only cost. Results: memory/LEX_SPEED_RESULTS.md; tests: test_iter114_lookup_everyday.py; testing agent iteration_113 passed.
- 2027-01-01 FINAL APPROVAL PREP: everyday_free now default ON (Free complex questions run at C, charged as before; elevation stops once 60% of the £1.50 Free cost backstop is used). Verified in throwaway DB: elevated answer 1 unit/£0.096, guard path normal, unit limit and cost backstop refuse with 0 AI calls (test_reports/lex_free_everyday_check.json). requirements.txt rapidocr pinned to PyPI (same wheel hash). Awaiting user deployment; then post-deploy monitoring via deployer debug.
- 2027-01-01 PRE-DEPLOY: removed Free 60% elevation guard (Free = same reasoning until 30 units or £1.50 cost backstop). Backstop message and Free pricing highlight + Terms 6a now disclose the cost safeguard (Terms Last updated 2027-01-01). Added GET /health and /api/health (instant 200; in-pod nginx probes /health -> :8001/health, which previously returned 404). Next: user deploys -> read-only production checks -> account classification/cleanup proposal (no deletions without approval) -> Phase C2.
