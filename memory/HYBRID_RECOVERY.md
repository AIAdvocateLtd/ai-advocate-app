# AI Advocate — Original-interface recovery procedure (founder-controlled)

## Baseline
- Production baseline commit: `40e7f79` (live release 54cc0d47, deployed 2026-12-22 09:26 UTC).
- Verified: `frontend/src` and `backend` at `40e7f79` were byte-identical to HEAD before hybrid work began.
- Local git tag created: `original-interface-2026-12-22` -> `40e7f79`. Push it to GitHub with "Save to GitHub".
- Original assets untouched: `public/assets/splash-clean.mp4`, `logo.jpg`, `logo-transparent.png`, `lex.jpg`, `/icons/*.png`.
  New derived assets live alongside them (never overwrite): `assets/lex-halo.webp` (lex.jpg with the scales removed), `assets/logo-lockup.png` (built from logo-transparent.png pixels).

## How the hybrid is isolated
- All new UI lives in `frontend/src/hybrid/` (config.js, strings.js, hybrid.css, HybridWelcome, HybridHome, HybridToolsMenu, HybridCase).
- `App.js` keeps the full original interface. Every hybrid change in it is behind `IS_HYBRID`, so the original
  home, tiles, BottomNav, DailyTip, DocSmartRouter, WelcomeTour, tier banners and SponsorFooter are still in the code.
- Backend: one additive field only (`usage_preference` in PATCH /auth/preferences). Ignored by the original UI.
- There is no customer-facing switch.

## Restore the original interface (keeps all later backend, security and Lex fixes)
1. Edit `frontend/src/hybrid/config.js`: `export const INTERFACE = "original";`
2. Check it in preview (startup, original home with tiles and bottom navigation).
3. Redeploy. No database, secret or Stripe change is involved, and customer data isn't touched.

## Full code rollback (last resort; also undoes later improvements)
- Emergent "Rollback" to a checkpoint, or check out tag `original-interface-2026-12-22` from GitHub.
