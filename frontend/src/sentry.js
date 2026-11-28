// Sentry browser instrumentation — MUST be imported FIRST in index.js
// so early errors are captured before any React render.
import * as Sentry from "@sentry/react";

const dsn = process.env.REACT_APP_SENTRY_DSN;

// 🔒 User opt-out — respected at init time + each beforeSend. Set in Settings →
// Privacy & analytics. localStorage key: aa_crash_off = "1"
function _crashOptedOut() {
  try { return localStorage.getItem("aa_crash_off") === "1"; } catch (e) { return false; }
}

// Privacy: technical context only — no customer content, credentials or identifiers.
function _scrub(event) {
  try {
    delete event.user;
    delete event.extra;
    if (event.request) event.request = { url: String(event.request.url || "").split("?")[0].split("#")[0] };
    (event.breadcrumbs || []).forEach((b) => { if (b && b.data) { delete b.data.body; } });
  } catch (e) { /* no-op */ }
  return event;
}

// Web: crash reporting starts only after the customer accepts cookies (banner). Native builds have no banner and keep
// the existing opt-out (Settings → Privacy & analytics).
function _isNative() {
  try { return !!(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform()); } catch (e) { return false; }
}
function _consented() {
  try { return localStorage.getItem("aa_cookie_consent") === "accepted" || localStorage.getItem("aa_crash_consent") === "1"; } catch (e) { return false; }
}
let _started = false;

export function initSentry() {
  if (_started || !dsn || _crashOptedOut() || !(_isNative() || _consented())) return;
  _started = true;
  Sentry.init({
    dsn,
    sendDefaultPii: false,
    environment: process.env.NODE_ENV || "production",
    tracesSampleRate: 0.2,
    integrations: [
      Sentry.browserTracingIntegration(),
    ],
    // Drop events on the floor if the user has flipped the toggle since init
    beforeSend: (event) => (_crashOptedOut() ? null : _scrub(event)),
    beforeSendTransaction: (event) => (_crashOptedOut() ? null : _scrub(event)),
    beforeBreadcrumb: (crumb) => {
      if (crumb.category === "ui.input" || crumb.category === "console") return null;
      if (crumb.data) { delete crumb.data.body; delete crumb.data.request_body; delete crumb.data.response_body; }
      if (crumb.category === "ui.click") crumb.message = undefined;  // element text may be legal content
      return crumb;
    },
    ignoreErrors: [
      "ResizeObserver loop limit exceeded",
      "Non-Error promise rejection captured",
      "NetworkError when attempting to fetch resource",
      "Load failed",
      // user just cancelled an action mid-fetch
      "AbortError",
      // Injected by crypto-wallet extensions and in-app browsers (Firefox iOS etc.) — not our code
      /window\.ethereum/,
      /__firefox__/,
      /__gCrWeb/,
      /webkit\.messageHandlers/,
    ],
    // Reduce noise from common 3rd-party browser extension errors
    denyUrls: [
      /extensions\//i, /^chrome:\/\//i, /^chrome-extension:\/\//i, /^moz-extension:\/\//i,
    ],
  });
}

initSentry();

// Optional helper: lets non-React modules set the current user once login happens.
export const setSentryUser = (user) => {
  if (!dsn || !user) return;
  try {
    Sentry.setUser({ tier: user.tier });  // no email or account id in crash reports
  } catch (e) { /* no-op */ }
};

export const clearSentryUser = () => {
  if (!dsn) return;
  try { Sentry.setUser(null); } catch (e) { /* no-op */ }
};
