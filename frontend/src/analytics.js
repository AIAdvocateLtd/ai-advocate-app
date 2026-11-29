// PostHog product analytics — autocapture + identify by backend user_id + custom events.
// Loaded lazily so it never blocks first paint or app boot.
import posthog from "posthog-js";

const TOKEN = process.env.REACT_APP_POSTHOG_TOKEN;
const HOST = process.env.REACT_APP_POSTHOG_HOST || "https://eu.i.posthog.com";

let initialized = false;

// 🍪 Cookie / PECR consent gate — analytics is disabled until the user clicks "Accept all"
// in the CookieConsentBanner. The banner sets `aa_cookie_consent = "accepted" | "rejected"`
// in localStorage, and we honour Do-Not-Track too.
function _consentGranted() {
  try {
    if (window.__aa_analytics_off === true) return false;
    if (localStorage.getItem("aa_analytics_off") === "1") return false;  // Settings opt-out
    const c = localStorage.getItem("aa_cookie_consent");
    return c === "accepted";
  } catch (e) { return false; }
}

function ensureInit() {
  if (initialized || !TOKEN) return initialized;
  if (!_consentGranted()) return false;        // never init until user opts in
  try {
    posthog.init(TOKEN, {
      api_host: HOST,
      autocapture: false,                 // no click/element text capture — legal content must never reach analytics
      capture_pageview: true,
      capture_pageleave: false,
      disable_session_recording: true,
      disable_surveys: true,
      enable_heatmaps: false,
      capture_dead_clicks: false,
      mask_all_element_attributes: true,
      sanitize_properties: _sanitize,
      before_send: (ev) => (_isSupportEvent(ev) ? null : ev),  // Help & Support visits are never sent to analytics
      persistence: "localStorage+cookie",
      respect_dnt: true,                  // honour browser Do-Not-Track
      // Mask any sensitive form fields by default (PINs, passwords, vault content)
      mask_all_text: true,
      mask_personal_data_properties: true,
      // Bootstrap the session_id from localStorage when present (avoids splitting users across tabs)
      loaded: () => { initialized = true; },
    });
    initialized = true;
  } catch (e) {
    initialized = false;
  }
  return initialized;
}

// Defer init until consent is granted (see ensureInit). The track()/identify() calls
// below are idempotent — they call ensureInit() each time, so they auto-activate the
// first time the user clicks "Accept all" in the cookie banner.
// ensureInit();  // disabled — analytics now opt-in only per UK PECR

// Only short, non-sensitive values leave the device: no free text, names, contact details or case content.
const _BLOCKED = /text|message|content|note|desc|statement|name|email|phone|address|postcode|question|answer|title|query|file|case|letter|summary/i;
function _clean(props) {
  const out = {};
  Object.entries(props || {}).forEach(([k, v]) => {
    if (_BLOCKED.test(k)) return;
    if (typeof v === "number" || typeof v === "boolean") out[k] = v;
    else if (typeof v === "string" && v.length <= 40 && !/[@\s]{1}.*[@\s]/.test(v)) out[k] = v;
  });
  return out;
}
function _isSupportEvent(ev) {
  const p = (ev && ev.properties) || {};
  return [p.$current_url, p.$pathname].some(u => typeof u === "string" && /\/help\/?($|[?#])/.test(u.replace(/^https?:\/\/[^/]+/, "")));
}

function _sanitize(properties) {
  const p = { ...properties };
  ["$current_url", "$referrer", "$initial_referrer", "$initial_current_url"].forEach((k) => {
    if (typeof p[k] === "string") p[k] = p[k].split("?")[0].split("#")[0];
  });
  delete p.$el_text; delete p.$elements; delete p.$elements_chain;
  return p;
}

export function track(event, props = {}) {
  if (!ensureInit()) return;
  try { posthog.capture(event, _clean(props)); } catch (e) { /* no-op */ }
}

export function identify(user) {
  if (!ensureInit() || !user || !user.id) return;
  try {
    posthog.identify(String(user.id), {
      tier: user.tier,
      country: user.country,
      language: user.language,
    });
  } catch (e) { /* no-op */ }
}

export function resetAnalytics() {
  if (!ensureInit()) return;
  try { posthog.reset(); } catch (e) { /* no-op */ }
}
