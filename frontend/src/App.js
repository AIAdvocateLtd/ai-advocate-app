import { LegalVerificationNote } from "./components/LegalVerificationNote";
import { CaseReviewPanel } from "./components/CaseReviewPanel";
import { DeepThinkBadge } from "./components/DeepThinkBadge";
import React, { useState, useEffect, useRef, useCallback, useMemo } from "react";
import "@/App.css";
import axios from "axios";
import {
  MessageCircle, Mic, Folder, FileText, Gavel, Globe, Briefcase, Home as HomeIcon,
  Stethoscope, Scale, X, Send, Upload, Languages, LogOut, Check, ArrowLeft, Square, Play,
  Camera, MapPin, Phone, ExternalLink, Settings as SettingsIcon, Star, Building2, Image as ImageIcon,
  Download, Trash2, Video, Lock, Unlock, ShieldCheck, AlertTriangle, Share2, KeyRound, Fingerprint, Sparkles, Volume2, ChevronDown, Paperclip, FileType, Mail, BarChart3
} from "lucide-react";
import { STRINGS, t, RTL_LANGS } from "@/i18n";
import { setAutoTranslateLang } from "@/autoTranslate";
import { setAppIconBadge } from "@/appBadge";
import { setSentryUser, clearSentryUser, initSentry } from "@/sentry";
import { identify as identifyAnalytics, resetAnalytics, track } from "@/analytics";
import native, { isNative, hideSplash, openExternal as nativeOpenExternal } from "@/nativeBridge";
import PWAInstallPrompt from "@/PWAInstallPrompt";
import { CaseKeyDates, DeadlineEmailsRow } from "@/CaseKeyDates";
import { renderLexMarkdown, stripLexMarkdown, extractPdfTag } from "@/LexMarkdown";
import { ShareActions, ShareActionsRow } from "@/ShareActions";
import WillWriterModal from "@/WillWriter";
import { useFormDraft, clearAllFormDrafts, DraftNotice } from "@/FormDrafts";
import { MyLetters } from "@/MyLetters";
import { AdminStripeResyncCard } from "@/AdminStripeResync";
import { AdminSubscribersCard } from "@/AdminSubscribers";
import { AdminEmailPreferencesCard } from "@/AdminEmailPreferences";
import { EmailPreferences } from "@/EmailPreferences";
import { ControlCentre } from "@/ControlCentre";
import { AdminFinanceCard } from "@/AdminFinance";
import { AdminFairUseCard } from "@/AdminFairUse";
import { FairUseNotice } from "@/FairUseNotice";
import { installGuard, guardOn, screenText, HOLD_MESSAGE } from "@/restrictedData";
import { ExtraCreditsCard } from "./components/ExtraCreditsCard";
import { QueuedPassesList } from "./components/QueuedPassesList";
import { HomeNationPrompt } from "./components/HomeNationPrompt";
import { AllowanceText, FairUseFootnote } from "./useAllowances";
import ConveyancingModal from "@/Conveyancing";
import { TrustpilotPrompt, AdminTestimonialsCard } from "@/Reviews";
import { LawMonitoringCard } from "./components/LawMonitoringCard";
import { ResearchHealthCard } from "./components/ResearchHealthCard";
import { SecuritySettingsCard } from "./components/SecuritySettingsCard";

// Apple Reader-App compliance — when running inside the native iOS binary,
// we hide all Subscribe / Upgrade buttons (and replace them with a web-billing notice).
// This passes Apple Guideline 3.1.3(a). Web users see Stripe checkout as normal.
const IS_NATIVE = typeof window !== "undefined" && !!(window.Capacitor && window.Capacitor.isNativePlatform && window.Capacitor.isNativePlatform());
import {
  AskLexIcon, RecordIcon, CameraIcon, LawyerIcon, FilesIcon, LetterIcon,
  CourtIcon, ImmigrationIcon, EmploymentIcon, PropertyIcon, MedicalIcon,
  OutcomeIcon, CostIcon, HearingIcon, AidIcon, ReminderIcon,
  ContractIcon, DraftIcon, VaultIcon, SuggestIcon, HandshakeIcon, RecycleIcon
} from "@/icons";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const COUNTRIES = [
  { code: "GB", name: "United Kingdom" }, { code: "US", name: "United States" },
  { code: "ES", name: "Spain" }, { code: "FR", name: "France" }, { code: "IQ", name: "Iraq" },
  { code: "PL", name: "Poland" }, { code: "DE", name: "Germany" }, { code: "IN", name: "India" },
  { code: "PK", name: "Pakistan" }, { code: "IT", name: "Italy" }, { code: "PT", name: "Portugal" },
  { code: "CN", name: "China" }, { code: "AE", name: "UAE" }, { code: "AU", name: "Australia" },
  { code: "CA", name: "Canada" },
];

const LANGS = [
  { code: "en-GB", name: "English", flag: "🇬🇧", cc: "gb" }, { code: "es-ES", name: "Español", flag: "🇪🇸", cc: "es" },
  { code: "fr-FR", name: "Français", flag: "🇫🇷", cc: "fr" }, { code: "ar-IQ", name: "العربية", flag: "🇮🇶", cc: "iq" },
  { code: "pl-PL", name: "Polski", flag: "🇵🇱", cc: "pl" }, { code: "de-DE", name: "Deutsch", flag: "🇩🇪", cc: "de" },
  { code: "hi-IN", name: "हिन्दी", flag: "🇮🇳", cc: "in" }, { code: "ur-PK", name: "اردو", flag: "🇵🇰", cc: "pk" },
  { code: "it-IT", name: "Italiano", flag: "🇮🇹", cc: "it" }, { code: "pt-PT", name: "Português", flag: "🇵🇹", cc: "pt" },
  { code: "zh-CN", name: "中文 (简体)", flag: "🇨🇳", cc: "cn" },
];

// Cross-platform flag — uses flagcdn.com SVGs so flags render
// identically on Windows/Edge (which doesn't render emoji flags) and on iOS/Android.
const Flag = ({ cc, size = 22, alt = "" }) => (
  <img
    src={`https://flagcdn.com/w40/${cc}.png`}
    srcSet={`https://flagcdn.com/w80/${cc}.png 2x`}
    width={Math.round(size * 1.4)}
    height={size}
    alt={alt}
    loading="lazy"
    style={{
      display: "inline-block",
      verticalAlign: "middle",
      borderRadius: 3,
      boxShadow: "0 0 0 1px rgba(0,0,0,0.25)",
      objectFit: "cover",
    }}
  />
);

// ---------- API helpers ----------
const api = axios.create({ baseURL: API });
installGuard(api, API);  // restricted-data guard (preview flag): held text never leaves the device
// 📱 Tell the backend which client platform we're on so it can skip web-only
// bot protection (Turnstile) for native app users who already went through
// App Store / Play Store review.
if (IS_NATIVE) {
  api.defaults.headers.common["X-Client-Platform"] =
    (typeof window !== "undefined" && window.Capacitor?.getPlatform && window.Capacitor.getPlatform() === "android")
      ? "android-native"
      : "ios-native";
}
const setAuthHeader = (token) => {
  if (token) api.defaults.headers.common["Authorization"] = `Bearer ${token}`;
  else delete api.defaults.headers.common["Authorization"];
};

// 401 interceptor — when a token expires or is invalid:
// Clear the stale token + redirect to auth screen.
api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const status = error?.response?.status;
    const cfg = error?.config || {};
    const url = cfg.url || "";
    // 📧 403 + email_not_verified → flag globally so App renders the verify screen.
    // We don't reject the promise differently — the caller's try/catch sees the
    // 403, but the app's render path will swap to EmailVerifyScreen on next tick.
    if (status === 403) {
      const detail = error?.response?.data?.detail;
      const code = (detail && typeof detail === "object") ? detail.code : null;
      if (code === "email_not_verified") {
        try {
          window.__aaVerifyEmail = (detail && detail.email) || window.__aaVerifyEmail || "";
          window.dispatchEvent(new CustomEvent("aa-verify-required", { detail }));
        } catch {}
      }
    }
    if (status !== 401 || cfg.__aaRetried) return Promise.reject(error);
    // Never retry auth endpoints themselves (avoid loops)
    if (url.startsWith("/auth/")) return Promise.reject(error);
    // Token expired — boot to auth screen.
    localStorage.removeItem("aa_token");
    clearAllFormDrafts();
    window.location.reload();
    return Promise.reject(error);
  }
);

// ---------- In-app confirm + toast (replaces window.confirm/alert) ----------
// Why: native window.confirm() is suppressed in some mobile browsers (Brave/iOS,
// preview iframes) so users tap delete and nothing seems to happen. These render
// our own gold-themed dialog/toast that always shows, regardless of browser.
const __aaUI = { confirm: null, toast: null, prompt: null };
const aaConfirm = (opts) => new Promise((resolve) => {
  if (!__aaUI.confirm) { resolve(window.confirm(typeof opts === "string" ? opts : (opts?.message || ""))); return; }
  __aaUI.confirm(typeof opts === "string" ? { message: opts } : opts, resolve);
});
// iOS Safari / Brave silently block window.prompt() in many contexts. This is a
// gold-themed in-app replacement that always works. `opts` can be { title, message,
// placeholder, defaultValue, confirmLabel, cancelLabel }.
const aaPrompt = (opts) => new Promise((resolve) => {
  if (!__aaUI.prompt) { resolve(window.prompt(typeof opts === "string" ? opts : (opts?.message || ""), (opts?.defaultValue || ""))); return; }
  __aaUI.prompt(typeof opts === "string" ? { message: opts } : opts, resolve);
});
const aaToast = (msg, type = "success") => {
  if (!__aaUI.toast) { try { console.log(`[toast/${type}]`, msg); } catch (e) {} return; }
  __aaUI.toast(msg, type);
};

function SavedRemindersNote({ items, idx }) {
  if (!items || !items.length) return null;
  return (
    <div data-testid={`saved-reminders-${idx}`} style={{ width: "100%", background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)",
         borderRadius: 10, padding: "8px 10px", fontSize: 12, color: "var(--text)", marginBottom: 4 }}>
      <div style={{ color: "var(--gold)", fontWeight: 700, marginBottom: 4 }}>Saved to your Reminders</div>
      {items.map(r => (
        <div key={r.id}>{r.title} — <b>{new Date(r.due_at).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "Europe/London" })}</b></div>
      ))}
      <div style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 4 }}>We'll email you 7, 3 and 1 day before. You can mark them done in Reminders.</div>
    </div>
  );
}

// Solicitor Sanity Check is only purchasable once at least one eligible law firm is live.
let __sanityAvail = null;
function SanityGate({ children, soon }) {
  const [ok, setOk] = useState(__sanityAvail);
  useEffect(() => {
    if (__sanityAvail !== null) return;
    api.get("/sanity-checks/availability")
      .then(r => { __sanityAvail = !!r.data?.available; setOk(__sanityAvail); })
      .catch(() => setOk(false));
  }, []);
  return ok ? children : soon;
}

function AAConfirmHost() {
  const [c, setC] = useState(null);   // { message, title, danger, confirmLabel, cancelLabel, resolve }
  const [p, setP] = useState(null);   // { message, title, defaultValue, placeholder, confirmLabel, cancelLabel, resolve }
  const [pVal, setPVal] = useState("");
  const [toasts, setToasts] = useState([]);
  useEffect(() => {
    __aaUI.confirm = (opts, resolve) => setC({ ...opts, resolve });
    __aaUI.prompt = (opts, resolve) => { setPVal(opts.defaultValue || ""); setP({ ...opts, resolve }); };
    __aaUI.toast = (msg, type) => {
      const id = Date.now() + Math.random();
      setToasts(ts => [...ts, { id, msg, type }]);
      setTimeout(() => setToasts(ts => ts.filter(t => t.id !== id)), type === "error" ? 5000 : 3000);
    };
    return () => { __aaUI.confirm = null; __aaUI.prompt = null; __aaUI.toast = null; };
  }, []);
  const close = (ok) => { if (c) { c.resolve(ok); setC(null); } };
  const closeP = (val) => { if (p) { p.resolve(val); setP(null); setPVal(""); } };
  return (
    <>
      {c && (
        <div data-testid="aa-confirm" style={{
          position: "fixed", inset: 0, background: "rgba(0,0,0,0.75)", zIndex: 100000,
          display: "flex", alignItems: "center", justifyContent: "center", padding: 20,
        }} onClick={() => close(false)}>
          <div onClick={(e) => e.stopPropagation()} style={{
            background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14,
            padding: 22, maxWidth: 360, width: "100%", boxShadow: "0 20px 60px rgba(0,0,0,0.6)",
          }}>
            {c.title && <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 15, marginBottom: 8 }}>{c.title}</div>}
            <div style={{ color: "var(--text)", fontSize: 13.5, lineHeight: 1.55, marginBottom: 18, whiteSpace: "pre-wrap" }}>
              {c.message}
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button data-testid="aa-confirm-cancel" onClick={() => close(false)} className="btn-ghost"
                style={{ flex: 1, padding: "10px 14px", fontSize: 13 }}>
                {c.cancelLabel || "Cancel"}
              </button>
              <button data-testid="aa-confirm-ok" onClick={() => close(true)}
                style={{
                  flex: 1, padding: "10px 14px", fontSize: 13, fontWeight: 700, borderRadius: 10, cursor: "pointer",
                  background: c.danger ? "#7f1d1d" : "var(--gold)",
                  color: c.danger ? "#fff" : "#0a0a0a",
                  border: c.danger ? "1px solid #b91c1c" : "1px solid var(--gold-deep)",
                }}>
                {c.confirmLabel || (c.danger ? "Delete" : "Confirm")}
              </button>
            </div>
          </div>
        </div>
      )}
      {p && (
        <div data-testid="aa-prompt" style={{
          position: "fixed", inset: 0, background: "rgba(0,0,0,0.75)", zIndex: 100000,
          display: "flex", alignItems: "center", justifyContent: "center", padding: 20,
        }} onClick={() => closeP(null)}>
          <div onClick={(e) => e.stopPropagation()} style={{
            background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14,
            padding: 22, maxWidth: 380, width: "100%", boxShadow: "0 20px 60px rgba(0,0,0,0.6)",
          }}>
            {p.title && <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 15, marginBottom: 8 }}>{p.title}</div>}
            {p.message && (
              <div style={{ color: "var(--text)", fontSize: 13.5, lineHeight: 1.55, marginBottom: 12, whiteSpace: "pre-wrap" }}>
                {p.message}
              </div>
            )}
            <input data-testid="aa-prompt-input" autoFocus
              value={pVal} onChange={(e) => setPVal(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") closeP(pVal); if (e.key === "Escape") closeP(null); }}
              placeholder={p.placeholder || ""}
              style={{
                width: "100%", padding: "10px 12px", fontSize: 14, borderRadius: 10,
                background: "var(--bg-2)", border: "1px solid var(--gold-deep)", color: "var(--text)",
                marginBottom: 16, boxSizing: "border-box",
              }} />
            <div style={{ display: "flex", gap: 8 }}>
              <button data-testid="aa-prompt-cancel" onClick={() => closeP(null)} className="btn-ghost"
                style={{ flex: 1, padding: "10px 14px", fontSize: 13 }}>
                {p.cancelLabel || "Cancel"}
              </button>
              <button data-testid="aa-prompt-ok" onClick={() => closeP(pVal)}
                disabled={!pVal.trim()}
                style={{
                  flex: 1, padding: "10px 14px", fontSize: 13, fontWeight: 700, borderRadius: 10,
                  cursor: pVal.trim() ? "pointer" : "not-allowed",
                  background: pVal.trim() ? "var(--gold)" : "var(--bg-2)",
                  color: pVal.trim() ? "#0a0a0a" : "var(--text-dim)",
                  border: "1px solid var(--gold-deep)",
                  opacity: pVal.trim() ? 1 : 0.6,
                }}>
                {p.confirmLabel || "Save"}
              </button>
            </div>
          </div>
        </div>
      )}
      {/* Stack of toasts, bottom-center, gold theme */}
      <div style={{
        position: "fixed", bottom: 80, left: "50%", transform: "translateX(-50%)",
        zIndex: 100001, display: "flex", flexDirection: "column", gap: 8, pointerEvents: "none",
        width: "min(420px, calc(100% - 28px))",
      }}>
        {toasts.map(t => (
          <div key={t.id} data-testid={`aa-toast-${t.type}`} style={{
            background: t.type === "error" ? "#3a0e0e" : t.type === "info" ? "#102a36" : "#1a1300",
            border: `1px solid ${t.type === "error" ? "#7f1d1d" : t.type === "info" ? "#155e75" : "var(--gold-deep)"}`,
            borderRadius: 10, padding: "11px 14px", fontSize: 13,
            color: t.type === "error" ? "#fecaca" : t.type === "info" ? "#67e8f9" : "var(--gold)",
            boxShadow: "0 10px 30px rgba(0,0,0,0.5)", pointerEvents: "auto",
          }}>{t.msg}</div>
        ))}
      </div>
    </>
  );
}

// 🍪 Cookie / analytics consent banner — PECR + UK-GDPR requirement for the WEB app.
// Shows on first visit; persists choice in localStorage. If user declines analytics,
// we still serve the app but skip identifyAnalytics / track() calls.
// 🍏 Apple 5.1.2 compliance: this banner is hidden inside the native (Capacitor) iOS/Android
// build because (a) cookie-consent law applies to websites, not installed apps, and (b) Apple
// reads "cookies" as "user tracking" and requires an App Tracking Transparency prompt —
// but AI Advocate does not track under Apple's definition (no third-party ad linking,
// no data broker sharing), so we simply remove the prompt on native as Apple advises.
function CookieConsentBanner() {
  const [show, setShow] = useState(() => {
    if (IS_NATIVE) return false; // native builds: no cookie banner, no tracking prompt
    try { return !localStorage.getItem("aa_cookie_consent"); } catch (e) { return false; }
  });
  if (!show) return null;
  const choose = (decision) => {
    try { localStorage.setItem("aa_cookie_consent", decision); } catch (e) {}
    try { localStorage.setItem("aa_cookie_consent_at", new Date().toISOString()); } catch (e) {}
    if (decision === "rejected") {
      // Best-effort: block subsequent analytics calls by setting a global flag
      try { window.__aa_analytics_off = true; } catch (e) {}
    } else {
      initSentry();
    }
    setShow(false);
  };
  return (
    <div data-testid="cookie-consent" style={{
      position: "fixed", bottom: 0, left: 0, right: 0, zIndex: 99999,
      background: "rgba(10,10,10,0.96)", backdropFilter: "blur(10px)",
      borderTop: "1px solid var(--gold-deep)", padding: 14,
      display: "flex", flexDirection: "column", gap: 10,
      boxShadow: "0 -8px 24px rgba(0,0,0,0.5)",
    }}>
      <div style={{ color: "var(--text)", fontSize: 12.5, lineHeight: 1.5, maxWidth: 580, margin: "0 auto" }}>
        We use essential cookies to keep you signed in and run the app. With your permission, we also use
        <strong style={{ color: "var(--gold-soft)" }}> anonymous analytics</strong> (which features get used) and
        <strong style={{ color: "var(--gold-soft)" }}> crash reporting</strong> (Sentry) — both can be turned off any time in Settings.
        See our <a href="/privacy.html" target="_blank" rel="noopener noreferrer" style={{ color: "var(--gold)" }}>Privacy Policy</a>.
      </div>
      <div style={{ display: "flex", gap: 8, justifyContent: "center", flexWrap: "wrap" }}>
        <button data-testid="cookie-reject" onClick={() => choose("rejected")}
          className="btn-ghost" style={{ flex: 1, maxWidth: 200, padding: "9px 14px", fontSize: 12 }}>
          Essential only
        </button>
        <button data-testid="cookie-accept" onClick={() => choose("accepted")}
          className="btn-gold" style={{ flex: 1, maxWidth: 200, padding: "9px 14px", fontSize: 12, fontWeight: 700 }}>
          Accept all
        </button>
      </div>
    </div>
  );
}

// ---------- PDF download helper ----------
const downloadBlob = (blob, filename) => {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename; document.body.appendChild(a);
  a.click(); a.remove(); URL.revokeObjectURL(url);
};

const pdfInline = async ({ title, body, subtitle, meta, filename, signature_data_url, signer_name, signer_date }) => {
  const payload = { title, body, subtitle, meta, filename };
  if (signature_data_url) payload.signature_data_url = signature_data_url;
  if (signer_name) payload.signer_name = signer_name;
  if (signer_date) payload.signer_date = signer_date;
  const r = await api.post("/pdf/inline", payload, { responseType: "blob" });
  downloadBlob(r.data, filename || "ai_advocate.pdf");
};

const pdfForFile = async (fileId, filename) => {
  const r = await api.get(`/pdf/file/${fileId}`, { responseType: "blob" });
  downloadBlob(r.data, (filename || "ai_advocate") + ".pdf");
};

// ---------- Logo / Lex visuals ----------
const Logo = ({ size = "lg", lang = "en-GB" }) => {
  const w = size === "lg" ? 220 : size === "md" ? 140 : 80;
  const showTagline = size === "lg";
  return (
    <div className="flex flex-col items-center" data-testid="app-logo">
      <div className="aa-logo-shimmer" style={{ width: w, display: "inline-block" }}>
        <img src="/assets/logo-notag.png" alt="AI Advocate"
             style={{ width: w, height: "auto", display: "block" }} />
      </div>
      {showTagline && (
        <div style={{ color: "var(--gold)", fontSize: 11, letterSpacing: "0.08em",
                      marginTop: 6, opacity: 0.85, textAlign: "center" }}>
          {t(lang, "tagline")}
        </div>
      )}
    </div>
  );
};

const LexAvatar = ({ size = 70, recording = false, onClick }) => (
  <div className={`lex-circle ${recording ? "recording" : ""}`} onClick={onClick}
       style={{ width: size, height: size, padding: 0, overflow: "hidden",
                background: "#000" }} data-testid="lex-avatar">
    <img src="/assets/lex.jpg" alt="Lex"
         style={{ width: "100%", height: "100%", objectFit: "cover", borderRadius: "50%",
                  mixBlendMode: "lighten" }} />
  </div>
);

// ---------- Onboarding ----------
function LanguagePicker({ initial, onConfirm, lang }) {
  const [sel, setSel] = useState(initial || "en-GB");
  return (
    <div className="modal-bg" data-testid="lang-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <h2 className="brand-font gold" style={{ fontSize: 22, marginTop: 6 }}>{t(lang, "selectLanguage")}</h2>
        <div data-no-translate="" style={{ overflowY: "auto", maxHeight: "60vh", marginTop: 10 }}>
          {LANGS.map(l => (
            <button key={l.code} onClick={() => setSel(l.code)}
              data-testid={`lang-${l.code}`}
              className="flex items-center gap-3 w-full p-3 rounded-lg"
              style={{
                background: sel === l.code ? "rgba(247,201,72,0.1)" : "transparent",
                border: sel === l.code ? "1px solid var(--gold)" : "1px solid transparent",
                marginBottom: 6, color: "var(--text)", textAlign: "left", cursor: "pointer"
              }}>
              <Flag cc={l.cc} size={22} alt={l.name} />
              <span lang={l.code} style={{ flex: 1, marginLeft: 4 }}>{l.name}</span>
              <span style={{ color: "var(--text-muted)", fontSize: 13 }}>({l.code})</span>
            </button>
          ))}
        </div>
        <button className="btn-gold w-full" data-testid="lang-ok-btn" onClick={() => onConfirm(sel)} style={{ marginTop: 12 }}>
          {t(lang, "ok")}
        </button>
      </div>
    </div>
  );
}

function TermsScreen({ lang, onAccept, onDecline, onChangeLang }) {
  const [agree, setAgree] = useState(false);
  const [over18, setOver18] = useState(false);
  const [body, setBody] = useState("");
  const [note, setNote] = useState("");
  const [englishFull, setEnglishFull] = useState("");
  const [showEnglish, setShowEnglish] = useState(false);
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setBusy(true);
    setShowEnglish(false);
    api.get(`/legal/terms?language=${encodeURIComponent(lang)}`)
      .then(r => { if (!cancelled) {
        setBody(r.data.body || "");
        setNote(r.data.note || "");
        setEnglishFull(r.data.english_full || "");
      }})
      .catch(() => { if (!cancelled) setBody(""); })
      .finally(() => { if (!cancelled) setBusy(false); });
    return () => { cancelled = true; };
  }, [lang]);

  const dateStr = new Date().toLocaleDateString(lang.replace("_", "-"), { day: "numeric", month: "long", year: "numeric" });
  const isRTL = ["ar-IQ", "ur-PK"].includes(lang);
  return (
    <div className="modal-bg" data-testid="terms-modal">
      <div className="modal-card" style={{ padding: 22, height: "92vh", display: "flex", flexDirection: "column" }} dir={isRTL ? "rtl" : "ltr"}>
        <div className="flex items-center justify-between" style={{ marginBottom: 12, flexShrink: 0 }}>
          <h2 className="brand-font gold" style={{ fontSize: 22 }}>{t(lang, "termsTitle")}</h2>
          <button className="btn-gold" data-testid="terms-lang-btn" onClick={onChangeLang}
                  title={t(lang, "changeLanguage")}
                  style={{ padding: "8px 12px", lineHeight: 1, display: "inline-flex", alignItems: "center" }}>
            <Flag cc={(LANGS.find(l => l.code === lang) || LANGS[0]).cc} size={20} />
          </button>
        </div>
        <p style={{ color: "var(--text-dim)", fontSize: 13, flexShrink: 0 }}>
          {t(lang, "effectiveDate", { date: dateStr })}
        </p>
        {!lang.startsWith("en") && (
          <p data-testid="terms-translation-note" style={{ color: "var(--text-muted)", fontSize: 11, flexShrink: 0, marginTop: 2, fontStyle: "italic" }}>
            Translations are provided for convenience. If a translation differs from the English version, the English version applies.
          </p>
        )}
        {note && (
          <p style={{ color: "var(--gold-soft)", fontSize: 11, flexShrink: 0, marginTop: 4, fontStyle: "italic" }}>
            {note}
          </p>
        )}
        <div data-testid="terms-body" style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: 14, background: "#0a0a0a", borderRadius: 12, border: "1px solid var(--line)", marginTop: 10, fontSize: 12.5, color: "var(--text-dim)", lineHeight: 1.65, whiteSpace: "pre-wrap" }}>
          {busy ? <span className="spinner" /> : (showEnglish ? englishFull : body)}
        </div>
        {englishFull && !showEnglish && (
          <button data-testid="show-english-btn" onClick={() => setShowEnglish(true)}
            style={{ marginTop: 8, padding: "8px 12px", background: "transparent", color: "var(--gold)",
                     border: "1px solid var(--gold-deep)", borderRadius: 10, fontSize: 12, cursor: "pointer", flexShrink: 0 }}>
            View full English authoritative version
          </button>
        )}
        {showEnglish && (
          <button data-testid="show-summary-btn" onClick={() => setShowEnglish(false)}
            style={{ marginTop: 8, padding: "8px 12px", background: "transparent", color: "var(--gold)",
                     border: "1px solid var(--gold-deep)", borderRadius: 10, fontSize: 12, cursor: "pointer", flexShrink: 0 }}>
            Back to summary
          </button>
        )}
        <label className="flex items-center gap-2" style={{ marginTop: 14, cursor: "pointer", flexShrink: 0 }}>
          <input type="checkbox" data-testid="agree-checkbox" checked={agree} onChange={(e) => setAgree(e.target.checked)}
                 style={{ width: 18, height: 18, accentColor: "var(--gold)" }} />
          <span style={{ fontSize: 14 }}>{t(lang, "iAgree")}</span>
        </label>
        {/* 🛡 18+ age gate — required for App Store 17+ rating + UK consumer law */}
        <label className="flex items-center gap-2" style={{ marginTop: 10, cursor: "pointer", flexShrink: 0 }}>
          <input type="checkbox" data-testid="age-gate-checkbox" checked={over18} onChange={(e) => setOver18(e.target.checked)}
                 style={{ width: 18, height: 18, accentColor: "var(--gold)" }} />
          <span style={{ fontSize: 13, color: "var(--text-dim)" }}>I confirm I am <strong style={{ color: "var(--gold-soft)" }}>18 years or older</strong>.</span>
        </label>
        <div className="flex gap-2" style={{ marginTop: 14, flexShrink: 0 }}>
          <button className="btn-gold" data-testid="accept-terms-btn" disabled={!agree || !over18 || busy} style={{ flex: 2 }} onClick={onAccept}>{t(lang, "accept")}</button>
          <button className="btn-ghost" data-testid="decline-terms-btn" onClick={onDecline} style={{ flex: 1 }}>{t(lang, "decline")}</button>
        </div>
      </div>
    </div>
  );
}

// ---------- Auth ----------
function AuthScreen({ lang, country, onAuth }) {
  const [mode, setMode] = useState("signin");
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [name, setName] = useState(""); const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [marketingOptIn, setMarketingOptIn] = useState(false); // optional, unticked by default
  const optIn = mode === "signup" && marketingOptIn;
  const [providers, setProviders] = useState({ google_enabled: false, apple_enabled: false });

  // 🛡 Cloudflare Turnstile (bot-shield on signup). The widget renders only if
  // a site key is configured. We prefer the RUNTIME value returned by
  // /auth/providers over the build-time REACT_APP_TURNSTILE_SITE_KEY env var,
  // so the key can be set/rotated in production secrets without rebuilding
  // the React bundle. Backend skips verification too if its secret isn't set,
  // so dev/preview continues to work end-to-end without keys.
  const [turnstileSiteKey, setTurnstileSiteKey] = useState(
    process.env.REACT_APP_TURNSTILE_SITE_KEY || ""
  );
  const TURNSTILE_SITE_KEY = turnstileSiteKey;
  const [turnstileToken, setTurnstileToken] = useState("");
  const turnstileRef = useRef(null);
  const turnstileWidgetId = useRef(null);

  // 🤝 Partner referral attribution — captures ?ref=CODE from the URL on the
  // FIRST visit and persists it through to signup (even if the user closes the
  // tab and comes back later). Cleared only after a successful signup.
  const [partnerCode, setPartnerCode] = useState(() => {
    try {
      const url = new URL(window.location.href);
      const fromUrl = (url.searchParams.get("ref") || "").trim().toUpperCase();
      if (fromUrl) {
        localStorage.setItem("aa_partner_code", fromUrl);
        return fromUrl;
      }
      return localStorage.getItem("aa_partner_code") || "";
    } catch { return ""; }
  });

  // First-run experience: show onboarding tour then taster Lex on initial visit
  const [showWelcome, setShowWelcome] = useState(() => !localStorage.getItem("aa_welcomed"));
  const [showTaster, setShowTaster] = useState(false);

  useEffect(() => {
    api.get("/auth/providers").then(r => {
      setProviders(r.data);
      // Runtime Turnstile site key — overrides build-time env var if set.
      // This lets the key be configured/rotated via production secrets
      // without rebuilding the React bundle.
      if (r.data?.turnstile_site_key) setTurnstileSiteKey(r.data.turnstile_site_key);
    }).catch(() => {});
  }, []);

  // Inject Google Identity Services script when enabled
  useEffect(() => {
    if (!providers.google_enabled || !providers.google_client_id) return;
    if (document.getElementById("google-id-script")) return;
    const s = document.createElement("script");
    s.id = "google-id-script"; s.src = "https://accounts.google.com/gsi/client"; s.async = true;
    document.body.appendChild(s);
  }, [providers]);

  // Inject Apple Sign-In script when enabled
  useEffect(() => {
    if (!providers.apple_enabled || !providers.apple_services_id) return;
    if (document.getElementById("apple-id-script")) return;
    const s = document.createElement("script");
    s.id = "apple-id-script";
    s.src = "https://appleid.cdn-apple.com/appleauth/static/jsapi/appleid/1/en_US/appleid.auth.js";
    s.async = true;
    s.onload = () => {
      try {
        window.AppleID.auth.init({
          clientId: providers.apple_services_id,
          scope: "name email",
          redirectURI: window.location.origin + "/",
          usePopup: true,
        });
      } catch {}
    };
    document.body.appendChild(s);
  }, [providers]);

  // 🛡 Inject Cloudflare Turnstile widget when site key is configured AND we're
  // in signup mode (no point bot-shielding the sign-in form — they already have an account).
  // NEVER load Turnstile inside a Capacitor native WebView — the widget requires
  // popups/challenges that iOS WKWebView aggressively blocks, so it never resolves
  // and blocks signup entirely. Bot risk from installed-app users is negligible;
  // the app itself already passed Apple's App Review gate.
  useEffect(() => {
    if (IS_NATIVE) return; // native (iOS/Android) — skip entirely
    if (!TURNSTILE_SITE_KEY || mode !== "signup") return;
    const loadScript = () => new Promise((resolve) => {
      if (window.turnstile) return resolve();
      const existing = document.getElementById("cf-turnstile-script");
      if (existing) { existing.addEventListener("load", () => resolve()); return; }
      const s = document.createElement("script");
      s.id = "cf-turnstile-script";
      s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
      s.async = true; s.defer = true;
      s.onload = () => resolve();
      document.body.appendChild(s);
    });
    let cancelled = false;
    loadScript().then(() => {
      if (cancelled || !turnstileRef.current || !window.turnstile) return;
      try {
        if (turnstileWidgetId.current) {
          try { window.turnstile.remove(turnstileWidgetId.current); } catch {}
          turnstileWidgetId.current = null;
        }
        turnstileWidgetId.current = window.turnstile.render(turnstileRef.current, {
          sitekey: TURNSTILE_SITE_KEY,
          theme: "dark",
          size: "flexible",
          callback: (tok) => setTurnstileToken(tok),
          "error-callback": () => setTurnstileToken(""),
          "expired-callback": () => setTurnstileToken(""),
        });
      } catch { /* render failed — backend will still allow signup if secret not set */ }
    });
    return () => { cancelled = true; };
  }, [TURNSTILE_SITE_KEY, mode]);

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setErr("");
    try {
      const path = mode === "signup" ? "/auth/signup" : "/auth/login";
      // Stable per-device fingerprint — prevents trivial farming of free accounts
      // (the backend caps signups at 2 per device per 24h).
      let deviceId = "";
      try {
        deviceId = localStorage.getItem("aa_device_id") || "";
        if (!deviceId) {
          deviceId = (crypto.randomUUID && crypto.randomUUID()) || Math.random().toString(36).slice(2) + Date.now().toString(36);
          localStorage.setItem("aa_device_id", deviceId);
        }
      } catch { /* localStorage blocked — pass empty, backend is permissive */ }
      const body = mode === "signup"
        ? { email, password, full_name: name, language: lang, country, device_id: deviceId, turnstile_token: turnstileToken, partner_code: partnerCode || undefined, marketing_opt_in: marketingOptIn }
        : { email, password };
      const { data } = await api.post(path, body);
      // 🔐 2FA gate — if the account has TOTP enabled, the backend returns
      // {requires_2fa, tmp_token} instead of a JWT. Show the 6-digit challenge.
      if (data?.requires_2fa && data.tmp_token) {
        setTwofa({ tmp_token: data.tmp_token, email: data.email || email, method: data.method });
        return;
      }
      onAuth(data);
      // 🤝 Clear stored partner code after successful signup so we don't re-attribute
      // a returning user later. (Only on signup — sign-in leaves it alone.)
      if (mode === "signup") {
        try { localStorage.removeItem("aa_partner_code"); } catch {}
      }
    } catch (e) {
      const detail = e?.response?.data?.detail || "Auth failed";
      // 🔁 Duplicate-email signup: backend now returns 409 + a friendly message.
      // Auto-switch to sign-in mode, keep the email, surface a clearer banner with
      // "Forgot password?" + "Resend welcome email" actions instead of dumping the user
      // back at a generic red error.
      if (e?.response?.status === 409 || /already/i.test(detail)) {
        setMode("signin");
        setErr("");
        setDuplicateInfo({ email: email.trim().toLowerCase(), resent: false, busy: false });
        return;
      }
      setErr(detail);
    }
    finally { setBusy(false); }
  };

  // 🔐 2FA challenge state — when set, render the code-entry screen instead of the form.
  const [twofa, setTwofa] = useState(null); // { tmp_token, email, method } | null
  const [twofaNote, setTwofaNote] = useState("");
  const resend2fa = async () => {
    try { const { data } = await api.post("/auth/2fa/email/resend", { tmp_token: twofa.tmp_token }); setTwofaNote(`New code sent to ${data.to}.`); }
    catch (e) { setTwofaNote(e?.response?.data?.detail || "Could not send a new code."); }
  };
  const [twofaCode, setTwofaCode] = useState("");

  const submit2fa = async (e) => {
    e.preventDefault(); setBusy(true); setErr("");
    try {
      const { data } = await api.post("/auth/2fa/login", { tmp_token: twofa.tmp_token, code: twofaCode.trim() });
      onAuth(data);
    } catch (e) {
      setErr(e?.response?.data?.detail || "Code incorrect");
    } finally { setBusy(false); }
  };

  // 🔁 Duplicate-account banner state (shown when signup hits an existing email).
  const [duplicateInfo, setDuplicateInfo] = useState(null); // {email, resent, busy}
  const resendWelcome = async () => {
    if (!duplicateInfo) return;
    setDuplicateInfo(d => ({ ...d, busy: true }));
    try { await api.post("/auth/resend-welcome", { email: duplicateInfo.email }); }
    catch { /* always 200 — only network err lands here */ }
    setDuplicateInfo(d => ({ ...d, busy: false, resent: true }));
  };

  // 🔑 Forgot password — overlay state. Posts to /auth/forgot-password.
  const [forgot, setForgot] = useState({ open: false, email: "", sent: false, busy: false });
  const submitForgot = async () => {
    setForgot(f => ({ ...f, busy: true }));
    try {
      await api.post("/auth/forgot-password", { email: forgot.email.trim() });
      setForgot(f => ({ ...f, busy: false, sent: true }));
    } catch {
      // Endpoint always returns 200 — only network errors land here
      setForgot(f => ({ ...f, busy: false, sent: true }));
    }
  };

  const googleReal = () => {
    if (!window.google?.accounts?.oauth2) { aaToast(t(lang, "googleNotLoaded"), "error"); return; }
    try {
      const client = window.google.accounts.oauth2.initTokenClient({
        client_id: providers.google_client_id,
        scope: "openid email profile",
        callback: async (resp) => {
          if (resp.error) { setErr(`Google sign-in failed: ${resp.error}`); return; }
          if (!resp.access_token) { setErr("Google sign-in failed: no access token returned"); return; }
          try {
            const { data } = await api.post("/auth/google", { access_token: resp.access_token, marketing_opt_in: optIn });
            if (data?.requires_2fa && data.tmp_token) { setTwofa({ tmp_token: data.tmp_token, email: data.email, method: data.method }); return; }
            onAuth(data);
          } catch (e) { setErr(e?.response?.data?.detail || "Google sign-in failed"); }
        },
        error_callback: (err) => {
          setErr(`Google sign-in failed: ${err?.type || "popup_closed"}`);
        },
      });
      client.requestAccessToken({ prompt: "consent" });
    } catch (e) {
      setErr("Google sign-in failed to initialize");
    }
  };

  const googleDemo = async () => {
    setBusy(true); setErr("");
    try {
      const fakeId = "g_" + Math.random().toString(36).slice(2);
      const { data } = await api.post("/auth/google", { email: `demo.${fakeId.slice(0,6)}@gmail.com`, name: "Google User", google_id: fakeId, marketing_opt_in: optIn });
      onAuth(data);
    } catch (e) { setErr(e?.response?.data?.detail || "Google sign-in failed"); }
    finally { setBusy(false); }
  };

  const appleSignIn = async () => {
    if (!window.AppleID?.auth) { aaToast(t(lang, "appleNotLoaded"), "error"); return; }
    setBusy(true); setErr("");
    try {
      const r = await window.AppleID.auth.signIn();
      const idToken = r?.authorization?.id_token;
      if (!idToken) {
        setErr("Apple did not return an ID token. Check Services ID config.");
        return;
      }
      const { data } = await api.post("/auth/apple", {
        identity_token: idToken,
        user: r.user,
        marketing_opt_in: optIn,
      });
      if (data?.requires_2fa && data.tmp_token) { setTwofa({ tmp_token: data.tmp_token, email: data.email, method: data.method }); return; }
      onAuth(data);
    } catch (e) {
      // Apple errors look like {error: "popup_closed_by_user", ...}
      const appleErr = e?.error || e?.message || "";
      let msg = e?.response?.data?.detail || appleErr || "Apple sign-in failed";
      if (appleErr === "popup_closed_by_user") msg = "Sign-in cancelled.";
      if (appleErr === "invalid_client") msg = "Apple says: invalid_client. Domain/Services ID not configured correctly.";
      if (appleErr === "popup_blocked_by_browser") msg = "Pop-up blocked — allow popups for this site.";
      console.error("Apple sign-in error:", e);
      setErr(msg);
    }
    finally { setBusy(false); }
  };

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", padding: 24 }} data-testid="auth-screen">
      <Logo lang={lang} />

      {/* 🔐 2FA challenge — only when backend returned requires_2fa from /auth/login */}
      {twofa && (
        <form onSubmit={submit2fa} style={{ width: "100%", maxWidth: 380, marginTop: 30 }} data-testid="twofa-screen">
          <div style={{ background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 16, marginBottom: 14 }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: "var(--gold)", marginBottom: 6 }}>Two-step sign-in</div>
            <div style={{ fontSize: 12.5, color: "var(--text-muted)", lineHeight: 1.5 }}>
              {twofa.method === "email"
                ? <>We've emailed a 6-digit code to <strong>{twofa.email}</strong>. It expires in 5 minutes.</>
                : <>Enter the 6-digit code from your authenticator app for <strong>{twofa.email}</strong>. Lost your phone? Enter one of your recovery codes.</>}
            </div>
          </div>
          <input className="input" type="text" inputMode="numeric" autoComplete="one-time-code"
                 data-testid="twofa-code-input" placeholder="123 456"
                 value={twofaCode} onChange={(e) => setTwofaCode(e.target.value)} autoFocus
                 style={{ marginBottom: 10, letterSpacing: "0.3em", textAlign: "center", fontSize: 18 }} />
          {err && <div style={{ color: "var(--danger)", fontSize: 13, marginBottom: 8 }}>{err}</div>}
          {twofa.method === "email" && (
            <div style={{ fontSize: 12, marginBottom: 8 }}>
              <button type="button" data-testid="twofa-resend-btn" onClick={resend2fa} style={{ background: "none", border: "none", color: "var(--gold)", cursor: "pointer", textDecoration: "underline", padding: 0 }}>Send a new code</button>
              {twofaNote && <span data-testid="twofa-resend-note" style={{ marginLeft: 8, color: "var(--text-muted)" }}>{twofaNote}</span>}
            </div>
          )}
          <button className="btn-gold w-full" data-testid="twofa-submit-btn" type="submit" disabled={busy || !twofaCode}>
            {busy ? <span className="spinner" /> : "Verify & sign in"}
          </button>
          <button type="button" data-testid="twofa-cancel-btn"
                  onClick={() => { setTwofa(null); setTwofaCode(""); setErr(""); }}
                  style={{ marginTop: 12, width: "100%", background: "transparent", border: "none", color: "var(--text-muted)", fontSize: 13, cursor: "pointer", textDecoration: "underline" }}>
            ← Use a different account
          </button>
        </form>
      )}

      {!twofa && (<>
      {duplicateInfo && (
        <div data-testid="duplicate-account-banner"
             style={{ width: "100%", maxWidth: 380, marginTop: 24,
                      background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)",
                      borderRadius: 12, padding: 16 }}>
          <div style={{ fontSize: 12.5, color: "var(--gold)", fontWeight: 700, letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 8 }}>
            📬 You already have an account
          </div>
          <div style={{ fontSize: 13, color: "var(--text)", lineHeight: 1.55, marginBottom: 12 }}>
            <strong>{duplicateInfo.email}</strong> is already registered. Sign in below — or pick one of these if you've lost access:
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <button data-testid="duplicate-forgot-btn"
                    onClick={() => setForgot({ open: true, email: duplicateInfo.email, sent: false, busy: false })}
                    style={{ background: "transparent", border: "1px solid var(--gold-deep)",
                             color: "var(--gold)", borderRadius: 8, padding: "8px 12px",
                             fontSize: 12.5, fontWeight: 600, cursor: "pointer" }}>
              🔑 Send password reset email
            </button>
            {!duplicateInfo.resent ? (
              <button data-testid="duplicate-resend-welcome-btn"
                      onClick={resendWelcome} disabled={duplicateInfo.busy}
                      style={{ background: "transparent", border: "1px solid var(--line)",
                               color: "var(--text-muted)", borderRadius: 8, padding: "8px 12px",
                               fontSize: 12.5, fontWeight: 600, cursor: "pointer" }}>
                {duplicateInfo.busy ? "Sending…" : "📨 Resend my welcome email"}
              </button>
            ) : (
              <div style={{ background: "rgba(34,197,94,0.08)", border: "1px solid #166534",
                            color: "#86efac", borderRadius: 8, padding: "8px 12px",
                            fontSize: 12.5, textAlign: "center" }}>
                ✓ Welcome email sent — check inbox (and Junk/Other folder first time)
              </div>
            )}
            <button onClick={() => setDuplicateInfo(null)}
                    style={{ background: "transparent", border: "none",
                             color: "var(--text-muted)", fontSize: 11.5, cursor: "pointer", marginTop: 2 }}>
              Dismiss
            </button>
          </div>
        </div>
      )}
      <form onSubmit={submit} style={{ width: "100%", maxWidth: 380, marginTop: 30 }}>
        {mode === "signup" && (
          <input className="input" data-testid="name-input" placeholder={t(lang, "fullName")} value={name} onChange={(e) => setName(e.target.value)} style={{ marginBottom: 10 }} />
        )}
        <input className="input" type="email" data-testid="email-input" placeholder={t(lang, "email")} value={email} onChange={(e) => setEmail(e.target.value)} required style={{ marginBottom: 10 }} />
        <input className="input" type="password" data-testid="password-input" placeholder={t(lang, "password")} value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} style={{ marginBottom: 10 }} />
        {mode === "signup" && partnerCode && (
          <div data-testid="partner-code-banner" style={{
            marginBottom: 10, padding: "8px 12px", borderRadius: 8,
            background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)",
            fontSize: 12, color: "var(--text)", textAlign: "center",
          }}>
            🤝 Referred by <strong style={{ color: "var(--gold)" }}>{partnerCode}</strong>
          </div>
        )}
        {mode === "signup" && (
          <label data-testid="marketing-consent-label" style={{ display: "flex", gap: 8, alignItems: "flex-start", fontSize: 12, color: "var(--text-muted)", lineHeight: 1.45, marginBottom: 10, cursor: "pointer", textAlign: "left" }}>
            <input type="checkbox" data-testid="marketing-consent-checkbox" checked={marketingOptIn}
                   onChange={(e) => setMarketingOptIn(e.target.checked)} style={{ marginTop: 2, accentColor: "var(--gold)", flexShrink: 0 }} />
            <span>Optional: Yes, send me occasional AI Advocate emails about news, offers, new features and legal tips. I can unsubscribe at any time.</span>
          </label>
        )}
        {mode === "signup" && TURNSTILE_SITE_KEY && !IS_NATIVE && (
          <div ref={turnstileRef} data-testid="turnstile-widget" style={{ marginBottom: 10, display: "flex", justifyContent: "center" }} />
        )}
        {err && <div style={{ color: "var(--danger)", fontSize: 13, marginBottom: 8 }}>{err}</div>}
        <button className="btn-gold w-full" data-testid="auth-submit-btn" type="submit" disabled={busy || (mode === "signup" && TURNSTILE_SITE_KEY && !IS_NATIVE && !turnstileToken)}>
          {busy ? <span className="spinner" /> : (mode === "signup" ? t(lang, "signUp") : t(lang, "signIn"))}
        </button>
        {mode === "signin" && (
          <div style={{ textAlign: "right", marginTop: 8 }}>
            <button type="button" data-testid="forgot-password-link"
                    onClick={() => setForgot({ open: true, email: email || "", sent: false, busy: false })}
                    style={{ background: "transparent", border: "none", color: "var(--gold-soft)", fontSize: 12.5, cursor: "pointer", padding: 0, textDecoration: "underline" }}>
              Forgot password?
            </button>
          </div>
        )}
      </form>
      <div style={{ width: "100%", maxWidth: 380, marginTop: 16, textAlign: "center", color: "var(--text-muted)" }}>
        — {t(lang, "or")} —
      </div>
      <button className="btn-ghost" data-testid="google-btn"
              onClick={providers.google_enabled ? googleReal : googleDemo}
              disabled={busy} style={{ width: "100%", maxWidth: 380, marginTop: 12 }}>
        {t(lang, "continueWithGoogle")}
      </button>
      {providers.apple_enabled && (
        <button onClick={appleSignIn} disabled={busy} data-testid="apple-btn"
                style={{ width: "100%", maxWidth: 380, marginTop: 8, padding: "12px 18px",
                  background: "#000", color: "#fff", border: "1px solid #fff", borderRadius: 14, cursor: "pointer",
                  fontSize: 15, fontWeight: 500, display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
           Sign in with Apple
        </button>
      )}
      <button data-testid="toggle-mode-btn" onClick={() => setMode(mode === "signin" ? "signup" : "signin")}
              style={{ marginTop: 20, color: "var(--gold-soft)", background: "transparent", border: "none", cursor: "pointer" }}>
        {mode === "signin" ? t(lang, "noAccount") + " " + t(lang, "signUp") : t(lang, "haveAccount") + " " + t(lang, "signIn")}
      </button>

      {/* Try Lex Free — single CTA below auth, always available */}
      <button data-testid="try-lex-free-btn" onClick={() => setShowTaster(true)}
              style={{
                marginTop: 22,
                padding: "10px 18px",
                background: "transparent",
                color: "var(--gold)",
                border: "1px solid var(--gold-deep)",
                borderRadius: 12,
                cursor: "pointer",
                fontSize: 13,
                letterSpacing: "0.02em",
                display: "inline-flex", alignItems: "center", gap: 8,
              }}>
        <Sparkles size={14} /> {t(lang, "tryLexFree")}
      </button>

      {/* Try Sample Case removed — Founder decision (2026-02): the free tier already
          allows one free Lex question without commitment, so the sample-case demo
          duplicates the funnel without adding value, while costing LLM tokens. */}

      {showWelcome && (
        <WelcomeTour lang={lang} onDone={() => { localStorage.setItem("aa_welcomed", "1"); setShowWelcome(false); setShowTaster(true); }} />
      )}
      {showTaster && (
        <TasterLex lang={lang} country={country} onClose={() => setShowTaster(false)} onSignupClick={() => { setShowTaster(false); setMode("signup"); }} />
      )}
      </>)}

      {/* 🔑 Forgot password — same-origin POST, no enumeration, success state stays static */}
      {forgot.open && (
        <div className="modal-bg" data-testid="forgot-modal" onClick={() => setForgot({ open: false, email: "", sent: false, busy: false })} style={{ zIndex: 11000 }}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()} style={{ padding: 24, maxWidth: 420 }}>
            <h2 className="brand-font gold" style={{ fontSize: 19, margin: "0 0 12px" }}>Reset your password</h2>
            {!forgot.sent ? (
              <>
                <p style={{ fontSize: 13, color: "var(--text-muted)", margin: "0 0 14px", lineHeight: 1.55 }}>
                  Enter the email on your account. We'll send a secure reset link that expires after 60 minutes.
                </p>
                <input className="input" type="email" placeholder="your@email.com" autoFocus
                       value={forgot.email} data-testid="forgot-email-input"
                       onChange={(e) => setForgot(f => ({ ...f, email: e.target.value }))}
                       onKeyDown={(e) => e.key === "Enter" && forgot.email.trim() && submitForgot()}
                       style={{ marginBottom: 12 }} />
                <button className="btn-gold w-full" data-testid="forgot-submit-btn"
                        onClick={submitForgot} disabled={forgot.busy || !forgot.email.trim()}>
                  {forgot.busy ? <span className="spinner" /> : "Send reset link"}
                </button>
                <button onClick={() => setForgot({ open: false, email: "", sent: false, busy: false })}
                        style={{ marginTop: 10, width: "100%", background: "transparent", border: "none", color: "var(--text-muted)", fontSize: 13, cursor: "pointer" }}>
                  Cancel
                </button>
              </>
            ) : (
              <>
                <p style={{ fontSize: 13, color: "var(--text)", margin: "0 0 14px", lineHeight: 1.55 }}>
                  If an account exists for <strong>{forgot.email}</strong>, a reset link has been sent. Check your inbox (and spam folder) — the link expires in 60 minutes.
                </p>
                <button className="btn-gold w-full" data-testid="forgot-done-btn"
                        onClick={() => setForgot({ open: false, email: "", sent: false, busy: false })}>
                  Got it
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

// ---------- First-run onboarding (3 swipeable cards) ----------
function WelcomeTour({ lang, onDone }) {
  const [step, setStep] = useState(0);
  const cards = [
    { icon: "/icons/ask_lex.png", title: t(lang, "tourTitle1"), body: t(lang, "tourBody1") },
    { icon: "/icons/camera.png",  title: t(lang, "tourTitle2"), body: t(lang, "tourBody2") },
    { icon: "/icons/vault.png",   title: t(lang, "tourTitle3"), body: t(lang, "tourBody3") },
  ];
  const next = () => step < cards.length - 1 ? setStep(step + 1) : onDone();
  const c = cards[step];
  return (
    <div className="modal-bg" data-testid="welcome-tour" style={{ zIndex: 10000 }}>
      <div className="modal-card" style={{ padding: 28, maxWidth: 420, textAlign: "center" }}>
        <img src={c.icon} alt="" style={{ width: 96, height: 96, objectFit: "contain", margin: "0 auto 14px", filter: "drop-shadow(0 4px 16px rgba(247,201,72,0.35))" }} />
        <h2 style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 20, margin: "0 0 10px", letterSpacing: "0.05em" }}>{c.title}</h2>
        <p style={{ color: "var(--text)", fontSize: 14, lineHeight: 1.55, margin: "0 0 24px" }}>{c.body}</p>
        <div style={{ display: "flex", justifyContent: "center", gap: 6, marginBottom: 20 }}>
          {cards.map((_, i) => (
            <span key={i} style={{ width: i === step ? 18 : 6, height: 6, borderRadius: 3, background: i === step ? "var(--gold)" : "var(--line)", transition: "0.2s" }} />
          ))}
        </div>
        <button className="btn-gold w-full" data-testid="welcome-tour-next" onClick={next}>
          {step < cards.length - 1 ? t(lang, "next") : t(lang, "tourCta")}
        </button>
        <button data-testid="welcome-tour-skip" onClick={onDone}
                style={{ marginTop: 10, background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", fontSize: 12 }}>
          {t(lang, "skip")}
        </button>
      </div>
    </div>
  );
}

// ---------- Free taster Lex chat (no signup, 1 question) ----------
function TasterLex({ lang, country, onClose, onSignupClick }) {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [available, setAvailable] = useState(true);

  // Stable per-device id (survives reloads, not incognito)
  const deviceId = useMemo(() => {
    let d = localStorage.getItem("aa_device_id");
    if (!d) { d = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`); localStorage.setItem("aa_device_id", d); }
    return d;
  }, []);

  useEffect(() => {
    api.get(`/lex/taster/status?device_id=${encodeURIComponent(deviceId)}`)
      .then(r => setAvailable(!!r.data?.available))
      .catch(() => {});
  }, [deviceId]);

  const ask = async (e) => {
    e?.preventDefault?.();
    if (!question.trim() || busy) return;
    setBusy(true); setErr(""); setAnswer("");
    try {
      const { data } = await api.post("/lex/taster", {
        message: question.trim(), device_id: deviceId, language: lang, country,
      });
      setAnswer(data.response);
      if (data.taster_id) localStorage.setItem("aa_taster_id", data.taster_id);
      setAvailable(false);
    } catch (e2) {
      setErr(e2?.response?.data?.detail || "Lex is busy — try again");
      if (e2?.response?.status === 429) setAvailable(false);
    } finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="taster-lex" style={{ zIndex: 10000 }}>
      <div className="modal-card" style={{ padding: 22, maxWidth: 480 }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 14 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <img src="/icons/ask_lex.png" alt="" style={{ width: 36, height: 36, objectFit: "contain" }} />
            <div>
              <h2 style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 17, margin: 0, letterSpacing: "0.04em" }}>{t(lang, "tasterTitle")}</h2>
              <div style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 2 }}>{t(lang, "tasterSubtitle")}</div>
            </div>
          </div>
          <button onClick={onClose} data-testid="taster-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={20} /></button>
        </div>

        {!answer && available && (
          <form onSubmit={ask}>
            <textarea data-testid="taster-input"
              value={question} onChange={(e) => setQuestion(e.target.value)}
              placeholder={t(lang, "tasterPlaceholder")}
              maxLength={500} rows={4}
              style={{ width: "100%", padding: 12, background: "var(--bg-elev)", border: "1px solid var(--line)", borderRadius: 12, color: "var(--text)", fontSize: 14, fontFamily: "inherit", resize: "vertical" }} />
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 6, fontSize: 11, color: "var(--text-muted)" }}>
              <span>{question.length}/500</span>
              <span>{t(lang, "tasterLimitNote")}</span>
            </div>
            {err && <div style={{ color: "var(--danger)", fontSize: 13, marginTop: 8 }}>{err}</div>}
            <button type="submit" className="btn-gold w-full" data-testid="taster-submit"
                    disabled={busy || question.trim().length < 4}
                    style={{ marginTop: 14 }}>
              {busy ? <span className="spinner" /> : t(lang, "tasterAskBtn")}
            </button>
          </form>
        )}

        {answer && (
          <div data-testid="taster-answer">
            <div style={{ background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 14, fontSize: 13, lineHeight: 1.6, color: "var(--text)", whiteSpace: "pre-wrap", maxHeight: "55vh", overflowY: "auto" }}>
              {answer}
            </div>
            <div style={{ marginTop: 16, padding: 14, background: "linear-gradient(135deg, rgba(247,201,72,0.12), rgba(247,201,72,0.02))", border: "1px solid var(--gold)", borderRadius: 12 }}>
              <div style={{ color: "var(--gold)", fontWeight: 600, fontSize: 13, marginBottom: 4 }}>{t(lang, "tasterUpsellTitle")}</div>
              <div style={{ color: "var(--text)", fontSize: 12, lineHeight: 1.5 }}>{t(lang, "tasterUpsellBody")}</div>
              <button className="btn-gold w-full" data-testid="taster-signup-btn" onClick={onSignupClick} style={{ marginTop: 12 }}>
                {t(lang, "tasterUpsellCta")}
              </button>
            </div>
          </div>
        )}

        {!available && !answer && (
          <div data-testid="taster-exhausted" style={{ padding: 16, background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 12, textAlign: "center" }}>
            <div style={{ color: "var(--gold)", fontWeight: 600, marginBottom: 6 }}>{t(lang, "tasterExhaustedTitle")}</div>
            <div style={{ color: "var(--text-dim)", fontSize: 13, lineHeight: 1.5, marginBottom: 14 }}>{t(lang, "tasterExhaustedBody")}</div>
            <button className="btn-gold w-full" data-testid="taster-signup-exhausted" onClick={onSignupClick}>
              {t(lang, "tasterUpsellCta")}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Lex metadata parser (Confidence / Sources / Connected-to) ----------
// Strips structured markers from Lex's reply body and returns { body, confidence, sources, connectedTo }.
// Markers are expected on their OWN line at the end of the reply, e.g.
//   [CONFIDENCE: HIGH]
//   [SOURCES: Housing Act 2004 s.213; Smith v Jones [2019] EWCA Civ 123]
//   [CONNECTED_TO: deposit dispute with previous landlord]
function parseLexMetadata(raw) {
  if (!raw || typeof raw !== "string") return { body: raw || "", confidence: null, sources: [], connectedTo: null };
  let confidence = null, sources = [], connectedTo = null;
  // Line-based match so source values can contain [...] (e.g. "Smith v Jones [2019]")
  const lineRe = /^\s*\[(CONFIDENCE|SOURCES|CONNECTED_TO):\s*([\s\S]*?)\]\s*$/im;
  const lines = raw.split(/\r?\n/);
  const kept = [];
  for (const line of lines) {
    const m = line.match(lineRe);
    if (m) {
      const key = m[1].toUpperCase();
      const val = m[2].trim();
      if (key === "CONFIDENCE") confidence = val.toUpperCase();
      else if (key === "SOURCES") {
        sources = val.split(/[;|]/).map(s => s.trim()).filter(s => s && s !== "—" && s !== "-");
      } else if (key === "CONNECTED_TO") {
        // Strip leading "#N" reference (used for backend → session_id lookup) so chip text is clean
        connectedTo = val.replace(/^#\d+\s*[-:|–]?\s*/, "").replace(/^["']|["']$/g, "").trim();
      }
    } else {
      kept.push(line);
    }
  }
  const body = kept.join("\n").replace(/\n{3,}/g, "\n\n").trim();
  return { body, confidence, sources, connectedTo };
}

// Map a source citation string to its best-guess official-source URL.
// UK case ("X v Y [YYYY]")              → BAILII search
// EU regulation / directive             → EUR-Lex search
// UK statute ("X Act YYYY")              → legislation.gov.uk search
// fallback                              → Google site-restricted search
function buildSourceUrl(source) {
  if (!source || typeof source !== "string") return null;
  const s = source.trim();
  if (!s || s === "—" || s === "-") return null;
  const q = encodeURIComponent(s);

  // UK case law: " v " or " v. " with surrounding name parts
  if (/\b[A-Z][\w'.-]+\s+v\.?\s+[A-Z][\w'.-]+/.test(s)) {
    return `https://www.bailii.org/cgi-bin/sino_search_1.cgi?query=${q}`;
  }
  // EU regulation or directive
  if (/regulation\s*\(eu\)/i.test(s) || /^directive\s+\d/i.test(s) || /\beu\s+\d{4}\/\d+/i.test(s)) {
    return `https://eur-lex.europa.eu/search.html?qid=&text=${q}`;
  }
  // UK statute ("Housing Act 2004", "s.213 Housing Act", "Consumer Rights Act 2015 s.54")
  if (/\bact\s+\d{4}\b/i.test(s) || /^s\.?\s*\d/i.test(s) || /\bschedule\s+\d/i.test(s)) {
    return `https://www.legislation.gov.uk/search?text=${q}`;
  }
  // Fallback — Google scoped to canonical legal sources
  return `https://www.google.com/search?q=${q}+site%3Alegislation.gov.uk+OR+site%3Abailii.org+OR+site%3Aeur-lex.europa.eu`;
}

// Render Lex message body with inline [1], [2] citation pills that open the actual
// BAILII / legislation.gov.uk source URL. Falls back to the raw text if no citations.
function renderWithCitationPills(text, citations, msgIdx) {
  if (!text || !Array.isArray(citations) || citations.length === 0) return text;
  const byN = new Map(citations.map((c) => [c.n, c]));
  // Split on any [n] marker, keeping the markers
  const parts = text.split(/(\[\d+\])/g);
  return parts.map((part, idx) => {
    const m = /^\[(\d+)\]$/.exec(part);
    if (m) {
      const n = parseInt(m[1], 10);
      const cite = byN.get(n);
      if (cite && cite.url) {
        return (
          <a
            key={idx}
            href={cite.url}
            target="_blank"
            rel="noopener noreferrer"
            title={cite.title}
            data-testid={`citation-pill-${msgIdx}-${n}`}
            onClick={(e) => {
              e.stopPropagation();
              // On native (iOS/Android), open in the in-app browser sheet (Safari View
              // Controller / Chrome Custom Tab) so users stay inside the app — this is
              // also required for App Store approval (no bouncing to mobile Safari).
              if (isNative()) {
                e.preventDefault();
                nativeOpenExternal(cite.url);
              }
            }}
            style={{
              display: "inline-flex",
              alignItems: "center",
              gap: 2,
              background: cite.source === "official" ? "var(--gold)" : "rgba(247,201,72,0.2)",
              color: cite.source === "official" ? "#0a0a0a" : "var(--gold)",
              border: `1px solid ${cite.source === "official" ? "var(--gold-deep)" : "var(--gold-deep)"}`,
              borderRadius: 999,
              padding: "1px 7px",
              fontSize: 10.5,
              fontWeight: 700,
              textDecoration: "none",
              margin: "0 1px",
              lineHeight: 1.4,
              verticalAlign: "baseline",
            }}
          >
            [{n}]
          </a>
        );
      }
    }
    return <React.Fragment key={idx}>{linkifyStatutes(part, `${msgIdx}-${idx}`)}</React.Fragment>;
  });
}

// ---------- Citation Tooltips (auto-detect UK statute references) ----------
// Converts inline references like "s.213 Housing Act 2004", "section 21 HA 1988",
// or "Housing Act 2004" into clickable gold chips that open legislation.gov.uk
// in the in-app browser. Pure trust-builder — users can verify Lex's sources
// without leaving the conversation.
//
// Conservative regex: matches "[s.NUM | section NUM] [Act-name] [year]" or just
// "[Capitalised Act Name] [4-digit year]". Anchored to "Act" to keep false
// positives low — we don't want to underline every random number.
const STATUTE_PATTERN = /\b(?:(?:s\.?|section)\s*(\d+[A-Za-z]*)\s+)?((?:[A-Z][A-Za-z]+\s+){1,5})(Act|Regulations?|Order)\s+(\d{4})\b/g;

function linkifyStatutes(text, keyPrefix = "stat") {
  if (typeof text !== "string" || !text) return text;
  const out = [];
  let lastIdx = 0;
  let m;
  let idx = 0;
  STATUTE_PATTERN.lastIndex = 0;
  while ((m = STATUTE_PATTERN.exec(text)) !== null) {
    if (m.index > lastIdx) out.push(text.slice(lastIdx, m.index));
    const sectionNum = m[1];
    const actName = (m[2] || "").trim();
    const actType = m[3];
    const year = m[4];
    const label = `${actName} ${actType} ${year}`;
    const fullMatch = m[0];
    const query = encodeURIComponent(label + (sectionNum ? ` section ${sectionNum}` : ""));
    const url = `https://www.legislation.gov.uk/search?text=${query}`;
    out.push(
      <a
        key={`${keyPrefix}-${idx++}`}
        href={url}
        target="_blank"
        rel="noopener noreferrer"
        title={`Open ${label}${sectionNum ? ` (section ${sectionNum})` : ""} on legislation.gov.uk`}
        data-testid={`statute-chip-${idx}`}
        onClick={(e) => {
          e.stopPropagation();
          if (typeof isNative === "function" && isNative()) {
            e.preventDefault();
            nativeOpenExternal(url);
          }
        }}
        style={{
          display: "inline",
          background: "rgba(247,201,72,0.12)",
          color: "var(--gold)",
          borderBottom: "1px dashed var(--gold-deep)",
          textDecoration: "none",
          padding: "0 2px",
          borderRadius: 3,
          fontWeight: 600,
          cursor: "pointer",
        }}
      >
        {fullMatch}
      </a>
    );
    lastIdx = m.index + fullMatch.length;
  }
  if (lastIdx < text.length) out.push(text.slice(lastIdx));
  return out.length ? out : text;
}



// ---------- Voice Recording Hook ----------
const useRecorder = () => {
  const mr = useRef(null); const chunks = useRef([]);
  const [recording, setRecording] = useState(false);

  const start = async () => {
    // Respect the user's app-level mic disable (set in Settings → Microphone access).
    // We refuse to acquire the stream entirely if they've explicitly turned it off —
    // they get a clear toast directing them back to Settings.
    if (localStorage.getItem("aa_mic_disabled") === "1") {
      aaToast("Microphone is disabled in your settings. Re-enable it in Settings → Microphone access.", "error");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunks.current = [];
      recorder.ondataavailable = (e) => chunks.current.push(e.data);
      recorder.start();
      mr.current = { recorder, stream };
      setRecording(true);
    } catch (e) { aaToast("Microphone access denied. Please enable it in Settings.", "error"); }
  };
  const stop = () => new Promise((resolve) => {
    if (!mr.current) return resolve(null);
    const { recorder, stream } = mr.current;
    recorder.onstop = () => {
      stream.getTracks().forEach(t => t.stop());
      const blob = new Blob(chunks.current, { type: "audio/webm" });
      mr.current = null; setRecording(false); resolve(blob);
    };
    recorder.stop();
  });
  return { recording, start, stop };
};

// ---------- "Hey Lex" Wake-Word Hook ----------
// Continuous SpeechRecognition listening for the phrase "hey lex" / "hi lex" / "ok lex".
// When detected, fires onWake(). Works in Chrome / Edge / Safari (with permission).
// Multilingual: uses the user's chosen lang so the recognizer picks up local accents.
const useHeyLex = ({ enabled, lang, onWake }) => {
  const recRef = useRef(null);
  const stoppedRef = useRef(false);
  // Buffer to also catch any text spoken right after the wake word in the same utterance
  const trailingRef = useRef("");

  useEffect(() => {
    if (!enabled) {
      try { recRef.current?.stop(); } catch {}
      recRef.current = null;
      stoppedRef.current = true;
      return;
    }
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return; // unsupported browser

    stoppedRef.current = false;
    const rec = new SR();
    rec.continuous = true;
    rec.interimResults = true;
    rec.lang = lang || "en-GB";

    rec.onresult = (event) => {
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = (event.results[i][0].transcript || "").toLowerCase().trim();
        // Wake-word variants across languages
        const wakeMatch = transcript.match(/(?:^|\s)(?:hey|hi|okay|ok|hola|salam|你好|bonjour|hallo|ciao|olá|namaste)[ ,.]*(?:lex|leks|lekss|лекс)\b(.*)$/);
        if (wakeMatch) {
          // Capture anything spoken AFTER "hey lex" in the same utterance (e.g. "hey lex, my landlord is keeping my deposit")
          const trailing = (wakeMatch[1] || "").trim();
          trailingRef.current = trailing;
          try { rec.stop(); } catch {}
          onWake(trailing);
          return;
        }
      }
    };
    rec.onend = () => {
      if (!stoppedRef.current) {
        try { rec.start(); } catch {}
      }
    };
    rec.onerror = (e) => {
      if (e?.error === "not-allowed" || e?.error === "service-not-allowed") {
        stoppedRef.current = true;
      }
    };
    try { rec.start(); recRef.current = rec; } catch {}

    return () => {
      stoppedRef.current = true;
      try { rec.stop(); } catch {}
      recRef.current = null;
    };
  }, [enabled, lang, onWake]);
};

// ---------- Siri-style Voice Mode (hands-free, cross-platform reliable) ----------
// Uses MediaRecorder + WebAudio silence detection + Whisper STT + OpenAI TTS.
// Works on iOS Safari, Android, Chrome, Edge, Firefox.
//
// iOS audio-unlock trick: on first ever user gesture in the app, we prime an AudioContext
// + a silent <audio> element so subsequent programmatic playback isn't blocked.
let _audioUnlocked = false;
const unlockAudio = () => {
  if (_audioUnlocked) return;
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (Ctx) {
      const ctx = new Ctx();
      const buffer = ctx.createBuffer(1, 1, 22050);
      const src = ctx.createBufferSource();
      src.buffer = buffer; src.connect(ctx.destination); src.start(0);
      ctx.resume?.();
    }
    const a = document.createElement("audio");
    a.muted = true; a.playsInline = true; a.preload = "auto";
    a.src = "data:audio/mp3;base64,SUQzBAAAAAAAI1RTU0UAAAAPAAADTGF2ZjU4Ljc2LjEwMAAAAAAAAAAAAAAA//tQwAADB8AhSmxhIBHHCk6ABMjMTRgQRMAAAAAA////////////////////////////////////////////////////8AAAA8";
    a.play().catch(() => {});
    _audioUnlocked = true;
  } catch {}
};

function VoiceModeOverlay({ lang, country, category, initialText, onClose }) {
  const [phase, setPhase] = useState("ready"); // ready | listening | thinking | speaking | tap-to-play
  const [transcript, setTranscript] = useState("");
  const [reply, setReply] = useState("");
  const [error, setError] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [pendingAudioUrl, setPendingAudioUrl] = useState(null);

  const streamRef = useRef(null);
  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const audioCtxRef = useRef(null);
  const analyserRef = useRef(null);
  const rafRef = useRef(null);
  const silenceStartRef = useRef(0);
  const speakingDetectedRef = useRef(false);
  const audioElRef = useRef(null);
  const cancelledRef = useRef(false);
  const startTimeRef = useRef(0);

  const SILENCE_MS = 1200;
  const SPEECH_THRESH = 0.012;
  const MAX_RECORD_MS = 30000;

  const stopAll = useCallback(() => {
    if (rafRef.current) cancelAnimationFrame(rafRef.current);
    rafRef.current = null;
    try { recorderRef.current?.stop(); } catch {}
    recorderRef.current = null;
    try { audioCtxRef.current?.close(); } catch {}
    audioCtxRef.current = null; analyserRef.current = null;
    try { streamRef.current?.getTracks().forEach(t => t.stop()); } catch {}
    streamRef.current = null;
    try { audioElRef.current?.pause(); } catch {}
  }, []);

  // Attempt to play TTS; if iOS autoplay blocks, surface a "Tap to hear" button
  const tryPlayAudio = useCallback(async (url) => {
    const a = audioElRef.current;
    if (!a) { startListening(); return; }
    a.src = url;
    a.onended = () => { if (!cancelledRef.current) startListening(); };
    try {
      await a.play();
      setPendingAudioUrl(null);
    } catch (err) {
      // iOS blocked it — show the tap button
      setPendingAudioUrl(url);
      setPhase("tap-to-play");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const sendAudio = useCallback(async (blob) => {
    if (!blob || blob.size < 1500) {
      if (!cancelledRef.current) startListening();
      return;
    }
    setPhase("thinking");
    try {
      const fd = new FormData();
      fd.append("audio", blob, "voice.webm");
      fd.append("language", (lang || "en").split("-")[0]);
      const stt = await api.post("/voice/transcribe", fd);
      const userText = (stt.data?.text || "").trim();
      if (cancelledRef.current) return;
      if (!userText) { startListening(); return; }
      setTranscript(userText);
      const chat = await api.post("/lex/chat", {
        session_id: sessionId, message: userText, language: lang, country, category: category || "ask_lex",
      });
      if (cancelledRef.current) return;
      setSessionId(chat.data.session_id);
      setReply(chat.data.response);
      setPhase("speaking");
      const tts = await api.post("/voice/tts",
        { text: chat.data.response, language: (lang || "en").split("-")[0] },
        { responseType: "blob" });
      if (cancelledRef.current) return;
      tryPlayAudio(URL.createObjectURL(tts.data));
    } catch (e) {
      const msg = e?.response?.data?.detail || e?.message || "Network error";
      setError(msg);
      setPhase("ready");
      setTimeout(() => { if (!cancelledRef.current) { setError(""); startListening(); } }, 1500);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, lang, country, category, tryPlayAudio]);

  const startListening = useCallback(async () => {
    if (cancelledRef.current) return;
    setTranscript(""); setReply(""); setError(""); setPendingAudioUrl(null);
    setPhase("listening");
    speakingDetectedRef.current = false;
    silenceStartRef.current = 0;
    chunksRef.current = [];

    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    } catch (e) {
      setError("Microphone permission denied. Please enable it in your browser settings.");
      setPhase("ready");
      return;
    }
    streamRef.current = stream;
    startTimeRef.current = Date.now();

    const mime = (typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported) ?
      (MediaRecorder.isTypeSupported("audio/mp4") ? "audio/mp4" :
       MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" :
       MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "") : "";
    let recorder;
    try { recorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream); }
    catch (e) { setError("Recording not supported in this browser."); setPhase("ready"); return; }
    recorderRef.current = recorder;

    recorder.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunksRef.current.push(e.data); };
    recorder.onstop = () => {
      const blob = new Blob(chunksRef.current, { type: mime || "audio/webm" });
      try { streamRef.current?.getTracks().forEach(t => t.stop()); } catch {}
      try { audioCtxRef.current?.close(); } catch {}
      audioCtxRef.current = null; analyserRef.current = null;
      streamRef.current = null;
      sendAudio(blob);
    };
    try { recorder.start(); } catch (e) { setError("Could not start recorder"); setPhase("ready"); return; }

    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      const ctx = new Ctx();
      audioCtxRef.current = ctx;
      const src = ctx.createMediaStreamSource(stream);
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 1024;
      analyserRef.current = analyser;
      src.connect(analyser);
      const buf = new Uint8Array(analyser.fftSize);

      const tick = () => {
        if (!analyserRef.current || cancelledRef.current) return;
        analyser.getByteTimeDomainData(buf);
        let sum = 0;
        for (let i = 0; i < buf.length; i++) {
          const v = (buf[i] - 128) / 128;
          sum += v * v;
        }
        const rms = Math.sqrt(sum / buf.length);
        const now = Date.now();
        const elapsed = now - startTimeRef.current;
        if (rms > SPEECH_THRESH) {
          speakingDetectedRef.current = true;
          silenceStartRef.current = 0;
        } else if (speakingDetectedRef.current) {
          if (silenceStartRef.current === 0) silenceStartRef.current = now;
          else if (now - silenceStartRef.current > SILENCE_MS) {
            try { recorder.stop(); } catch {}
            return;
          }
        }
        if (elapsed > MAX_RECORD_MS) { try { recorder.stop(); } catch {}; return; }
        rafRef.current = requestAnimationFrame(tick);
      };
      rafRef.current = requestAnimationFrame(tick);
    } catch (e) {
      setTimeout(() => { try { recorder.stop(); } catch {} }, 8000);
    }
  }, [sendAudio]);

  const sendInitialText = useCallback(async (text) => {
    setPhase("thinking");
    setTranscript(text);
    try {
      const chat = await api.post("/lex/chat", { session_id: sessionId, message: text, language: lang, country, category: category || "ask_lex" });
      if (cancelledRef.current) return;
      setSessionId(chat.data.session_id);
      setReply(chat.data.response);
      setPhase("speaking");
      const tts = await api.post("/voice/tts", { text: chat.data.response, language: (lang || "en").split("-")[0] }, { responseType: "blob" });
      if (cancelledRef.current) return;
      tryPlayAudio(URL.createObjectURL(tts.data));
    } catch (e) {
      setError(e?.response?.data?.detail || "Could not reach Lex.");
      setPhase("ready");
      setTimeout(() => { if (!cancelledRef.current) { setError(""); startListening(); } }, 1500);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionId, lang, country, category, tryPlayAudio, startListening]);

  useEffect(() => {
    cancelledRef.current = false;
    unlockAudio();
    const initial = (initialText || "").trim();
    if (initial.length > 2) sendInitialText(initial);
    else startListening();
    return () => { cancelledRef.current = true; stopAll(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const phaseLabel = phase === "listening" ? "Listening…"
                    : phase === "thinking" ? "Thinking…"
                    : phase === "speaking" ? "Lex is speaking…"
                    : phase === "tap-to-play" ? "Tap to hear Lex"
                    : "Tap mic to speak";

  return (
    <div className="modal-bg" data-testid="voice-mode-overlay" style={{ background: "rgba(0,0,0,0.96)" }}>
      <div style={{ maxWidth: 480, margin: "0 auto", padding: 24, height: "100vh", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", position: "relative" }}>
        <button onClick={onClose} data-testid="voice-mode-close" style={{ position: "absolute", top: 22, right: 22, background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}>
          <X size={28} />
        </button>

        <div className={`voice-orb ${phase}`} data-testid="voice-orb" style={{
          width: 180, height: 180, borderRadius: "50%",
          background: "#000",
          border: "3px solid var(--gold)",
          overflow: "hidden",
          display: "flex", alignItems: "center", justifyContent: "center",
          boxShadow: phase === "speaking" ? "0 0 60px rgba(247,201,72,0.85)"
                    : phase === "thinking" ? "0 0 30px rgba(247,201,72,0.45)"
                    : phase === "listening" ? "0 0 50px rgba(247,201,72,0.75)"
                    : "0 0 18px rgba(247,201,72,0.35)",
          marginBottom: 26,
          animation: phase === "listening" ? "voicePulse 1.6s ease-in-out infinite" : "none",
        }}>
          <img src="/assets/lex.jpg" alt="Lex" style={{ width: "100%", height: "100%", objectFit: "cover", borderRadius: "50%", mixBlendMode: "lighten" }} />
        </div>

        <div data-testid="voice-mode-phase" style={{ fontSize: 14, color: "var(--gold)", letterSpacing: "0.08em", textTransform: "uppercase", fontFamily: "Cinzel, serif", marginBottom: 16 }}>
          {phaseLabel}
        </div>

        {transcript && (
          <div data-testid="voice-mode-transcript" style={{ color: "var(--text-dim)", fontSize: 13, textAlign: "center", padding: "0 14px", marginBottom: 10, fontStyle: "italic" }}>
            "{transcript}"
          </div>
        )}
        {reply && (
          <div data-testid="voice-mode-reply" style={{ color: "var(--text)", fontSize: 14, textAlign: "center", padding: "0 14px", maxHeight: "26vh", overflowY: "auto", lineHeight: 1.55 }}>
            {reply}
          </div>
        )}
        {error && (
          <div data-testid="voice-mode-error" style={{ color: "#fca5a5", fontSize: 13, textAlign: "center", padding: "10px 14px", marginTop: 8, background: "rgba(127,29,29,0.3)", border: "1px solid #7f1d1d", borderRadius: 10 }}>
            {error}
          </div>
        )}

        {/* "Tap to hear Lex" fallback for iOS autoplay block */}
        {phase === "tap-to-play" && pendingAudioUrl && (
          <button data-testid="voice-mode-tap-to-play"
            onClick={async () => {
              const a = audioElRef.current;
              if (!a) return;
              try { await a.play(); setPhase("speaking"); setPendingAudioUrl(null); }
              catch (err) { setError("Could not play audio. " + (err?.message || "")); }
            }}
            style={{ marginTop: 16, padding: "14px 24px", background: "var(--gold)", color: "#1a1300",
                     border: "none", borderRadius: 30, fontWeight: 700, fontSize: 15,
                     boxShadow: "0 0 24px rgba(247,201,72,0.7)", cursor: "pointer",
                     fontFamily: "Cinzel, serif", letterSpacing: "0.06em" }}>
            ▶ TAP TO HEAR LEX
          </button>
        )}

        <div style={{ marginTop: "auto", display: "flex", gap: 12 }}>
          <button onClick={() => { unlockAudio(); stopAll(); try { audioElRef.current?.pause(); } catch {}; startListening(); }}
            data-testid="voice-mode-mic" title={t(lang, "talkToLex")}
            style={{ background: "#000", border: "2px solid var(--gold)", borderRadius: "50%",
                     width: 76, height: 76, cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
                     boxShadow: phase === "listening" ? "0 0 20px rgba(247,201,72,0.6)" : "none" }}>
            <Mic size={32} style={{ color: "var(--gold)" }} />
          </button>
        </div>

        <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 14, textAlign: "center", padding: "0 20px" }}>
          Speak naturally. Lex will respond when you pause for ~2 seconds.
          <br/>Tap the gold mic to re-speak · Tap X to close.
        </div>

        <audio ref={audioElRef} style={{ display: "none" }} playsInline />
      </div>
    </div>
  );
}


// ---------- Strategic helper panels — Outcome Ladder + Devil's Advocate ----------
// Both render below a Lex answer when the user taps the corresponding button.
// Designed to feel premium and structured without overwhelming the chat flow.

function OutcomeLadderPanel({ ladder }) {
  const probColor = (p) => {
    if (!p) return "var(--text-muted)";
    const x = String(p).toLowerCase();
    if (x.includes("high")) return "#fca5a5";
    if (x.includes("moderate")) return "#f7c948";
    return "#86efac";
  };
  const Step = ({ data, accent }) => (
    <div data-testid={`ladder-step-${data?.label}`} style={{ background: "var(--bg-2)", border: `1px solid ${accent}`, borderLeft: `3px solid ${accent}`, borderRadius: 10, padding: 12, marginBottom: 8 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6, gap: 8 }}>
        <div style={{ color: accent, fontWeight: 700, fontSize: 12, letterSpacing: "0.04em", textTransform: "uppercase" }}>{data?.label}</div>
        {data?.probability && (
          <div style={{ fontSize: 10, color: probColor(data.probability), background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 6, padding: "2px 8px", textTransform: "uppercase", fontWeight: 600 }}>
            {data.probability}
          </div>
        )}
      </div>
      <div style={{ color: "var(--text)", fontSize: 13, lineHeight: 1.5, marginBottom: 6 }}>{data?.summary}</div>
      {data?.next_step && (
        <div style={{ fontSize: 12, color: "var(--gold)", fontWeight: 600, marginTop: 6 }}>→ {data.next_step}</div>
      )}
      {data?.what_triggers_it && (
        <div style={{ fontSize: 11.5, color: "var(--text-dim)", marginTop: 4, fontStyle: "italic" }}>Avoid: {data.what_triggers_it}</div>
      )}
      {data?.how_to_aim_for_it && (
        <div style={{ fontSize: 11.5, color: "var(--text-dim)", marginTop: 4, fontStyle: "italic" }}>Aim: {data.how_to_aim_for_it}</div>
      )}
    </div>
  );
  return (
    <div data-testid="outcome-ladder-panel" style={{ marginTop: 10, background: "rgba(247,201,72,0.04)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 12 }}>
      {ladder?.headline && (
        <div style={{ fontSize: 13, color: "var(--gold)", fontWeight: 700, marginBottom: 10, fontFamily: "'Cinzel', serif", letterSpacing: "0.02em" }}>
          {ladder.headline}
        </div>
      )}
      <Step data={ladder?.worst_case} accent="#fca5a5" />
      <Step data={ladder?.likely_case} accent="#f7c948" />
      <Step data={ladder?.best_case} accent="#86efac" />
      {ladder?.calm_note && (
        <div style={{ fontSize: 12.5, color: "var(--text-dim)", marginTop: 8, padding: "8px 10px", background: "var(--bg-card)", borderRadius: 8, fontStyle: "italic", lineHeight: 1.5 }}>
          {ladder.calm_note}
        </div>
      )}
    </div>
  );
}

function DevilAdvocatePanel({ devil }) {
  return (
    <div data-testid="devil-advocate-panel" style={{ marginTop: 10, background: "rgba(239,68,68,0.05)", border: "1px solid rgba(239,68,68,0.35)", borderRadius: 12, padding: 12 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
        <Scale size={16} color="#fca5a5" />
        <div style={{ fontSize: 13, color: "#fca5a5", fontWeight: 700, fontFamily: "'Cinzel', serif" }}>Their argument: what the other side will say</div>
      </div>
      {devil?.their_position_in_one_line && (
        <div style={{ background: "var(--bg-2)", borderLeft: "3px solid #fca5a5", borderRadius: 6, padding: "8px 10px", marginBottom: 10, fontSize: 13, color: "var(--text)", fontStyle: "italic" }}>
          "{devil.their_position_in_one_line}"
        </div>
      )}

      {Array.isArray(devil?.their_strongest_arguments) && devil.their_strongest_arguments.length > 0 && (
        <div style={{ marginBottom: 12 }}>
          <div style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>Their strongest arguments</div>
          {devil.their_strongest_arguments.map((a, idx) => (
            <div key={idx} style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 8, padding: 10, marginBottom: 6 }}>
              <div style={{ fontSize: 12.5, color: "var(--text)", fontWeight: 600, marginBottom: 4 }}>{idx + 1}. {a.argument}</div>
              {a.why_it_might_work && (
                <div style={{ fontSize: 11.5, color: "var(--text-dim)", marginBottom: 4 }}>⚠ Why it might work: {a.why_it_might_work}</div>
              )}
              {a.how_to_neutralise_it && (
                <div style={{ fontSize: 11.5, color: "#86efac" }}>✓ Your counter: {a.how_to_neutralise_it}</div>
              )}
            </div>
          ))}
        </div>
      )}

      {Array.isArray(devil?.evidence_they_will_try_to_use) && devil.evidence_they_will_try_to_use.length > 0 && (
        <div style={{ marginBottom: 12 }}>
          <div style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 4 }}>Evidence they'll use</div>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "var(--text-dim)", lineHeight: 1.6 }}>
            {devil.evidence_they_will_try_to_use.map((e, i) => <li key={i}>{e}</li>)}
          </ul>
        </div>
      )}

      {Array.isArray(devil?.questions_they_will_try_to_trap_you_with) && devil.questions_they_will_try_to_trap_you_with.length > 0 && (
        <div style={{ marginBottom: 12 }}>
          <div style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 4 }}>Loaded questions to expect</div>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "var(--text-dim)", lineHeight: 1.6, fontStyle: "italic" }}>
            {devil.questions_they_will_try_to_trap_you_with.map((q, i) => <li key={i}>"{q}"</li>)}
          </ul>
        </div>
      )}

      {devil?.your_weakest_point && (
        <div style={{ background: "rgba(252,165,165,0.08)", border: "1px solid rgba(252,165,165,0.3)", borderRadius: 8, padding: 10, marginBottom: 8 }}>
          <div style={{ fontSize: 11, color: "#fca5a5", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 4 }}>Your weakest point (honest)</div>
          <div style={{ fontSize: 12.5, color: "var(--text)", lineHeight: 1.5 }}>{devil.your_weakest_point}</div>
        </div>
      )}

      {devil?.your_strongest_counter && (
        <div style={{ background: "rgba(34,197,94,0.08)", border: "1px solid rgba(34,197,94,0.3)", borderRadius: 8, padding: 10, marginBottom: 8 }}>
          <div style={{ fontSize: 11, color: "#86efac", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 4 }}>Your best counter</div>
          <div style={{ fontSize: 12.5, color: "var(--text)", lineHeight: 1.5 }}>{devil.your_strongest_counter}</div>
        </div>
      )}

      {Array.isArray(devil?.preparation_checklist) && devil.preparation_checklist.length > 0 && (
        <div>
          <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 4 }}>Preparation checklist</div>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, color: "var(--text)", lineHeight: 1.6 }}>
            {devil.preparation_checklist.map((p, i) => <li key={i}>{p}</li>)}
          </ul>
        </div>
      )}
    </div>
  );
}


// 👥 InviteWitnessFromChatPanel — quick witness-invite trigger from inside the
// Lex chat. The context is pre-filled from the user's question + Lex's reply.
function InviteWitnessFromChatPanel({ caseId, initialContext, onClose }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [context, setContext] = useState(initialContext || "");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [copied, setCopied] = useState(false);
  const [err, setErr] = useState("");

  const send = async () => {
    if (!caseId) { setErr("This chat isn't linked to a case yet. Open the chat from inside a case to invite a witness."); return; }
    if (name.trim().length < 2 || context.trim().length < 20) {
      setErr("Add a witness name and at least 20 chars of context."); return;
    }
    setBusy(true); setErr("");
    try {
      const { data } = await api.post(`/cases/${caseId}/witness/invite`, {
        witness_name: name.trim(),
        witness_email: email.trim() || null,
        context_for_witness: context.trim(),
      });
      setResult(data);
    } catch (e) { setErr(e?.response?.data?.detail || "Failed"); }
    finally { setBusy(false); }
  };

  const copyLink = (link) => {
    navigator.clipboard.writeText(link);
    setCopied(true); setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div data-testid="invite-witness-chat-panel" style={{ marginTop: 10, background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
        <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em" }}>
          👥 Invite a witness about this
        </div>
        <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", fontSize: 16 }} data-testid="invite-witness-chat-close">×</button>
      </div>
      {!result ? (
        <>
          <p style={{ color: "var(--text-dim)", fontSize: 11.5, marginBottom: 8, lineHeight: 1.5 }}>
            We've pre-filled the context from this chat. Edit anything you don't want to share with the witness, then send.
          </p>
          <input className="input" placeholder="Witness's name *" value={name} onChange={(e) => setName(e.target.value)} data-testid="invite-witness-chat-name" style={{ marginBottom: 6, fontSize: 12.5 }} />
          <input className="input" type="email" placeholder="Witness's email (optional — we'll send the link)" value={email} onChange={(e) => setEmail(e.target.value)} data-testid="invite-witness-chat-email" style={{ marginBottom: 6, fontSize: 12.5 }} />
          <textarea className="input" rows={5} value={context} onChange={(e) => setContext(e.target.value)} data-testid="invite-witness-chat-context"
            style={{ marginBottom: 8, fontSize: 12 }} />
          {err && <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", color: "#fca5a5", padding: 8, borderRadius: 6, fontSize: 11.5, marginBottom: 8 }}>{err}</div>}
          <button className="btn-gold w-full" onClick={send} disabled={busy || !caseId} data-testid="invite-witness-chat-send">
            {busy ? <span className="spinner" /> : "Generate secure link"}
          </button>
        </>
      ) : (
        <div data-testid="invite-witness-chat-result">
          <div style={{ padding: 10, background: "rgba(34,197,94,0.10)", border: "1px solid #22c55e", borderRadius: 8, marginBottom: 8, color: "#86efac", fontSize: 12 }}>
            ✓ Invite created. {result.email_sent ? "Email sent." : "Copy the link to share."}
          </div>
          <div style={{ background: "var(--bg-2)", border: "1px solid var(--gold-deep)", borderRadius: 6, padding: 8, marginBottom: 8, wordBreak: "break-all", fontSize: 10.5, color: "var(--text-dim)", fontFamily: "monospace" }} data-testid="invite-witness-chat-link">
            {result.magic_link}
          </div>
          <button onClick={() => copyLink(result.magic_link)} className="btn-gold w-full" data-testid="invite-witness-chat-copy" style={{ fontSize: 12 }}>
            {copied ? "✓ Copied" : "Copy link"}
          </button>
        </div>
      )}
    </div>
  );
}


// ---------- Lex Chat ----------
function LexChat({ lang, country, category, title, onClose, autoMic = false, tier = "free", onSwitchCategory, onSwitchTool, initialSeed = "", resumeSessionId = null, caseId = null }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [lexStatus, setLexStatus] = useState("");
  const [sessionId, setSessionId] = useState(null);
  const [deepThink, setDeepThink] = useState(false);
  const [dtUsed, setDtUsed] = useState(null); // {used, limit}
  const [smartCat, setSmartCat] = useState(null);  // suggested category banner
  // 🌍 Per-thread jurisdiction override — see JurisdictionPill below the chat.
  // Lets the user ask "actually, what about UK law?" without leaving their profile
  // permanently. Initialized from the profile country and resets per LexChat mount.
  const [threadCountry, setThreadCountry] = useState(country);
  const [jurisdictionPickerOpen, setJurisdictionPickerOpen] = useState(false);
  useEffect(() => { setThreadCountry(country); }, [country]);
  const { recording, start, stop } = useRecorder();
  const audioRef = useRef(null);
  const scrollRef = useRef(null);
  const autoStartedRef = useRef(false);
  const seedSentRef = useRef(false);
  const classifiedRef = useRef(false);

  // 🔊 Opt-in "Read aloud" per Lex reply. We track which message is speaking
  // so the icon can switch to a stop control. Nothing auto-plays — this is a
  // user-triggered action only (sister feature request, Feb 2026).
  const [speakingIdx, setSpeakingIdx] = useState(null);
  const ttsAudioRef = useRef(null);
  const stopSpeaking = useCallback(() => {
    try { ttsAudioRef.current?.pause(); } catch {}
    ttsAudioRef.current = null;
    setSpeakingIdx(null);
  }, []);
  const speakMessage = useCallback(async (idx, text) => {
    if (!text || !text.trim()) return;
    if (speakingIdx === idx) { stopSpeaking(); return; }
    stopSpeaking();
    setSpeakingIdx(idx);
    try {
      const r = await api.post("/voice/tts",
        { text: text.slice(0, 4000), language: (lang || "en").split("-")[0] },
        { responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      const a = new Audio(url);
      ttsAudioRef.current = a;
      a.onended = () => { URL.revokeObjectURL(url); setSpeakingIdx(null); ttsAudioRef.current = null; };
      a.onerror = () => { URL.revokeObjectURL(url); setSpeakingIdx(null); ttsAudioRef.current = null; };
      await a.play();
    } catch (e) {
      setSpeakingIdx(null);
      aaToast("Couldn't read this aloud. Try again in a moment.", "error");
    }
  }, [lang, speakingIdx, stopSpeaking]);
  // Stop any in-flight audio when the chat modal closes
  useEffect(() => () => stopSpeaking(), [stopSpeaking]);

  // ⚖ One-time UPL acknowledgment — App Store + UK Legal Services Act 2007 evidence trail.
  // Persisted per-device so users only see this once. Required disclosure: this is
  // information, not regulated legal advice, no solicitor-client relationship.
  const [showUplAck, setShowUplAck] = useState(() => !localStorage.getItem("aa_lex_upl_ack"));
  const acceptUpl = () => { localStorage.setItem("aa_lex_upl_ack", new Date().toISOString()); setShowUplAck(false); };

  const isPro = tier === "pro" || tier === "yearly" || tier === "trial_pro";

  // 📎 Attached docs — Lex remembers these for the whole session (whole-session memory).
  // Each entry: { doc_id, filename, pages, doc_type }. Persisted in sessionStorage by
  // sessionId so a page refresh doesn't drop the attachment.
  const [attachedDocs, setAttachedDocs] = useState([]);
  const [uploadingDoc, setUploadingDoc] = useState(false);
  const [docRoutingSuggestion, setDocRoutingSuggestion] = useState(null); // {doc_type, doc_id, filename}
  const [quotaExceeded, setQuotaExceeded] = useState(null);                // { message, tier } when 402 from /lex/upload
  const [paywallBusy, setPaywallBusy] = useState(false);
  const fileInputRef = useRef(null);

  // Re-load attachments if we resume an existing session
  useEffect(() => {
    if (!sessionId) return;
    try {
      const stored = sessionStorage.getItem(`aa_docs_${sessionId}`);
      if (stored) setAttachedDocs(JSON.parse(stored));
    } catch (e) { /* no-op */ }
  }, [sessionId]);
  // Persist whenever attachedDocs change
  useEffect(() => {
    if (!sessionId) return;
    try { sessionStorage.setItem(`aa_docs_${sessionId}`, JSON.stringify(attachedDocs)); } catch (e) { /* no-op */ }
  }, [attachedDocs, sessionId]);

  const handleFileAttach = async (files) => {
    if (!files || !files.length) return;
    const fileList = Array.from(files).slice(0, 10); // hard cap 10/attach action
    setUploadingDoc(true);
    setQuotaExceeded(null);
    let quotaHitDetail = null;
    let lastDocType = null;
    let lastSuggestion = null;
    let successCount = 0;
    for (const file of fileList) {
      try {
        const fd = new FormData();
        fd.append("file", file);
        const { data } = await api.post("/lex/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
        const doc = {
          doc_id: data.doc_id, filename: data.filename, pages: data.pages,
          doc_type: data.doc_type, char_count: data.char_count, truncated: data.truncated,
        };
        setAttachedDocs(prev => [...prev, doc]);
        lastDocType = data.doc_type;
        if (data.doc_type === "contract" || data.doc_type === "letter") {
          lastSuggestion = { doc_type: data.doc_type, doc_id: data.doc_id, filename: data.filename };
        }
        successCount++;
      } catch (e) {
        const status = e?.response?.status;
        const detail = e?.response?.data?.detail || `Couldn't read ${file.name}.`;
        if (status === 402) {
          quotaHitDetail = detail;
          break; // stop here — paywall will appear
        } else {
          aaToast(detail, "error");
        }
      }
    }
    if (quotaHitDetail) setQuotaExceeded({ message: quotaHitDetail, tier });
    if (lastSuggestion) setDocRoutingSuggestion(lastSuggestion);
    if (successCount > 0) {
      aaToast(
        successCount === 1
          ? `📎 ${fileList[0].name} attached — Lex can read it.`
          : `📎 ${successCount} files attached — Lex can read them all.`,
        "success"
      );
    }
    setUploadingDoc(false);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const buyDocPack = async () => {
    setPaywallBusy(true);
    try {
      const { data } = await api.post("/topups/checkout", { pack_id: "doc_pack" });
      if (data?.checkout_url) {
        window.location.href = data.checkout_url;
      } else {
        aaToast("Couldn't start checkout. Please try again.", "error");
      }
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Checkout failed. Please try again.", "error");
    } finally {
      setPaywallBusy(false);
    }
  };

  const upgradeToPlus = async () => {
    setPaywallBusy(true);
    try {
      const { data } = await api.post("/subscription/checkout", { plan: "plus" });
      if (data?.checkout_url) {
        window.location.href = data.checkout_url;
      } else {
        aaToast("Couldn't start upgrade. Please try again.", "error");
      }
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Upgrade failed. Please try again.", "error");
    } finally {
      setPaywallBusy(false);
    }
  };

  const removeAttachedDoc = (id) => {
    setAttachedDocs(prev => prev.filter(d => d.doc_id !== id));
    setDocRoutingSuggestion(s => (s && s.doc_id === id) ? null : s);
  };

  // 🪄 Smart scroll behaviour:
  //   • new user message → scroll to bottom (so the user sees their own send)
  //   • new lex message → scroll the TOP of the new bubble to near the top
  //     of the chat container, ONCE. Then leave the user alone while content
  //     streams in (so the answer reads naturally top → down without chasing).
  //   • content streaming within an existing bubble → never auto-scroll.
  // (Old buggy behaviour: depended on the whole `messages` array, so every
  // streaming chunk forced a scroll-to-bottom and the answer kept fleeing up.)
  const lastMsgCountRef = useRef(0);
  useEffect(() => {
    const container = scrollRef.current;
    if (!container) return;
    if (messages.length > lastMsgCountRef.current) {
      const newMsg = messages[messages.length - 1];
      if (newMsg?.role === "user") {
        container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
      } else if (newMsg?.role === "lex") {
        requestAnimationFrame(() => {
          const node = container.querySelector(`[data-msg-index="${messages.length - 1}"]`);
          if (node) {
            const delta = node.getBoundingClientRect().top
                        - container.getBoundingClientRect().top - 12;
            container.scrollBy({ top: delta, behavior: "smooth" });
          } else {
            container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
          }
        });
      }
    }
    lastMsgCountRef.current = messages.length;
  }, [messages.length]);

  // 📜 Resume a previous session from Case Timeline.
  // When the user taps "open" on a chat row, we re-hydrate the full message history
  // so they can pick up where they left off. Backend returns the conversation
  // turns in chronological order; we map them into the local message shape and
  // adopt the session_id so subsequent sends append to the same thread.
  const resumedRef = useRef(false);
  useEffect(() => {
    if (!resumeSessionId || resumedRef.current) return;
    resumedRef.current = true;
    setBusy(true);
    api.get(`/lex/sessions/${resumeSessionId}`).then(r => {
      const turns = r.data || [];
      const hydrated = [];
      for (const t of turns) {
        if (t.user_message) hydrated.push({ role: "user", content: t.user_message, at: t.created_at });
        if (t.assistant_response) hydrated.push({
          role: "lex", content: t.assistant_response, at: t.created_at,
          model: t.model_used, replyLang: t.language, citations: t.citations || [], deepThink: !!t.deep_think_used, deepThinkAuto: !!t.deep_think_auto,
        });
      }
      setMessages(hydrated);
      setSessionId(resumeSessionId);
      // Don't auto-classify or re-fire the seed for a resumed conversation
      classifiedRef.current = true;
      seedSentRef.current = true;
    }).catch(() => { aaToast("Could not load previous chat", "error"); })
      .finally(() => setBusy(false));
  }, [resumeSessionId]);

  // 📂 Case context: if opening Lex from a Case File (no prior session yet),
  // fetch the case summary + items and seed the chat with a context banner +
  // a synthesized first turn so Lex has the full background before the user
  // even types. We only do this once per mount.
  const caseLoadedRef = useRef(false);
  useEffect(() => {
    if (!caseId || resumeSessionId || caseLoadedRef.current) return;
    caseLoadedRef.current = true;
    (async () => {
      try {
        const { data: c } = await api.get(`/cases/${caseId}`);
        const summary = (c.summary || "").trim();
        const items = c.items || [];
        const recentPreviews = items.slice(0, 4)
          .map(it => `• ${it.title}${it.preview ? `: ${it.preview.slice(0, 220)}` : ""}`)
          .join("\n");
        const contextBlock = [
          `📂 Case: ${c.name}`,
          summary && `Summary: ${summary}`,
          recentPreviews && `Files & chats on this case:\n${recentPreviews}`,
        ].filter(Boolean).join("\n\n");
        // Show a non-AI "context loaded" banner at the top of the chat.
        setMessages([{
          role: "system", content: contextBlock, at: new Date().toISOString(), _isCaseContext: true,
        }]);
      } catch (e) {
        // Soft-fail — Lex still works, just without case context
        console.warn("Could not load case context", e);
      }
    })();
  }, [caseId, resumeSessionId]);

  // Phase 4 (preview flag): shared units replace the separate Deep Think button and counter
  const [p4, setP4] = useState(false);
  useEffect(() => {
    api.get("/subscription/usage").then(r => setP4(!!r.data?.phase4)).catch(() => {});
  }, []);
  // Load Deep Think usage so the user sees their counter (Pro-only)
  useEffect(() => {
    if (!isPro) return;
    api.get("/subscription/usage").then(r => {
      const u = r.data?.usage?.deep_think;
      if (u) setDtUsed({ used: u.used, limit: u.limit });
    }).catch(() => {});
  }, [isPro]);

  // Auto-start mic when triggered by "Hey Lex" wake word
  useEffect(() => {
    if (autoMic && !autoStartedRef.current) {
      autoStartedRef.current = true;
      // small delay so the modal animation finishes
      const id = setTimeout(() => { start(); }, 350);
      return () => clearTimeout(id);
    }
  }, [autoMic, start]);

  // Auto-send an initial seed message (e.g. from Courtroom Live Assist "Ask Lex to review")
  useEffect(() => {
    if (initialSeed && !seedSentRef.current) {
      seedSentRef.current = true;
      // small delay so the modal animates open first
      const id = setTimeout(() => { send(initialSeed); }, 200);
      return () => clearTimeout(id);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialSeed]);

  const send = async (text) => {
    if (!text.trim()) return;
    if (await guardOn(API) && screenText(text)) {  // held on the device: nothing is sent, nothing is used
      setMessages(m => [...m, { role: "user", content: text, at: new Date().toISOString() },
                            { role: "lex", content: HOLD_MESSAGE, held: true, at: new Date().toISOString() }]);
      setInput("");
      return;
    }
    let unitsOk;
    if (p4) {  // shared units: the existing confirm pop-up before larger tasks
      try {
        const est = (await api.post("/usage/estimate", { message: text, case_id: caseId || undefined, category,
                                                         country: threadCountry, session_id: sessionId })).data;
        if (est?.active && est.confirm) {
          const ok = await aaConfirm({ title: "Detailed legal analysis",
            message: `This question needs a detailed legal analysis and uses ${est.units} of your ${est.units_left} remaining usage units this month. Continue?`,
            confirmLabel: "Continue", cancelLabel: "Not now" });
          if (!ok) return;
          unitsOk = est.units;
        }
      } catch (e) { /* estimate unavailable: the server still never charges more than the task level */ }
    }
    setMessages(m => [...m, { role: "user", content: text, at: new Date().toISOString() }]); setInput(""); setBusy(true); setLexStatus("");

    const autoDetect = localStorage.getItem("aa_autodetect") !== "0";
    // 🚀 Real SSE streaming — tokens render as the LLM produces them.
    // We use fetch + ReadableStream (EventSource doesn't support POST).
    // If the stream fails for any reason we fall back to the buffered endpoint.
    let streamed = false;
    let incomplete = false;
    try {
      const token = localStorage.getItem("aa_token");
      const resp = await fetch(`${API}/lex/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "text/event-stream",
                   ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({
          message: text, session_id: sessionId, language: lang, country: threadCountry, category,
          deep_think: deepThink && isPro && !p4, auto_detect: autoDetect, units_ok: unitsOk,
          case_id: caseId || undefined,
          doc_ids: attachedDocs.length ? attachedDocs.map(d => d.doc_id) : undefined,
        }),
      });
      if (!resp.ok || !resp.body) throw new Error(`stream ${resp.status}`);

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let lexMsgIndex = -1;          // index of the in-flight assistant bubble
      let assembled = "";            // running accumulated text (raw)
      let finalMeta = null;          // meta event payload
      let finalDone = null;          // done event payload

      // Helper to strip Lex's internal markers from displayed text.
      // The full marker block is at the END of the response, so we cut from
      // the first occurrence of any of these onwards.
      const stripMarkers = (s) => {
        if (!s) return s;
        const cuts = ["[CONFIDENCE:", "[SOURCES:", "[CONNECTED_TO:", "\nDisclaimer:"];
        let earliest = s.length;
        for (const c of cuts) {
          const i = s.indexOf(c);
          if (i >= 0 && i < earliest) earliest = i;
        }
        const tag = (s.match(/\[\[\s*PDF[^\]]*\]\]/i) || [""])[0];
        const kept = s.slice(0, earliest).trimEnd();
        return tag && !kept.includes(tag) ? `${kept}\n\n${tag}` : kept;
      };

      // Insert the placeholder Lex bubble immediately so the user sees "typing…"
      setMessages(ms => {
        const next = [...ms, { role: "lex", content: "", at: new Date().toISOString(), _typing: true, citations: [], model: null, replyLang: null, connectedSessionId: null }];
        lexMsgIndex = next.length - 1;
        return next;
      });

      // Client-side typewriter reveal that runs IN PARALLEL with token arrival.
      // Why? Emergent's LLM proxy currently buffers the full response — even with
      // stream=True, all tokens arrive as one burst at the end. The typewriter
      // gives us a smooth reveal regardless of whether tokens trickle (true SSE,
      // once Emergent enables it) or land in a burst (current proxy behaviour).
      let displayed = 0;
      let revealTimer = null;
      let streamDone = false;
      const stepChars = 30;
      const stepMs = 25;
      const tickReveal = () => {
        const visible = stripMarkers(assembled);
        if (displayed >= visible.length) {
          if (streamDone) {
            setMessages(ms => ms.map((mm, idx) => idx === lexMsgIndex
              ? { ...mm, content: visible, _typing: false, connectedSessionId: finalDone?.connected_session_id || null, savedReminders: finalDone?.saved_reminders || [] }
              : mm));
            return;
          }
          // Waiting for more tokens — re-check soon
          revealTimer = setTimeout(tickReveal, stepMs);
          return;
        }
        displayed = Math.min(visible.length, displayed + stepChars);
        const slice = visible.slice(0, displayed);
        setMessages(ms => ms.map((mm, idx) => idx === lexMsgIndex ? { ...mm, content: slice } : mm));
        revealTimer = setTimeout(tickReveal, stepMs);
      };
      tickReveal();

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        // SSE events are separated by \n\n
        let nlIdx;
        while ((nlIdx = buffer.indexOf("\n\n")) >= 0) {
          const chunk = buffer.slice(0, nlIdx).trim();
          buffer = buffer.slice(nlIdx + 2);
          if (!chunk.startsWith("data:")) continue;
          let payload;
          try { payload = JSON.parse(chunk.slice(5).trim()); } catch { continue; }

          if (payload.type === "meta") {
            finalMeta = payload;
            setSessionId(payload.session_id);
            setMessages(ms => ms.map((mm, idx) => idx === lexMsgIndex
              ? { ...mm, citations: payload.citations || [], model: payload.model, replyLang: payload.reply_language }
              : mm));
          } else if (payload.type === "status") {
            setLexStatus(payload.text || "");
          } else if (payload.type === "token") {
            // Just accumulate — the typewriter loop drives the visual reveal.
            // (Currently Emergent's proxy buffers and emits the whole response
            // as one chunk, but if real streaming ever lands, this still works.)
            assembled += payload.text || "";
          } else if (payload.type === "done") {
            finalDone = payload;
            // If `done` arrived before any tokens (rare error path), make sure
            // we still surface the full_text the backend computed.
            // The server's final text includes citation/research safety checks, so it replaces the raw tokens.
            if (payload.full_text) assembled = payload.full_text;
            if (Array.isArray(payload.citations)) {
              setMessages(ms => ms.map((mm, idx) => idx === lexMsgIndex ? { ...mm, citations: payload.citations } : mm));
            }
          } else if (payload.type === "error" && payload.code === "lex_incomplete") {
            // Server already retried and refunded the message — show its notice instead of retrying again.
            assembled = payload.message; incomplete = true;
          } else if (payload.type === "error") {
            throw new Error(payload.message || "stream error");
          }
        }
      }

      // Signal the typewriter that no more tokens are coming — it will finish
      // revealing whatever's left then mark the bubble as no longer typing.
      streamDone = true;
      streamed = true;
      if (incomplete) return;

      // Post-stream side effects (smart category, deep-think usage, reminders/deadlines)
      const finalText = stripMarkers(finalDone?.full_text || assembled);
      if (finalDone?.deep_think_used) setMessages(ms => ms.map((mm, idx) => idx === lexMsgIndex ? { ...mm, deepThink: true, deepThinkLive: true, deepThinkAuto: !!finalDone.deep_think_auto } : mm));
      const data = { response: finalText, reply_language: finalMeta?.reply_language, model: finalMeta?.model };
      if (category === "ask_lex" && !classifiedRef.current && onSwitchCategory) {
        classifiedRef.current = true;
        api.post("/lex/classify", { text }).then(rc => {
          const d = rc?.data;
          const known = { employment: "employment", property: "property", immigration: "immigration", medical: "medical_negligence" };
          if (d && d.confidence !== "low" && known[d.category]) setSmartCat({ category: d.category, mapped: known[d.category] });
        }).catch(() => {});
      }
      if (isPro && (deepThink || finalDone?.deep_think_used)) {
        api.get("/subscription/usage").then(r => {
          const u = r.data?.usage?.deep_think;
          if (u) setDtUsed({ used: u.used, limit: u.limit });
        }).catch(() => {});
      }
      const fd = new FormData();
      fd.append("message", text); fd.append("language", lang); fd.append("country", country);
      if (finalDone?.home_nation_prompt) setMessages(m => m.some(x => x.role === "home-nation") ? m : [...m, { role: "home-nation", content: "", suggest: finalDone.home_nation_prompt.suggest }]);
      const proposed = finalDone?.proposed_reminders || [];
      if (proposed.length) setMessages(m => [...m, { role: "deadlines", proposed: true, content: "", at: new Date().toISOString(), deadlines: proposed }]);
      else if (!finalDone?.hypothetical && !(finalDone?.saved_reminders || []).length) api.post("/reminders/detect", fd).then(r => {
        const dls = r.data?.deadlines || [];
        if (dls.length) setMessages(m => [...m, { role: "deadlines", content: "", at: new Date().toISOString(), deadlines: dls }]);
      }).catch(() => {});
      // Auto-read-back removed — users found it slow and annoying. Voice mode still
      // reads answers aloud on its own dedicated screen; chat replies stay silent.
    } catch (streamErr) {
      // Streaming failed — fall back to the buffered endpoint with the original
      // typewriter animation. User sees a tiny delay but never a broken chat.
      if (streamed) { setBusy(false); return; }
      console.warn("Streaming chat failed, falling back to buffered:", streamErr);
      try {
        const { data } = await api.post("/lex/chat", {
          message: text, session_id: sessionId, language: lang, country: threadCountry, category,
          deep_think: deepThink && isPro && !p4, auto_detect: autoDetect, units_ok: unitsOk,
          case_id: caseId || undefined,
          doc_ids: attachedDocs.length ? attachedDocs.map(d => d.doc_id) : undefined,
        });
        setSessionId(data.session_id);
        const fullText = data.response;
        const lexMsg = { role: "lex", content: "", _fullContent: fullText, at: new Date().toISOString(), model: data.model, replyLang: data.reply_language, connectedSessionId: data.connected_session_id || null, citations: data.citations || [], savedReminders: data.saved_reminders || [], deepThink: !!data.deep_think_used, deepThinkLive: true, deepThinkAuto: !!data.deep_think_auto, _typing: true };
        setMessages(m => [...m, lexMsg, ...((data.proposed_reminders || []).length ? [{ role: "deadlines", proposed: true, content: "", at: new Date().toISOString(), deadlines: data.proposed_reminders }] : [])]);
        let revealed = 0;
        const step = 30;
        const tick = () => {
          if (revealed >= fullText.length) {
            setMessages(ms => ms.map((mm, idx) => idx === ms.length - 1 && mm._typing ? { ...mm, content: fullText, _typing: false, _fullContent: undefined } : mm));
            return;
          }
          revealed += step;
          const slice = fullText.slice(0, revealed);
          setMessages(ms => ms.map((mm, idx) => idx === ms.length - 1 && mm._typing ? { ...mm, content: slice } : mm));
          setTimeout(tick, 25);
        };
        tick();
        // Auto-read-back removed here too — chat replies stay silent by default.
      } catch (e) {
        setMessages(m => [...m, { role: "lex", content: e?.response?.data?.detail || "Error: try again" }]);
      }
    } finally { setBusy(false); }
  };

  const addDeadlineAsReminder = async (dl, idx) => {
    const ok = await aaConfirm({ title: "Add this reminder?", confirmLabel: "Yes, add reminder",
      message: `Only add this if it is your real situation, not an example.${dl.deadline_label ? ` Legal deadline: ${dl.deadline_label}.` : ""} ${dl.note || "Check the date on your papers or with an adviser."}` });
    if (!ok) return;
    try {
      await api.post("/reminders", { title: dl.title, description: dl.note || "", due_at: dl.due_at, kind: dl.kind || "deadline", case_id: caseId || undefined, session_id: sessionId || undefined,
        deadline_label: dl.deadline_label || undefined, deadline_basis: dl.deadline_basis || undefined, deadline_time_confirmed: dl.deadline_time_confirmed });
      // Mark this deadline as "added" in the local message
      setMessages(ms => ms.map((m, i) => {
        if (m.role !== "deadlines") return m;
        const newDls = m.deadlines.map((d, di) => di === idx ? { ...d, _added: true } : d);
        return { ...m, deadlines: newDls };
      }));
    } catch (e) {
      aaToast(e?.response?.data?.detail || t(lang, "failed"), "error");
    }
  };

  const onMic = async () => {
    if (recording) {
      const blob = await stop();
      if (!blob) return;
      setBusy(true);
      const fd = new FormData(); fd.append("audio", blob, "rec.webm"); fd.append("language", lang.split("-")[0]);
      try {
        const { data } = await api.post("/voice/transcribe", fd);
        if (data.text) await send(data.text);
        else setBusy(false);
      } catch (e) { setBusy(false); aaToast(e?.response?.data?.detail || "Transcribe failed", "error"); }
    } else { start(); }
  };

  return (
    <div className="modal-bg" data-testid="lex-chat-modal">
      {/* ⚖ First-use UPL acknowledgment — UK Legal Services Act 2007 evidence trail */}
      {showUplAck && (
        <div data-testid="lex-upl-modal" style={{
          position: "fixed", inset: 0, background: "rgba(0,0,0,0.85)", zIndex: 100002,
          display: "flex", alignItems: "center", justifyContent: "center", padding: 20,
        }}>
          <div style={{
            background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 16,
            padding: 24, maxWidth: 400, width: "100%", boxShadow: "0 20px 60px rgba(0,0,0,0.7)",
          }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
              <ShieldCheck size={22} style={{ color: "var(--gold)" }} />
              <div className="brand-font gold" style={{ fontSize: 16, letterSpacing: "0.05em" }}>Before you ask Lex</div>
            </div>
            <div style={{ color: "var(--text)", fontSize: 13.5, lineHeight: 1.6, marginBottom: 18 }}>
              <p style={{ marginTop: 0 }}>Lex is an <strong style={{ color: "var(--gold-soft)" }}>AI legal information assistant</strong> — not a solicitor, barrister, or qualified lawyer.</p>
              <p style={{ margin: "12px 0 0" }}>By continuing you confirm you understand:</p>
              <ul style={{ marginTop: 6, paddingLeft: 18, color: "var(--text-dim)", fontSize: 12.5 }}>
                <li>Lex provides <strong>general legal information</strong>, not regulated legal advice.</li>
                <li>No solicitor-client relationship is created (Legal Services Act 2007).</li>
                <li>AI can be wrong — <strong>always verify</strong> with a qualified solicitor before acting.</li>
                <li>For arrests, court hearings, or life-changing decisions, instruct a regulated lawyer.</li>
              </ul>
            </div>
            <button data-testid="lex-upl-accept" onClick={acceptUpl}
              className="btn-gold" style={{ width: "100%", padding: "12px 16px", fontSize: 14, fontWeight: 700 }}>
              I understand — continue to Lex
            </button>
            <button data-testid="lex-upl-decline" onClick={() => { setShowUplAck(false); onClose(); }}
              style={{ width: "100%", marginTop: 8, padding: "10px 16px", background: "transparent", color: "var(--text-muted)", border: "1px solid var(--line)", borderRadius: 10, fontSize: 12, cursor: "pointer" }}>
              Cancel
            </button>
          </div>
        </div>
      )}
      <div className="modal-card" style={{ height: "90vh" }}>
        <div className="flex items-center justify-between" style={{ padding: 16, borderBottom: "1px solid var(--line)" }}>
          <div>
            <div className="brand-font gold" style={{ fontSize: 18, letterSpacing: "0.04em" }}>{title || "LEX"}</div>
          </div>
          <div className="flex items-center gap-2">
            {/* 🌍 Per-chat jurisdiction pill — session-level setting alongside Deep Think.
                Compact flag-only design keeps the header uncluttered; the dropdown
                still opens downward and shows the full country name + "for this
                chat only" label. Pulses gold when the country changes. */}
            <div data-testid="jurisdiction-pill-wrap" style={{ position: "relative", display: "flex", alignItems: "center" }}>
              <button data-testid="jurisdiction-pill"
                      onClick={() => setJurisdictionPickerOpen(o => !o)}
                      title={`${(COUNTRIES.find(c => c.code === threadCountry)?.name) || threadCountry} law — tap to change for this chat only`}
                      key={`pill-${threadCountry}`}
                      style={{
                        display: "inline-flex", alignItems: "center", gap: 4,
                        background: "rgba(247,201,72,0.08)",
                        border: "1px solid var(--gold-deep)",
                        color: "var(--gold-soft)",
                        padding: "4px 8px", borderRadius: 16,
                        fontSize: 11, fontWeight: 600,
                        cursor: "pointer", whiteSpace: "nowrap",
                        animation: "jurisdictionPulse 1500ms ease-out",
                      }}>
                <Flag cc={threadCountry.toLowerCase()} size={14} alt="" />
                <ChevronDown size={11} style={{ opacity: 0.7,
                  transform: jurisdictionPickerOpen ? "rotate(180deg)" : "rotate(0)",
                  transition: "transform 120ms" }} />
              </button>
              {jurisdictionPickerOpen && (
                <div data-testid="jurisdiction-pill-menu"
                     style={{
                       position: "absolute", top: "100%", right: 0, marginTop: 6,
                       background: "var(--bg-card)",
                       border: "1px solid var(--gold-deep)",
                       borderRadius: 10, padding: 6,
                       boxShadow: "0 8px 24px rgba(0,0,0,0.55)",
                       zIndex: 50, minWidth: 240,
                       maxHeight: "min(60vh, 400px)",
                       overflowY: "auto", WebkitOverflowScrolling: "touch",
                     }}>
                  <div style={{ fontSize: 10, color: "var(--text-muted)", padding: "6px 8px",
                                letterSpacing: "0.04em", fontWeight: 700,
                                borderBottom: "1px solid var(--line)", marginBottom: 4,
                                textTransform: "uppercase" }}>
                    Change law for this chat only
                  </div>
                  {COUNTRIES.map(c => (
                    <button key={c.code}
                            data-testid={`jurisdiction-pick-${c.code}`}
                            onClick={() => {
                              setThreadCountry(c.code);
                              setJurisdictionPickerOpen(false);
                              if (c.code !== country) {
                                aaToast(`Lex will use ${c.name} law for this chat only`, "info");
                              } else {
                                aaToast(`Back to ${c.name} law (your profile default)`, "info");
                              }
                            }}
                            style={{
                              display: "flex", alignItems: "center", gap: 8, width: "100%",
                              padding: "7px 10px", borderRadius: 8, cursor: "pointer",
                              background: c.code === threadCountry ? "rgba(247,201,72,0.18)" : "transparent",
                              border: "none", color: "var(--text)", fontSize: 12.5, textAlign: "left",
                              fontWeight: c.code === threadCountry ? 700 : 500,
                            }}>
                      <Flag cc={c.code.toLowerCase()} size={14} alt={c.name} />
                      <span style={{ flex: 1 }}>{c.name}</span>
                      {c.code === threadCountry && <Check size={13} style={{ color: "var(--gold)" }} />}
                    </button>
                  ))}
                  <div style={{ borderTop: "1px solid var(--line)", marginTop: 4, padding: "8px 10px 4px",
                                fontSize: 10.5, color: "var(--text-muted)", lineHeight: 1.4 }}>
                    💡 Or just type "<em>actually, this is about UK law</em>" — Lex will switch automatically.
                  </div>
                </div>
              )}
            </div>
            {/* Deep Think toggle — Pro only. Hidden entirely for Free/Plus so they
                don't see a locked/inert button that just clutters the header. */}
            {isPro && !p4 && (
              <button data-testid="deep-think-toggle"
                onClick={() => setDeepThink(v => !v)}
                title={t(lang, "deepThink") + (dtUsed && dtUsed.limit != null ? ` — ${dtUsed.used}/${dtUsed.limit}` : "")}
                style={{
                  background: deepThink ? "var(--gold)" : "transparent",
                  color: deepThink ? "#1a1300" : "var(--gold)",
                  border: "1px solid var(--gold-deep)",
                  borderRadius: 16, padding: "5px 10px", fontSize: 11, cursor: "pointer",
                  fontWeight: 600, letterSpacing: "0.04em",
                }}>
                🧠 {deepThink ? t(lang, "deepThinkOn") : t(lang, "deepThink")}
                {dtUsed && dtUsed.limit != null ? (
                  <span data-testid="dt-counter" style={{ marginLeft: 6, fontSize: 10, opacity: 0.8 }}>
                    {dtUsed.used}/{dtUsed.limit}
                  </span>
                ) : null}
              </button>
            )}
            <button onClick={onClose} data-testid="lex-close-btn" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}>
              <X size={24} />
            </button>
          </div>
        </div>

        <div ref={scrollRef} style={{ flex: 1, overflowY: "auto", padding: 16, display: "flex", flexDirection: "column", gap: 10 }}>
          {/* Legal disclaimer — dismissible, shown once per session */}
          <LexDisclaimerBanner lang={lang} />
          {messages.length === 0 && (
            <div style={{ textAlign: "center", color: "var(--text-muted)", marginTop: 24, padding: "0 6px" }}>
              <p style={{ marginTop: 6, marginBottom: 6 }}>{t(lang, "chatPlaceholder")}</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} data-msg-index={i} style={{ display: (m.role === "lex" && m._typing && !m.content) ? "none" : "flex", flexDirection: "column", alignItems: m.role === "user" ? "flex-end" : "flex-start" }}>
              {m._isCaseContext ? (
                <div data-testid={`case-context-banner-${i}`} style={{ background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 12, width: "100%", marginTop: 4 }}>
                  <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 11.5, letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 6 }}>📂 Case context loaded</div>
                  <div style={{ color: "var(--text)", fontSize: 12.5, whiteSpace: "pre-wrap", lineHeight: 1.55 }}>{m.content}</div>
                  <div style={{ color: "var(--text-muted)", fontSize: 10.5, marginTop: 8, fontStyle: "italic" }}>
                    Lex has this background — go ahead and ask your next question.
                  </div>
                </div>
              ) : m.role === "home-nation" ? (
                <HomeNationPrompt api={api} suggest={m.suggest} idx={i} />
              ) : m.role === "deadlines" ? (
                <div data-testid={`deadline-card-${i}`} style={{ background: "rgba(220,38,38,0.15)", border: "1px solid #fca5a5", borderRadius: 12, padding: 12, width: "100%", marginTop: 4 }}>
                  <div style={{ color: "#fca5a5", fontWeight: 700, fontSize: 12, marginBottom: 6 }}>⏰ {t(lang, "deadlineFound")}</div>
                  {m.proposed && <div data-testid={`deadline-proposed-note-${i}`} style={{ color: "var(--text-muted)", fontSize: 11, marginBottom: 8 }}>Worked out from the dates you gave. Nothing has been saved — add a reminder only if this is your real situation.</div>}
                  {(m.deadlines || []).map((dl, di) => (
                    <div key={di} style={{ marginBottom: 6 }}>
                      <div style={{ color: "var(--text)", fontSize: 13, fontWeight: 600 }}>{dl.title}</div>
                      <span data-testid={`deadline-status-${i}-${di}`} style={{ display: "inline-block", fontSize: 10, fontWeight: 700, padding: "1px 8px", borderRadius: 999, marginBottom: 4,
                        background: dl.estimate ? "rgba(234,179,8,0.18)" : "rgba(34,197,94,0.15)", color: dl.estimate ? "#facc15" : "#86efac" }}>
                        {dl.estimate ? "Estimate — depends on facts not yet confirmed" : "Calculated from the rule and the dates you gave"}
                      </span>
                      <div style={{ color: "var(--text-muted)", fontSize: 11, marginBottom: 4 }}>
                        {dl.deadline_label
                          ? <span data-testid={`deadline-label-${i}-${di}`}>Legal deadline: {dl.deadline_label}</span>
                          : <>Due {new Date(dl.due_at).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "Europe/London" })} — cut-off time to be confirmed</>}
                      </div>
                      {dl.deadline_basis && <div data-testid={`deadline-basis-${i}-${di}`} style={{ color: "var(--text-muted)", fontSize: 11, marginBottom: 4 }}>{dl.deadline_basis} {dl.reminder_schedule ? `${dl.reminder_schedule}.` : ""}</div>}
                      {dl.note && <div data-testid={`deadline-note-${i}-${di}`} style={{ color: "var(--text-muted)", fontSize: 11, marginBottom: 4 }}>{dl.note}</div>}
                      <button data-testid={`add-deadline-${i}-${di}`} onClick={() => addDeadlineAsReminder(dl, di)} disabled={dl._added}
                        style={{ background: dl._added ? "var(--bg-card)" : "var(--gold)", color: dl._added ? "var(--text-muted)" : "#1a1300",
                                 border: "none", borderRadius: 12, padding: "5px 12px", fontSize: 11, fontWeight: 600, cursor: dl._added ? "default" : "pointer" }}>
                        {dl._added ? "✓ Added" : t(lang, "addToReminders")}
                      </button>
                    </div>
                  ))}
                </div>
              ) : (
                <>
                  {(() => {
                    const meta = m.role === "lex" ? parseLexMetadata(extractPdfTag(m.content).body) : { body: m.content, confidence: null, sources: [], connectedTo: null };
                    return (
                      <>
                        {meta.connectedTo && (() => {
                          const targetId = m.connectedSessionId;
                          const clickable = !!targetId;
                          const handler = clickable ? async () => {
                            try {
                              setBusy(true);
                              const r = await api.get(`/lex/sessions/${targetId}`);
                              const loaded = (r.data || []).flatMap(row => [
                                { role: "user", content: row.user_message, at: row.created_at },
                                { role: "lex", content: row.assistant_response, at: row.created_at, model: row.model_used, citations: row.citations || [] },
                              ]);
                              setMessages(loaded);
                              setSessionId(targetId);
                              classifiedRef.current = true;  // skip auto-categorisation on loaded thread
                            } catch {
                              // silent — fail gracefully, user can still keep chatting in current session
                            } finally {
                              setBusy(false);
                            }
                          } : undefined;
                          return (
                            <div data-testid={`connected-${i}`}
                                 onClick={handler}
                                 title={clickable ? "Tap to open this earlier conversation" : ""}
                                 style={{
                                   display: "inline-flex", alignItems: "center", gap: 6,
                                   background: "rgba(247,201,72,0.08)",
                                   border: `1px solid ${clickable ? "var(--gold)" : "var(--gold-deep)"}`,
                                   color: "var(--gold)", borderRadius: 999, padding: "3px 10px",
                                   fontSize: 11, marginBottom: 6, alignSelf: "flex-start",
                                   cursor: clickable ? "pointer" : "default",
                                   transition: "background 150ms, transform 150ms",
                                 }}
                                 onMouseEnter={(e) => { if (clickable) e.currentTarget.style.background = "rgba(247,201,72,0.18)"; }}
                                 onMouseLeave={(e) => { if (clickable) e.currentTarget.style.background = "rgba(247,201,72,0.08)"; }}>
                              <Sparkles size={11} /> Connected to: {meta.connectedTo}
                              {clickable && <ExternalLink size={10} style={{ opacity: 0.8, marginLeft: 2 }} />}
                            </div>
                          );
                        })()}
                        <div className={m.role === "user" ? "bubble-user" : "bubble-lex"}
                             data-testid={`msg-${m.role}-${i}`} data-no-translate="" dir="auto"
                             style={{ padding: "10px 14px", borderRadius: 14, maxWidth: "82%", whiteSpace: m.role === "user" ? "pre-wrap" : "normal", lineHeight: 1.5, fontSize: 14 }}>
                          {m.role === "lex"
                            ? renderLexMarkdown(meta.body, (txt, k) => (Array.isArray(m.citations) && m.citations.length > 0
                                ? renderWithCitationPills(txt, m.citations, i)
                                : linkifyStatutes(txt, `m${i}-${k}`)))
                            : meta.body}
                        </div>
                        {m.role === "lex" && m.deepThink && isPro && !p4 && <DeepThinkBadge auto={m.deepThinkAuto} usage={m.deepThinkLive ? dtUsed : null} testid={`deep-think-badge-${i}`} />}
                        {/* RAG citations list — appears under the bubble when Tavily returned sources */}
                        {m.role === "lex" && Array.isArray(m.citations) && m.citations.length > 0 && (
                          <div data-testid={`citations-${i}`} style={{
                            display: "flex", flexDirection: "column", gap: 4, marginTop: 6,
                            alignSelf: "flex-start", maxWidth: "82%",
                            background: "rgba(247,201,72,0.05)", border: "1px solid var(--line)",
                            borderRadius: 10, padding: "8px 10px",
                          }}>
                            <div style={{ fontSize: 9, color: "var(--gold-soft)", letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 4 }}>
                              📜 Sources cited above — tap to verify
                            </div>
                            {m.citations.map((c) => (
                              <a key={c.n} href={c.url} target="_blank" rel="noopener noreferrer"
                                 data-testid={`citation-row-${i}-${c.n}`}
                                 style={{
                                   color: "var(--gold-soft)", fontSize: 11, textDecoration: "none",
                                   display: "flex", alignItems: "center", gap: 6, lineHeight: 1.4,
                                 }}
                                 onMouseEnter={(e) => { e.currentTarget.style.color = "var(--gold)"; }}
                                 onMouseLeave={(e) => { e.currentTarget.style.color = "var(--gold-soft)"; }}>
                                <span style={{
                                  background: c.source === "official" ? "var(--gold)" : "var(--gold-deep)",
                                  color: c.source === "official" ? "#0a0a0a" : "#1a1300",
                                  borderRadius: 999, padding: "1px 6px",
                                  fontSize: 9, fontWeight: 700, flexShrink: 0,
                                }}>[{c.n}]</span>
                                <span style={{ flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{c.title}</span>
                                <ExternalLink size={10} style={{ opacity: 0.65, flexShrink: 0 }} />
                              </a>
                            ))}
                          </div>
                        )}
                        {m.role === "lex" && (meta.confidence || meta.sources.length > 0) && (
                          <div data-testid={`lex-meta-${i}`} style={{
                            display: "flex", flexWrap: "wrap", gap: 6, marginTop: 6, alignSelf: "flex-start", maxWidth: "82%",
                          }}>
                            {meta.confidence && (
                              <span style={{
                                display: "inline-flex", alignItems: "center", gap: 4,
                                background: meta.confidence === "HIGH" ? "rgba(34,197,94,0.12)"
                                          : meta.confidence === "MEDIUM" ? "rgba(247,201,72,0.12)"
                                          : "rgba(239,68,68,0.12)",
                                border: `1px solid ${meta.confidence === "HIGH" ? "#22c55e" : meta.confidence === "MEDIUM" ? "var(--gold-deep)" : "#ef4444"}`,
                                color: meta.confidence === "HIGH" ? "#22c55e" : meta.confidence === "MEDIUM" ? "var(--gold)" : "#ef4444",
                                fontSize: 10, fontWeight: 700, letterSpacing: "0.06em",
                                padding: "2px 8px", borderRadius: 999,
                              }}>
                                <ShieldCheck size={10} /> {meta.confidence}
                              </span>
                            )}
                            {meta.sources.map((src, si) => {
                              const url = buildSourceUrl(src);
                              const chipStyle = {
                                display: "inline-flex", alignItems: "center", gap: 4,
                                background: "rgba(255,255,255,0.04)", border: "1px solid var(--line)",
                                color: "var(--gold-soft)", fontSize: 10, padding: "2px 8px",
                                borderRadius: 999, textDecoration: "none",
                                transition: "background 150ms, border-color 150ms",
                              };
                              return url ? (
                                <a key={si} href={url} target="_blank" rel="noopener noreferrer"
                                   title={`Open ${src} on the official source`}
                                   data-testid={`source-link-${i}-${si}`}
                                   onClick={(e) => e.stopPropagation()}
                                   onMouseEnter={(e) => { e.currentTarget.style.background = "rgba(247,201,72,0.10)"; e.currentTarget.style.borderColor = "var(--gold-deep)"; }}
                                   onMouseLeave={(e) => { e.currentTarget.style.background = "rgba(255,255,255,0.04)"; e.currentTarget.style.borderColor = "var(--line)"; }}
                                   style={chipStyle}>
                                  {src} <ExternalLink size={9} style={{ opacity: 0.7 }} />
                                </a>
                              ) : (
                                <span key={si} title="Source Lex cited" style={{ ...chipStyle, color: "var(--text-dim)" }}>
                                  {src}
                                </span>
                              );
                            })}
                          </div>
                        )}
                        {/* 📌 SRA compliance — per-response "not legal advice" tag on every Lex reply */}
                        {m.role === "lex" && (
                          <div data-testid={`lex-not-advice-${i}`}
                               style={{
                                 marginTop: 6, alignSelf: "flex-start", maxWidth: "82%",
                                 fontSize: 9.5, color: "var(--text-muted)", letterSpacing: "0.02em",
                                 fontStyle: "italic", opacity: 0.75, lineHeight: 1.3,
                               }}>
                            This is legal information, not legal advice.
                          </div>
                        )}
                      </>
                    );
                  })()}
                  {m.role === "lex" && !m.held && (
                    <div style={{ display: "flex", gap: 6, marginTop: 4, flexWrap: "wrap" }}>
                      {(() => {
                        const { body: noTag, pdfTitle } = extractPdfTag(m.content);
                        const pdfBody = parseLexMetadata(noTag).body;
                        return (
                          <>
                            {pdfTitle && (
                              <button data-testid={`lex-pdf-${i}`} onClick={() => pdfInline({ title: pdfTitle, body: stripLexMarkdown(pdfBody), filename: `${pdfTitle.replace(/[^A-Za-z0-9]+/g, "_").slice(0, 60)}.pdf` }).catch(() => aaToast("Couldn't create the PDF — try again", "error"))}
                                style={{ background: "var(--gold)", border: "1px solid var(--gold)", color: "#1a1300", borderRadius: 8, padding: "2px 12px", fontSize: 11, cursor: "pointer", fontWeight: 700, display: "inline-flex", alignItems: "center", gap: 4, minHeight: 26 }}>
                                <Download size={12} /> Download PDF
                              </button>
                            )}
                            <ShareActions text={pdfBody} title={pdfTitle || "Lex's reply — AI Advocate"} api={api} toast={aaToast} showPdf={false} testIdPrefix={`msg-${i}`} />
                          </>
                        );
                      })()}

                      {/* 🪜 Outcome Ladder — strategic on-demand structuring */}
                      <button data-testid={`ladder-${i}`} title="See the best, likely and worst outcomes"
                        disabled={m._ladderBusy}
                        onClick={async () => {
                          if (m._ladder) {
                            setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _ladderOpen: !mm._ladderOpen } : mm));
                            return;
                          }
                          setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _ladderBusy: true } : mm));
                          try {
                            const { data: r } = await api.post("/lex/outcome-ladder", { session_id: sessionId, language: lang, country });
                            setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _ladder: r.ladder, _ladderOpen: true, _ladderBusy: false } : mm));
                          } catch (e) {
                            aaToast(e?.response?.data?.detail || "Couldn't build the best & worst case", "error");
                            setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _ladderBusy: false } : mm));
                          }
                        }}
                        style={{ background: m._ladderOpen ? "rgba(247,201,72,0.18)" : "transparent",
                                 border: "1px solid var(--gold-deep)", color: "var(--gold)",
                                 borderRadius: 8, padding: "2px 10px", fontSize: 11, cursor: "pointer", fontWeight: 600, display: "inline-flex", alignItems: "center", gap: 4 }}>
                        {m._ladderBusy ? "…" : <><BarChart3 size={12} /> {m._ladderOpen ? "Hide best & worst case" : "Best & worst case"}</>}
                      </button>

                      {/* 😈 Devil's Advocate — what would the other side argue */}
                      <button data-testid={`devil-${i}`} title="What the other side would argue"
                        disabled={m._devilBusy}
                        onClick={async () => {
                          if (m._devil) {
                            setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _devilOpen: !mm._devilOpen } : mm));
                            return;
                          }
                          setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _devilBusy: true } : mm));
                          try {
                            const { data: r } = await api.post("/lex/devil-advocate", { session_id: sessionId, language: lang, country });
                            setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _devil: r.devil_advocate, _devilOpen: true, _devilBusy: false } : mm));
                          } catch (e) {
                            aaToast(e?.response?.data?.detail || "Couldn't build their argument", "error");
                            setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _devilBusy: false } : mm));
                          }
                        }}
                        style={{ background: m._devilOpen ? "rgba(239,68,68,0.16)" : "transparent",
                                 border: "1px solid rgba(239,68,68,0.4)", color: "#fca5a5",
                                 borderRadius: 8, padding: "2px 10px", fontSize: 11, cursor: "pointer", fontWeight: 600, display: "inline-flex", alignItems: "center", gap: 4 }}>
                        {m._devilBusy ? "…" : <><Scale size={12} /> {m._devilOpen ? "Hide their argument" : "Their argument"}</>}
                      </button>

                      <SavedRemindersNote items={m.savedReminders} idx={i} />

                      {/* 🎖 Solicitor Sanity Check — £49 one-off, routed to a Founding Firm */}
                      <SanityGate soon={
                        <button data-testid={`sanity-soon-${i}`} disabled title="Solicitor reviews are coming soon"
                          style={{ background: "transparent", border: "1px dashed var(--line)", color: "var(--text-muted)",
                                   borderRadius: 8, padding: "2px 10px", fontSize: 11, cursor: "not-allowed", fontWeight: 600, opacity: 0.7 }}>
                          Solicitor check · Coming soon
                        </button>
                      }>
                      <button data-testid={`sanity-${i}`} title="Get a real UK solicitor to verify this answer (£49)"
                        onClick={async () => {
                          if (!aaConfirm("Get a real UK solicitor to review and verify this Lex answer? £49 one-off · 24-hour turnaround · response emailed to you the moment a verified law firm completes the review.")) return;
                          setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _sanityBusy: true } : mm));
                          try {
                            const { data: r } = await api.post("/sanity-checks/create-and-checkout", {
                              session_id: sessionId, matter_type: category || "general", language: lang, country,
                            });
                            // Open Stripe checkout in the same tab so the success URL returns cleanly
                            window.location.href = r.checkout_url;
                          } catch (e) {
                            aaToast(e?.response?.data?.detail || "Couldn't start checkout", "error");
                            setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _sanityBusy: false } : mm));
                          }
                        }}
                        style={{ background: "linear-gradient(135deg, rgba(247,201,72,0.2), rgba(247,201,72,0.05))",
                                 border: "1px solid var(--gold)", color: "var(--gold)",
                                 borderRadius: 8, padding: "2px 10px", fontSize: 11, cursor: "pointer", fontWeight: 700 }}>
                        {m._sanityBusy ? "…" : "🎖 Solicitor check · £49"}
                      </button>
                      </SanityGate>

                      {/* 👥 Invite a witness about this — pre-fills context from the chat turn.
                          Only available when the chat is linked to a case (caseId). */}
                      {caseId && (
                        <button data-testid={`invite-witness-${i}`} title="Invite a witness about what we're discussing"
                          onClick={() => {
                            // Build context from the user's last question + Lex's reply
                            const prevUser = messages[i - 1]?.role === "user" ? messages[i - 1].content : "";
                            const ctx = (prevUser ? `What I discussed with Lex:\n${prevUser}\n\n` : "") +
                                        `Lex's analysis:\n${(m.content || "").slice(0, 800)}\n\n` +
                                        "Please write what you witnessed about the above event.";
                            setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _witnessOpen: !mm._witnessOpen, _witnessCtx: ctx } : mm));
                          }}
                          style={{ background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)",
                                   borderRadius: 8, padding: "2px 10px", fontSize: 11, cursor: "pointer" }}>
                          {m._witnessOpen ? "👥 Hide" : "👥 Invite witness"}
                        </button>
                      )}
                    </div>
                  )}

                  {/* 🪜 Outcome Ladder rendering */}
                  {m.role === "lex" && m._ladderOpen && m._ladder && (
                    <OutcomeLadderPanel ladder={m._ladder} />
                  )}

                  {/* 😈 Devil's Advocate rendering */}
                  {m.role === "lex" && m._devilOpen && m._devil && (
                    <DevilAdvocatePanel devil={m._devil} />
                  )}

                  {/* 👥 Invite-witness inline panel (auto-prefilled context from chat) */}
                  {m.role === "lex" && m._witnessOpen && caseId && (
                    <InviteWitnessFromChatPanel
                      caseId={caseId} initialContext={m._witnessCtx || ""}
                      onClose={() => setMessages(ms => ms.map((mm, ii) => ii === i ? { ...mm, _witnessOpen: false } : mm))}
                    />
                  )}
                  {m.at && (
                    <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 2, padding: "0 6px" }} data-testid={`ts-${i}`}>
                      {new Date(m.at).toLocaleString(document.documentElement.lang || "en-GB")}
                    </div>
                  )}
                </>
              )}
            </div>
          ))}
          {!busy && <TrustpilotPrompt lexReplies={messages.filter(m => m.role === "lex").length} />}
          {busy && (
            <div className="bubble-lex aa-lex-typing" style={{ alignSelf: "flex-start", padding: "10px 14px", borderRadius: 14, display: "inline-flex", alignItems: "center", gap: 8 }}>
              <span className="aa-typing-dots"><span /><span /><span /></span>
              <span style={{ color: "var(--text-dim)", fontSize: 13 }}>
                {lexStatus || (messages.length > 1 ? "Lex is reading the conversation…" : "Lex is thinking…")}
              </span>
            </div>
          )}
        </div>

        <FairUseNotice api={api} refreshKey={busy} />
        <div className="flex items-center gap-2" style={{ padding: "12px 12px 56px", borderTop: "1px solid var(--line)", position: "relative" }}>
          <button onClick={onMic} data-testid="mic-btn"
                  style={{ background: "#000", border: `2px solid ${recording ? "var(--danger)" : "var(--gold)"}`,
                           borderRadius: "50%", width: 48, height: 48, cursor: "pointer", padding: 0, overflow: "hidden",
                           display: "flex", alignItems: "center", justifyContent: "center", position: "relative",
                           boxShadow: recording ? "0 0 0 4px rgba(220,38,38,0.25)" : "0 0 14px rgba(247,201,72,0.35)" }}
                  className={recording ? "recording" : ""}>
            {recording ? (
              <Square size={18} style={{ color: "var(--danger)" }} />
            ) : (
              <img src="/assets/lex.jpg" alt="Lex"
                   style={{ width: "100%", height: "100%", objectFit: "cover", borderRadius: "50%", mixBlendMode: "lighten" }} />
            )}
          </button>
          {/* 📎 Attach a document (PDF/Word/photo/RTF/Excel/CSV/etc.) — Lex remembers it for the whole session.
              `multiple` lets users select 2-3 phone photos at once (e.g. multi-page contract). */}
          <input ref={fileInputRef} type="file" multiple
                 accept=".pdf,.docx,.doc,.txt,.md,.rtf,.csv,.xlsx,.odt,.pages,image/*"
                 onChange={(e) => handleFileAttach(e.target.files)}
                 style={{ display: "none" }}
                 data-testid="lex-doc-file-input" />
          <button onClick={() => fileInputRef.current?.click()} disabled={uploadingDoc || busy}
                  data-testid="lex-attach-doc-btn"
                  title="Attach a document for Lex to read"
                  style={{ background: "transparent", border: "1px solid var(--gold-deep)",
                           color: "var(--gold)", borderRadius: 10, width: 40, height: 40, cursor: uploadingDoc ? "wait" : "pointer",
                           display: "flex", alignItems: "center", justifyContent: "center",
                           opacity: uploadingDoc ? 0.5 : 1 }}>
            {uploadingDoc ? <span className="spinner" style={{ width: 14, height: 14 }} /> : <Paperclip size={16} />}
          </button>
          <input className="input" data-testid="chat-input" placeholder={t(lang, "chatPlaceholder")} value={input} onChange={(e) => setInput(e.target.value)}
                 onKeyDown={(e) => e.key === "Enter" && send(input)}
                 onFocus={(e) => {
                   // iOS keyboard fix — scroll the input into view after the keyboard
                   // animation completes so it never hides behind the software keyboard.
                   const el = e.currentTarget;
                   setTimeout(() => { try { el.scrollIntoView({ block: "center", behavior: "smooth" }); } catch {} }, 320);
                 }}
                 style={{ flex: 1 }} />
          <button className="btn-gold" data-testid="send-btn" onClick={() => send(input)} disabled={!input.trim() || busy} style={{ padding: "12px 16px" }}>
            <Send size={18} />
          </button>
        </div>

        {/* ⚖ Persistent UPL footer — required to evidence "general legal information, not advice"
            on every Lex chat surface. Apple App Review + SRA compliance rely on this. */}
        <div data-testid="lex-upl-footer" style={{
          padding: "6px 16px 8px", textAlign: "center",
          fontSize: 10, color: "var(--text-muted)", lineHeight: 1.4, letterSpacing: "0.02em",
        }}>
          <ShieldCheck size={9} style={{ display: "inline", marginRight: 4, opacity: 0.6 }} />
          AI Advocate is <strong style={{ color: "var(--gold-soft)" }}>not a law firm</strong> and is not SRA regulated. AI-generated legal information, not legal advice — always verify with a regulated solicitor.
        </div>

        {/* 📎 Attached document pills — visible while ≥1 file is attached to the session */}
        {attachedDocs.length > 0 && (
          <div data-testid="lex-attached-docs" style={{ margin: "0 16px 8px", display: "flex", flexWrap: "wrap", gap: 6 }}>
            {attachedDocs.map(d => (
              <div key={d.doc_id} data-testid={`lex-attached-doc-${d.doc_id}`}
                   style={{ display: "inline-flex", alignItems: "center", gap: 6,
                            background: "rgba(247,201,72,0.1)", border: "1px solid var(--gold-deep)",
                            borderRadius: 999, padding: "4px 8px 4px 10px", fontSize: 11, color: "var(--text)",
                            maxWidth: "100%" }}>
                <FileType size={11} style={{ color: "var(--gold)", flexShrink: 0 }} />
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 180 }}>{d.filename}</span>
                <span style={{ color: "var(--text-muted)", fontSize: 10 }}>· {d.pages}p</span>
                <button onClick={() => removeAttachedDoc(d.doc_id)}
                        data-testid={`lex-remove-doc-${d.doc_id}`}
                        title="Remove from this chat"
                        style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer", padding: 0, marginLeft: 2 }}>
                  <X size={11} />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* 🪄 Smart-route suggestion — fires when the uploaded doc looks like a contract or letter */}
        {docRoutingSuggestion && (
          <div data-testid="lex-doc-routing-banner"
               style={{ margin: "0 16px 8px", padding: 10, background: "rgba(34,197,94,0.08)",
                        border: "1px solid rgba(34,197,94,0.45)", borderRadius: 10,
                        display: "flex", alignItems: "center", gap: 10 }}>
            <Sparkles size={14} style={{ color: "#86efac", flexShrink: 0 }} />
            <div style={{ flex: 1, fontSize: 11.5, color: "var(--text)", lineHeight: 1.4 }}>
              This looks like a <strong>{docRoutingSuggestion.doc_type === "contract" ? "contract" : "solicitor / official letter"}</strong>.
              {docRoutingSuggestion.doc_type === "contract"
                ? <> Want a deep clause-by-clause review in <strong>Contract Tools</strong> instead, or just chat about it here?</>
                : <> Want a threat-meter rating in <strong>Letter Reader</strong> instead, or just chat about it here?</>}
            </div>
            <button data-testid="lex-doc-route-open-tool"
                    onClick={() => {
                      const tool = docRoutingSuggestion.doc_type === "contract" ? "contracts" : "letter_reader";
                      const docPayload = {
                        doc_id: docRoutingSuggestion.doc_id,
                        filename: docRoutingSuggestion.filename,
                        doc_type: docRoutingSuggestion.doc_type,
                      };
                      setDocRoutingSuggestion(null);
                      if (onSwitchTool) onSwitchTool({ tool, doc: docPayload });
                      else if (onClose) onClose();
                    }}
                    style={{ fontSize: 10.5, padding: "5px 9px", background: "#86efac", color: "#0a3a1f",
                             border: "none", borderRadius: 6, fontWeight: 700, cursor: "pointer" }}>
              Open {docRoutingSuggestion.doc_type === "contract" ? "Contract Tools" : "Letter Reader"}
            </button>
            <button data-testid="lex-doc-route-dismiss" onClick={() => setDocRoutingSuggestion(null)}
                    style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer", padding: 4 }}>
              <X size={11} />
            </button>
          </div>
        )}

        {/* 💷 Polite paywall — fires only when the user hit the daily Doc upload cap.
            Two CTAs side-by-side: pay-as-you-go Doc Pack vs subscribe to Plus. */}
        {quotaExceeded && (
          <div data-testid="lex-doc-paywall"
               style={{ margin: "0 16px 8px", padding: 12,
                        background: "linear-gradient(135deg, rgba(247,201,72,0.12), rgba(247,201,72,0.04))",
                        border: "1px solid var(--gold-deep)", borderRadius: 12 }}>
            <div style={{ display: "flex", alignItems: "flex-start", gap: 8, marginBottom: 10 }}>
              <span style={{ fontSize: 18 }}>📎</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 13, color: "var(--text)", fontWeight: 700, marginBottom: 2 }}>
                  Daily document limit reached
                </div>
                <div style={{ fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.45 }}>
                  Free tier includes <strong>1 document/day</strong>. Add 5 more documents instantly with a Doc Pack,
                  or upgrade to Plus for <strong>10 documents/day</strong> + 25-page support.
                </div>
              </div>
              <button data-testid="lex-doc-paywall-dismiss" onClick={() => setQuotaExceeded(null)}
                      style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer", padding: 4 }}>
                <X size={12} />
              </button>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button data-testid="lex-doc-buy-doc-pack" onClick={buyDocPack} disabled={paywallBusy}
                      style={{ flex: 1, background: "var(--gold)", color: "#1a1300", border: "none",
                               padding: "10px 12px", borderRadius: 8, fontSize: 12, fontWeight: 700,
                               cursor: paywallBusy ? "wait" : "pointer", opacity: paywallBusy ? 0.6 : 1 }}>
                Buy Doc Pack £4.99
                <div style={{ fontSize: 9.5, fontWeight: 500, marginTop: 1, opacity: 0.85 }}>
                  +5 docs, 100 pages each · never expires
                </div>
              </button>
              <button data-testid="lex-doc-upgrade-plus" onClick={upgradeToPlus} disabled={paywallBusy}
                      style={{ flex: 1, background: "transparent", color: "var(--gold)",
                               border: "1px solid var(--gold-deep)", padding: "10px 12px", borderRadius: 8,
                               fontSize: 12, fontWeight: 700, cursor: paywallBusy ? "wait" : "pointer",
                               opacity: paywallBusy ? 0.6 : 1 }}>
                Upgrade to Plus £19.99/mo
                <div style={{ fontSize: 9.5, fontWeight: 500, marginTop: 1, opacity: 0.85 }}>
                  <AllowanceText plan="plus" /> · 25-page docs
                </div>
              </button>
            </div>
          </div>
        )}

        {smartCat && (
          <div data-testid="smart-cat-banner" style={{ margin: "10px 16px 0", padding: 10, background: "rgba(247,201,72,0.12)", border: "1px solid var(--gold-deep)", borderRadius: 10, display: "flex", alignItems: "center", gap: 10 }}>
            <Scale size={16} style={{ color: "var(--gold)", flexShrink: 0 }} />
            <div style={{ flex: 1, fontSize: 12, color: "var(--text)" }}>
              {t(lang, "smartCatBanner").replace("{category}", smartCat.category)}
            </div>
            <button data-testid="smart-cat-switch" onClick={() => { onSwitchCategory && onSwitchCategory(smartCat.mapped); setSmartCat(null); }}
                    style={{ fontSize: 11, padding: "5px 10px", background: "var(--gold)", color: "#1a1300", border: "none", borderRadius: 6, fontWeight: 700, cursor: "pointer" }}>
              {t(lang, "smartCatSwitch")}
            </button>
            <button data-testid="smart-cat-dismiss" onClick={() => setSmartCat(null)}
                    style={{ fontSize: 10, padding: "5px 8px", background: "transparent", color: "var(--text-dim)", border: "none", cursor: "pointer" }}>
              <X size={12} />
            </button>
          </div>
        )}
        <audio ref={audioRef} style={{ display: "none" }} />
      </div>
    </div>
  );
}

// ---------- Emergency Mode ("I've Been Arrested") ----------
// Minimal markdown renderer for the Emergency rights script.
// Lex returns Claude-generated markdown with `# Headings`, `**bold**`, and
// occasional bullets. We don't want to pull in `react-markdown` (~50KB) for one
// surface, so this tiny helper handles the three patterns that actually appear:
//   - lines starting with `# ` or `## ` → gold heading
//   - `**bold**` segments inline → <strong>
//   - blank lines → paragraph breaks
function renderRightsScript(md) {
  if (!md) return null;
  const lines = String(md).split("\n");
  const out = [];
  lines.forEach((raw, i) => {
    let line = raw.replace(/\r$/, "");
    // Trim **leading-only** ** if a line is wholly emphasised (Claude does this).
    if (/^\*\*[^*]+\*\*$/.test(line.trim())) {
      out.push(
        <div key={i} style={{ fontWeight: 700, color: "var(--gold-soft)", marginTop: 6, marginBottom: 6 }}>
          {line.trim().replace(/^\*\*|\*\*$/g, "")}
        </div>
      );
      return;
    }
    // Headings
    const m = line.match(/^(#{1,3})\s+(.*)$/);
    if (m) {
      const size = m[1].length === 1 ? 19 : m[1].length === 2 ? 17 : 15;
      out.push(
        <div key={i} style={{ fontSize: size, fontWeight: 800, color: "var(--gold)",
                              marginTop: i === 0 ? 0 : 14, marginBottom: 8, letterSpacing: "0.02em" }}>
          {m[2]}
        </div>
      );
      return;
    }
    if (line.trim() === "") { out.push(<div key={i} style={{ height: 6 }} />); return; }
    // Inline bold inside a line: split on **…**.
    const parts = line.split(/(\*\*[^*]+\*\*)/g);
    out.push(
      <div key={i} style={{ marginBottom: 2 }}>
        {parts.map((p, j) =>
          p.startsWith("**") && p.endsWith("**")
            ? <strong key={j} style={{ color: "var(--text)", fontWeight: 700 }}>{p.slice(2, -2)}</strong>
            : <span key={j}>{p}</span>
        )}
      </div>
    );
  });
  return out;
}

function EmergencyModal({ lang, country, user, onClose, onAddContact }) {
  const [rights, setRights] = useState("");
  const [busy, setBusy] = useState(true);
  const [note, setNote] = useState("");
  const [coords, setCoords] = useState(null);
  const [reading, setReading] = useState(false);
  const [profile, setProfile] = useState(null);          // { contacts, lawyer_standby_enabled, ... }
  const [sosBusy, setSosBusy] = useState(false);
  const [sosResult, setSosResult] = useState(null);      // {notified, standby_pinged}
  const [embassy, setEmbassy] = useState(null);
  const [nearbyLawyers, setNearbyLawyers] = useState([]);
  const [lawyersBusy, setLawyersBusy] = useState(false);
  const [lawyersSearched, setLawyersSearched] = useState(false);
  const [trackSession, setTrackSession] = useState(null); // {sos_id, expires_at, window_minutes}
  const [trackRemain, setTrackRemain] = useState(0);      // seconds remaining
  const [batteryLowPrompt, setBatteryLowPrompt] = useState(null); // {level, charging}
  const batteryHandledRef = useRef(false);
  const trackPingHandleRef = useRef(null);
  const trackTickHandleRef = useRef(null);
  const audioRef = useRef(null);

  // Load emergency profile + embassy + lawyer-near-me in parallel as soon as we know GPS
  useEffect(() => {
    api.get("/emergency/contacts").then(r => setProfile(r.data)).catch(() => setProfile({ contacts: [] }));
    if (country) api.get(`/embassy/lookup?country=${country}`).then(r => setEmbassy(r.data)).catch(() => {});
  }, [country]);
  useEffect(() => {
    if (!coords) return;
    setLawyersBusy(true);
    api.get(`/lawfirms?latitude=${coords.latitude}&longitude=${coords.longitude}&max_km=50`)
      .then(r => setNearbyLawyers((r.data || []).slice(0, 5)))
      .catch(() => setNearbyLawyers([]))
      .finally(() => { setLawyersBusy(false); setLawyersSearched(true); });
  }, [coords]);

  const fetchRights = useCallback(async (n) => {
    setBusy(true);
    try {
      const { data } = await api.post("/emergency/rights", { language: lang, country, note: n || undefined,
        location: coords ? `${coords.latitude.toFixed(4)},${coords.longitude.toFixed(4)}` : undefined });
      setRights(data.rights_script + (data.limited ? "\n\n_Standard emergency guidance shown (daily limit for new personalised scripts reached). Helplines are always free._" : ""));
    } catch (e) { setRights(e?.response?.data?.detail || "Could not load rights. Stay silent. Ask for a lawyer."); }
    finally { setBusy(false); }
  }, [lang, country, coords]);

  // ⚠ THE BIG BUTTON. Records the SOS server-side (for audit + Lawyer Standby firm pings),
  // then opens the native SMS composer with ALL contacts pre-loaded so the user only
  // taps Send. SMS goes from the user's own number → family instantly recognises them.
  // Email contacts (if any) get a parallel mailto:.
  const buildSosBody = (coordsOverride, sosId) => {
    const c = coordsOverride || coords;
    const parts = [
      `🚨 EMERGENCY: ${user?.full_name || user?.email || "I"} need help.`,
      profile?.sos_message?.trim() || note?.trim() || "I've been stopped or detained.",
    ];
    if (c) {
      parts.push(`📍 My location: https://maps.google.com/?q=${c.latitude},${c.longitude}`);
      if (c.accuracy) parts.push(`(±${Math.round(c.accuracy)}m)`);
    } else {
      parts.push("📍 Location not available (GPS off or denied).");
    }
    // Live tracking link — family can follow movement in real-time for the configured window
    if (sosId) {
      const origin = (process.env.REACT_APP_BACKEND_URL || window.location.origin).replace(/\/$/, "");
      parts.push(`🔴 Live location (auto-updates): ${origin}/track.html?sid=${sosId}`);
    }
    if (country) parts.push(`Country: ${country}`);
    parts.push("(Sent via AI Advocate.)");
    return parts.join(" ");
  };

  // Fetch fresh GPS just-in-time before composing the SOS. This is the safety net:
  // even if the initial mount-time fetch failed/timed-out, we get one more shot
  // right at the moment the user needs it. Tries hi-accuracy first, low-accuracy fallback.
  const fetchFreshCoords = () => new Promise((resolve) => {
    if (!navigator.geolocation) { resolve(null); return; }
    const fallback = setTimeout(() => {
      navigator.geolocation.getCurrentPosition(
        (p) => resolve({ latitude: p.coords.latitude, longitude: p.coords.longitude, accuracy: p.coords.accuracy }),
        () => resolve(null),
        { timeout: 5000, enableHighAccuracy: false, maximumAge: 300000 },
      );
    }, 4500); // if hi-accuracy hasn't responded in 4.5s, try low-accuracy
    navigator.geolocation.getCurrentPosition(
      (p) => { clearTimeout(fallback); resolve({ latitude: p.coords.latitude, longitude: p.coords.longitude, accuracy: p.coords.accuracy }); },
      () => { /* let fallback run */ },
      { timeout: 6000, enableHighAccuracy: true, maximumAge: 60000 },
    );
  });

  const openNativeSms = (phones, body) => {
    if (!phones.length) return;
    const isIOS = /iPad|iPhone|iPod/.test(navigator.userAgent);
    const sep = isIOS ? "&" : "?";
    const list = phones.map(p => p.replace(/\s/g, "")).join(",");
    window.location.href = `sms:${list}${sep}body=${encodeURIComponent(body)}`;
  };

  const openNativeEmail = (emails, body) => {
    if (!emails.length) return;
    const subject = encodeURIComponent("🚨 EMERGENCY — please help");
    const to = emails.join(",");
    window.location.href = `mailto:${to}?subject=${subject}&body=${encodeURIComponent(body)}`;
  };

  const fireSilentSOS = async () => {
    if (sosBusy) return;
    setSosBusy(true);
    try {
      // 0) Get the freshest possible location BEFORE composing the SMS. Use the existing
      // coords if we have them (instant) and kick off a fresh fetch in parallel — whichever
      // resolves first wins. This makes "location included" the rule, not the exception.
      let liveCoords = coords;
      if (!liveCoords) {
        liveCoords = await fetchFreshCoords();
        if (liveCoords) setCoords(liveCoords);
      }

      // 1) Record server-side (audit log + Lawyer Standby firm pings if Pro enabled)
      const { data } = await api.post("/emergency/silent-sos", {
        silent: true,
        latitude: liveCoords?.latitude, longitude: liveCoords?.longitude,
        country, note: note || profile?.sos_message || "",
        source: "phone",
      });
      setSosResult(data);

      // 2) Open the user's native SMS composer with all SOS-included contacts pre-filled.
      const sosContacts = (profile?.contacts || []).filter(c => c.include_in_sos);
      const phones = sosContacts.map(c => c.phone).filter(Boolean);
      const emails = sosContacts.map(c => c.email).filter(Boolean);
      const body = buildSosBody(liveCoords, data.sos_id);

      if (phones.length) {
        setTimeout(() => openNativeSms(phones, body), 250);
      }
      if (emails.length && !phones.length) {
        setTimeout(() => openNativeEmail(emails, body), 250);
      }
      window.__aaLastSos = { phones, emails, body };

      // 3) Start the live-location ping loop. Every 2 min, send current GPS to the server
      // for the configured window. Family's track.html page auto-refreshes from the same data.
      if (data.track_session?.sos_id) {
        startLiveTracking(data.track_session);
      }
    } catch (e) {
      setSosResult({ error: e?.response?.data?.detail || "Could not send SOS." });
    } finally {
      setSosBusy(false);
    }
  };

  const startLiveTracking = (session) => {
    setTrackSession(session);
    batteryHandledRef.current = false;
    // Tick a 1-second countdown for the banner
    const expiresAt = new Date(session.expires_at).getTime();
    const tick = () => {
      const r = Math.max(0, Math.floor((expiresAt - Date.now()) / 1000));
      setTrackRemain(r);
      if (r <= 0) stopLiveTracking(true);
    };
    tick();
    if (trackTickHandleRef.current) clearInterval(trackTickHandleRef.current);
    trackTickHandleRef.current = setInterval(tick, 1000);
    // Ping immediately, then every 2 minutes
    const pingNow = async () => {
      if (!navigator.geolocation) return;
      navigator.geolocation.getCurrentPosition(async (pos) => {
        try {
          await api.post("/emergency/track/ping", {
            sos_id: session.sos_id,
            latitude: pos.coords.latitude,
            longitude: pos.coords.longitude,
            accuracy: pos.coords.accuracy,
            source: "phone",
          });
        } catch {}
      }, () => {}, { timeout: 8000, enableHighAccuracy: true, maximumAge: 60000 });
    };
    pingNow();
    if (trackPingHandleRef.current) clearInterval(trackPingHandleRef.current);
    trackPingHandleRef.current = setInterval(pingNow, 120000); // every 2 minutes

    // 🔋 Battery monitor — if phone drops below 15% AND is discharging, prompt to extend
    // the window to max so family doesn't lose visibility right when the phone dies.
    // Only Android Chrome currently exposes the Battery API; on iOS Safari this is a no-op
    // (we still show a manual "Extend to max" button on the banner as a universal fallback).
    if (navigator.getBattery) {
      navigator.getBattery().then((battery) => {
        const check = () => {
          if (batteryHandledRef.current) return;
          if (!battery.charging && battery.level < 0.15) {
            batteryHandledRef.current = true;
            setBatteryLowPrompt({ level: battery.level, charging: battery.charging });
          }
        };
        check();
        battery.addEventListener("levelchange", check);
        battery.addEventListener("chargingchange", check);
      }).catch(() => {});
    }
  };

  // Extend the active track session to the user's tier-maximum (24h Pro, 2h Free).
  // Triggered by the battery-low banner or the manual "Extend" button on the SOS banner.
  const extendTrackToMax = async () => {
    if (!trackSession?.sos_id) return;
    try {
      const { data } = await api.post(`/emergency/track/${trackSession.sos_id}/extend`);
      if (data.already_at_max) {
        aaToast("Your SOS is already at the maximum tracking window.", "success");
      } else if (data.expires_at) {
        // Update local countdown
        setTrackSession(s => ({ ...s, expires_at: data.expires_at, window_minutes: data.max_window_minutes }));
        const expiresAt = new Date(data.expires_at).getTime();
        if (trackTickHandleRef.current) clearInterval(trackTickHandleRef.current);
        trackTickHandleRef.current = setInterval(() => {
          const r = Math.max(0, Math.floor((expiresAt - Date.now()) / 1000));
          setTrackRemain(r);
          if (r <= 0) stopLiveTracking(true);
        }, 1000);
      }
      setBatteryLowPrompt(null);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Could not extend.", "error");
      setBatteryLowPrompt(null);
    }
  };

  const stopLiveTracking = async (auto = false) => {
    if (trackPingHandleRef.current) { clearInterval(trackPingHandleRef.current); trackPingHandleRef.current = null; }
    if (trackTickHandleRef.current) { clearInterval(trackTickHandleRef.current); trackTickHandleRef.current = null; }
    if (trackSession?.sos_id && !auto) {
      try { await api.post(`/emergency/track/${trackSession.sos_id}/stop`); } catch {}
    }
    setTrackSession(null);
    setTrackRemain(0);
  };

  // Cleanup ping loops when modal unmounts (does NOT stop server-side track — it keeps
  // pinging from background until window expires, which is what families need)
  useEffect(() => () => {
    if (trackPingHandleRef.current) clearInterval(trackPingHandleRef.current);
    if (trackTickHandleRef.current) clearInterval(trackTickHandleRef.current);
  }, []);

  const fmtRemain = (sec) => {
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60);
    if (h > 0) return `${h}h ${m}m`;
    return `${m}m`;
  };

  // Manual location prompt — fires when the user taps the "Enable location" pill
  const requestLocationNow = async () => {
    const c = await fetchFreshCoords();
    if (c) setCoords(c);
    else aaToast("Location permission denied. Open your device settings to enable GPS for AI Advocate, then try again.", "error");
  };

  const callEmbassy = () => {
    const phone = embassy?.found ? embassy.embassy?.phone : embassy?.fallback?.phone;
    if (phone) window.location.href = `tel:${phone.replace(/\s/g, "")}`;
  };

  const readAloud = async () => {
    if (reading) {
      try { audioRef.current?.pause(); } catch {}
      setReading(false);
      return;
    }
    if (!rights) return;
    try {
      setReading(true);
      const r = await api.post("/voice/tts", { text: rights, language: lang }, { responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      const a = new Audio(url);
      audioRef.current = a;
      a.onended = () => { setReading(false); URL.revokeObjectURL(url); };
      a.onerror = () => { setReading(false); };
      await a.play();
    } catch (e) {
      setReading(false);
    }
  };

  useEffect(() => {
    return () => { try { audioRef.current?.pause(); } catch {} };
  }, []);

  useEffect(() => {
    // Aggressive geo-fetch on mount: hi-accuracy first, fall back to low-accuracy after 4s.
    // This makes GPS-included-in-SOS the norm rather than the exception.
    if (navigator.geolocation) {
      let lowAccTimer = setTimeout(() => {
        navigator.geolocation.getCurrentPosition(
          (pos) => setCoords({ latitude: pos.coords.latitude, longitude: pos.coords.longitude, accuracy: pos.coords.accuracy }),
          () => {},
          { timeout: 6000, enableHighAccuracy: false, maximumAge: 600000 },
        );
      }, 4000);
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          clearTimeout(lowAccTimer);
          setCoords({ latitude: pos.coords.latitude, longitude: pos.coords.longitude, accuracy: pos.coords.accuracy });
        },
        () => { /* let the low-acc fallback try */ },
        { timeout: 5000, enableHighAccuracy: true, maximumAge: 60000 },
      );
    }
    fetchRights("");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="modal-bg" data-testid="emergency-modal" style={{ background: "rgba(60,0,0,0.85)" }}>
      <div className="modal-card" style={{ padding: 18, border: "2px solid #dc2626", maxHeight: "94%", overflowY: "auto" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 10 }}>
          <h2 style={{ fontSize: 20, color: "#fca5a5", fontFamily: "Cinzel, serif", letterSpacing: "0.04em" }}>{t(lang, "emergencyTitle")}</h2>
          <button onClick={onClose} data-testid="emergency-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}>
            <X size={24} />
          </button>
        </div>

        {/* 🚨 LIFE-SAFETY DISCLAIMER — App Store + UK coroner risk. Must be visually
            prominent so it's impossible to miss. Tappable to dial 999 immediately. */}
        <a href="tel:999" data-testid="emergency-999-banner"
          style={{
            display: "flex", alignItems: "center", gap: 10,
            background: "rgba(220,38,38,0.18)", border: "2px solid #dc2626",
            borderRadius: 12, padding: "10px 12px", marginBottom: 10,
            color: "#fca5a5", textDecoration: "none", fontSize: 12.5, lineHeight: 1.4,
          }}>
          <AlertTriangle size={18} style={{ color: "#fca5a5", flexShrink: 0 }} />
          <div style={{ flex: 1 }}>
            <strong style={{ color: "#fee2e2" }}>In immediate danger? Call emergency services first.</strong><br/>
            <span style={{ opacity: 0.85 }}>UK 999 · EU 112 · US/CA 911. AI Advocate is a supplementary tool, not a replacement for police, fire, ambulance or coastguard.</span>
          </div>
          <Phone size={16} style={{ color: "#fee2e2", flexShrink: 0 }} />
        </a>

        {/* GPS status pill — gives the user clear, up-front confidence that their
            location IS in the SOS text. If permission denied / not yet resolved,
            shows a tappable "Enable location" button. */}
        <button data-testid="sos-gps-status" onClick={coords ? undefined : requestLocationNow}
          disabled={!!coords}
          style={{
            width: "100%", marginBottom: 8, padding: "8px 12px", borderRadius: 10,
            background: coords ? "rgba(34,197,94,0.10)" : "rgba(247,201,72,0.08)",
            border: `1px solid ${coords ? "#22c55e" : "var(--gold)"}`,
            color: coords ? "#86efac" : "var(--gold)",
            cursor: coords ? "default" : "pointer",
            display: "flex", alignItems: "center", justifyContent: "center", gap: 6,
            fontSize: 11.5, fontWeight: 600,
          }}>
          {coords
            ? `📍 Location ON — will be included in SOS (±${Math.round(coords.accuracy || 0)}m)`
            : "📍 Tap to enable location (recommended for SOS)"}
        </button>

        {/* 🚨 THE BIG SOS BUTTON — fires SOS to all stored contacts + Lawyer Standby */}
        <button data-testid="emergency-sos-fire" onClick={fireSilentSOS} disabled={sosBusy}
          style={{
            width: "100%", padding: "14px 16px", marginBottom: 8,
            background: sosResult?.error ? "rgba(220,38,38,0.20)"
                       : (sosResult && sosResult.notified > 0) ? "rgba(34,197,94,0.15)"
                       : (sosResult && sosResult.notified === 0) ? "rgba(247,201,72,0.15)"
                       : "linear-gradient(135deg,#dc2626,#7f1d1d)",
            border: sosResult?.error ? "1px solid #fca5a5"
                   : (sosResult && sosResult.notified > 0) ? "1px solid #22c55e"
                   : (sosResult && sosResult.notified === 0) ? "1px solid var(--gold)"
                   : "1px solid #fca5a5",
            color: sosResult?.error ? "#fca5a5"
                  : (sosResult && sosResult.notified > 0) ? "#86efac"
                  : (sosResult && sosResult.notified === 0) ? "var(--gold)"
                  : "#fff",
            borderRadius: 12, fontWeight: 800, fontSize: 14, letterSpacing: "0.04em",
            cursor: sosBusy ? "wait" : "pointer", display: "flex", alignItems: "center", justifyContent: "center", gap: 8,
            textAlign: "center",
          }}>
          {sosBusy ? <span className="spinner" /> : sosResult ? <Check size={18} /> : <AlertTriangle size={18} />}
          {sosBusy ? "Recording SOS…"
            : sosResult?.error ? sosResult.error
            : (sosResult && sosResult.notified === 0)
              ? "⚠ SOS recorded but NO contacts notified — add Emergency Contacts in Settings."
              : sosResult ? `✓ SOS recorded — SMS app opened with ${sosResult.notified} contact(s). Tap Send.`
            : "🚨 SEND SOS TO MY CONTACTS"}
        </button>
        {/* Re-open native SMS / email composer if user accidentally cancelled the OS popup.
            Only show when SMS actually had recipients — otherwise these buttons are confusing. */}
        {sosResult && !sosResult.error && sosResult.notified > 0 && (
          <div style={{ display: "flex", gap: 8, marginBottom: 10 }}>
            <button data-testid="sos-reopen-sms" onClick={() => {
              const s = window.__aaLastSos; if (s?.phones?.length) openNativeSms(s.phones, s.body);
            }} style={{ flex: 1, padding: "8px 10px", background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 10, fontSize: 12, fontWeight: 600, cursor: "pointer" }}>
              📱 Re-open SMS
            </button>
            <button data-testid="sos-email-family" onClick={() => {
              const s = window.__aaLastSos; if (s?.emails?.length) openNativeEmail(s.emails, s.body);
              else aaToast("No email addresses on your SOS contacts. Add one in Settings → Emergency Contacts.", "error");
            }} style={{ flex: 1, padding: "8px 10px", background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 10, fontSize: 12, fontWeight: 600, cursor: "pointer" }}>
              ✉ Email family
            </button>
          </div>
        )}

        {/* 📍 Live tracking active banner — pulsing red dot, countdown, STOP button. */}
        {trackSession && trackRemain > 0 && (
          <div data-testid="sos-live-tracking-banner" style={{
            background: "linear-gradient(135deg, rgba(220,38,38,0.18), rgba(34,211,238,0.12))",
            border: "1px solid #67e8f9", borderRadius: 12, padding: 12, marginBottom: 12,
            display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap",
          }}>
            <span style={{
              width: 10, height: 10, borderRadius: "50%", background: "#ef4444",
              animation: "lex-pulse 1.2s ease-in-out infinite", flexShrink: 0,
            }} />
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ fontSize: 12, fontWeight: 700, color: "#67e8f9" }}>📍 Live location active</div>
              <div style={{ fontSize: 11, color: "var(--text-dim)" }}>Sharing your position with family. Auto-stops in <strong style={{ color: "#fff" }}>{fmtRemain(trackRemain)}</strong>.</div>
            </div>
            <button data-testid="sos-extend-tracking" onClick={extendTrackToMax}
              title="Extend the tracking window to your tier maximum (24h Pro / 2h Free)"
              style={{ background: "transparent", border: "1px solid var(--gold)", color: "var(--gold)", borderRadius: 8, padding: "5px 10px", fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
              ⏱ EXTEND
            </button>
            <button data-testid="sos-stop-tracking" onClick={() => stopLiveTracking(false)}
              style={{ background: "transparent", border: "1px solid #fca5a5", color: "#fca5a5", borderRadius: 8, padding: "5px 10px", fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
              STOP
            </button>
          </div>
        )}

        {/* 🔋 Battery-low extend prompt — auto-fires when phone hits <15% while tracking is active. */}
        {batteryLowPrompt && trackSession && (
          <div data-testid="sos-battery-prompt" style={{
            background: "linear-gradient(135deg, rgba(220,38,38,0.25), rgba(247,201,72,0.15))",
            border: "2px solid var(--gold)", borderRadius: 12, padding: 14, marginBottom: 12,
            boxShadow: "0 0 20px rgba(247,201,72,0.4)",
          }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
              <span style={{ fontSize: 22 }}>🔋</span>
              <div>
                <div style={{ fontSize: 13, fontWeight: 800, color: "var(--gold)" }}>BATTERY LOW · {Math.round(batteryLowPrompt.level * 100)}%</div>
                <div style={{ fontSize: 11, color: "var(--text-dim)" }}>Your phone is about to die — extend SOS to max so family doesn't lose you.</div>
              </div>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button data-testid="sos-battery-extend" onClick={extendTrackToMax} className="btn-gold" style={{ flex: 2, fontSize: 13, fontWeight: 800 }}>
                ⏱ Extend to maximum
              </button>
              <button data-testid="sos-battery-dismiss" onClick={() => setBatteryLowPrompt(null)}
                style={{ flex: 1, background: "transparent", border: "1px solid var(--line)", color: "var(--text-muted)", borderRadius: 10, fontSize: 12, cursor: "pointer" }}>
                Dismiss
              </button>
            </div>
          </div>
        )}
        {(!profile?.contacts || profile.contacts.length === 0) && !sosResult && (
          <div data-testid="emergency-no-contacts-banner"
               style={{ background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 8, padding: 10, marginBottom: 12, fontSize: 11.5, color: "var(--gold)" }}>
            <div style={{ marginBottom: 8 }}>
              ⚠ No emergency contacts saved yet. Add family + your lawyer so SOS reaches someone instantly.
            </div>
            {onAddContact && (
              <button data-testid="emergency-add-contact-shortcut"
                      onClick={onAddContact}
                      style={{
                        width: "100%", padding: "8px 12px",
                        background: "var(--gold)", color: "#1a1300",
                        border: "none", borderRadius: 8,
                        fontSize: 12, fontWeight: 700, cursor: "pointer",
                      }}>
                + Add emergency contact now
              </button>
            )}
          </div>
        )}

        {/* Embassy quick-dial — only abroad (country differs from user's home country may not be set; we show it if found) */}
        {embassy && (
          <button data-testid="emergency-embassy-call" onClick={callEmbassy}
            style={{ width: "100%", padding: "10px 14px", marginBottom: 10, background: "transparent",
                     border: "1px solid #67e8f9", color: "#67e8f9", borderRadius: 12, fontWeight: 700, fontSize: 13, cursor: "pointer",
                     display: "flex", alignItems: "center", justifyContent: "center", gap: 6 }}>
            🏛 Call my embassy — {embassy.found ? embassy.embassy.name : embassy.fallback.name}
          </button>
        )}

        {/* Nearest lawyer — visible whenever GPS is known. Stays put after the
            search completes (showing a friendly "none nearby" message if no firms
            were within 50km) so it never appears to vanish from under the user. */}
        {coords && (
          <div data-testid="emergency-nearby-lawyers" style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 10, marginBottom: 10 }}>
            <div style={{ fontSize: 11, fontWeight: 700, color: "var(--gold)", marginBottom: 6 }}>📍 NEAREST LAWYERS TO YOU</div>
            {lawyersBusy && <div data-testid="emergency-lawyers-loading" style={{ fontSize: 12, color: "var(--text-muted)" }}>Searching…</div>}
            {!lawyersBusy && nearbyLawyers.length === 0 && lawyersSearched && (
              <div data-testid="emergency-lawyers-empty" style={{ fontSize: 12, color: "var(--text-muted)", lineHeight: 1.5 }}>
                No partner firms within 50&nbsp;km of your current location.
                <button data-testid="emergency-open-directory"
                        onClick={() => { onClose && onClose(); }}
                        style={{ display: "block", marginTop: 6, background: "transparent", border: "1px solid var(--gold-deep)",
                                  color: "var(--gold)", padding: "5px 10px", borderRadius: 6, fontSize: 11,
                                  fontWeight: 600, cursor: "pointer" }}>
                  Close → open the Lawyers tab to browse the full directory
                </button>
              </div>
            )}
            {nearbyLawyers.slice(0, 3).map(f => (
              <div key={f.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "5px 0", borderTop: "1px solid var(--line)" }}>
                <div style={{ minWidth: 0 }}>
                  <div style={{ fontSize: 12.5, color: "var(--text)", fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{f.name}</div>
                  <div style={{ fontSize: 10.5, color: "var(--text-muted)" }}>{f.city} · {f.distance_km != null ? `${f.distance_km}km` : "—"}</div>
                </div>
                {f.phone && (
                  <a href={`tel:${f.phone.replace(/\s/g, "")}`} data-testid={`emergency-call-firm-${f.id}`}
                    style={{ background: "var(--gold)", color: "#1a1300", padding: "5px 10px", borderRadius: 8, fontSize: 11, fontWeight: 700, textDecoration: "none" }}>
                    📞 Call
                  </a>
                )}
              </div>
            ))}
          </div>
        )}

        {/* Country line: show the full localised country name (e.g. "United Kingdom"
            instead of just "GB"). Falls back to the ISO code if Intl.DisplayNames
            isn't available (very old browsers). */}
        <div style={{ fontSize: 12, color: "#fca5a5", marginBottom: 8 }}>
          {t(lang, "emergencyStayCalm", { country: (() => {
            try {
              if (!country) return "";
              const dn = new Intl.DisplayNames([lang || "en-GB"], { type: "region" });
              return dn.of(country) || country;
            } catch { return country; }
          })() })}
        </div>
        {/* Rights script: render very lightweight markdown (`# heading`, `**bold**`)
            so the user reads a styled, scannable script instead of literal #/**.
            Box auto-grows up to ~75vh — readability in an arrest situation is critical,
            so we let the box dominate the screen rather than cap it small. Larger font
            (15px) for low-stress / panic-state reading. */}
        <div data-testid="rights-script" style={{ overflowY: "auto", minHeight: 280, maxHeight: "75vh", padding: 18, background: "#0a0000",
                     borderRadius: 12, border: "1px solid #7f1d1d", fontSize: 15, color: "var(--text)",
                     lineHeight: 1.7, fontWeight: 500 }}>
          {busy ? <span className="spinner" /> : renderRightsScript(rights)}
        </div>
        <button data-testid="emergency-read-aloud" onClick={readAloud} disabled={busy || !rights}
          style={{ width: "100%", marginTop: 10, padding: "10px 14px",
                   background: reading ? "var(--gold)" : "transparent",
                   color: reading ? "#1a1300" : "var(--gold)",
                   border: "1px solid var(--gold-deep)", borderRadius: 12, fontWeight: 600,
                   cursor: "pointer", fontSize: 13, display: "flex", alignItems: "center", justifyContent: "center", gap: 6 }}>
          🔊 {reading ? t(lang, "emergencyStopReading") : t(lang, "emergencyReadAloud")}
        </button>
        <textarea className="input" data-testid="emergency-note" rows={2} placeholder={t(lang, "emergencyNotePlaceholder")}
          value={note} onChange={(e) => setNote(e.target.value)} style={{ marginTop: 10 }} />
        <div className="flex gap-2" style={{ marginTop: 10 }}>
          <button className="btn-gold" data-testid="rights-refresh" disabled={busy} onClick={() => fetchRights(note)} style={{ flex: 1 }}>
            {t(lang, "emergencyRegenWithNote")}
          </button>
          <button className="btn-ghost" onClick={onClose} style={{ flex: 1 }}>{t(lang, "emergencyClose")}</button>
        </div>
        <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 10, textAlign: "center" }}>
          {t(lang, "emergencyDisclaimer")}
        </div>
      </div>
    </div>
  );
}

// ---------- Practice + Live Legal Assist Modal (combined) ----------
const PRACTICE_ROLES = [
  { v: "police_uk", label: "UK Police Interview" },
  { v: "police_us", label: "US Police Interrogation" },
  { v: "prosecutor", label: "Cross-Examination by Prosecutor" },
  { v: "tribunal", label: "Employment Tribunal" },
  { v: "judge", label: "Mitigation Before a Judge" },
  { v: "opposing_counsel", label: "Opposing Counsel (Civil)" },
  { v: "boss_disciplinary", label: "HR Disciplinary Hearing" },
  { v: "small_claims_judge", label: "Small Claims Hearing (Judge)" },
];
const LIVE_SCENARIOS = [
  { v: "police_interview", label: "Police interview (with rep present)" },
  { v: "tribunal", label: "Tribunal hearing (recording permitted)" },
  { v: "lawyer_call", label: "Call with my own lawyer" },
  { v: "mediation", label: "Mediation / Arbitration (consented)" },
  { v: "disciplinary", label: "Internal disciplinary / HR" },
  { v: "other", label: "Other permitted conversation" },
];

function CourtroomModal({ lang, country, onClose }) {
  const [tab, setTab] = useState("practice"); // practice | live
  // Practice state
  const [role, setRole] = useState("police_uk");
  const [facts, setFacts] = useState("");
  const [pMsgs, setPMsgs] = useState([]);
  const [pInput, setPInput] = useState("");
  const [pBusy, setPBusy] = useState(false);
  const [pSession, setPSession] = useState(null);
  const { recording, start, stop } = useRecorder();
  const pScroll = useRef(null);
  // 🪄 Smart scroll: scroll to bottom on user-send, top-anchor on new lex
  // reply, no auto-scroll on streaming content updates. Match LexChat.
  const pLastCountRef = useRef(0);
  useEffect(() => {
    const container = pScroll.current;
    if (!container) return;
    if (pMsgs.length > pLastCountRef.current) {
      const newMsg = pMsgs[pMsgs.length - 1];
      if (newMsg?.role === "user") {
        container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
      } else if (newMsg?.role === "lex") {
        requestAnimationFrame(() => {
          const node = container.querySelector(`[data-pmsg-index="${pMsgs.length - 1}"]`);
          if (node) {
            const delta = node.getBoundingClientRect().top
                        - container.getBoundingClientRect().top - 12;
            container.scrollBy({ top: delta, behavior: "smooth" });
          } else {
            container.scrollTo({ top: container.scrollHeight, behavior: "smooth" });
          }
        });
      }
    }
    pLastCountRef.current = pMsgs.length;
  }, [pMsgs.length]);

  const sendPractice = async (text) => {
    if (!text.trim()) return;
    setPMsgs(m => [...m, { role: "user", content: text }]); setPInput(""); setPBusy(true);
    try {
      const { data } = await api.post("/lex/practice", { session_id: pSession, role, message: text, language: lang, country, facts });
      setPSession(data.session_id);
      setPMsgs(m => [...m, { role: "lex", content: data.response }]);
    } catch (e) {
      setPMsgs(m => [...m, { role: "lex", content: e?.response?.data?.detail || "Error" }]);
    } finally { setPBusy(false); }
  };

  const onPracticeMic = async () => {
    if (recording) {
      const blob = await stop();
      if (!blob) return;
      setPBusy(true);
      const fd = new FormData(); fd.append("audio", blob, "rec.webm"); fd.append("language", lang.split("-")[0]);
      try {
        const { data } = await api.post("/voice/transcribe", fd);
        if (data.text) await sendPractice(data.text);
        else setPBusy(false);
      } catch { setPBusy(false); }
    } else { start(); }
  };

  // Live Assist state
  const [consentChecked, setConsentChecked] = useState(false); // tick box state
  const [consent, setConsent] = useState(false);               // gate passed (Accept clicked)
  const [scenario, setScenario] = useState("police_interview");
  const [liveActive, setLiveActive] = useState(false);
  const [lFacts, setLFacts] = useState("");
  const [advice, setAdvice] = useState([]); // {at, said, advice}
  const [reviewBusy, setReviewBusy] = useState(false);         // "Send to Lex for review" loading
  const [liveStatus, setLiveStatus] = useState("");            // "listening" | "transcribing" | "thinking" | ""
  const lStreamRef = useRef(null);
  const lRecRef = useRef(null);
  const lChunkLoopRef = useRef(null);                          // setInterval handle for chunk rotation
  const lSessionRef = useRef(null);
  const lStartedAtRef = useRef(null);                          // ISO timestamp of session start
  const lLiveActiveRef = useRef(false);                        // mirrors liveActive for use in async callbacks

  // Send a finalised audio chunk through Whisper → Lex live-assist, append to advice list.
  // Runs in the background so the next chunk can record while this one is being processed.
  const processChunk = async (blob) => {
    if (!blob || blob.size < 2000) return; // skip tiny / silent chunks
    try {
      setLiveStatus("transcribing");
      const fd = new FormData();
      fd.append("audio", blob, `chunk-${Date.now()}.webm`);
      fd.append("language", (lang || "en-GB").split("-")[0]);
      const tx = await api.post("/voice/transcribe", fd);
      const said = (tx?.data?.text || "").trim();
      if (!said || said.length < 4) {
        setLiveStatus(lLiveActiveRef.current ? "listening" : "");
        return;
      }
      setLiveStatus("thinking");
      const { data } = await api.post("/lex/live-assist", {
        session_id: lSessionRef.current, scenario,
        other_party_said: said, my_facts: lFacts, language: lang, country,
      });
      lSessionRef.current = data.session_id;
      setAdvice(a => [{ at: new Date().toLocaleTimeString(), said, advice: data.response }, ...a].slice(0, 50));
      // Persist timestamped notes server-side
      api.post("/live/notes", { session_id: data.session_id, speaker: "other_party", text: said }).catch(() => {});
      api.post("/live/notes", { session_id: data.session_id, speaker: "lex", text: data.response, note_kind: "advice" }).catch(() => {});
    } catch (e) {
      // never crash the recording loop
      console.warn("live-assist chunk failed", e?.response?.data || e?.message);
    } finally {
      setLiveStatus(lLiveActiveRef.current ? "listening" : "");
    }
  };

  // Rotate the MediaRecorder every 8s: stop -> capture blob -> process -> start a new one.
  // This lets Whisper transcribe in near-real-time while the next slice is being recorded.
  const rotateRecorder = () => {
    const old = lRecRef.current;
    const stream = lStreamRef.current;
    if (!stream || !lLiveActiveRef.current) return;
    try {
      const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus"
        : MediaRecorder.isTypeSupported("audio/mp4") ? "audio/mp4"
        : MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
      const fresh = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      const chunks = [];
      fresh.ondataavailable = (ev) => { if (ev.data && ev.data.size > 0) chunks.push(ev.data); };
      fresh.onstop = () => {
        const blob = new Blob(chunks, { type: fresh.mimeType || "audio/webm" });
        processChunk(blob); // fire-and-forget — runs in background
      };
      fresh.start();
      lRecRef.current = fresh;
      // Stop the previous recorder (its onstop will process the blob)
      if (old && old.state !== "inactive") {
        try { old.stop(); } catch {}
      }
    } catch (e) {
      console.error("rotateRecorder failed", e);
    }
  };

  const startLive = async () => {
    if (!navigator.mediaDevices?.getUserMedia) {
      aaToast("Microphone not supported in this browser. Use Chrome, Safari, or Edge.", "info");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      lStreamRef.current = stream;
      lStartedAtRef.current = new Date().toISOString();
      lLiveActiveRef.current = true;
      setLiveActive(true);
      setLiveStatus("listening");
      // First chunk
      rotateRecorder();
      // Rotate every 8 seconds → balance latency vs Whisper accuracy
      lChunkLoopRef.current = setInterval(() => rotateRecorder(), 8000);
    } catch (e) {
      aaToast("Microphone permission denied. Open Settings → Microphone access to grant it.", "error");
    }
  };

  const stopLive = () => {
    lLiveActiveRef.current = false;
    setLiveActive(false);
    setLiveStatus("");
    if (lChunkLoopRef.current) { clearInterval(lChunkLoopRef.current); lChunkLoopRef.current = null; }
    try {
      if (lRecRef.current && lRecRef.current.state !== "inactive") {
        lRecRef.current.stop(); // last blob flushes through processChunk
      }
    } catch {}
    lRecRef.current = null;
    // Release the microphone
    if (lStreamRef.current) {
      try { lStreamRef.current.getTracks().forEach(t => t.stop()); } catch {}
      lStreamRef.current = null;
    }
  };

  useEffect(() => () => {
    // Cleanup on unmount
    lLiveActiveRef.current = false;
    if (lChunkLoopRef.current) clearInterval(lChunkLoopRef.current);
    try { lRecRef.current?.stop?.(); } catch {}
    try { lStreamRef.current?.getTracks?.().forEach(t => t.stop()); } catch {}
  }, []);

  // ============= Translation Mode state =============
  // Bidirectional live interpreter for travellers stopped abroad.
  const [tLanguages, setTLanguages] = useState([]);            // {code, name, native}[]
  const [tTheirLang, setTTheirLang] = useState("ar");          // language spoken by the other party
  const [tMyLang, setTMyLang]       = useState("en");          // user's language
  const [tContext, setTContext]     = useState("");            // e.g. "Iraqi checkpoint, traveller"
  const [tActive, setTActive]       = useState(false);         // listening for the OTHER party
  const [tStatus, setTStatus]       = useState("");            // "listening" | "transcribing" | "translating"
  const [tHistory, setTHistory]     = useState([]);            // {at, dir, original, translation, tip, suggested_reply}
  const [tConsent, setTConsent]     = useState(false);
  const [tConsentChecked, setTConsentChecked] = useState(false);
  const [tReplyBusy, setTReplyBusy] = useState(false);
  const tSessionRef = useRef(null);
  const tStreamRef = useRef(null);
  const tRecRef = useRef(null);
  const tChunkLoopRef = useRef(null);
  const tActiveRef = useRef(false);
  const tTheirLangRef = useRef("ar");
  const tMyLangRef = useRef("en");
  useEffect(() => { tTheirLangRef.current = tTheirLang; }, [tTheirLang]);
  useEffect(() => { tMyLangRef.current = tMyLang; }, [tMyLang]);

  // Load Whisper language list once
  useEffect(() => {
    api.get("/lex/translate/languages")
      .then(r => setTLanguages(r.data?.languages || []))
      .catch(() => setTLanguages([]));
  }, []);

  const playTTS = async (text, language) => {
    if (!text) return;
    try {
      const r = await api.post("/voice/tts", { text, language }, { responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      const audio = new Audio(url);
      audio.onended = () => URL.revokeObjectURL(url);
      await audio.play();
    } catch (e) { console.warn("TTS failed", e?.response?.data || e?.message); }
  };

  // Process one incoming chunk for Translation Mode
  const processTransChunk = async (blob) => {
    if (!blob || blob.size < 2000) return;
    try {
      setTStatus("transcribing");
      const fd = new FormData();
      fd.append("audio", blob, `chunk-${Date.now()}.webm`);
      fd.append("language", tTheirLangRef.current);
      const tx = await api.post("/voice/transcribe", fd);
      const heard = (tx?.data?.text || "").trim();
      if (!heard || heard.length < 3) { setTStatus(tActiveRef.current ? "listening" : ""); return; }
      setTStatus("translating");
      const { data } = await api.post("/lex/translate", {
        session_id: tSessionRef.current,
        text: heard,
        source_lang: tTheirLangRef.current,
        target_lang: tMyLangRef.current,
        direction: "incoming",
        context: tContext,
        country,
      });
      tSessionRef.current = data.session_id;
      const entry = {
        at: new Date().toLocaleTimeString(),
        dir: "incoming",
        original: heard,
        translation: data.translation || "",
        tip: data.tip || "",
        suggested_reply: data.suggested_reply || "",
      };
      setTHistory(h => [entry, ...h].slice(0, 50));
    } catch (e) {
      console.warn("trans chunk failed", e?.response?.data || e?.message);
    } finally {
      setTStatus(tActiveRef.current ? "listening" : "");
    }
  };

  const rotateTransRecorder = () => {
    const old = tRecRef.current;
    const stream = tStreamRef.current;
    if (!stream || !tActiveRef.current) return;
    try {
      const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus"
        : MediaRecorder.isTypeSupported("audio/mp4") ? "audio/mp4"
        : MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
      const fresh = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
      const chunks = [];
      fresh.ondataavailable = (ev) => { if (ev.data?.size > 0) chunks.push(ev.data); };
      fresh.onstop = () => {
        const blob = new Blob(chunks, { type: fresh.mimeType || "audio/webm" });
        processTransChunk(blob);
      };
      fresh.start();
      tRecRef.current = fresh;
      if (old && old.state !== "inactive") { try { old.stop(); } catch {} }
    } catch (e) { console.error("rotateTransRecorder failed", e); }
  };

  const startTranslation = async () => {
    if (!navigator.mediaDevices?.getUserMedia) { aaToast("Microphone not supported.", "info"); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      });
      tStreamRef.current = stream;
      tActiveRef.current = true;
      setTActive(true); setTStatus("listening");
      rotateTransRecorder();
      tChunkLoopRef.current = setInterval(() => rotateTransRecorder(), 6000);
    } catch (e) {
      aaToast("Microphone permission denied. Go to Settings → Microphone access to grant it.", "error");
    }
  };

  const stopTranslation = () => {
    tActiveRef.current = false;
    setTActive(false); setTStatus("");
    if (tChunkLoopRef.current) { clearInterval(tChunkLoopRef.current); tChunkLoopRef.current = null; }
    try { if (tRecRef.current?.state !== "inactive") tRecRef.current?.stop?.(); } catch {}
    tRecRef.current = null;
    if (tStreamRef.current) {
      try { tStreamRef.current.getTracks().forEach(t => t.stop()); } catch {}
      tStreamRef.current = null;
    }
  };

  // User wants to reply IN their language → translate to other-party language → speak it out loud.
  const speakMyReply = async (myText) => {
    if (!myText?.trim() || tReplyBusy) return;
    setTReplyBusy(true);
    try {
      const { data } = await api.post("/lex/translate", {
        session_id: tSessionRef.current,
        text: myText.trim(),
        source_lang: tMyLang,
        target_lang: tTheirLang,
        direction: "outgoing",
      });
      tSessionRef.current = data.session_id;
      const entry = {
        at: new Date().toLocaleTimeString(),
        dir: "outgoing",
        original: myText.trim(),
        translation: data.translation || "",
        tip: "", suggested_reply: "",
      };
      setTHistory(h => [entry, ...h].slice(0, 50));
      // Speak the translation aloud for the OTHER party
      await playTTS(data.translation, tTheirLang);
    } catch (e) {
      aaToast("Translation failed. Try again.", "error");
    } finally {
      setTReplyBusy(false);
    }
  };

  useEffect(() => () => {
    tActiveRef.current = false;
    if (tChunkLoopRef.current) clearInterval(tChunkLoopRef.current);
    try { tRecRef.current?.stop?.(); } catch {}
    try { tStreamRef.current?.getTracks?.().forEach(t => t.stop()); } catch {}
  }, []);

  return (
    <div className="modal-bg" data-testid="courtroom-modal">
      <div className="modal-card" style={{ height: "92vh", padding: 0 }}>
        <div className="flex items-center justify-between" style={{ padding: 14, borderBottom: "1px solid var(--line)" }}>
          <h2 className="brand-font gold" style={{ fontSize: 18, letterSpacing: "0.04em" }}>{t(lang, "courtroomTrainer").toUpperCase()}</h2>
          <button onClick={onClose} data-testid="courtroom-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>
        <div style={{ display: "flex", padding: "10px 14px", gap: 6 }}>
          <button data-testid="tab-practice" onClick={() => setTab("practice")}
            style={{ flex: 1, padding: "8px 8px", borderRadius: 10, cursor: "pointer", fontSize: 12,
              background: tab === "practice" ? "var(--gold)" : "transparent",
              color: tab === "practice" ? "#1a1300" : "var(--gold)", border: "1px solid var(--gold-deep)", fontWeight: 600 }}>
            Practice
          </button>
          <button data-testid="tab-live" onClick={() => setTab("live")}
            style={{ flex: 1, padding: "8px 8px", borderRadius: 10, cursor: "pointer", fontSize: 12,
              background: tab === "live" ? "var(--gold)" : "transparent",
              color: tab === "live" ? "#1a1300" : "var(--gold)", border: "1px solid var(--gold-deep)", fontWeight: 600 }}>
            Live Assist
          </button>
          <button data-testid="tab-translate" onClick={() => setTab("translate")}
            style={{ flex: 1, padding: "8px 8px", borderRadius: 10, cursor: "pointer", fontSize: 12,
              background: tab === "translate" ? "var(--gold)" : "transparent",
              color: tab === "translate" ? "#1a1300" : "var(--gold)", border: "1px solid var(--gold-deep)", fontWeight: 600 }}>
            🌍 Translate
          </button>
        </div>

        {tab === "practice" ? (
          <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "0 14px 14px", overflow: "hidden" }}>
            {pMsgs.length === 0 && (
              <>
                <div style={{ fontSize: 12, color: "var(--text-dim)", marginBottom: 6 }}>{t(lang, "practiceIntro")}</div>
                <select className="input" data-testid="practice-role" value={role} onChange={(e) => setRole(e.target.value)} style={{ marginBottom: 8 }}>
                  {PRACTICE_ROLES.map(r => <option key={r.v} value={r.v}>{r.label}</option>)}
                </select>
                <textarea className="input" data-testid="practice-facts" rows={3} value={facts} onChange={(e) => setFacts(e.target.value)} placeholder={t(lang, "practiceFactsPlaceholder")} />
              </>
            )}
            <div ref={pScroll} style={{ flex: 1, overflowY: "auto", marginTop: 10, display: "flex", flexDirection: "column", gap: 8 }}>
              {pMsgs.map((m, i) => (
                <div key={i} data-pmsg-index={i} className={m.role === "user" ? "bubble-user" : "bubble-lex"}
                     style={{ alignSelf: m.role === "user" ? "flex-end" : "flex-start", padding: "9px 12px", borderRadius: 14, maxWidth: "82%", whiteSpace: m.role === "user" ? "pre-wrap" : "normal", fontSize: 14 }}>
                  {m.role === "user" ? m.content : renderLexMarkdown(m.content)}
                </div>
              ))}
              {pBusy && <div className="bubble-lex" style={{ alignSelf: "flex-start", padding: "9px 12px", borderRadius: 14 }}><span className="spinner" /></div>}
            </div>
            <div className="flex items-center gap-2" style={{ marginTop: 10 }}>
              <button onClick={onPracticeMic} data-testid="practice-mic"
                style={{ background: "#000", border: `2px solid ${recording ? "var(--danger)" : "var(--gold)"}`, borderRadius: "50%", width: 44, height: 44, cursor: "pointer", padding: 0, overflow: "hidden", display: "flex", alignItems: "center", justifyContent: "center" }}>
                {recording ? <Square size={18} style={{ color: "var(--danger)" }} /> : <Mic size={18} style={{ color: "var(--gold)" }} />}
              </button>
              <input className="input" data-testid="practice-input" placeholder={pMsgs.length === 0 ? "Type your opening reply or tap mic…" : "Reply…"} value={pInput} onChange={(e) => setPInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && sendPractice(pInput)} style={{ flex: 1 }} />
              <button className="btn-gold" data-testid="practice-send" onClick={() => sendPractice(pInput || (pMsgs.length === 0 ? "Begin." : ""))} disabled={pBusy} style={{ padding: "10px 14px" }}>
                <Send size={16} />
              </button>
            </div>
          </div>
        ) : tab === "live" ? (
          <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "0 14px 14px", overflow: "hidden" }}>
            {!consent ? (
              <div style={{ padding: 8, overflowY: "auto" }}>
                <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", borderRadius: 12, padding: 14, marginBottom: 10 }}>
                  <div style={{ color: "#fca5a5", fontWeight: 600, marginBottom: 6 }}>⚠ Permitted use only</div>
                  <div style={{ fontSize: 12.5, color: "var(--text-dim)", lineHeight: 1.6 }}>
                    {t(lang, "liveAssistWarning")}
                    <br /><br />
                    {t(lang, "liveAssistAllowed")}
                    <ul style={{ marginLeft: 18, marginTop: 6 }}>
                      <li>{t(lang, "liveUse1")}</li>
                      <li>{t(lang, "liveUse2")}</li>
                      <li>{t(lang, "liveUse3")}</li>
                      <li>{t(lang, "liveUse4")}</li>
                      <li>{t(lang, "liveUse5")}</li>
                    </ul>
                  </div>
                </div>
                <a href="/terms.html" target="_blank" rel="noopener noreferrer"
                   data-testid="live-consent-terms-link"
                   style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "var(--gold)", fontSize: 12.5, textDecoration: "underline", marginBottom: 12 }}>
                  <FileText size={14} /> Read full Terms & Conditions
                </a>
                <label className="flex items-start gap-2" style={{ cursor: "pointer" }}>
                  <input type="checkbox" data-testid="consent-checkbox" checked={consentChecked}
                    onChange={(e) => setConsentChecked(e.target.checked)}
                    style={{ width: 18, height: 18, accentColor: "var(--gold)", marginTop: 3 }} />
                  <span style={{ fontSize: 12.5, color: "var(--text-dim)" }}>I have read and understood the Terms above. I confirm I have lawful permission to record this conversation, that I am NOT in an active courtroom, and I accept full responsibility for the legality of this use in my jurisdiction.</span>
                </label>
                <button className="btn-gold w-full" data-testid="consent-continue"
                  disabled={!consentChecked}
                  onClick={() => setConsent(true)}
                  style={{
                    marginTop: 14,
                    opacity: consentChecked ? 1 : 0.4,
                    cursor: consentChecked ? "pointer" : "not-allowed",
                  }}>
                  {consentChecked ? "Accept & continue" : "Tick the box to continue"}
                </button>
              </div>
            ) : (
              <>
                {!liveActive && (
                  <>
                    <select className="input" data-testid="live-scenario" value={scenario} onChange={(e) => setScenario(e.target.value)} style={{ marginBottom: 8 }}>
                      {LIVE_SCENARIOS.map(s => <option key={s.v} value={s.v}>{s.label}</option>)}
                    </select>
                    <textarea className="input" data-testid="live-facts" rows={2} value={lFacts} onChange={(e) => setLFacts(e.target.value)} placeholder={t(lang, "liveFactsPlaceholder")} />
                    <PastSessionsBrowser />
                  </>
                )}
                <button className="btn-gold w-full" data-testid={liveActive ? "live-stop" : "live-start"} onClick={liveActive ? stopLive : startLive}
                  style={{ marginTop: 10, background: liveActive ? "#dc2626" : undefined, color: liveActive ? "#fff" : undefined }}>
                  {liveActive ? "STOP listening" : "START listening"}
                </button>
                {liveActive && (
                  <div style={{
                    background: "rgba(247,201,72,0.08)",
                    border: "1px solid var(--gold-deep)",
                    borderRadius: 10, padding: "8px 12px", marginTop: 8,
                    display: "flex", alignItems: "center", justifyContent: "center", gap: 8,
                    fontSize: 12, color: "var(--gold)",
                  }}>
                    <span style={{
                      width: 8, height: 8, borderRadius: "50%",
                      background: liveStatus === "listening" ? "#ef4444" : liveStatus === "thinking" ? "var(--gold)" : "#86efac",
                      animation: "lex-pulse 1.4s ease-in-out infinite",
                    }} />
                    {liveStatus === "transcribing" ? "📝 Transcribing what they said…"
                      : liveStatus === "thinking" ? "🧠 Lex is preparing your reply…"
                      : "🎙 Listening — speak naturally"}
                  </div>
                )}

                {/* Latest "SAY THIS" card — pinned at top so user reads it without looking away */}
                {liveActive && advice.length > 0 && (
                  <div data-testid="live-say-this" style={{
                    background: "linear-gradient(135deg, rgba(247,201,72,0.18), rgba(247,201,72,0.06))",
                    border: "2px solid var(--gold)",
                    borderRadius: 14, padding: 14, marginTop: 10,
                    boxShadow: "0 0 24px rgba(247,201,72,0.25)",
                    // Cap height so long advice can't starve the history scroll
                    maxHeight: "38vh", overflowY: "auto", flexShrink: 0,
                  }}>
                    <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 6, gap: 8 }}>
                      <div style={{
                        fontSize: 10, fontWeight: 800, letterSpacing: "0.12em",
                        color: "var(--gold)",
                      }}>💬 SAY THIS — {advice[0].at}</div>
                      <WhisperButton text={advice[0].advice} language={lang} />
                    </div>
                    <div style={{
                      fontSize: 16, fontWeight: 600, color: "#fff", lineHeight: 1.45,
                    }}>{advice[0].advice}</div>
                    <div style={{
                      fontSize: 11, color: "var(--text-dim)", marginTop: 8, fontStyle: "italic",
                      borderTop: "1px solid var(--gold-deep)", paddingTop: 6,
                    }}>They said: "{advice[0].said}"</div>
                  </div>
                )}
                {!liveActive && lSessionRef.current && advice.length > 0 && (
                  <>
                    <div data-testid="live-saved-indicator" style={{
                      background: "rgba(34,197,94,0.1)", border: "1px solid #22c55e",
                      borderRadius: 10, padding: 10, marginTop: 8, fontSize: 12, color: "#86efac",
                      display: "flex", alignItems: "center", gap: 8,
                    }}>
                      <Check size={14} />
                      <span>Session saved · {advice.length} turn{advice.length === 1 ? "" : "s"} · started {lStartedAtRef.current ? new Date(lStartedAtRef.current).toLocaleString(document.documentElement.lang || "en-GB") : "just now"}</span>
                    </div>
                    <button data-testid="export-live-pdf" onClick={async () => {
                      try {
                        const r = await fetch(`${API}/live/notes/${lSessionRef.current}/export`, {
                          headers: { Authorization: `Bearer ${localStorage.getItem("aa_token")}` },
                        });
                        const blob = await r.blob();
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement("a");
                        a.href = url; a.download = `ai-advocate-session-${lSessionRef.current.slice(0,8)}.pdf`;
                        document.body.appendChild(a); a.click(); a.remove();
                        URL.revokeObjectURL(url);
                      } catch (e) { aaToast("Export failed", "error"); }
                    }} className="btn-ghost w-full" style={{ marginTop: 8, fontSize: 13 }}>
                      <Download size={14} style={{ display: "inline", marginRight: 6 }} />
                      Export timestamped notes (PDF)
                    </button>
                    <button data-testid="lex-review-session" disabled={reviewBusy} onClick={async () => {
                      // Build a structured summary of the live session and hand it to Lex chat
                      // for a full advisory — what was said, what was advised in the moment,
                      // and now what should the user do next (especially for police interviews
                      // or HR / disciplinary). Opens the normal Lex chat with this as the seed.
                      setReviewBusy(true);
                      try {
                        const lines = advice.slice().reverse().map((a, i) => (
                          `[${a.at}] Other party: "${a.said}"\n[${a.at}] Lex (in the moment): ${a.advice}`
                        )).join("\n\n");
                        const seed = (
                          `I've just finished a recorded ${scenario.replace(/_/g, " ")} session.\n\n` +
                          `My situation / facts:\n${lFacts || "(none provided)"}\n\n` +
                          `Transcript & in-the-moment advice (chronological):\n${lines}\n\n` +
                          `Please review the FULL session and tell me:\n` +
                          `1) What did I do well?\n` +
                          `2) What did I get wrong or should have answered differently?\n` +
                          `3) What are my next steps right now?\n` +
                          `4) Any red flags I should escalate (legal aid, formal complaint, solicitor)?\n` +
                          `Treat this as the most important review you'll do today.`
                        );
                        // Hand off to the main Lex chat — close this modal first.
                        window.dispatchEvent(new CustomEvent("aa:open-lex-with-seed", {
                          detail: { seed, category: "ask_lex", title: "Lex — Session Review" }
                        }));
                        onClose();
                      } catch (e) {
                        aaToast("Couldn't hand off to Lex. Please try again.", "error");
                      } finally {
                        setReviewBusy(false);
                      }
                    }} className="btn-gold w-full" style={{ marginTop: 8, fontSize: 13, display: "flex", alignItems: "center", justifyContent: "center", gap: 6 }}>
                      {reviewBusy ? <span className="spinner" /> : <Sparkles size={14} />}
                      Ask Lex to review this session
                    </button>
                  </>
                )}
                <div style={{ flex: 1, overflowY: "auto", marginTop: 12, display: "flex", flexDirection: "column", gap: 10, minHeight: 0 }}>
                  {advice.length === 0 && liveActive && <div style={{ color: "var(--text-muted)", textAlign: "center", padding: 20, fontSize: 13 }}>{t(lang, "waitingForOtherSide")}</div>}
                  {/* During live mode the latest advice is shown in the SAY THIS pinned card above — skip it here to avoid duplication. */}
                  {(liveActive ? advice.slice(1) : advice).map((a, i) => (
                    <div key={i} style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 10 }}>
                      <div style={{ fontSize: 10.5, color: "var(--text-muted)" }}>{a.at} — They said:</div>
                      <div style={{ fontSize: 12.5, color: "var(--text-dim)", fontStyle: "italic", marginBottom: 6 }}>"{a.said}"</div>
                      <div style={{ fontSize: 14, color: "var(--gold)", fontWeight: 600 }}>{a.advice}</div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        ) : (
          /* ============= TRANSLATION MODE TAB ============= */
          <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "0 14px 14px", overflow: "hidden" }}>
            {!tConsent ? (
              <div style={{ padding: 8, overflowY: "auto" }}>
                <div style={{ background: "#0a1f2a", border: "1px solid #155e75", borderRadius: 12, padding: 14, marginBottom: 10 }}>
                  <div style={{ color: "#67e8f9", fontWeight: 600, marginBottom: 6 }}>🌍 Live Translation Mode</div>
                  <div style={{ fontSize: 12.5, color: "var(--text-dim)", lineHeight: 1.6 }}>
                    For travellers, expats, and migrants in a foreign-language conversation (checkpoint, hospital, immigration, hotel, taxi). Lex listens to the other party, translates to YOUR language, and suggests a safe reply. You can speak back and Lex will translate it into their language and read it aloud.
                    <br /><br />
                    <strong style={{ color: "#fca5a5" }}>⚠ Not for use in courtrooms or sworn legal proceedings.</strong> AI translation is best-effort — for binding legal proceedings, you must request a certified court interpreter.
                  </div>
                </div>
                <a href="/terms.html" target="_blank" rel="noopener noreferrer"
                   data-testid="trans-consent-terms-link"
                   style={{ display: "inline-flex", alignItems: "center", gap: 6, color: "var(--gold)", fontSize: 12.5, textDecoration: "underline", marginBottom: 12 }}>
                  <FileText size={14} /> Read full Terms & Conditions
                </a>
                <label className="flex items-start gap-2" style={{ cursor: "pointer" }}>
                  <input type="checkbox" data-testid="trans-consent-checkbox" checked={tConsentChecked}
                    onChange={(e) => setTConsentChecked(e.target.checked)}
                    style={{ width: 18, height: 18, accentColor: "var(--gold)", marginTop: 3 }} />
                  <span style={{ fontSize: 12.5, color: "var(--text-dim)" }}>I understand AI translation is best-effort, not a substitute for a certified interpreter in legal proceedings, and that I am responsible for the lawful use of recording in the jurisdiction I'm in.</span>
                </label>
                <button className="btn-gold w-full" data-testid="trans-consent-continue"
                  disabled={!tConsentChecked} onClick={() => setTConsent(true)}
                  style={{ marginTop: 14, opacity: tConsentChecked ? 1 : 0.4, cursor: tConsentChecked ? "pointer" : "not-allowed" }}>
                  {tConsentChecked ? "Accept & continue" : "Tick the box to continue"}
                </button>
              </div>
            ) : (
              <>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 10 }}>
                  <div>
                    <label style={{ fontSize: 10.5, color: "var(--text-muted)", letterSpacing: "0.06em" }}>THEIR LANGUAGE</label>
                    <select className="input" data-testid="trans-their-lang" value={tTheirLang}
                      onChange={(e) => setTTheirLang(e.target.value)} style={{ width: "100%" }} disabled={tActive}>
                      {tLanguages.map(l => <option key={l.code} value={l.code}>{l.native} — {l.name}</option>)}
                    </select>
                  </div>
                  <div>
                    <label style={{ fontSize: 10.5, color: "var(--text-muted)", letterSpacing: "0.06em" }}>MY LANGUAGE</label>
                    <select className="input" data-testid="trans-my-lang" value={tMyLang}
                      onChange={(e) => setTMyLang(e.target.value)} style={{ width: "100%" }} disabled={tActive}>
                      {tLanguages.map(l => <option key={l.code} value={l.code}>{l.native} — {l.name}</option>)}
                    </select>
                  </div>
                </div>
                <input className="input" data-testid="trans-context" placeholder="Context (optional, e.g. 'Iraqi checkpoint, tourist')"
                  value={tContext} onChange={(e) => setTContext(e.target.value)} style={{ marginBottom: 10 }} disabled={tActive} />
                {!tActive && <PastSessionsBrowser />}
                <div className="flex items-center gap-2" style={{ marginBottom: 6 }}>
                  {!tActive ? (
                    <button className="btn-gold flex-1" data-testid="trans-start" onClick={startTranslation}
                      style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
                      <Mic size={16} /> Start listening
                    </button>
                  ) : (
                    <button className="btn-ghost flex-1" data-testid="trans-stop" onClick={stopTranslation}
                      style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8, borderColor: "var(--danger)", color: "var(--danger)" }}>
                      <Square size={16} /> Stop
                    </button>
                  )}
                </div>

                {tActive && (
                  <div style={{
                    background: "rgba(34,211,238,0.08)", border: "1px solid #155e75",
                    borderRadius: 10, padding: "8px 12px", marginTop: 4,
                    display: "flex", alignItems: "center", justifyContent: "center", gap: 8,
                    fontSize: 12, color: "#67e8f9",
                  }}>
                    <span style={{
                      width: 8, height: 8, borderRadius: "50%",
                      background: tStatus === "listening" ? "#ef4444" : tStatus === "translating" ? "#67e8f9" : "#86efac",
                      animation: "lex-pulse 1.4s ease-in-out infinite",
                    }} />
                    {tStatus === "transcribing" ? "📝 Transcribing what they said…"
                      : tStatus === "translating" ? "🌍 Translating…"
                      : `🎙 Listening in ${tLanguages.find(l => l.code === tTheirLang)?.native || tTheirLang}`}
                  </div>
                )}

                {tHistory.length > 0 && (
                  <div data-testid="trans-latest" style={{
                    background: tHistory[0].dir === "incoming"
                      ? "linear-gradient(135deg, rgba(34,211,238,0.16), rgba(34,211,238,0.04))"
                      : "linear-gradient(135deg, rgba(247,201,72,0.16), rgba(247,201,72,0.04))",
                    border: `2px solid ${tHistory[0].dir === "incoming" ? "#22d3ee" : "var(--gold)"}`,
                    borderRadius: 14, padding: 14, marginTop: 10,
                    boxShadow: tHistory[0].dir === "incoming"
                      ? "0 0 24px rgba(34,211,238,0.25)"
                      : "0 0 24px rgba(247,201,72,0.25)",
                    // 🔑 Cap the pinned card so a long translation cannot eat
                    // the whole modal and starve the history scroll area.
                    maxHeight: "38vh", overflowY: "auto", flexShrink: 0,
                  }}>
                    <div style={{
                      fontSize: 10, fontWeight: 800, letterSpacing: "0.12em",
                      color: tHistory[0].dir === "incoming" ? "#67e8f9" : "var(--gold)",
                      marginBottom: 6,
                    }}>
                      {tHistory[0].dir === "incoming" ? `💬 THEY SAID (${tLanguages.find(l => l.code === tTheirLang)?.native || tTheirLang} → ${tLanguages.find(l => l.code === tMyLang)?.native || tMyLang})` : "📢 YOU SAID (translated & spoken)"} — {tHistory[0].at}
                    </div>
                    <div style={{ fontSize: 12.5, color: "var(--text-dim)", fontStyle: "italic", marginBottom: 6 }}>"{tHistory[0].original}"</div>
                    <div style={{
                      fontSize: 16, fontWeight: 600, color: "#fff", lineHeight: 1.45,
                      direction: ["ar","fa","he","ur"].includes(tHistory[0].dir === "incoming" ? tMyLang : tTheirLang) ? "rtl" : "ltr",
                    }}>{tHistory[0].translation}</div>
                    {tHistory[0].dir === "incoming" && (
                      <button data-testid="trans-replay" onClick={() => playTTS(tHistory[0].translation, tMyLang)}
                        style={{ marginTop: 8, background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 8, padding: "4px 10px", fontSize: 11, cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 4 }}>
                        <Volume2 size={12} /> Hear translation
                      </button>
                    )}
                    {tHistory[0].dir === "incoming" && tHistory[0].tip && (
                      <div style={{ marginTop: 10, padding: 8, background: "rgba(247,201,72,0.08)", borderLeft: "3px solid var(--gold)", borderRadius: 4, fontSize: 12, color: "var(--gold)" }}>
                        💡 {tHistory[0].tip}
                      </div>
                    )}
                    {tHistory[0].dir === "incoming" && tHistory[0].suggested_reply && (
                      <div style={{ marginTop: 8, padding: 10, background: "rgba(34,197,94,0.08)", border: "1px dashed #22c55e", borderRadius: 8 }}>
                        <div style={{ fontSize: 10, fontWeight: 800, color: "#86efac", marginBottom: 4 }}>SUGGESTED REPLY</div>
                        <div style={{ fontSize: 13, color: "#fff", marginBottom: 6 }}>{tHistory[0].suggested_reply}</div>
                        <button data-testid="trans-speak-suggested" onClick={() => speakMyReply(tHistory[0].suggested_reply)} disabled={tReplyBusy}
                          className="btn-gold" style={{ fontSize: 11, padding: "5px 10px", display: "inline-flex", alignItems: "center", gap: 4 }}>
                          {tReplyBusy ? <span className="spinner" /> : <Volume2 size={12} />} Speak this reply
                        </button>
                      </div>
                    )}
                  </div>
                )}

                <TransReplyBar lang={lang} myLang={tMyLang} disabled={tReplyBusy} onSend={speakMyReply} />

                <div style={{ flex: 1, overflowY: "auto", marginTop: 10, display: "flex", flexDirection: "column", gap: 8, minHeight: 0 }}>
                  {tHistory.length === 0 && tActive && <div style={{ color: "var(--text-muted)", textAlign: "center", padding: 20, fontSize: 13 }}>Waiting for the other party to speak…</div>}
                  {tHistory.slice(1).map((h, i) => (
                    <div key={i} style={{
                      background: "var(--bg-card)", border: `1px solid ${h.dir === "incoming" ? "#155e75" : "var(--gold-deep)"}`,
                      borderRadius: 10, padding: 10,
                    }}>
                      <div style={{ fontSize: 10, color: "var(--text-muted)", marginBottom: 4 }}>
                        {h.at} — {h.dir === "incoming" ? "They said" : "You said"}
                      </div>
                      <div style={{ fontSize: 12, color: "var(--text-dim)", fontStyle: "italic", marginBottom: 4 }}>"{h.original}"</div>
                      <div style={{ fontSize: 13, color: h.dir === "incoming" ? "#67e8f9" : "var(--gold)", fontWeight: 600 }}>{h.translation}</div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

// =============== PAST SESSIONS BROWSER ===============
// Lists every saved Courtroom Trainer / Live Assist / Translation session
// for the logged-in user. Lets them re-download the timestamped PDF of any
// past session at any time (sessions are stored server-side in db.live_notes,
// not on the user's device, so they survive log-out / reinstall / new phone).
function PastSessionsBrowser() {
  const [open, setOpen] = useState(false);
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/live/sessions");
      setSessions(Array.isArray(data) ? data : []);
    } catch (e) { /* ignore */ }
    finally { setLoading(false); }
  };

  useEffect(() => { if (open) load(); /* eslint-disable-next-line */ }, [open]);

  const exportPdf = async (sid) => {
    try {
      const r = await fetch(`${API}/live/notes/${sid}/export`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("aa_token")}` },
      });
      if (!r.ok) throw new Error("export failed");
      const blob = await r.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `ai-advocate-session-${sid.slice(0, 8)}.pdf`;
      document.body.appendChild(a); a.click(); a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      aaToast("Could not export. Try again.", "error");
    }
  };

  return (
    <div data-testid="past-sessions-browser" style={{ marginBottom: 10, border: "1px solid var(--line)", borderRadius: 10, background: "var(--bg-2)" }}>
      <button onClick={() => setOpen(o => !o)} data-testid="past-sessions-toggle"
        style={{ width: "100%", background: "transparent", border: "none", color: "var(--text)", padding: "10px 12px", cursor: "pointer", display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: 12.5 }}>
        <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
          📁 <strong style={{ color: "var(--gold)" }}>Past sessions</strong>
          <span style={{ color: "var(--text-muted)", fontWeight: 400 }}>— recorded transcripts saved to your account</span>
        </span>
        <span style={{ color: "var(--text-muted)" }}>{open ? "▴" : "▾"}</span>
      </button>
      {open && (
        <div style={{ padding: "0 12px 12px", maxHeight: 240, overflowY: "auto" }}>
          {loading ? (
            <div style={{ fontSize: 12, color: "var(--text-muted)", padding: 10, textAlign: "center" }}>Loading…</div>
          ) : sessions.length === 0 ? (
            <div style={{ fontSize: 12, color: "var(--text-muted)", padding: 10, textAlign: "center", fontStyle: "italic" }}>
              No past sessions yet. Start a Live Assist or Translation session to record one.
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {sessions.map(s => (
                <div key={s.session_id} data-testid={`past-session-${s.session_id}`}
                  style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 8, padding: "8px 10px" }}>
                  <div style={{ minWidth: 0, flex: 1 }}>
                    <div style={{ fontSize: 12.5, color: "var(--text)", fontWeight: 600 }}>
                      {new Date(s.first_at).toLocaleString(document.documentElement.lang || "en-GB")}
                    </div>
                    <div style={{ fontSize: 10.5, color: "var(--text-muted)", marginTop: 2 }}>
                      {s.count} turn{s.count === 1 ? "" : "s"} · ID {s.session_id.slice(0, 8)}
                    </div>
                  </div>
                  <button data-testid={`past-session-dl-${s.session_id}`} onClick={() => exportPdf(s.session_id)}
                    style={{ background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 6, padding: "4px 10px", fontSize: 11, cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 4 }}>
                    <Download size={11} /> PDF
                  </button>
                </div>
              ))}
              <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 4, textAlign: "center", fontStyle: "italic" }}>
                💡 Saved on AI Advocate servers — survives log-out / device change.
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}


// Whisper Mode button — TTS read-aloud for the SAY THIS card.
// Includes a court-proximity warning with one-tap override (legitimate uses:
// waiting rooms, prep meetings, lawyer-client conversations near courts).
// "Auto-play" remembers the user's preference in localStorage so future advice
// is read aloud automatically when arrives.
function WhisperButton({ text, language }) {
  const [busy, setBusy] = useState(false);
  const [auto, setAuto] = useState(() => localStorage.getItem("aa_whisper_auto") === "1");
  const [override, setOverride] = useState(() => sessionStorage.getItem("aa_court_override") === "1");
  const [nearCourt, setNearCourt] = useState(false);
  const audioRef = useRef(null);
  const lastSpokenRef = useRef("");

  // Best-effort court-proximity check — only flags if recordingLaw helper exists
  // and explicitly returns isNearCourt:true. Otherwise assume safe.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const mod = await import("./recordingLaw").catch(() => null);
        if (!mod || !mod.detectNearCourt || cancelled) return;
        const near = await mod.detectNearCourt();
        if (!cancelled) setNearCourt(!!near);
      } catch {}
    })();
    return () => { cancelled = true; };
  }, []);

  const play = async () => {
    if (!text || busy) return;
    if (nearCourt && !override) return;          // visual only inside court
    setBusy(true);
    try {
      const r = await api.post("/voice/tts", { text, language }, { responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      if (audioRef.current) { try { audioRef.current.pause(); } catch {} }
      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => URL.revokeObjectURL(url);
      await audio.play();
    } catch (e) {
      console.warn("whisper TTS failed", e?.response?.data || e?.message);
    } finally {
      setBusy(false);
    }
  };

  // Auto-play newly-arrived advice (skips repeats by text-hash)
  useEffect(() => {
    if (!auto || !text || lastSpokenRef.current === text) return;
    lastSpokenRef.current = text;
    if (nearCourt && !override) return;
    play();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [text, auto]);

  const toggleAuto = () => {
    const next = !auto;
    setAuto(next);
    localStorage.setItem("aa_whisper_auto", next ? "1" : "0");
  };

  if (nearCourt && !override) {
    return (
      <button data-testid="whisper-court-override" onClick={() => { sessionStorage.setItem("aa_court_override", "1"); setOverride(true); }}
        title="Court area detected — tap to confirm you're in the waiting area, not the courtroom"
        style={{ background: "transparent", border: "1px solid #fca5a5", color: "#fca5a5", borderRadius: 8, padding: "3px 8px", fontSize: 10, cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 4 }}>
        🚫 Audio off near court — tap to enable
      </button>
    );
  }

  return (
    <div style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
      <button data-testid="whisper-play" onClick={play} disabled={busy}
        title="Read aloud — pair AirPods for discreet listening"
        style={{ background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 8, padding: "3px 8px", fontSize: 11, cursor: busy ? "wait" : "pointer", display: "inline-flex", alignItems: "center", gap: 4 }}>
        {busy ? <span className="spinner" style={{ width: 10, height: 10 }} /> : <Volume2 size={12} />}
        Listen
      </button>
      <button data-testid="whisper-auto-toggle" onClick={toggleAuto}
        title={auto ? "Auto-play ON: new advice will be spoken automatically" : "Tap to auto-play future advice"}
        style={{
          background: auto ? "var(--gold)" : "transparent",
          border: "1px solid var(--gold-deep)",
          color: auto ? "#1a1300" : "var(--gold)",
          borderRadius: 8, padding: "3px 8px", fontSize: 10, fontWeight: 700,
          cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 3,
        }}>
        {auto ? "AUTO ✓" : "Auto"}
      </button>
    </div>
  );
}

// Compact text/mic input for Translation Mode replies
function TransReplyBar({ lang, myLang, disabled, onSend }) {
  const [val, setVal] = useState("");
  const { recording, start, stop } = useRecorder();
  const handleMic = async () => {
    if (recording) {
      const blob = await stop();
      if (!blob) return;
      try {
        const fd = new FormData();
        fd.append("audio", blob, "reply.webm");
        fd.append("language", myLang);
        const tx = await api.post("/voice/transcribe", fd);
        const heard = (tx?.data?.text || "").trim();
        if (heard) setVal(v => (v ? v + " " : "") + heard);
      } catch {}
    } else {
      try { await start(); } catch { aaToast("Microphone needed for voice reply.", "info"); }
    }
  };
  const submit = () => {
    if (!val.trim()) return;
    onSend(val.trim());
    setVal("");
  };
  return (
    <div className="flex items-center gap-2" style={{ marginTop: 10 }}>
      <button onClick={handleMic} data-testid="trans-reply-mic"
        style={{ background: "#000", border: `2px solid ${recording ? "var(--danger)" : "var(--gold)"}`, borderRadius: "50%", width: 40, height: 40, cursor: "pointer", padding: 0, display: "flex", alignItems: "center", justifyContent: "center" }}>
        {recording ? <Square size={16} style={{ color: "var(--danger)" }} /> : <Mic size={16} style={{ color: "var(--gold)" }} />}
      </button>
      <input className="input" data-testid="trans-reply-input"
        placeholder="Type your reply (or tap mic) — Lex will speak it in their language"
        value={val} onChange={(e) => setVal(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && submit()} style={{ flex: 1 }} disabled={disabled} />
      <button className="btn-gold" data-testid="trans-reply-send" onClick={submit} disabled={disabled || !val.trim()} style={{ padding: "9px 12px" }}>
        <Volume2 size={14} />
      </button>
    </div>
  );
}

// ---------- Letter Library Modal ----------
const LETTER_EMPTY = { tpl_id: "", your_name: "", recipient: "", facts: "", letter: "" };

function LetterLibraryModal({ lang, country, onClose }) {
  const [tpls, setTpls] = useState([]);
  const [form, setForm, draft] = useFormDraft("letter", LETTER_EMPTY);
  const sel = tpls.find(tp => tp.id === form.tpl_id) || null;
  const letter = form.letter;
  const setLetter = (v) => setForm(f => ({ ...f, letter: v }));
  // Picking the same template keeps the draft; a different one starts fresh
  const setSel = (tpl) => setForm(f => !tpl ? { ...f, tpl_id: "" }
    : (f.tpl_id === tpl.id || (!f.tpl_id && !f.letter) ? { ...f, tpl_id: tpl.id } : { ...LETTER_EMPTY, tpl_id: tpl.id }));
  const [busy, setBusy] = useState(false);
  const [search, setSearch] = useState("");
  const [libTab, setLibTab] = useState("templates");
  // 🖊 In-document e-signature (optional, free, legally valid under ECA 2000)
  const [showSignPad, setShowSignPad] = useState(false);
  const [signatureData, setSignatureData] = useState("");

  useEffect(() => { api.get("/letters/templates").then(r => setTpls(r.data)).catch(() => {}); }, []);

  const filtered = tpls.filter(t => !search ||
    t.title.toLowerCase().includes(search.toLowerCase()) ||
    t.category.toLowerCase().includes(search.toLowerCase()));
  const grouped = filtered.reduce((acc, t) => { (acc[t.category] = acc[t.category] || []).push(t); return acc; }, {});

  const generate = async () => {
    setBusy(true); setLetter("");
    try {
      const { data } = await api.post("/letters/generate", { template_id: sel.id, language: lang, country,
        your_name: form.your_name, recipient: form.recipient, facts: form.facts });
      setLetter(data.letter);
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="letter-lib-modal">
      <div className="modal-card" style={{ padding: 18 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 12, flexShrink: 0 }}>
          <h2 className="brand-font gold" style={{ fontSize: 18 }}>{sel ? sel.title : "Letter Library"}</h2>
          <button onClick={onClose} data-testid="letter-lib-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>

        {!sel && (
          <div className="flex gap-2" style={{ marginBottom: 12, flexShrink: 0 }}>
            {[["templates", "Templates"], ["mine", "My letters"]].map(([k, label]) => (
              <button key={k} onClick={() => setLibTab(k)} data-testid={`letter-lib-tab-${k}`}
                className={libTab === k ? "btn-gold" : "btn-ghost"} style={{ flex: 1, padding: "8px 10px", fontSize: 13 }}>{label}</button>
            ))}
          </div>
        )}

        {!sel && libTab === "mine" && <MyLetters api={api} toast={aaToast} pdfInline={pdfInline} />}

        {!sel && libTab === "templates" && (
          <>
            <input className="input" data-testid="letter-search" placeholder={t(lang, "searchTemplates")} value={search} onChange={(e) => setSearch(e.target.value)} style={{ marginBottom: 12, flexShrink: 0 }} />
            <div style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
              {filtered.length === 0 && search && (
                <div style={{ color: "var(--text-dim)", fontSize: 13, textAlign: "center", padding: 20 }}>
                  No templates found for "{search}". Try a different keyword.
                </div>
              )}
              {Object.entries(grouped).map(([cat, items]) => (
                <div key={cat} style={{ marginBottom: 14 }}>
                  <div style={{ fontSize: 11, color: "var(--gold)", textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 6 }}>{cat}</div>
                  {items.map(tpl => (
                    <button key={tpl.id} data-testid={`letter-tpl-${tpl.id}`} onClick={() => setSel(tpl)}
                      style={{ display: "block", width: "100%", textAlign: "left", padding: "10px 12px", marginBottom: 6,
                               background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10,
                               color: "var(--text)", cursor: "pointer", fontSize: 13.5 }}>
                      {tpl.title}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          </>
        )}

        {sel && !letter && (
          <div style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
            <button className="btn-ghost" onClick={() => setSel(null)} style={{ marginBottom: 10, padding: "6px 12px" }}>
              <ArrowLeft size={14} style={{ display: "inline", marginRight: 4 }} />Back
            </button>
            <DraftNotice draft={draft} testid="letter-draft-notice" />
            <input className="input" data-testid="letter-name" placeholder={t(lang, "yourFullName")} value={form.your_name} onChange={(e) => setForm({ ...form, your_name: e.target.value })} style={{ marginBottom: 8 }} />
            <input className="input" data-testid="letter-recipient" placeholder={t(lang, "recipientNameAddr")} value={form.recipient} onChange={(e) => setForm({ ...form, recipient: e.target.value })} style={{ marginBottom: 8 }} />
            <textarea className="input" data-testid="letter-facts" rows={5} placeholder={t(lang, "letterFactsPlaceholder")} value={form.facts} onChange={(e) => setForm({ ...form, facts: e.target.value })} />
            <button className="btn-gold w-full" data-testid="letter-gen-btn" onClick={generate} disabled={busy || !form.your_name || !form.recipient || !form.facts} style={{ marginTop: 12 }}>
              {busy ? <span className="spinner" /> : "Generate Letter"}
            </button>
          </div>
        )}

        {letter && sel && (
          <div style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
            <DraftNotice draft={draft} testid="letter-result-draft-notice" />
            <div data-testid="letter-output" style={{ fontSize: 13.5, color: "var(--text-dim)", lineHeight: 1.6,
                          background: "#0a0a0a", border: "1px solid var(--line)", borderRadius: 10, padding: 14 }}>{renderLexMarkdown(letter)}</div>

            {/* 🖊 Optional canvas e-signature — drawn, embedded in PDF, legally valid under ECA 2000 */}
            <div data-testid="letter-sign-card" style={{ marginTop: 12, padding: 12, borderRadius: 12, background: "var(--bg-card)", border: "1px solid var(--gold-deep)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                <div>
                  <div style={{ fontSize: 13, fontWeight: 700, color: "var(--gold)" }}>
                    {signatureData ? "✓ Signature applied" : "Sign this letter (optional)"}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>
                    {signatureData ? "Your signature will appear at the bottom of the PDF." : "Draw with finger or mouse — embedded into the PDF. Free, legally valid under ECA 2000."}
                  </div>
                </div>
                <button type="button" className="btn-ghost" data-testid="toggle-signature-btn"
                  onClick={() => setShowSignPad(v => !v)} style={{ padding: "6px 14px", fontSize: 12 }}>
                  {showSignPad ? "Hide pad" : (signatureData ? "Re-sign" : "Sign letter")}
                </button>
              </div>
              {showSignPad && (
                <SignaturePad value={signatureData} onChange={setSignatureData} height={150} />
              )}
            </div>

            <div className="flex gap-2" style={{ marginTop: 12 }}>
              <button className="btn-gold" data-testid="letter-pdf"
                onClick={() => pdfInline({
                  title: sel.title,
                  subtitle: form.recipient,
                  body: letter,
                  filename: `${sel.id}${signatureData ? "_SIGNED" : ""}.pdf`,
                  signature_data_url: signatureData || undefined,
                  signer_name: signatureData ? (form.your_name || undefined) : undefined,
                  signer_date: signatureData ? new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }) : undefined,
                })}
                style={{ flex: 1 }}>
                <Download size={14} style={{ display: "inline", marginRight: 6 }} />Download PDF
              </button>
              <button className="btn-ghost" onClick={() => { setLetter(""); setSignatureData(""); setShowSignPad(false); }} style={{ flex: 1 }}>{t(lang, "letterRedo")}</button>
            </div>
            <ShareActionsRow text={letter} title={sel.title} api={api} toast={aaToast} showPdf={false} testIdPrefix="letter-lib" />
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Contract Upload ----------
function ContractUploader({ lang, country, onClose }) {
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  const upload = async () => {
    if (!file) return; setBusy(true);
    const fd = new FormData(); fd.append("file", file); fd.append("language", lang); fd.append("country", country);
    try {
      const { data } = await api.post("/contracts/analyze", fd);
      setResult(data);
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="contract-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "contractReview")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)" }}><X size={24} /></button>
        </div>
        {!result ? (
          <>
            <label htmlFor="cfile" style={{ display: "block", border: "2px dashed var(--gold-deep)", borderRadius: 14, padding: 30, textAlign: "center", cursor: "pointer", color: "var(--text-dim)" }} data-testid="contract-dropzone">
              <Upload size={32} style={{ color: "var(--gold)", marginBottom: 8 }} />
              <div>{file ? file.name : "Click to upload PDF, DOCX, or image"}</div>
            </label>
            <input id="cfile" data-testid="contract-file-input" type="file" accept=".pdf,.docx,.txt,image/*" onChange={(e) => setFile(e.target.files[0])} style={{ display: "none" }} />
            <button className="btn-gold w-full" data-testid="contract-analyze-btn" disabled={!file || busy} onClick={upload} style={{ marginTop: 16 }}>
              {busy ? <span className="spinner" /> : t(lang, "upload")}
            </button>
            {busy && <div style={{ textAlign: "center", color: "var(--gold-soft)", marginTop: 14 }}>{t(lang, "analysisRunning")}</div>}
          </>
        ) : (
          <div style={{ overflowY: "auto", flex: 1 }}>
            <div style={{ color: "var(--gold)", fontWeight: 600, marginBottom: 8 }}>{result.filename}</div>
            <div style={{ whiteSpace: "pre-wrap", fontSize: 14, lineHeight: 1.6, color: "var(--text-dim)" }}>{result.analysis}</div>
            <button className="btn-ghost w-full" onClick={() => { setResult(null); setFile(null); }} style={{ marginTop: 16 }}>
              Analyze another
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Legal Letter ----------
// ---------- Legal Letter Modal ----------
//
// 🖊 SignaturePad — drawable HTML5 canvas the user signs with finger or mouse.
// Returns base64 PNG via onChange. Strokes are crisp on Retina (devicePixelRatio aware).
// Used in LegalLetterModal so users can sign drafted letters before downloading the PDF.
function SignaturePad({ value, onChange, height = 140 }) {
  const canvasRef = useRef(null);
  const drawing = useRef(false);
  const last = useRef({ x: 0, y: 0 });
  const isEmpty = useRef(true);

  const fit = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.scale(dpr, dpr);
    ctx.lineWidth = 2.2;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#1a1300";
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, rect.width, rect.height);
  }, []);

  useEffect(() => { fit(); window.addEventListener("resize", fit); return () => window.removeEventListener("resize", fit); }, [fit]);

  const pos = (e) => {
    const r = canvasRef.current.getBoundingClientRect();
    const t = e.touches ? e.touches[0] : e;
    return { x: t.clientX - r.left, y: t.clientY - r.top };
  };
  const start = (e) => { e.preventDefault(); drawing.current = true; last.current = pos(e); };
  const move = (e) => {
    if (!drawing.current) return;
    e.preventDefault();
    const p = pos(e);
    const ctx = canvasRef.current.getContext("2d");
    ctx.beginPath();
    ctx.moveTo(last.current.x, last.current.y);
    ctx.lineTo(p.x, p.y);
    ctx.stroke();
    last.current = p;
    isEmpty.current = false;
  };
  const end = () => {
    if (!drawing.current) return;
    drawing.current = false;
    if (!isEmpty.current) onChange(canvasRef.current.toDataURL("image/png"));
  };
  const clear = () => {
    fit();
    isEmpty.current = true;
    onChange("");
  };

  return (
    <div style={{ marginTop: 8 }}>
      <canvas
        ref={canvasRef}
        data-testid="signature-canvas"
        style={{ width: "100%", height, background: "#fff", borderRadius: 8, border: "1px solid var(--gold-deep)", touchAction: "none", cursor: "crosshair" }}
        onMouseDown={start} onMouseMove={move} onMouseUp={end} onMouseLeave={end}
        onTouchStart={start} onTouchMove={move} onTouchEnd={end}
      />
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 6 }}>
        <span style={{ fontSize: 11, color: "var(--text-muted)" }}>
          Sign with your finger (mobile) or mouse (desktop). Legally valid for most letters under the Electronic Communications Act 2000.
        </span>
        <button type="button" className="btn-ghost" data-testid="signature-clear-btn" onClick={clear} style={{ padding: "4px 12px", fontSize: 12 }}>
          Clear
        </button>
      </div>
    </div>
  );
}

function LegalLetterModal({ lang, country, onClose }) {
  const [form, setForm] = useState({ letter_type: "", recipient: "", your_name: "", details: "", tone: "firm" });
  const [letter, setLetter] = useState(""); const [busy, setBusy] = useState(false);
  // 🖊 Optional e-signature state. signatureData is a base64 PNG produced by SignaturePad.
  const [showSignPad, setShowSignPad] = useState(false);
  const [signatureData, setSignatureData] = useState("");

  const TONE_INFO = {
    polite:     { label: "Polite",     hint: "Goodwill, reasonable request. NO threats. First-contact tone.", pos: 0 },
    firm:       { label: "Firm",       hint: "14-day deadline + named statute. Direct but no threats.", pos: 1 },
    pre_action: { label: "Pre-action", hint: "LETTER BEFORE ACTION. Court WILL be issued if ignored.", pos: 2 },
    court:      { label: "Court",      hint: "Skeleton submission. Numbered paras + statement of truth.", pos: 3 },
  };
  const toneKeys = ["polite", "firm", "pre_action", "court"];

  const generate = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/legal-letter", { ...form, language: lang });
      setLetter(data.letter);
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="letter-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "legalLetterTitle")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)" }}><X size={24} /></button>
        </div>
        {!letter ? (
          <div style={{ overflowY: "auto" }}>
            <input className="input" data-testid="letter-type" placeholder={t(lang, "letterType")} value={form.letter_type} onChange={(e) => setForm({ ...form, letter_type: e.target.value })} style={{ marginBottom: 10 }} />
            <input className="input" data-testid="letter-yourname" placeholder={t(lang, "yourName")} value={form.your_name} onChange={(e) => setForm({ ...form, your_name: e.target.value })} style={{ marginBottom: 10 }} />
            <input className="input" data-testid="letter-recipient" placeholder={t(lang, "recipient")} value={form.recipient} onChange={(e) => setForm({ ...form, recipient: e.target.value })} style={{ marginBottom: 10 }} />
            <textarea className="input" data-testid="letter-details" placeholder={t(lang, "details")} rows={6} value={form.details} onChange={(e) => setForm({ ...form, details: e.target.value })} />

            {/* TONE SLIDER */}
            <div style={{ marginTop: 14, padding: 12, background: "rgba(247,201,72,0.04)", border: "1px solid var(--gold-deep)", borderRadius: 10 }}>
              <div style={{ fontSize: 10.5, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 8 }}>
                Tone of letter
              </div>
              <div style={{ display: "flex", gap: 4, marginBottom: 8 }} data-testid="letter-tone-pills">
                {toneKeys.map((k) => (
                  <button key={k} data-testid={`letter-tone-${k}`}
                    onClick={() => setForm({ ...form, tone: k })}
                    style={{
                      flex: 1, padding: "8px 4px", fontSize: 11.5, fontWeight: 600, borderRadius: 8, cursor: "pointer",
                      background: form.tone === k ? "var(--gold)" : "transparent",
                      color: form.tone === k ? "#1a1300" : "var(--gold)",
                      border: `1px solid ${form.tone === k ? "var(--gold)" : "var(--gold-deep)"}`,
                    }}>
                    {TONE_INFO[k].label}
                  </button>
                ))}
              </div>
              {/* Position indicator bar */}
              <div style={{ position: "relative", height: 4, background: "var(--bg-2)", borderRadius: 2, overflow: "hidden", marginBottom: 6 }}>
                <div style={{
                  position: "absolute", left: 0, top: 0, height: "100%",
                  width: `${((TONE_INFO[form.tone].pos + 1) / 4) * 100}%`,
                  background: form.tone === "court" ? "#ef4444" : form.tone === "pre_action" ? "#fb923c" : form.tone === "firm" ? "var(--gold)" : "#22c55e",
                  transition: "width 0.25s ease",
                }} />
              </div>
              <div style={{ fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.4 }} data-testid="letter-tone-hint">
                {TONE_INFO[form.tone].hint}
              </div>
            </div>

            <button className="btn-gold w-full" data-testid="letter-generate-btn" onClick={generate} disabled={busy || !form.letter_type || !form.details} style={{ marginTop: 12 }}>
              {busy ? <span className="spinner" /> : t(lang, "generate")}
            </button>
          </div>
        ) : (
          <div style={{ overflowY: "auto" }}>
            <div style={{ display: "flex", gap: 6, marginBottom: 8 }}>
              <span style={{ fontSize: 10.5, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>Tone:</span>
              <span style={{ fontSize: 11, fontWeight: 700, color: "var(--gold)" }}>{TONE_INFO[form.tone].label}</span>
            </div>
            <pre style={{ background: "#0a0a0a", padding: 16, borderRadius: 12, whiteSpace: "pre-wrap", color: "var(--text-dim)", fontSize: 13.5, fontFamily: "Outfit, sans-serif" }}>{letter}</pre>

            {/* 🖊 In-document e-signature (optional) */}
            <div style={{ marginTop: 12, padding: 12, borderRadius: 12, background: "var(--bg-card)", border: "1px solid var(--gold-deep)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div>
                  <div style={{ fontSize: 13, fontWeight: 700, color: "var(--gold)" }}>
                    {signatureData ? "✓ Signature applied" : "Sign this letter"}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>
                    {signatureData ? "Your signature will appear at the bottom of the PDF." : "Optional. Draw with finger or mouse — legally valid under Electronic Communications Act 2000."}
                  </div>
                </div>
                <button type="button" className="btn-ghost" data-testid="toggle-signature-btn"
                  onClick={() => setShowSignPad(v => !v)}
                  style={{ padding: "6px 14px", fontSize: 12 }}>
                  {showSignPad ? "Hide pad" : (signatureData ? "Re-sign" : "Sign letter")}
                </button>
              </div>
              {showSignPad && (
                <SignaturePad value={signatureData} onChange={setSignatureData} height={150} />
              )}
            </div>

            <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
              <button className="btn-gold" data-testid="letter-pdf-btn" onClick={() => pdfInline({
                title: form.letter_type || "Legal Letter",
                subtitle: `From: ${form.your_name} · To: ${form.recipient}`,
                body: letter,
                meta: { Date: new Date().toLocaleDateString(), Tone: TONE_INFO[form.tone].label },
                filename: `${(form.letter_type || "letter").replace(/[^A-Za-z0-9]/g, "_")}${signatureData ? "_SIGNED" : ""}.pdf`,
                signature_data_url: signatureData || undefined,
                signer_name: signatureData ? (form.your_name || undefined) : undefined,
                signer_date: signatureData ? new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }) : undefined,
              })} style={{ flex: 1 }}>
                <Download size={16} style={{ display: "inline", marginRight: 6 }} />Download PDF
              </button>
              <button className="btn-ghost" onClick={() => { setLetter(""); setSignatureData(""); setShowSignPad(false); }} style={{ flex: 1 }}>{t(lang, "letterNewLetter")}</button>
            </div>
            <ShareActionsRow text={letter} title={form.letter_type || "Legal Letter"} api={api} toast={aaToast} showPdf={false} testIdPrefix="letter" />
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Record Hub (unified entry: Encounter ↔ Hearing) ----------
// One tile, two modes. Encounter = the original RecordModal (Plus tier, panic-mic GPS-stamped).
// Hearing = HearingRecorderModal (Pro tier, title field + file upload, no GPS).
// Mode persists per-user via localStorage so frequent users land on their preferred mode.
function RecordHub({ lang, country, user, hasTier, onUpsell, onClose }) {
  const [mode, setMode] = useState(() => localStorage.getItem("aa_record_mode") || "encounter");
  const setModePersist = (m) => {
    if (m === "hearing" && !hasTier("pro")) {
      onUpsell?.();
      return;
    }
    setMode(m);
    localStorage.setItem("aa_record_mode", m);
  };
  const ModePill = ({ k, icon, label, tierBadge }) => (
    <button data-testid={`record-mode-${k}`} onClick={() => setModePersist(k)}
      style={{
        flex: 1, padding: "10px 8px", borderRadius: 999, cursor: "pointer",
        background: mode === k ? "var(--gold)" : "transparent",
        color: mode === k ? "#0a0a0a" : "var(--gold)",
        border: `1px solid ${mode === k ? "var(--gold)" : "var(--gold-deep)"}`,
        fontSize: 12.5, fontWeight: 700, letterSpacing: "0.04em",
        display: "flex", alignItems: "center", justifyContent: "center", gap: 6,
      }}>
      <span style={{ fontSize: 14 }}>{icon}</span>{label}
      {tierBadge && (
        <span style={{
          fontSize: 9, padding: "1px 5px", borderRadius: 6,
          background: mode === k ? "rgba(0,0,0,0.15)" : "rgba(247,201,72,0.15)",
          letterSpacing: "0.06em",
        }}>{tierBadge}</span>
      )}
    </button>
  );
  return (
    <>
      {/* Floating mode-picker sits above the chosen sub-modal */}
      <div data-testid="record-hub-modeswitch" style={{
        position: "fixed", top: 18, left: "50%", transform: "translateX(-50%)",
        zIndex: 1001, background: "rgba(10,10,10,0.92)", backdropFilter: "blur(10px)",
        border: "1px solid var(--gold-deep)", borderRadius: 999, padding: 4,
        display: "flex", gap: 4, width: "min(360px, calc(100% - 24px))",
        boxShadow: "0 8px 24px rgba(0,0,0,0.5)",
      }}>
        <ModePill k="encounter" icon="🚔" label="Encounter" />
        <ModePill k="hearing" icon="🏛" label="Hearing" tierBadge={!hasTier("pro") ? "PRO" : null} />
      </div>
      {mode === "hearing"
        ? <HearingRecorderModal lang={lang} country={country} onClose={onClose} />
        : <RecordModal lang={lang} country={country} onClose={onClose} />}
    </>
  );
}

// ---------- Record Legal Interaction ----------
function RecordModal({ lang, country, onClose }) {
  const { recording, start, stop } = useRecorder();
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [meta, setMeta] = useState(null);  // {started_at, ended_at, duration_s, location}
  const startedAtRef = useRef(null);
  const { ensureConsent, GateModal } = useRecordingConsent({ lang, country, surface: "record_legal", recordingTitle: "" });

  // Best-effort GPS: silently captured ONCE, after the user starts recording.
  // Permission may be denied — that's fine, we just omit location from the evidence header.
  const captureLocation = () => new Promise((resolve) => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => resolve({
        lat: pos.coords.latitude.toFixed(5),
        lng: pos.coords.longitude.toFixed(5),
        accuracy_m: Math.round(pos.coords.accuracy || 0),
      }),
      () => resolve(null),
      { enableHighAccuracy: false, timeout: 4000, maximumAge: 60000 }
    );
  });

  const onMic = async () => {
    if (recording) {
      // STOP — capture wall-clock end time + duration
      const endedAt = new Date();
      const blob = await stop(); if (!blob) return;
      const startedAt = startedAtRef.current || new Date(endedAt.getTime());
      const durationS = Math.max(1, Math.round((endedAt - startedAt) / 1000));
      setBusy(true);
      const fd = new FormData();
      fd.append("audio", blob, "rec.webm");
      fd.append("language", lang);
      fd.append("country", country);
      fd.append("recorded_at", startedAt.toISOString());
      fd.append("ended_at", endedAt.toISOString());
      fd.append("duration_seconds", String(durationS));
      fd.append("timezone", Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC");
      // Attach the location we captured at start (if user granted permission)
      const loc = startedAtRef.current?.__loc;
      if (loc) {
        fd.append("location_lat", loc.lat);
        fd.append("location_lng", loc.lng);
        fd.append("location_accuracy_m", String(loc.accuracy_m));
      }
      try {
        const { data } = await api.post("/record/analyze", fd);
        setResult(data);
        setMeta({
          started_at: startedAt.toISOString(),
          ended_at: endedAt.toISOString(),
          duration_s: durationS,
          location: loc || null,
          timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
        });
      } catch (e) {
        aaToast(e?.response?.data?.detail || "Failed", "error");
      } finally {
        setBusy(false);
        startedAtRef.current = null;
      }
    } else {
      // START — stamp wall-clock now, request location in parallel (non-blocking)
      const now = new Date();
      startedAtRef.current = now;
      captureLocation().then((loc) => { if (loc && startedAtRef.current) startedAtRef.current.__loc = loc; });
      start();
    }
  };

  // Wrap mic press in consent gate (only fires before first start, not for stop)
  const onMicGated = recording ? onMic : ensureConsent(onMic);

  // Pretty time helpers
  const fmtTime = (iso) => {
    try {
      const d = new Date(iso);
      return d.toLocaleString(lang || "en-GB", {
        year: "numeric", month: "short", day: "2-digit",
        hour: "2-digit", minute: "2-digit", second: "2-digit",
        timeZoneName: "short",
      });
    } catch { return iso; }
  };
  const fmtDur = (s) => {
    if (!s) return "0s";
    const m = Math.floor(s / 60); const r = s % 60;
    return m > 0 ? `${m}m ${r}s` : `${r}s`;
  };

  return (
    <div className="modal-bg" data-testid="record-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "recordLegal")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)" }}><X size={24} /></button>
        </div>
        {!result ? (
          <div style={{ textAlign: "center", padding: "30px 10px" }}>
            <p style={{ color: "var(--text-dim)", marginBottom: 20 }}>
              Record your interaction with police, court, or any legal authority. Every recording is time-stamped (UTC + your local time) and optionally tagged with GPS location for evidentiary use. Lex will transcribe and analyse it.
            </p>
            <button onClick={onMicGated} disabled={busy} data-testid="record-mic-btn"
                    className={recording ? "lex-circle recording" : ""}
                    style={{ width: 100, height: 100, borderRadius: "50%", background: recording ? "var(--danger)" : "var(--bg-card)",
                             border: "2px solid var(--gold)", color: "var(--gold)", margin: "0 auto", display: "flex", alignItems: "center", justifyContent: "center", cursor: "pointer" }}>
              {busy ? <span className="spinner" /> : (recording ? <Square size={36} /> : <Mic size={36} />)}
            </button>
            <p style={{ marginTop: 14, color: "var(--gold-soft)" }}>
              {busy ? t(lang, "analyzing") : (recording ? t(lang, "recording") : t(lang, "tapToRecord"))}
            </p>
            {recording && startedAtRef.current && (
              <div data-testid="record-live-stamp" style={{ marginTop: 14, padding: "8px 12px", background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 10, display: "inline-block", color: "var(--gold)", fontSize: 11, letterSpacing: "0.03em" }}>
                ● Started: {fmtTime(startedAtRef.current.toISOString())}
              </div>
            )}
          </div>
        ) : (
          <div style={{ overflowY: "auto" }}>
            {/* Evidence header — time-stamped, prominent */}
            {meta && (
              <div data-testid="record-evidence-header" style={{ background: "linear-gradient(135deg, rgba(247,201,72,0.10), rgba(247,201,72,0.02))", border: "1px solid var(--gold)", borderRadius: 12, padding: 12, marginBottom: 14 }}>
                <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 11, letterSpacing: "0.14em", marginBottom: 6 }}>⚖ EVIDENCE METADATA</div>
                <div style={{ display: "grid", gridTemplateColumns: "auto 1fr", gap: "4px 12px", fontSize: 12, color: "var(--text)" }}>
                  <div style={{ color: "var(--gold-soft)" }}>Started:</div><div>{fmtTime(meta.started_at)}</div>
                  <div style={{ color: "var(--gold-soft)" }}>Ended:</div><div>{fmtTime(meta.ended_at)}</div>
                  <div style={{ color: "var(--gold-soft)" }}>Duration:</div><div>{fmtDur(meta.duration_s)}</div>
                  <div style={{ color: "var(--gold-soft)" }}>Timezone:</div><div>{meta.timezone}</div>
                  {meta.location && (
                    <><div style={{ color: "var(--gold-soft)" }}>Location:</div><div>{meta.location.lat}, {meta.location.lng} (±{meta.location.accuracy_m}m)</div></>
                  )}
                </div>
              </div>
            )}
            <div style={{ color: "var(--gold)", fontWeight: 600, marginBottom: 6 }}>{t(lang, "transcript")}</div>
            <div style={{ background: "#0a0a0a", padding: 12, borderRadius: 10, color: "var(--text-dim)", fontSize: 13.5, marginBottom: 14 }}>{result.transcript}</div>
            <div style={{ color: "var(--gold)", fontWeight: 600, marginBottom: 6 }}>{t(lang, "lexAnalysis")}</div>
            <div style={{ background: "#0a0a0a", padding: 12, borderRadius: 10, color: "var(--text-dim)", fontSize: 13.5, whiteSpace: "pre-wrap" }}>{result.analysis}</div>
            <div style={{ display: "flex", gap: 8, marginTop: 14, flexWrap: "wrap" }}>
              <button className="btn-gold" data-testid="record-pdf-btn" onClick={() => pdfForFile(result.id, result.filename || "recording")} style={{ flex: 1, minWidth: 120 }}>
                <Download size={16} style={{ display: "inline", marginRight: 6 }} />Download PDF
              </button>
              {/* Save the encounter recording's transcript + analysis into the Vault. */}
              <button className="btn-ghost" data-testid="record-vault-btn"
                onClick={async () => {
                  if (!result?.id) { aaToast("Save unavailable.", "error"); return; }
                  try {
                    const bundle = JSON.stringify({ transcript: result.transcript, analysis: result.analysis, meta }, null, 2);
                    await api.post(`/legal-files/${result.id}/save-to-vault`, {
                      file_id: result.id,
                      encrypted_content: btoa(unescape(encodeURIComponent(bundle))),
                      iv: "record-shim",
                      label: `Encounter — ${new Date().toLocaleDateString()}`,
                    });
                    aaToast("Saved to Vault", "success");
                  } catch (e) { aaToast(e?.response?.data?.detail || "Save failed", "error"); }
                }}
                style={{ flex: 1, minWidth: 120 }}>
                <ShieldCheck size={14} style={{ display: "inline", marginRight: 6 }} />Save to Vault
              </button>
              <button className="btn-ghost" onClick={() => { setResult(null); setMeta(null); }} style={{ flex: 1, minWidth: 120 }}>{t(lang, "recordAnother")}</button>
            </div>
          </div>
        )}
      </div>
      {GateModal}
    </div>
  );
}

// ---------- "What's the difference?" explainer ----------
// Shown when the user taps the small (?) icon next to "My Files" / "Case Files".
// Context-aware: `focus="files"` highlights My Legal Files; `focus="cases"`
// highlights Case Files. The other section is shown as a compact one-liner so
// the modal fits on a phone screen without scrolling past the close button.
function FilesVsCasesExplainer({ onClose, focus = "files" }) {
  const filesBlock = (
    <div style={{
      background: "var(--bg-card)", border: "1px solid var(--gold-deep)",
      borderRadius: 12, padding: 14, marginBottom: 10,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
        <img src="/icons/files.png" alt="" style={{ width: 28, height: 28 }} />
        <strong style={{ color: "var(--gold)", fontSize: 14, fontFamily: "Cinzel, serif" }}>My Legal Files</strong>
      </div>
      <p style={{ fontSize: 12.5, color: "var(--text-dim)", margin: 0, lineHeight: 1.5 }}>
        Your <strong>library of documents</strong> — letters Lex has drafted, contracts you've uploaded for review,
        evidence photos & videos, audio recordings, and timeline snapshots.
        Think of it like your <em>filing cabinet</em>: everything in one searchable list, regardless of which case it belongs to.
      </p>
    </div>
  );

  const casesBlock = (
    <div style={{
      background: "var(--bg-card)", border: "1px solid var(--gold-deep)",
      borderRadius: 12, padding: 14, marginBottom: 10,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
        <img src="/icons/files.png" alt="" style={{ width: 28, height: 28, filter: "hue-rotate(15deg)" }} />
        <strong style={{ color: "var(--gold)", fontSize: 14, fontFamily: "Cinzel, serif" }}>Case Files</strong>
      </div>
      <p style={{ fontSize: 12.5, color: "var(--text-dim)", margin: 0, lineHeight: 1.5 }}>
        A <strong>named matter</strong> — like "v. Acme Ltd · Unfair Dismissal" or "Deposit Return — 12 Elm Road".
        Each Case File is a <em>folder</em> that bundles chats, evidence, letters, deadlines and notes
        for ONE specific legal situation.
      </p>
    </div>
  );

  const isCases = focus === "cases";
  const title = isCases ? "What are Case Files?" : "What are My Legal Files?";
  const compareLine = isCases
    ? <>vs. <strong style={{ color: "var(--gold-soft)" }}>My Legal Files</strong> — your full library of documents across <em>all</em> cases.</>
    : <>vs. <strong style={{ color: "var(--gold-soft)" }}>Case Files</strong> — named matters (folders) that group documents, chats and deadlines for one situation.</>;

  return (
    <div className="modal-bg" data-testid="files-vs-cases-explainer" style={{ zIndex: 20000 }}>
      <div className="modal-card" style={{ padding: 22, maxWidth: 460, maxHeight: "85vh", display: "flex", flexDirection: "column" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14, flexShrink: 0 }}>
          <h2 className="brand-font gold" style={{ fontSize: 18 }}>{title}</h2>
          <button onClick={onClose} data-testid="explainer-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>

        <div style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
          {isCases ? casesBlock : filesBlock}

          <div style={{
            background: "rgba(247,201,72,0.06)", border: "1px dashed var(--gold-deep)",
            borderRadius: 10, padding: 12, marginBottom: 6,
          }}>
            <p style={{ fontSize: 12, color: "var(--text-dim)", margin: 0, lineHeight: 1.5 }}>
              {compareLine}
            </p>
          </div>

          <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.55, marginTop: 10 }}>
            <strong style={{ color: "var(--gold-soft)" }}>How they connect:</strong> the same document can live in My Legal Files AND be attached to a Case File. Editing it in one place updates both.
          </div>
        </div>

        <button onClick={onClose} className="btn-gold w-full" data-testid="explainer-got-it" style={{ marginTop: 14, flexShrink: 0 }}>
          Got it
        </button>
      </div>
    </div>
  );
}


// ---------- My Files ----------
function FilesModal({ lang, onClose }) {
  const [showExplain, setShowExplain] = useState(false);
  const [files, setFiles] = useState([]); const [open, setOpen] = useState(null); const [busy, setBusy] = useState(false);
  const load = () => api.get("/legal-files").then(r => setFiles(r.data)).catch(() => {});
  useEffect(() => { load(); }, []);
  const removeFile = async (id, e) => {
    e?.stopPropagation?.();
    const ok = await aaConfirm({
      title: "Delete file?",
      message: "It'll move to your Recycle Bin and stay there for 30 days. You can restore it anytime.",
      confirmLabel: "Delete",
      danger: true,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api.delete(`/legal-files/${id}`);
      if (open?.id === id) setOpen(null);
      setFiles(prev => prev.filter(f => f.id !== id));
      load();
      aaToast("File moved to Recycle Bin", "success");
    } catch (err) { aaToast(err?.response?.data?.detail || "Delete failed", "error"); }
    finally { setBusy(false); }
  };
  // Save the currently-open file's content into the Vault. Encryption happens on the
  // server side using the user's Fernet envelope (the client-side AES wrap is layered
  // on top inside the Vault modal itself when the user unlocks).
  const saveToVault = async (f) => {
    if (!f) return;
    setBusy(true);
    try {
      const body = (f.content || f.analysis || f.transcript || JSON.stringify(f)).slice(0, 50000);
      await api.post(`/legal-files/${f.id}/save-to-vault`, {
        file_id: f.id,
        encrypted_content: btoa(unescape(encodeURIComponent(body))),
        iv: "legal-file-shim",
        label: f.filename || f.type || "Legal file",
      });
      aaToast("Saved to Vault", "success");
    } catch (err) { aaToast(err?.response?.data?.detail || "Save to Vault failed", "error"); }
    finally { setBusy(false); }
  };
  return (
    <div className="modal-bg" data-testid="files-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20, display: "inline-flex", alignItems: "center", gap: 8 }}>
            {t(lang, "myFiles")}
            <button onClick={() => setShowExplain(true)} data-testid="files-help-btn"
              title="What's the difference between My Legal Files and Case Files?"
              style={{ background: "transparent", border: "1px solid var(--gold-deep)",
                       color: "var(--gold)", borderRadius: "50%", width: 22, height: 22,
                       fontSize: 12, fontWeight: 700, cursor: "pointer", lineHeight: 1, padding: 0 }}>
              ?
            </button>
          </h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)" }}><X size={24} /></button>
        </div>
        {!open ? (
          <div style={{ overflowY: "auto" }}>
            {files.length === 0 && <p style={{ color: "var(--text-muted)", textAlign: "center", padding: 20 }}>{t(lang, "noFilesYet")}</p>}
            {files.map(f => (
              <div key={f.id} style={{ display: "flex", gap: 6, marginBottom: 8 }}>
                <button onClick={() => setOpen(f)} className="w-full" data-testid={`file-${f.id}`}
                        style={{ flex: 1, background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 14, color: "var(--text)", textAlign: "left", cursor: "pointer" }}>
                  <div style={{ color: "var(--gold)", fontWeight: 600 }}>{f.filename || f.type}</div>
                  <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{new Date(f.created_at).toLocaleString(document.documentElement.lang || "en-GB")}</div>
                </button>
                <button data-testid={`file-delete-${f.id}`} title="Delete file" disabled={busy}
                        onClick={(e) => removeFile(f.id, e)}
                        style={{ background: "transparent", border: "1px solid #7f1d1d", color: "#fca5a5", borderRadius: 10, padding: "0 12px", cursor: "pointer" }}>
                  <Trash2 size={16} />
                </button>
              </div>
            ))}
          </div>
        ) : (
          <div style={{ overflowY: "auto" }}>
            <button className="btn-ghost" onClick={() => setOpen(null)} style={{ marginBottom: 12, padding: "8px 14px" }}><ArrowLeft size={16} /> Back</button>
            <h3 style={{ color: "var(--gold)" }}>{open.filename}</h3>
            {open.transcript && <><div style={{ color: "var(--gold)", marginTop: 10 }}>Transcript</div><div style={{ background: "#0a0a0a", padding: 10, borderRadius: 8, color: "var(--text-dim)", fontSize: 13 }}>{open.transcript}</div></>}
            {(open.analysis || open.content) && <><div style={{ color: "var(--gold)", marginTop: 10 }}>Content</div><div style={{ background: "#0a0a0a", padding: 10, borderRadius: 8, whiteSpace: "pre-wrap", color: "var(--text-dim)", fontSize: 13 }}>{open.analysis || open.content}</div></>}
            <div style={{ display: "flex", gap: 8, marginTop: 14, flexWrap: "wrap" }}>
              <button className="btn-gold" data-testid="file-pdf-btn" onClick={() => pdfForFile(open.id, open.filename || "ai_advocate")} style={{ flex: 1, minWidth: 120 }}>
                <Download size={16} style={{ display: "inline", marginRight: 6 }} />Download PDF
              </button>
              <button className="btn-ghost" data-testid="file-vault-btn" disabled={busy} onClick={() => saveToVault(open)}
                      style={{ flex: 1, minWidth: 120 }}>
                <ShieldCheck size={14} style={{ display: "inline", marginRight: 6 }} />Save to Vault
              </button>
              <button data-testid="file-delete-detail-btn" disabled={busy} onClick={(e) => removeFile(open.id, e)}
                      style={{ background: "transparent", border: "1px solid #7f1d1d", color: "#fca5a5", borderRadius: 10, padding: "10px 14px", cursor: "pointer", fontSize: 13, fontWeight: 600 }}>
                <Trash2 size={14} style={{ display: "inline", marginRight: 6 }} />Delete
              </button>
            </div>
          </div>
        )}
      </div>
      {showExplain && <FilesVsCasesExplainer focus="files" onClose={() => setShowExplain(false)} />}
    </div>
  );
}

// ---------- Case Files (group chats / photos / videos / letters per case) ----------

// 🎯 TimelineRibbon — horizontal scrubable visual timeline (month-by-month buckets).
// Renders compact pills the user can click to jump down to that event group.
function TimelineRibbon({ events }) {
  // Bucket events by year-month
  const buckets = {};
  for (const ev of events) {
    if (!ev.at) continue;
    const ym = (ev.at || "").slice(0, 7); // YYYY-MM
    if (!ym) continue;
    if (!buckets[ym]) buckets[ym] = [];
    buckets[ym].push(ev);
  }
  const sortedKeys = Object.keys(buckets).sort();
  if (sortedKeys.length === 0) return null;
  const fmtMonth = (ym) => {
    const [y, m] = ym.split("-");
    const dt = new Date(parseInt(y), parseInt(m) - 1, 1);
    return dt.toLocaleString("default", { month: "short", year: "2-digit" });
  };
  return (
    <div data-testid="timeline-ribbon" style={{
      marginBottom: 14, padding: "10px 12px",
      background: "linear-gradient(135deg, rgba(247,201,72,0.06), rgba(247,201,72,0.02))",
      border: "1px solid var(--gold-deep)", borderRadius: 12,
    }}>
      <div style={{ fontSize: 10.5, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 8 }}>
        Chronology — {sortedKeys.length} {sortedKeys.length === 1 ? "month" : "months"}
      </div>
      <div style={{ display: "flex", gap: 6, overflowX: "auto", paddingBottom: 4 }}>
        {sortedKeys.map((ym, i) => (
          <div key={ym} data-testid={`ribbon-month-${ym}`} style={{
            flex: "0 0 auto", padding: "6px 10px",
            background: "var(--bg-card)", border: "1px solid var(--gold-deep)",
            borderRadius: 8, minWidth: 64, textAlign: "center", position: "relative",
          }}>
            <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700 }}>{fmtMonth(ym)}</div>
            <div style={{ color: "var(--text-dim)", fontSize: 10 }}>{buckets[ym].length} {buckets[ym].length === 1 ? "event" : "events"}</div>
            {/* Connector dot/line to next month */}
            {i < sortedKeys.length - 1 && (
              <div style={{ position: "absolute", right: -6, top: "50%", width: 6, height: 1, background: "var(--gold-deep)" }} />
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// 🤖 CaseTimelineSummary — generates a Lex prose narrative from the raw events.
// Cached on the backend so subsequent renders re-use the prior summary instantly.
function CaseTimelineSummary({ caseId, eventCount }) {
  const [busy, setBusy] = useState(false);
  const [summary, setSummary] = useState(null);
  const [err, setErr] = useState("");
  const [show, setShow] = useState(false);

  const run = async () => {
    if (!caseId) return;
    setBusy(true); setErr("");
    try {
      const { data } = await api.post(`/cases/${caseId}/timeline/summarise`);
      setSummary(data); setShow(true);
    } catch (e) {
      setErr(e?.response?.data?.detail || "Couldn't generate the summary");
    } finally { setBusy(false); }
  };

  if (eventCount < 2) return null;
  return (
    <div data-testid="timeline-summary" style={{ marginBottom: 14 }}>
      {!show && !summary && (
        <button data-testid="timeline-summary-btn" onClick={run} disabled={busy} className="btn-gold w-full" style={{ display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 8, padding: "10px 14px" }}>
          {busy ? <span className="spinner" /> : "🤖 Generate Lex solicitor handover"}
        </button>
      )}
      {err && <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", color: "#fca5a5", padding: 10, borderRadius: 8, fontSize: 12, marginTop: 8 }}>{err}</div>}
      {summary && show && (
        <div data-testid="timeline-summary-result" style={{ padding: 14, background: "linear-gradient(135deg, rgba(247,201,72,0.08), rgba(247,201,72,0.02))", border: "1px solid var(--gold)", borderRadius: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 8 }}>
            <div style={{ color: "var(--gold)", fontSize: 14, fontWeight: 700, lineHeight: 1.4 }}>
              {summary.headline}
            </div>
            <button onClick={() => setShow(false)} style={{ background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", fontSize: 18 }} data-testid="timeline-summary-collapse">▾</button>
          </div>
          {summary.narrative && (
            <div style={{ color: "var(--text)", fontSize: 12.5, lineHeight: 1.6, marginBottom: 10, whiteSpace: "pre-wrap" }}>
              {summary.narrative}
            </div>
          )}
          {(summary.key_dates || []).length > 0 && (
            <div style={{ marginBottom: 10 }}>
              <div style={{ color: "var(--gold)", fontSize: 10.5, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 4 }}>Key dates</div>
              {summary.key_dates.map((kd, i) => (
                <div key={i} style={{ fontSize: 11.5, color: "var(--text-dim)", marginBottom: 2 }}>
                  <strong style={{ color: "var(--gold)" }}>{kd.date}</strong> · {kd.what}
                </div>
              ))}
            </div>
          )}
          {(summary.open_questions || []).length > 0 && (
            <div style={{ marginBottom: 10 }}>
              <div style={{ color: "var(--gold)", fontSize: 10.5, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 4 }}>Open questions</div>
              <ul style={{ paddingLeft: 18, margin: 0, fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.55 }}>
                {summary.open_questions.map((q, i) => <li key={i}>{q}</li>)}
              </ul>
            </div>
          )}
          {(summary.next_legal_steps || []).length > 0 && (
            <div>
              <div style={{ color: "var(--gold)", fontSize: 10.5, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 4 }}>Next legal steps</div>
              <ul style={{ paddingLeft: 18, margin: 0, fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.55 }}>
                {summary.next_legal_steps.map((s, i) => <li key={i}>{s}</li>)}
              </ul>
            </div>
          )}
          <button onClick={run} disabled={busy} className="btn-ghost" style={{ marginTop: 10, fontSize: 11, padding: "6px 10px", border: "1px solid var(--gold-deep)", color: "var(--gold)" }} data-testid="timeline-summary-regenerate">
            {busy ? <span className="spinner" /> : "↻ Regenerate"}
          </button>
        </div>
      )}
    </div>
  );
}

// 👥 CaseWitnessTab — invite witnesses + see received statements.
function CaseWitnessTab({ caseId, lang }) {
  const [data, setData] = useState({ statements: [], pending_invites: [] });
  const [loading, setLoading] = useState(true);
  const [showInvite, setShowInvite] = useState(false);
  const [form, setForm] = useState({ witness_name: "", witness_email: "", context_for_witness: "", questions_text: "" });
  const [inviteResult, setInviteResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [expandedId, setExpandedId] = useState(null);
  const [copied, setCopied] = useState(false);

  const load = async () => {
    if (!caseId) return;
    setLoading(true);
    try {
      const { data: d } = await api.get(`/cases/${caseId}/witness-statements`);
      setData(d);
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed to load", "error"); }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, [caseId]);

  const sendInvite = async () => {
    if (form.witness_name.length < 2 || form.context_for_witness.length < 20) {
      aaToast("Please provide a witness name and context (≥20 chars)", "error"); return;
    }
    setBusy(true); setInviteResult(null);
    try {
      const questions = form.questions_text.split(/\n+/).map(s => s.trim()).filter(Boolean).slice(0, 6);
      const { data: r } = await api.post(`/cases/${caseId}/witness/invite`, {
        witness_name: form.witness_name,
        witness_email: form.witness_email || null,
        context_for_witness: form.context_for_witness,
        questions,
      });
      setInviteResult(r);
      await load();
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed to send invite", "error"); }
    finally { setBusy(false); }
  };

  const downloadStatement = async (wsId, witnessName) => {
    try {
      const r = await fetch(`${API}/cases/${caseId}/witness-statements/${wsId}/pdf`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("aa_token")}` },
      });
      if (!r.ok) throw new Error("PDF failed");
      const blob = await r.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `witness-${witnessName.replace(/\s+/g, "_")}.pdf`;
      document.body.appendChild(a); a.click(); a.remove();
      URL.revokeObjectURL(url);
    } catch (e) { aaToast("Download failed", "error"); }
  };

  const copyLink = (link) => {
    navigator.clipboard.writeText(link);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div data-testid="case-witness-tab">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <div>
          <div style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700 }}>Witness Statements</div>
          <div style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 2 }}>Invite witnesses to write CPR 32-compliant statements — they get a magic link, no signup needed.</div>
        </div>
        <button onClick={() => { setShowInvite(true); setInviteResult(null); setForm({ witness_name: "", witness_email: "", context_for_witness: "", questions_text: "" }); }}
                className="btn-gold" data-testid="witness-invite-open-btn" style={{ fontSize: 12, padding: "8px 14px", whiteSpace: "nowrap" }}>
          + Invite witness
        </button>
      </div>

      {loading && <div style={{ textAlign: "center", padding: 18 }}><span className="spinner" /></div>}

      {/* Invite modal */}
      {showInvite && (
        <div className="modal-bg" data-testid="witness-invite-modal" style={{ zIndex: 200 }} onClick={(e) => { if (e.target === e.currentTarget) setShowInvite(false); }}>
          <div className="modal-card" style={{ padding: 20, maxWidth: 520 }}>
            <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
              <h3 className="brand-font gold" style={{ fontSize: 18, margin: 0 }}>Invite a witness</h3>
              <button onClick={() => setShowInvite(false)} data-testid="witness-invite-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
            </div>
            {!inviteResult ? (
              <>
                <input className="input" placeholder="Witness full name *" value={form.witness_name} onChange={(e) => setForm({ ...form, witness_name: e.target.value })} data-testid="witness-name-input" style={{ marginBottom: 10 }} />
                <input className="input" placeholder="Witness email (optional — we'll send them the link)" type="email" value={form.witness_email} onChange={(e) => setForm({ ...form, witness_email: e.target.value })} data-testid="witness-email-input" style={{ marginBottom: 10 }} />
                <textarea className="input" placeholder="What did they witness? Give context so they know what to write about… *" rows={4}
                  value={form.context_for_witness} onChange={(e) => setForm({ ...form, context_for_witness: e.target.value })}
                  data-testid="witness-context-input" style={{ marginBottom: 10 }} />
                <textarea className="input" placeholder="Optional: guiding questions, one per line (e.g. 'What time was it?', 'Who else was there?')" rows={3}
                  value={form.questions_text} onChange={(e) => setForm({ ...form, questions_text: e.target.value })}
                  data-testid="witness-questions-input" style={{ marginBottom: 12 }} />
                <button className="btn-gold w-full" disabled={busy || form.witness_name.length < 2 || form.context_for_witness.length < 20}
                  onClick={sendInvite} data-testid="witness-send-invite-btn">
                  {busy ? <span className="spinner" /> : "Generate secure link"}
                </button>
              </>
            ) : (
              <div data-testid="witness-invite-result">
                <div style={{ padding: 12, background: "rgba(34,197,94,0.10)", border: "1px solid #22c55e", borderRadius: 10, marginBottom: 12, color: "#86efac", fontSize: 13 }}>
                  ✓ Invite created. {inviteResult.email_sent ? "Email sent to your witness." : "Share this link with them:"}
                </div>
                <div style={{ background: "var(--bg-2)", border: "1px solid var(--gold-deep)", borderRadius: 8, padding: 10, marginBottom: 10, wordBreak: "break-all", fontSize: 11.5, color: "var(--text-dim)", fontFamily: "monospace" }} data-testid="witness-magic-link">
                  {inviteResult.magic_link}
                </div>
                <button onClick={() => copyLink(inviteResult.magic_link)} className="btn-gold w-full" data-testid="witness-copy-link-btn" style={{ marginBottom: 8 }}>
                  {copied ? "✓ Copied" : "Copy link"}
                </button>
                <button onClick={() => setShowInvite(false)} className="btn-ghost w-full" data-testid="witness-invite-done-btn">Done</button>
                <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 10, lineHeight: 1.5 }}>
                  Link expires in 30 days. When the witness submits, you'll get an email and see their statement here.
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Statements received */}
      {!loading && data.statements.length > 0 && (
        <div style={{ marginBottom: 16 }}>
          <div style={{ fontSize: 10.5, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 8 }}>
            Received ({data.statements.length})
          </div>
          {data.statements.map(ws => (
            <div key={ws.id} data-testid={`witness-statement-${ws.id}`} style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 12, marginBottom: 8 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                <div>
                  <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 13 }}>{ws.witness_name}</div>
                  {ws.witness_occupation && <div style={{ color: "var(--text-muted)", fontSize: 11 }}>{ws.witness_occupation}</div>}
                </div>
                <div style={{ display: "flex", gap: 6 }}>
                  <button onClick={() => setExpandedId(expandedId === ws.id ? null : ws.id)} className="btn-ghost" data-testid={`witness-expand-${ws.id}`} style={{ fontSize: 11, padding: "5px 8px", border: "1px solid var(--gold-deep)", color: "var(--gold)" }}>
                    {expandedId === ws.id ? "Collapse" : "View"}
                  </button>
                  <button onClick={() => downloadStatement(ws.id, ws.witness_name)} className="btn-gold" data-testid={`witness-pdf-${ws.id}`} style={{ fontSize: 11, padding: "5px 8px" }}>
                    PDF
                  </button>
                </div>
              </div>
              {expandedId === ws.id && (
                <div style={{ background: "var(--bg-2)", borderRadius: 6, padding: 10, marginTop: 6, fontSize: 12.5, color: "var(--text)", lineHeight: 1.55, whiteSpace: "pre-wrap", maxHeight: 280, overflowY: "auto" }}>
                  {ws.statement}
                </div>
              )}
              <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 6 }}>
                Submitted {ws.submitted_at?.slice(0, 16).replace("T", " ")} · Statement of Truth signed ✓
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Pending invites */}
      {!loading && data.pending_invites.length > 0 && (
        <div>
          <div style={{ fontSize: 10.5, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 8 }}>
            Pending ({data.pending_invites.length})
          </div>
          {data.pending_invites.map(inv => {
            const base = (process.env.REACT_APP_BACKEND_URL || window.location.origin).replace(/\/$/, "");
            const link = `${base}/witness/${inv.token}`;
            return (
              <div key={inv.id} data-testid={`witness-pending-${inv.id}`} style={{ background: "var(--bg-card)", border: "1px dashed var(--line)", borderRadius: 10, padding: 10, marginBottom: 6, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ color: "var(--text)", fontSize: 13, fontWeight: 600 }}>{inv.witness_name}</div>
                  <div style={{ color: "var(--text-muted)", fontSize: 11 }}>
                    {inv.witness_email || "no email — share link manually"} · invited {inv.created_at?.slice(0, 10)}
                  </div>
                </div>
                <button onClick={() => copyLink(link)} className="btn-ghost" style={{ fontSize: 11, padding: "5px 8px", border: "1px solid var(--gold-deep)", color: "var(--gold)" }} data-testid={`witness-pending-copy-${inv.id}`}>
                  Copy link
                </button>
              </div>
            );
          })}
        </div>
      )}

      {!loading && data.statements.length === 0 && data.pending_invites.length === 0 && (
        <p style={{ color: "var(--text-muted)", textAlign: "center", padding: 24, fontSize: 13 }}>
          No witnesses yet. Tap "Invite witness" above to send a secure link.
        </p>
      )}

      {/* 📎 Evidence-collection invites — same magic-link pattern, but for ANYONE to upload documents */}
      <EvidenceCollectionPanel caseId={caseId} />
    </div>
  );
}

// 📎 EvidenceCollectionPanel — magic-link invites for ANYONE to upload documents.
// Lives inside the case "People & files" tab below the witness section.
function EvidenceCollectionPanel({ caseId }) {
  const [data, setData] = useState({ invites: [], files: [] });
  const [loading, setLoading] = useState(true);
  const [showInvite, setShowInvite] = useState(false);
  const [form, setForm] = useState({ label: "", instructions: "", uploader_email: "", uploader_name: "" });
  const [inviteResult, setInviteResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState(false);

  const load = async () => {
    if (!caseId) return;
    setLoading(true);
    try { const { data: d } = await api.get(`/cases/${caseId}/evidence/invites`); setData(d); }
    catch (e) { /* ignore */ }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, [caseId]);

  const sendInvite = async () => {
    if (form.label.length < 2 || form.instructions.length < 10) {
      aaToast("Please give the request a label and clear instructions (≥10 chars)", "error"); return;
    }
    setBusy(true); setInviteResult(null);
    try {
      const { data: r } = await api.post(`/cases/${caseId}/evidence/invite`, {
        label: form.label,
        instructions: form.instructions,
        uploader_email: form.uploader_email || null,
        uploader_name: form.uploader_name || "",
      });
      setInviteResult(r);
      await load();
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
    finally { setBusy(false); }
  };

  const closeInvite = async (inviteId) => {
    try {
      await api.post(`/cases/${caseId}/evidence/invites/${inviteId}/close`);
      await load();
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
  };

  const downloadFile = async (fileId, filename) => {
    try {
      const r = await fetch(`${API}/cases/${caseId}/evidence/files/${fileId}/download`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("aa_token")}` },
      });
      if (!r.ok) throw new Error("Download failed");
      const blob = await r.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = filename || `evidence-${fileId.slice(0,8)}`;
      document.body.appendChild(a); a.click(); a.remove();
      URL.revokeObjectURL(url);
    } catch (e) { aaToast("Download failed", "error"); }
  };

  const copyLink = (link) => {
    navigator.clipboard.writeText(link);
    setCopied(true); setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div data-testid="evidence-collection-panel" style={{ marginTop: 20, paddingTop: 18, borderTop: "1px dashed var(--line)" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <div>
          <div style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700 }}>📎 Evidence Collection</div>
          <div style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 2 }}>Get anyone (HR, ex-employer, friend) to upload documents directly into this case. No signup for them.</div>
        </div>
        <button onClick={() => { setShowInvite(true); setInviteResult(null); setForm({ label: "", instructions: "", uploader_email: "", uploader_name: "" }); }}
                className="btn-gold" data-testid="evidence-invite-open-btn" style={{ fontSize: 12, padding: "8px 14px", whiteSpace: "nowrap" }}>
          + Request files
        </button>
      </div>

      {showInvite && (
        <div className="modal-bg" data-testid="evidence-invite-modal" style={{ zIndex: 200 }} onClick={(e) => { if (e.target === e.currentTarget) setShowInvite(false); }}>
          <div className="modal-card" style={{ padding: 20, maxWidth: 520 }}>
            <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
              <h3 className="brand-font gold" style={{ fontSize: 18, margin: 0 }}>Request documents</h3>
              <button onClick={() => setShowInvite(false)} data-testid="evidence-invite-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
            </div>
            {!inviteResult ? (
              <>
                <input className="input" placeholder="What are you asking for? e.g. 'Manager's emails' *" value={form.label}
                  onChange={(e) => setForm({ ...form, label: e.target.value })} data-testid="evidence-invite-label" style={{ marginBottom: 10 }} />
                <textarea className="input" placeholder="Detailed instructions — what files do they need to upload? Any specifics? *" rows={4}
                  value={form.instructions} onChange={(e) => setForm({ ...form, instructions: e.target.value })}
                  data-testid="evidence-invite-instructions" style={{ marginBottom: 10 }} />
                <input className="input" placeholder="Uploader's name (optional)" value={form.uploader_name}
                  onChange={(e) => setForm({ ...form, uploader_name: e.target.value })} data-testid="evidence-invite-uploader-name" style={{ marginBottom: 10 }} />
                <input className="input" type="email" placeholder="Their email (optional — we'll send the link)" value={form.uploader_email}
                  onChange={(e) => setForm({ ...form, uploader_email: e.target.value })} data-testid="evidence-invite-uploader-email" style={{ marginBottom: 12 }} />
                <button className="btn-gold w-full" disabled={busy || form.label.length < 2 || form.instructions.length < 10}
                        onClick={sendInvite} data-testid="evidence-invite-send-btn">
                  {busy ? <span className="spinner" /> : "Generate secure link"}
                </button>
              </>
            ) : (
              <div data-testid="evidence-invite-result">
                <div style={{ padding: 12, background: "rgba(34,197,94,0.10)", border: "1px solid #22c55e", borderRadius: 10, marginBottom: 12, color: "#86efac", fontSize: 13 }}>
                  ✓ Link created. {inviteResult.email_sent ? "Email sent to your uploader." : "Share this link with them:"}
                </div>
                <div style={{ background: "var(--bg-2)", border: "1px solid var(--gold-deep)", borderRadius: 8, padding: 10, marginBottom: 10, wordBreak: "break-all", fontSize: 11.5, color: "var(--text-dim)", fontFamily: "monospace" }} data-testid="evidence-magic-link">
                  {inviteResult.magic_link}
                </div>
                <button onClick={() => copyLink(inviteResult.magic_link)} className="btn-gold w-full" data-testid="evidence-copy-link-btn" style={{ marginBottom: 8 }}>
                  {copied ? "✓ Copied" : "Copy link"}
                </button>
                <button onClick={() => setShowInvite(false)} className="btn-ghost w-full" data-testid="evidence-invite-done-btn">Done</button>
                <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 10, lineHeight: 1.5 }}>
                  Up to 8 files, 12 MB each. Link expires in 30 days. You'll get an email each time a file is uploaded.
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {loading && <div style={{ textAlign: "center", padding: 14 }}><span className="spinner" /></div>}

      {!loading && data.files.length > 0 && (
        <div style={{ marginBottom: 14 }}>
          <div style={{ fontSize: 10.5, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 8 }}>
            Received ({data.files.length})
          </div>
          {data.files.map(f => (
            <div key={f.id} data-testid={`evidence-file-${f.id}`} style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 10, marginBottom: 6, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ color: "var(--gold)", fontWeight: 600, fontSize: 13 }}>{f.filename}</div>
                <div style={{ color: "var(--text-muted)", fontSize: 11 }}>
                  From <strong>{f.uploader_name}</strong> · {((f.size_bytes||0)/1024).toFixed(1)} KB · {f.content_type}
                </div>
                {f.description && <div style={{ color: "var(--text-dim)", fontSize: 11.5, marginTop: 3, fontStyle: "italic" }}>"{f.description}"</div>}
                <div style={{ color: "var(--text-muted)", fontSize: 10, marginTop: 3 }}>
                  Uploaded {f.uploaded_at?.slice(0, 16).replace("T", " ")} · SHA-256 {(f.sha256 || "").slice(0, 12)}…
                </div>
              </div>
              <button onClick={() => downloadFile(f.id, f.filename)} className="btn-gold" data-testid={`evidence-download-${f.id}`} style={{ fontSize: 11, padding: "6px 10px", whiteSpace: "nowrap" }}>
                Download
              </button>
            </div>
          ))}
        </div>
      )}

      {!loading && data.invites.filter(i => i.status === "open").length > 0 && (
        <div>
          <div style={{ fontSize: 10.5, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 8 }}>
            Active requests ({data.invites.filter(i => i.status === "open").length})
          </div>
          {data.invites.filter(i => i.status === "open").map(inv => {
            const base = (process.env.REACT_APP_BACKEND_URL || window.location.origin).replace(/\/$/, "");
            const link = `${base}/evidence/${inv.token}`;
            return (
              <div key={inv.id} data-testid={`evidence-invite-${inv.id}`} style={{ background: "var(--bg-card)", border: "1px dashed var(--line)", borderRadius: 10, padding: 10, marginBottom: 6 }}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ color: "var(--text)", fontSize: 13, fontWeight: 600 }}>{inv.label}</div>
                    <div style={{ color: "var(--text-muted)", fontSize: 11 }}>
                      {inv.uploader_email || "no email — share link manually"} · {inv.upload_count}/{inv.max_uploads} uploaded
                    </div>
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                    <button onClick={() => copyLink(link)} className="btn-ghost" style={{ fontSize: 10.5, padding: "4px 8px", border: "1px solid var(--gold-deep)", color: "var(--gold)" }} data-testid={`evidence-invite-copy-${inv.id}`}>Copy</button>
                    <button onClick={() => closeInvite(inv.id)} className="btn-ghost" style={{ fontSize: 10.5, padding: "4px 8px", border: "1px solid #7f1d1d", color: "#fca5a5" }} data-testid={`evidence-invite-close-${inv.id}`}>Close</button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

// ---------- Public Witness Page (no auth — accessed via magic link) ----------
function WitnessPublicPage() {
  const token = window.location.pathname.split("/witness/")[1]?.replace(/\/$/, "") || "";
  const [state, setState] = useState("loading"); // loading | ready | already_submitted | expired | not_found | submitted
  const [invite, setInvite] = useState(null);
  const [form, setForm] = useState({
    statement: "", witness_full_name: "", witness_address: "",
    witness_occupation: "", witness_phone: "", witness_email: "",
    statement_of_truth: false,
  });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  // Auto-draft helpers
  const [bullets, setBullets] = useState("");
  const [drafting, setDrafting] = useState(false);
  const [showDraftHelper, setShowDraftHelper] = useState(false);

  useEffect(() => {
    if (!token) { setState("not_found"); return; }
    (async () => {
      try {
        const { data } = await api.get(`/witness/${token}`);
        if (data.status === "ready") {
          setInvite(data); setState("ready");
          setForm(f => ({ ...f, witness_full_name: data.witness_name || "" }));
        } else if (data.status === "already_submitted") setState("already_submitted");
        else if (data.status === "expired") setState("expired");
        else setState("not_found");
      } catch (e) {
        setState("not_found");
      }
    })();
  }, [token]);

  const submit = async () => {
    setBusy(true); setErr("");
    try {
      await api.post(`/witness/${token}/submit`, form);
      setState("submitted");
    } catch (e) {
      setErr(e?.response?.data?.detail || "Failed to submit");
    } finally { setBusy(false); }
  };

  const generateDraft = async () => {
    setDrafting(true); setErr("");
    try {
      const { data } = await api.post(`/witness/${token}/auto-draft`, {
        bullet_points: bullets,
        witness_full_name: form.witness_full_name,
        witness_occupation: form.witness_occupation,
        language: "en-GB",
      });
      if (data?.draft) {
        // If the user has already written something, append; else replace.
        setForm(f => ({
          ...f,
          statement: f.statement?.trim()
            ? f.statement.trim() + "\n\n" + data.draft
            : data.draft,
        }));
        setShowDraftHelper(false);
      }
    } catch (e) {
      setErr(e?.response?.data?.detail || "Couldn't generate draft");
    } finally { setDrafting(false); }
  };

  const Box = ({ children }) => (
    <div style={{ minHeight: "100vh", background: "var(--bg, #0a0a0a)", color: "var(--text)", padding: "40px 16px", display: "flex", alignItems: "flex-start", justifyContent: "center" }} data-testid="witness-public-page">
      <div style={{ maxWidth: 640, width: "100%", background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14, padding: 28 }}>
        {children}
      </div>
    </div>
  );

  if (state === "loading") return <Box><div style={{ textAlign: "center" }}><span className="spinner" /></div></Box>;
  if (state === "not_found") return <Box>
    <h2 className="brand-font gold" style={{ fontSize: 22, margin: "0 0 8px" }}>Link not recognised</h2>
    <p style={{ color: "var(--text-dim)" }}>This witness invite link doesn't exist or has been revoked.</p>
  </Box>;
  if (state === "expired") return <Box>
    <h2 className="brand-font gold" style={{ fontSize: 22, margin: "0 0 8px" }}>This invite has expired</h2>
    <p style={{ color: "var(--text-dim)" }}>Please ask the case owner to send you a new link.</p>
  </Box>;
  if (state === "already_submitted") return <Box>
    <h2 className="brand-font gold" style={{ fontSize: 22, margin: "0 0 8px" }}>Already submitted ✓</h2>
    <p style={{ color: "var(--text-dim)" }}>Thank you. Your statement has already been recorded.</p>
  </Box>;
  if (state === "submitted") return <Box data-testid="witness-submitted">
    <h2 className="brand-font gold" style={{ fontSize: 24, margin: "0 0 8px" }}>Statement received — thank you 🙏</h2>
    <p style={{ color: "var(--text-dim)", lineHeight: 1.6 }}>
      Your witness statement has been securely delivered to {invite?.requester_name || "the case owner"}. They'll receive an email confirmation now.
    </p>
    <p style={{ color: "var(--text-muted)", fontSize: 12.5, marginTop: 14 }}>
      You can safely close this tab.
    </p>
  </Box>;

  // state = ready
  return (
    <Box>
      <div>
        <div style={{ marginBottom: 14 }}>
          <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 4 }}>AI Advocate · Witness Statement</div>
          <h2 className="brand-font gold" style={{ fontSize: 24, margin: 0 }}>You've been asked to give a witness statement</h2>
          <p style={{ color: "var(--text-dim)", fontSize: 13, marginTop: 6, lineHeight: 1.55 }}>
            Hi {invite.witness_name?.split(" ")[0]} — <strong>{invite.requester_name}</strong> has asked you to write a witness statement for a legal matter they're dealing with. Your statement is private and will only be used in their case.
          </p>
        </div>

        {invite.context_for_witness && (
          <div style={{ background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 12, marginBottom: 14, fontSize: 13, color: "var(--text)", lineHeight: 1.55 }}>
            <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", marginBottom: 4 }}>What they wrote:</div>
            "{invite.context_for_witness}"
          </div>
        )}

        {(invite.questions || []).length > 0 && (
          <div style={{ marginBottom: 14 }}>
            <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", marginBottom: 6 }}>Guiding questions</div>
            <ul style={{ paddingLeft: 20, color: "var(--text-dim)", fontSize: 12.5, lineHeight: 1.7, margin: 0 }}>
              {invite.questions.map((q, i) => <li key={i}>{q}</li>)}
            </ul>
          </div>
        )}

        <input className="input" placeholder="Your full legal name *" value={form.witness_full_name} onChange={(e) => setForm({ ...form, witness_full_name: e.target.value })} data-testid="witness-form-name" style={{ marginBottom: 8 }} />
        <input className="input" placeholder="Your occupation (optional)" value={form.witness_occupation} onChange={(e) => setForm({ ...form, witness_occupation: e.target.value })} data-testid="witness-form-occ" style={{ marginBottom: 8 }} />
        <input className="input" placeholder="Your address (optional)" value={form.witness_address} onChange={(e) => setForm({ ...form, witness_address: e.target.value })} data-testid="witness-form-addr" style={{ marginBottom: 8 }} />
        <input className="input" placeholder="Your phone (optional)" value={form.witness_phone} onChange={(e) => setForm({ ...form, witness_phone: e.target.value })} data-testid="witness-form-phone" style={{ marginBottom: 8 }} />
        <input className="input" type="email" placeholder="Your email (optional)" value={form.witness_email} onChange={(e) => setForm({ ...form, witness_email: e.target.value })} data-testid="witness-form-email" style={{ marginBottom: 12 }} />

        {/* ✨ Auto-draft helper — Lex drafts a first version from bullets + invite context */}
        <div style={{ marginBottom: 10, padding: 10, background: "rgba(247,201,72,0.05)", border: "1px solid var(--gold-deep)", borderRadius: 10 }}>
          {!showDraftHelper ? (
            <button onClick={() => setShowDraftHelper(true)} data-testid="witness-draft-open-btn"
              className="btn-ghost w-full" style={{ display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 8, padding: "10px 14px", border: "1px solid var(--gold-deep)", color: "var(--gold)", fontSize: 13, fontWeight: 600 }}>
              ✨ Help me write this — Lex can draft a first version
            </button>
          ) : (
            <>
              <div style={{ fontSize: 11.5, color: "var(--text-dim)", marginBottom: 8, lineHeight: 1.5 }}>
                Jot down your rough notes (dates, names, what you saw — bullets are fine). Lex will turn them into a numbered CPR Part 32 witness statement that you can review and edit before submitting.
              </div>
              <textarea className="input" rows={5} value={bullets}
                onChange={(e) => setBullets(e.target.value)}
                placeholder={"e.g.\n- 12 March 2026, around 2pm, office canteen\n- Heard manager Sarah tell Jane she'd be replaced by 'a younger employee'\n- Two other colleagues there: Mark and Priya\n- Jane looked shocked, left the room"}
                data-testid="witness-draft-bullets" style={{ marginBottom: 8, fontSize: 12.5 }} />
              <div style={{ display: "flex", gap: 6 }}>
                <button onClick={generateDraft} disabled={drafting} className="btn-gold" data-testid="witness-draft-generate-btn"
                  style={{ flex: 1, fontSize: 12.5, padding: "8px 12px" }}>
                  {drafting ? <span className="spinner" /> : "✨ Generate draft"}
                </button>
                <button onClick={() => setShowDraftHelper(false)} className="btn-ghost" data-testid="witness-draft-cancel-btn"
                  style={{ fontSize: 12, padding: "8px 12px", border: "1px solid var(--line)" }}>
                  Cancel
                </button>
              </div>
              <p style={{ fontSize: 10.5, color: "var(--text-muted)", marginTop: 8, lineHeight: 1.5 }}>
                Privacy: only your notes + the context the case owner gave you are sent to Lex. The case owner's private chats and other documents are never shared with you or with Lex's draft.
              </p>
            </>
          )}
        </div>

        <textarea className="input" rows={12} placeholder="Write your statement in your own words. Use plain English. Describe what you saw, heard, and did, in chronological order. Mention dates and times where you can. Separate paragraphs with a blank line. *"
          value={form.statement} onChange={(e) => setForm({ ...form, statement: e.target.value })}
          data-testid="witness-form-statement" style={{ marginBottom: 12, resize: "vertical", fontSize: 14, lineHeight: 1.6 }} />

        <div style={{ background: "rgba(252,165,165,0.08)", border: "1px solid rgba(252,165,165,0.3)", borderRadius: 10, padding: 12, marginBottom: 14 }}>
          <label style={{ display: "flex", gap: 10, alignItems: "flex-start", cursor: "pointer", fontSize: 12.5, color: "var(--text)", lineHeight: 1.55 }} data-testid="witness-form-truth-label">
            <input type="checkbox" checked={form.statement_of_truth} onChange={(e) => setForm({ ...form, statement_of_truth: e.target.checked })} data-testid="witness-form-truth" style={{ marginTop: 3, flexShrink: 0 }} />
            <span>
              <strong>Statement of Truth (CPR Part 32):</strong> I believe that the facts stated in this witness statement are true. I understand that proceedings for contempt of court may be brought against anyone who makes, or causes to be made, a false statement in a document verified by a statement of truth without an honest belief in its truth.
            </span>
          </label>
        </div>

        {err && <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", color: "#fca5a5", padding: 10, borderRadius: 8, fontSize: 12.5, marginBottom: 10 }}>{err}</div>}

        <button className="btn-gold w-full" disabled={busy || !form.statement_of_truth || form.statement.length < 80 || !form.witness_full_name}
          onClick={submit} data-testid="witness-form-submit">
          {busy ? <span className="spinner" /> : "Submit my statement"}
        </button>
        <p style={{ color: "var(--text-muted)", fontSize: 10.5, marginTop: 10, lineHeight: 1.5, textAlign: "center" }}>
          You'll see a confirmation once it's delivered. No account needed.
        </p>
      </div>
    </Box>
  );
}

// ---------- Public Evidence Upload Page (no auth — accessed via magic link) ----------
function EvidencePublicPage() {
  const token = window.location.pathname.split("/evidence/")[1]?.replace(/\/$/, "") || "";
  const [state, setState] = useState("loading"); // loading | ready | expired | closed | limit_reached | not_found
  const [invite, setInvite] = useState(null);
  const [uploaderName, setUploaderName] = useState("");
  const [uploaderEmail, setUploaderEmail] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [uploaded, setUploaded] = useState([]); // [{filename, sha256}]
  const fileRef = useRef(null);

  useEffect(() => {
    if (!token) { setState("not_found"); return; }
    (async () => {
      try {
        const { data } = await api.get(`/evidence/${token}`);
        if (data.status === "ready") {
          setInvite(data); setState("ready");
          if (data.uploader_name_hint) setUploaderName(data.uploader_name_hint);
        } else if (data.status === "closed") setState("closed");
        else if (data.status === "expired") setState("expired");
        else if (data.status === "limit_reached") setState("limit_reached");
        else setState("not_found");
      } catch (e) { setState("not_found"); }
    })();
  }, [token]);

  const upload = async () => {
    if (!file) return;
    if (uploaderName.trim().length < 2) { setErr("Please enter your name."); return; }
    setBusy(true); setErr("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("uploader_name", uploaderName);
      if (uploaderEmail) fd.append("uploader_email", uploaderEmail);
      if (description) fd.append("description", description);
      const { data } = await api.post(`/evidence/${token}/upload`, fd);
      setUploaded(u => [...u, { filename: file.name, size: file.size }]);
      setFile(null); setDescription("");
      if (fileRef.current) fileRef.current.value = "";
      // Refresh invite state (upload counter / limit)
      try {
        const { data: nu } = await api.get(`/evidence/${token}`);
        if (nu.status === "limit_reached") setState("limit_reached");
        else if (nu.status === "ready") setInvite(nu);
      } catch (_) {}
    } catch (e) {
      setErr(e?.response?.data?.detail || "Upload failed");
    } finally { setBusy(false); }
  };

  const Box = ({ children }) => (
    <div style={{ minHeight: "100vh", background: "var(--bg, #0a0a0a)", color: "var(--text)", padding: "40px 16px", display: "flex", alignItems: "flex-start", justifyContent: "center" }} data-testid="evidence-public-page">
      <div style={{ maxWidth: 640, width: "100%", background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14, padding: 28 }}>{children}</div>
    </div>
  );

  if (state === "loading") return <Box><div style={{ textAlign: "center" }}><span className="spinner" /></div></Box>;
  if (state === "not_found") return <Box>
    <h2 className="brand-font gold" style={{ fontSize: 22, margin: "0 0 8px" }}>Link not recognised</h2>
    <p style={{ color: "var(--text-dim)" }}>This evidence-upload link doesn't exist or has been revoked.</p>
  </Box>;
  if (state === "expired") return <Box>
    <h2 className="brand-font gold" style={{ fontSize: 22, margin: "0 0 8px" }}>This link has expired</h2>
    <p style={{ color: "var(--text-dim)" }}>Please ask the requester to send you a new link.</p>
  </Box>;
  if (state === "closed") return <Box>
    <h2 className="brand-font gold" style={{ fontSize: 22, margin: "0 0 8px" }}>This request was closed</h2>
    <p style={{ color: "var(--text-dim)" }}>The requester has closed this evidence request. No further uploads accepted.</p>
  </Box>;
  if (state === "limit_reached") return <Box>
    <h2 className="brand-font gold" style={{ fontSize: 22, margin: "0 0 8px" }}>Upload limit reached</h2>
    <p style={{ color: "var(--text-dim)" }}>Thanks — the maximum number of files has been received. Ask the requester for a new link if you have more.</p>
  </Box>;

  return (
    <Box>
      <div style={{ marginBottom: 14 }}>
        <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.08em", marginBottom: 4 }}>AI Advocate · Evidence Request</div>
        <h2 className="brand-font gold" style={{ fontSize: 24, margin: 0 }}>📎 {invite.label}</h2>
        <p style={{ color: "var(--text-dim)", fontSize: 13, marginTop: 6, lineHeight: 1.55 }}>
          <strong>{invite.requester_name}</strong> has asked you to upload some documents. Your files are end-to-end encrypted and only the requester can access them.
        </p>
      </div>

      <div style={{ background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 12, marginBottom: 14, fontSize: 13, color: "var(--text)", lineHeight: 1.55 }}>
        <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", marginBottom: 4 }}>What's needed:</div>
        {invite.instructions}
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--text-muted)", marginBottom: 12 }}>
        <span>{invite.upload_count} of {invite.max_uploads} uploaded</span>
        <span>Max 12 MB per file</span>
      </div>

      {uploaded.length > 0 && (
        <div style={{ background: "rgba(34,197,94,0.08)", border: "1px solid #22c55e", borderRadius: 10, padding: 10, marginBottom: 12 }} data-testid="evidence-uploaded-list">
          {uploaded.map((u, i) => (
            <div key={i} style={{ fontSize: 12, color: "#86efac", marginBottom: 2 }}>✓ {u.filename} uploaded</div>
          ))}
        </div>
      )}

      <input className="input" placeholder="Your name *" value={uploaderName} onChange={(e) => setUploaderName(e.target.value)} data-testid="evidence-uploader-name" style={{ marginBottom: 8 }} />
      <input className="input" type="email" placeholder="Your email (optional)" value={uploaderEmail} onChange={(e) => setUploaderEmail(e.target.value)} data-testid="evidence-uploader-email" style={{ marginBottom: 8 }} />

      <input ref={fileRef} type="file" onChange={(e) => { setFile(e.target.files?.[0] || null); setErr(""); }} accept="image/*,application/pdf,.doc,.docx,.txt,audio/*,video/*"
        data-testid="evidence-file-input" style={{ marginBottom: 8, color: "var(--text-dim)", fontSize: 12 }} />

      {file && (
        <div style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 8, padding: 10, marginBottom: 8, fontSize: 12, color: "var(--text)" }}>
          📎 {file.name} <span style={{ color: "var(--text-muted)" }}>({(file.size/1024).toFixed(1)} KB)</span>
        </div>
      )}

      <textarea className="input" rows={3} placeholder="Quick note about this file (optional, e.g. 'screenshot from work Slack on 12 March')"
        value={description} onChange={(e) => setDescription(e.target.value)} data-testid="evidence-description" style={{ marginBottom: 10, fontSize: 12.5 }} />

      {err && <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", color: "#fca5a5", padding: 10, borderRadius: 8, fontSize: 12.5, marginBottom: 10 }}>{err}</div>}

      <button className="btn-gold w-full" disabled={busy || !file || uploaderName.length < 2}
        onClick={upload} data-testid="evidence-upload-btn">
        {busy ? <span className="spinner" /> : "Upload file"}
      </button>
      <p style={{ color: "var(--text-muted)", fontSize: 10.5, marginTop: 10, lineHeight: 1.5, textAlign: "center" }}>
        SHA-256 of each file is recorded for chain-of-custody. The requester is notified by email on every upload.
      </p>
    </Box>
  );
}

function CaseFilesModal({ lang, onClose, openCaseId, isPro, onUpgrade }) {
  const [showExplain, setShowExplain] = useState(false);
  const [cases, setCases] = useState([]);
  const [open, setOpen] = useState(null);
  const [creating, setCreating] = useState(false);
  const [newName, setNewName] = useState("");
  const [busy, setBusy] = useState(false);
  // "items" tab = current view (uploads + chats list). "timeline" tab = new merged feed.
  const [tab, setTab] = useState("items");
  const [feed, setFeed] = useState(null);
  const [feedLoading, setFeedLoading] = useState(false);
  // 📂 expandedItem: id of the case_item whose full content is shown (tap to expand)
  const [expandedItem, setExpandedItem] = useState(null);

  const load = () => api.get("/cases").then(r => setCases(r.data.cases || [])).catch(() => {});
  useEffect(() => { load(); }, []);

  // Deep-link support: timeline taps a case → opens that case directly
  useEffect(() => {
    if (!openCaseId) return;
    let cancelled = false;
    api.get(`/cases/${openCaseId}`).then(r => { if (!cancelled) setOpen(r.data); }).catch(() => {});
    return () => { cancelled = true; };
  }, [openCaseId]);

  // Escape closes detail-view first, then closes the whole modal
  useEffect(() => {
    const onKey = (e) => {
      if (e.key !== "Escape") return;
      if (open) { setOpen(null); }
      else { onClose(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const openCase = async (c) => {
    const r = await api.get(`/cases/${c.id}`);
    setOpen(r.data);
    setTab("items");        // reset tab whenever a new case is opened
    setFeed(null);
  };

  // 🕘 Load the merged chronological timeline (chats + items + deadlines) on demand
  useEffect(() => {
    if (tab !== "timeline" || !open?.id) return;
    setFeedLoading(true);
    api.get(`/cases/${open.id}/timeline`)
      .then(r => setFeed(r.data))
      .catch(() => setFeed({ events: [], total_events: 0 }))
      .finally(() => setFeedLoading(false));
  }, [tab, open?.id]);

  const createCase = async () => {
    if (!newName.trim() && !creating) return;
    setBusy(true);
    try {
      const r = await api.post("/cases", { name: newName.trim() || "Untitled case" });
      setNewName(""); setCreating(false); await load(); openCase(r.data);
    } catch (e) { aaToast(e?.response?.data?.detail || t(lang, "failed"), "error"); }
    finally { setBusy(false); }
  };

  const rename = async () => {
    const v = await aaPrompt({
      title: t(lang, "renameCase"),
      message: "Give this case a new name:",
      defaultValue: open.name || "",
      placeholder: "e.g. Section 21 eviction — 14 Park Lane",
      confirmLabel: "Save",
    });
    if (!v || !v.trim()) return;
    try {
      const r = await api.patch(`/cases/${open.id}`, { name: v.trim() });
      setOpen({ ...open, name: r.data.name });
      aaToast("Case renamed", "success");
      load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Couldn't rename the case", "error");
    }
  };

  const remove = async () => {
    const ok = await aaConfirm({
      title: "Delete this case?",
      message: "It'll move to your Recycle Bin and stay there for 30 days. You can restore it anytime.",
      confirmLabel: "Delete",
      danger: true,
    });
    if (!ok) return;
    await api.delete(`/cases/${open.id}`);
    aaToast("Case moved to Recycle Bin", "success");
    setOpen(null); load();
  };

  // Upload an arbitrary file (doc/photo/audio/video) into the open case as a new item.
  const uploadRef = useRef(null);
  const onUpload = async (e) => {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (!f) return;
    if (f.size > 50 * 1024 * 1024) { aaToast("File too large (50MB max).", "error"); return; }
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("file", f);
      fd.append("title", f.name);
      await api.post(`/cases/${open.id}/upload-file`, fd);
      const r = await api.get(`/cases/${open.id}`);
      setOpen(r.data);
    } catch (err) { aaToast(err?.response?.data?.detail || "Upload failed", "error"); }
    finally { setBusy(false); }
  };

  // Soft-delete a single item in the case (file/photo/recording/letter).
  const deleteItem = async (itemId) => {
    const ok = await aaConfirm({
      title: "Delete this item?",
      message: "It'll move to your Recycle Bin and stay there for 30 days. You can restore it anytime.",
      confirmLabel: "Delete",
      danger: true,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api.delete(`/case-items/${itemId}`);
      const r = await api.get(`/cases/${open.id}`);
      setOpen(r.data);
      aaToast("Item moved to Recycle Bin", "success");
    } catch (err) { aaToast(err?.response?.data?.detail || "Delete failed", "error"); }
    finally { setBusy(false); }
  };

  // Save a case-item to the Vault. We let the user save the human-readable preview/title
  // (the bytes themselves aren't stored on the server for evidence items — Vault stores
  // a labelled snapshot of the item's metadata + preview that the user can recover later).
  const saveItemToVault = async (it) => {
    // Reuse the legal-files save-to-vault endpoint by first writing a tiny legal_file
    // shadow with the item's content, then calling save-to-vault. Simpler: dispatch a
    // global event so the Vault modal can pick it up — keeps logic isolated.
    window.dispatchEvent(new CustomEvent("aa:save-to-vault", { detail: {
      kind: it.item_type || "case_item",
      label: it.title || it.filename || "Case item",
      preview: it.preview || it.title || "",
    }}));
    aaToast("Open the Vault to confirm encrypting and saving this item.", "error");
  };

  const exportPdf = async () => {
    try {
      const r = await api.get(`/cases/${open.id}/export-pdf`, { responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      const a = document.createElement("a"); a.href = url; a.download = `case-${open.id.slice(0,8)}.pdf`; a.click();
    } catch (e) { aaToast(e?.response?.data?.detail || t(lang, "failed"), "error"); }
  };

  // 🔗 Share link modal — replaces the old aaToast(, "error")+clipboard approach which
  // silently fails on iOS Safari/Brave (clipboard.writeText only works inside a
  // synchronous user-gesture context, and aaToast(, "error") is often blocked). New flow:
  // generate the link, store it in state, render a modal with a copy button.
  const [shareUrl, setShareUrl] = useState("");
  const shareCase = async () => {
    try {
      const { data } = await api.post(`/cases/${open.id}/share`);
      setShareUrl(data.url);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Failed to create share link", "error");
    }
  };

  // 📦 Bundle — generates a single "solicitor handoff" markdown document containing
  // every upload, every Lex analysis, every deadline. Copies to clipboard AND offers
  // a .md download so the user can email it to their solicitor in one step.
  const bundleCase = async () => {
    try {
      const { data } = await api.post(`/cases/${open.id}/bundle`);
      const blob = new Blob([data.bundle_md], { type: "text/markdown" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `${(data.title || "case").replace(/[^a-z0-9]+/gi, "-").toLowerCase()}-bundle.md`;
      a.click();
      await navigator.clipboard.writeText(data.bundle_md).catch(() => {});
      aaToast(`Bundle ready — ${data.items} analyses · ${data.uploads} documents · ${data.reminders} deadlines.\n\n• Downloaded as .md\n• Copied to clipboard\n\nPaste it into an email to your solicitor.`, "success");
    } catch (e) { aaToast(e?.response?.data?.detail || "Couldn't build the bundle", "error"); }
  };

  return (
    <div className="modal-bg" data-testid="cases-modal" translate="no" lang={lang}>
      <div className="modal-card notranslate" translate="no" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20, display: "inline-flex", alignItems: "center", gap: 8 }}>
            {t(lang, "caseFiles")}
            <button onClick={() => setShowExplain(true)} data-testid="cases-help-btn"
              title="What's the difference between Case Files and My Legal Files?"
              style={{ background: "transparent", border: "1px solid var(--gold-deep)",
                       color: "var(--gold)", borderRadius: "50%", width: 22, height: 22,
                       fontSize: 12, fontWeight: 700, cursor: "pointer", lineHeight: 1, padding: 0 }}>
              ?
            </button>
          </h2>
          <button onClick={onClose} data-testid="cases-close" style={{ background: "transparent", border: "none", color: "var(--text)" }}><X size={24} /></button>
        </div>
        {!open ? (
          <div style={{ overflowY: "auto", paddingBottom: 60 }}>
            {!creating ? (
              <button className="btn-gold w-full" data-testid="new-case-btn" onClick={() => setCreating(true)} style={{ marginBottom: 12 }}>
                + {t(lang, "newCase")}
              </button>
            ) : (
              <div style={{ marginBottom: 12 }}>
                <input className="input" data-testid="new-case-name" placeholder={t(lang, "caseNamePlaceholder")} value={newName} onChange={(e) => setNewName(e.target.value)} style={{ marginBottom: 8 }} />
                <div className="flex gap-2">
                  <button className="btn-gold" data-testid="create-case-confirm" disabled={busy} onClick={createCase} style={{ flex: 1 }}>{busy ? <span className="spinner" /> : t(lang, "save")}</button>
                  <button className="btn-ghost" onClick={() => { setCreating(false); setNewName(""); }} style={{ flex: 1 }}>{t(lang, "cancel")}</button>
                </div>
              </div>
            )}
            {cases.length === 0 && <p style={{ color: "var(--text-muted)", textAlign: "center", padding: 20 }}>{t(lang, "noCases")}</p>}
            {cases.map(c => (
              <button key={c.id} onClick={() => openCase(c)} data-testid={`case-${c.id}`} className="w-full"
                      style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 12, padding: 14, marginBottom: 8, color: "var(--text)", textAlign: "left", cursor: "pointer" }}>
                <div style={{ color: "var(--gold)", fontWeight: 600 }}>{c.name}</div>
                <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4 }}>
                  {c.status === "open" ? t(lang, "caseStatusOpen") : t(lang, "caseStatusClosed")} · {t(lang, "itemsInCase", { n: c.items_count || 0 })} · {new Date(c.updated_at).toLocaleDateString()}
                </div>
              </button>
            ))}
          </div>
        ) : (
          <div style={{ overflowY: "auto", paddingBottom: 60 }}>
            <button className="btn-ghost" onClick={() => setOpen(null)} style={{ marginBottom: 12, padding: "6px 12px", fontSize: 13 }}><ArrowLeft size={14} /> {t(lang, "backToList")}</button>
            <h3 style={{ color: "var(--gold)", marginBottom: 4 }}>{open.name}</h3>
            <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 14 }}>
              {t(lang, "timestamp")}: {new Date(open.created_at).toLocaleString(document.documentElement.lang || "en-GB")}
            </div>
            <div className="flex gap-2" style={{ marginBottom: 14, flexWrap: "wrap" }}>
              <button className="btn-ghost" onClick={rename} data-testid="rename-case-btn" style={{ flex: 1, fontSize: 12 }}>{t(lang, "renameCase")}</button>
              <button className="btn-ghost" onClick={exportPdf} data-testid="export-case-btn" style={{ flex: 1, fontSize: 12 }}>{t(lang, "exportCasePdf")}</button>
              <button className="btn-ghost" onClick={shareCase} data-testid="share-case-btn" style={{ flex: 1, fontSize: 12 }}>Share</button>
              <button className="btn-ghost" onClick={bundleCase} data-testid="bundle-case-btn"
                      style={{ flex: 1, fontSize: 12, color: "var(--gold)", border: "1px solid var(--gold-deep)" }}
                      title="Generate a solicitor handoff document containing every upload, analysis and deadline">
                📦 Solicitor bundle
              </button>
              <button className="btn-ghost" onClick={(e) => { e.stopPropagation(); remove(); }} data-testid="delete-case-btn" aria-label="Delete this case" style={{ flex: 0.7, fontSize: 12, color: "#fca5a5", minHeight: 44 }}><Trash2 size={14} /></button>
            </div>

            <CaseKeyDates key={open.id} caseId={open.id} api={api} toast={aaToast} />

            {/* 🔗 Share-link modal — shown after shareCase() succeeds. Uses a synchronous
                onClick → writeText to satisfy iOS Safari/Brave's user-gesture requirement. */}
            {shareUrl && (
              <div data-testid="aa-share-modal" onClick={() => setShareUrl("")}
                   style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.75)", zIndex: 100000,
                            display: "flex", alignItems: "center", justifyContent: "center", padding: 20 }}>
                <div onClick={(e) => e.stopPropagation()} style={{
                  background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14,
                  padding: 22, maxWidth: 420, width: "100%", boxShadow: "0 20px 60px rgba(0,0,0,0.6)",
                }}>
                  <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 15, marginBottom: 10 }}>
                    🔗 Read-only share link
                  </div>
                  <div style={{ color: "var(--text)", fontSize: 13, lineHeight: 1.5, marginBottom: 12 }}>
                    Anyone with this link can view a read-only snapshot of this case. <b>Expires in 30 days.</b>
                  </div>
                  <input data-testid="aa-share-url" readOnly value={shareUrl} onFocus={(e) => e.target.select()}
                         style={{ width: "100%", padding: "10px 12px", fontSize: 12.5, borderRadius: 10,
                                  background: "var(--bg-2)", border: "1px solid var(--gold-deep)",
                                  color: "var(--text)", marginBottom: 12, boxSizing: "border-box", fontFamily: "monospace" }} />
                  <div style={{ display: "flex", gap: 8 }}>
                    <button data-testid="aa-share-close" onClick={() => setShareUrl("")} className="btn-ghost"
                            style={{ flex: 1, padding: "10px 14px", fontSize: 13 }}>Close</button>
                    <button data-testid="aa-share-copy"
                            onClick={() => {
                              // Synchronous clipboard call inside the click handler — required for iOS.
                              try {
                                navigator.clipboard.writeText(shareUrl);
                                aaToast("Link copied to clipboard", "success");
                              } catch (e) {
                                // Fallback: select + execCommand for old iOS
                                const inp = document.querySelector('[data-testid="aa-share-url"]');
                                if (inp) { inp.select(); try { document.execCommand("copy"); aaToast("Link copied", "success"); } catch (er) { aaToast("Couldn't copy — long-press the link instead", "info"); } }
                              }
                              setShareUrl("");
                            }}
                            style={{ flex: 1, padding: "10px 14px", fontSize: 13, fontWeight: 700, borderRadius: 10,
                                     background: "var(--gold)", color: "#0a0a0a", border: "1px solid var(--gold-deep)", cursor: "pointer" }}>
                      Copy link
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* 💬 CONTINUE WITH LEX — resumes the most recent linked session if one
                exists, otherwise opens a fresh chat with this case prefilled so all
                future turns auto-attach. The case modal closes so the chat takes over. */}
            {open.status !== "closed" && (
              <button data-testid="continue-with-lex-btn"
                      onClick={() => {
                        const sid = (open.linked_sessions && open.linked_sessions[0]?.session_id) || null;
                        // Dispatch the event — App.js handler will call setModal({type:"chat"...}).
                        // We deliberately do NOT call onClose() here: setModal already replaces
                        // whatever modal was open, and calling onClose() afterwards would set
                        // modal back to null, wiping out the chat we just opened.
                        window.dispatchEvent(new CustomEvent("aa:continue-case", {
                          detail: { session_id: sid, case_id: open.id,
                                    seed: sid ? "" : `Let's continue with my case: "${open.name}". What's the next step?` },
                        }));
                      }}
                      style={{ width: "100%", marginBottom: 14, padding: "12px 16px",
                               background: "linear-gradient(135deg, var(--gold), var(--gold-deep))",
                               color: "#1a1300", border: "none", borderRadius: 10, fontWeight: 700,
                               fontSize: 13.5, cursor: "pointer", display: "inline-flex",
                               alignItems: "center", justifyContent: "center", gap: 8 }}>
                💬 {open.linked_sessions && open.linked_sessions.length > 0
                      ? "Continue this case with Lex →"
                      : "Ask Lex about this case →"}
              </button>
            )}

            {/* Items / Timeline tab switcher */}
            <div data-testid="case-tab-switcher" style={{
              display: "flex", gap: 4, background: "var(--bg-card)", border: "1px solid var(--line)",
              borderRadius: 10, padding: 3, marginBottom: 12,
            }}>
              <button data-testid="tab-items-btn" onClick={() => setTab("items")}
                style={{ flex: 1, padding: "7px 10px", fontSize: 12, fontWeight: 700, borderRadius: 7,
                         border: "none", cursor: "pointer",
                         background: tab === "items" ? "var(--gold)" : "transparent",
                         color: tab === "items" ? "#1a1300" : "var(--text-dim)" }}>
                📂 Files
              </button>
              <button data-testid="tab-timeline-btn" onClick={() => setTab("timeline")}
                style={{ flex: 1, padding: "7px 10px", fontSize: 12, fontWeight: 700, borderRadius: 7,
                         border: "none", cursor: "pointer",
                         background: tab === "timeline" ? "var(--gold)" : "transparent",
                         color: tab === "timeline" ? "#1a1300" : "var(--text-dim)" }}>
                🕘 Timeline
              </button>
              <button data-testid="tab-witness-btn" onClick={() => setTab("witness")}
                style={{ flex: 1, padding: "7px 10px", fontSize: 12, fontWeight: 700, borderRadius: 7,
                         border: "none", cursor: "pointer",
                         background: tab === "witness" ? "var(--gold)" : "transparent",
                         color: tab === "witness" ? "#1a1300" : "var(--text-dim)" }}>
                👥 People & files
              </button>
            </div>

            {tab === "witness" && <CaseWitnessTab caseId={open?.id} lang={lang} />}

            {tab === "items" && <CaseReviewPanel api={api} caseId={open?.id} isPro={isPro} onUpgrade={onUpgrade} onToast={aaToast} />}
            {tab === "items" && <>
            {/* Upload to case — accepts document/photo/audio/video. Stored as a case_item with SHA256 + timestamp. */}
            <input ref={uploadRef} type="file" accept="image/*,video/*,audio/*,.pdf,.doc,.docx,.txt"
                   onChange={onUpload} style={{ display: "none" }} data-testid="case-upload-input" />
            <button className="btn-ghost w-full" data-testid="case-upload-btn" disabled={busy}
                    onClick={() => uploadRef.current?.click()}
                    style={{ marginBottom: 12, padding: 10, fontSize: 12, borderStyle: "dashed" }}>
              {busy ? <span className="spinner" /> : <>+ Upload file to this case</>}
            </button>
            {(open.items || []).length === 0 && <p style={{ color: "var(--text-muted)", textAlign: "center", padding: 14, fontSize: 13 }}>{t(lang, "noFilesYet")}</p>}
            {(open.items || []).map(it => {
              const kind = (it.item_type || it.kind || "").toLowerCase();
              const isChat = kind === "chat";
              const sid = it.session_id || it.chat_session_id || it.item_id || null;
              const isExpanded = expandedItem === it.id;
              const previewText = it.preview || it.summary || "";
              const isTruncatable = previewText.length > 240;
              const isClickable = (isChat && sid) || isTruncatable;
              const handleRowClick = () => {
                // 💬 CHAT items: open the FULL Lex session, in resume mode, with this case
                // still attached so any new turns continue to save against the case.
                if (isChat && sid) {
                  window.dispatchEvent(new CustomEvent("aa:continue-case", {
                    detail: { session_id: sid, case_id: open.id, seed: "" },
                  }));
                  return;
                }
                if (isTruncatable) setExpandedItem(isExpanded ? null : it.id);
              };
              return (
              <div key={it.id} data-testid={`case-item-${it.id}`}
                   onClick={handleRowClick}
                   style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 12, marginBottom: 8,
                            cursor: isClickable ? "pointer" : "default",
                            transition: "border-color 0.15s" }}
                   onMouseEnter={(e) => { if (isClickable) e.currentTarget.style.borderColor = "var(--gold-deep)"; }}
                   onMouseLeave={(e) => { if (isClickable) e.currentTarget.style.borderColor = "var(--line)"; }}>
                <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4 }}>
                  <span style={{ background: "var(--gold-deep)", color: "#1a1300", padding: "2px 7px", borderRadius: 8, fontSize: 10, fontWeight: 700, letterSpacing: "0.05em" }}>{(it.item_type || "ITEM").toUpperCase()}</span>
                  <span style={{ color: "var(--gold)", fontSize: 13, fontWeight: 600, flex: 1 }}>{it.title}</span>
                  {isChat && sid && (
                    <span style={{ color: "var(--gold)", fontSize: 11, fontWeight: 600 }}>Open full chat →</span>
                  )}
                  {!isChat && isTruncatable && (
                    <span style={{ color: "var(--gold)", fontSize: 11 }}>{isExpanded ? "▾ Hide" : "▸ Open"}</span>
                  )}
                </div>
                {previewText && (
                  <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 4, whiteSpace: "pre-wrap",
                                maxHeight: isExpanded ? "none" : (isTruncatable ? 90 : "none"),
                                overflow: isExpanded ? "visible" : "hidden",
                                WebkitMaskImage: !isExpanded && isTruncatable ? "linear-gradient(to bottom, #000 50%, transparent)" : "none" }}>
                    {previewText}
                  </div>
                )}
                <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 6 }}>
                  {new Date(it.timestamp_utc || it.created_at).toLocaleString(document.documentElement.lang || "en-GB")}
                  {it.location && ` · 📍 ${it.location}`}
                  {it.sha256 && ` · sha256:${it.sha256.slice(0,8)}…`}
                </div>
                {/* Per-item actions — Save to Vault + Delete (soft, restorable for 30 days) */}
                <div style={{ display: "flex", gap: 6, marginTop: 8 }}>
                  <button data-testid={`case-item-vault-${it.id}`} onClick={(e) => { e.stopPropagation(); saveItemToVault(it); }}
                          className="btn-ghost" style={{ flex: 1, fontSize: 11, padding: "6px 8px" }}>
                    🛡 Save to Vault
                  </button>
                  <button data-testid={`case-item-delete-${it.id}`}
                          onClick={(e) => { e.stopPropagation(); deleteItem(it.id); }}
                          disabled={busy}
                          aria-label="Delete this item"
                          style={{ background: "transparent", border: "1px solid #7f1d1d", color: "#fca5a5", borderRadius: 8, padding: "8px 14px", fontSize: 11, cursor: "pointer", minWidth: 44, minHeight: 36, display: "inline-flex", alignItems: "center", justifyContent: "center" }}>
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
              );
            })}
            </>}

            {/* 🕘 TIMELINE TAB — Chronological feed: case opening + every Lex turn + uploads + deadlines.
                This is the "solicitor handover" view — read it top-to-bottom, you've read the whole matter. */}
            {tab === "timeline" && (
              <div data-testid="case-timeline-feed">
                {feedLoading && <div style={{ textAlign: "center", padding: 30, color: "var(--text-muted)" }}><span className="spinner" /> Loading timeline…</div>}
                {!feedLoading && feed && feed.events.length === 0 && (
                  <p style={{ color: "var(--text-muted)", textAlign: "center", padding: 14, fontSize: 13 }}>
                    No events yet. Upload evidence or chat with Lex about this matter to populate the timeline.
                  </p>
                )}
                {!feedLoading && feed && feed.events.length > 0 && (
                  <>
                    {/* HORIZONTAL TIMELINE RIBBON — scrubable visual scrubber */}
                    <TimelineRibbon events={feed.events} />

                    {/* LEX AUTO-SUMMARY trigger */}
                    <CaseTimelineSummary caseId={open?.id} eventCount={feed.events.length} />
                  </>
                )}
                {!feedLoading && feed && feed.events.length > 0 && (
                  <div style={{ position: "relative", paddingLeft: 26 }}>
                    {/* The continuous vertical "gold thread" running down the left margin */}
                    <div style={{
                      position: "absolute", left: 10, top: 8, bottom: 8,
                      width: 2, background: "linear-gradient(180deg, var(--gold) 0%, var(--gold-deep) 100%)",
                      borderRadius: 1, opacity: 0.7,
                    }} />
                    {feed.events.map((ev, i) => (
                      <div key={i} data-testid={`timeline-event-${i}`}
                        style={{ position: "relative", marginBottom: 14 }}>
                        {/* The icon "node" on the gold thread */}
                        <div style={{
                          position: "absolute", left: -22, top: 10,
                          width: 22, height: 22, borderRadius: "50%",
                          background: "var(--bg-card)",
                          border: "2px solid var(--gold)",
                          display: "flex", alignItems: "center", justifyContent: "center",
                          fontSize: 11, lineHeight: 1, zIndex: 2,
                        }}>{ev.icon}</div>

                        <div style={{
                          background: ev.kind === "case_opened"
                            ? "linear-gradient(135deg, rgba(247,201,72,0.16), rgba(247,201,72,0.04))"
                            : "var(--bg-card)",
                          border: ev.kind === "case_opened" ? "1px solid var(--gold)" : "1px solid var(--line)",
                          borderRadius: 10, padding: "10px 12px",
                        }}>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 8, marginBottom: 4 }}>
                            <div style={{ color: "var(--gold)", fontSize: 12.5, fontWeight: 700 }}>
                              {ev.title}
                            </div>
                            <div style={{ fontSize: 10, color: "var(--text-muted)", whiteSpace: "nowrap" }}>
                              {ev.at ? new Date(ev.at).toLocaleString(document.documentElement.lang || "en-GB") : ""}
                            </div>
                          </div>
                          {ev.kind === "lex_turn" && (
                            <>
                              {ev.user_message && (
                                <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 4, lineHeight: 1.45 }}>
                                  <strong style={{ color: "var(--gold-soft)" }}>You: </strong>
                                  {ev.user_message}
                                </div>
                              )}
                              {ev.lex_reply && (
                                <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 4, lineHeight: 1.45 }}>
                                  <strong style={{ color: "var(--gold-soft)" }}>Lex: </strong>
                                  {ev.lex_reply}
                                </div>
                              )}
                            </>
                          )}
                          {ev.kind === "deadline" && (
                            <>
                              {ev.summary && <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 2 }}>{ev.summary}</div>}
                              {ev.due_at && <div style={{ fontSize: 11, color: "#fbbf24", marginTop: 4, fontWeight: 700 }}>Due: {new Date(ev.due_at).toLocaleDateString()} · {ev.status?.toUpperCase()}</div>}
                            </>
                          )}
                          {ev.kind !== "lex_turn" && ev.kind !== "deadline" && ev.preview && (
                            <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 2, whiteSpace: "pre-wrap" }}>{ev.preview}</div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
      {showExplain && <FilesVsCasesExplainer focus="cases" onClose={() => setShowExplain(false)} />}
    </div>
  );
}

// ---------- Reminders / Limitation Periods ----------
function RemindersModal({ lang, onClose }) {
  const [reminders, setReminders] = useState([]);
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ title: "", description: "", due_at: "" });
  const [busy, setBusy] = useState(false);
  const load = () => api.get("/reminders").then(r => setReminders(r.data.reminders || [])).catch(() => {});
  useEffect(() => { load(); }, []);

  const create = async () => {
    if (!form.title.trim() || !form.due_at) return;
    setBusy(true);
    try {
      // Ensure ISO format
      const dueIso = new Date(form.due_at).toISOString();
      await api.post("/reminders", { title: form.title, description: form.description, due_at: dueIso });
      setForm({ title: "", description: "", due_at: "" }); setAdding(false); load();
    } catch (e) { aaToast(e?.response?.data?.detail || t(lang, "failed"), "error"); }
    finally { setBusy(false); }
  };

  const markDone = async (rid) => { await api.patch(`/reminders/${rid}?status=done`); load(); };

  return (
    <div className="modal-bg" data-testid="reminders-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "reminders")}</h2>
          <button onClick={onClose} data-testid="reminders-close" style={{ background: "transparent", border: "none", color: "var(--text)" }}><X size={24} /></button>
        </div>
        <div style={{ overflowY: "auto", paddingBottom: 60 }}>
          {!adding ? (
            <button className="btn-gold w-full" data-testid="add-reminder-btn" onClick={() => setAdding(true)} style={{ marginBottom: 12 }}>+ {t(lang, "addReminder")}</button>
          ) : (
            <div style={{ marginBottom: 12 }}>
              <input className="input" data-testid="rem-title" placeholder={t(lang, "reminderTitle")} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} style={{ marginBottom: 8 }} />
              <textarea className="input" data-testid="rem-desc" rows={2} placeholder={t(lang, "reminderDescription")} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} style={{ marginBottom: 8 }} />
              <input className="input" data-testid="rem-due" type="datetime-local" value={form.due_at} onChange={(e) => setForm({ ...form, due_at: e.target.value })} style={{ marginBottom: 8 }} />
              <div className="flex gap-2">
                <button className="btn-gold" data-testid="save-rem-btn" disabled={busy} onClick={create} style={{ flex: 1 }}>{busy ? <span className="spinner" /> : t(lang, "save")}</button>
                <button className="btn-ghost" onClick={() => setAdding(false)} style={{ flex: 1 }}>{t(lang, "cancel")}</button>
              </div>
            </div>
          )}
          {reminders.length === 0 && <p style={{ color: "var(--text-muted)", textAlign: "center", padding: 20 }}>{t(lang, "noReminders")}</p>}
          {reminders.map(r => {
            const due = new Date(r.due_at);
            const daysOut = Math.ceil((due - new Date()) / (24 * 3600 * 1000));
            const urgent = daysOut <= 3;
            return (
              <div key={r.id} data-testid={`rem-${r.id}`}
                   style={{ background: "var(--bg-card)", border: `1px solid ${urgent ? "#dc2626" : "var(--line)"}`, borderRadius: 10, padding: 12, marginBottom: 8 }}>
                <div style={{ color: urgent ? "#fca5a5" : "var(--gold)", fontWeight: 600 }}>
                  {urgent && "⚠ "}{r.title}
                </div>
                {r.description && <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 4 }}>{r.description}</div>}
                <div style={{ fontSize: 11, color: urgent ? "#fca5a5" : "var(--text-muted)", marginTop: 6 }}>
                  Due {due.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "Europe/London" })} · {Math.abs(daysOut)} {daysOut > 0 ? "days left" : "days overdue"}
                </div>
                {r.deadline_label && <div data-testid={`rem-deadline-${r.id}`} style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>Legal deadline: {r.deadline_label}</div>}
                <button className="btn-ghost" onClick={() => markDone(r.id)} data-testid={`done-${r.id}`} style={{ marginTop: 8, padding: "4px 10px", fontSize: 11 }}>
                  ✓ {t(lang, "reminderMarkDone")}
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// ---------- Trustpilot pre-renewal review prompt ----------
function ReviewPrompt({ lang, onClose, daysLeft }) {
  return (
    <div className="modal-bg" data-testid="review-prompt" style={{ zIndex: 10001 }}>
      <div className="modal-card" style={{ padding: 22, maxHeight: "60vh", textAlign: "center" }}>
        <div style={{ fontSize: 38, marginBottom: 8 }}>⭐</div>
        <h2 className="brand-font gold" style={{ fontSize: 22, marginBottom: 8 }}>{t(lang, "leaveReview")}</h2>
        <p style={{ fontSize: 13, color: "var(--text-muted)", lineHeight: 1.6, marginBottom: 18 }}>
          {t(lang, "reviewSubText")}
          {daysLeft != null && daysLeft > 0 && (
            <><br /><strong style={{ color: "var(--gold)" }}>{daysLeft}d</strong></>
          )}
        </p>
        <a href="https://www.trustpilot.com/review/aiadvocate.co.uk" target="_blank" rel="noreferrer"
           data-testid="trustpilot-link"
           onClick={() => { api.post("/review/recorded").catch(() => {}); setTimeout(onClose, 200); }}
           className="btn-gold" style={{ display: "block", padding: "12px 18px", marginBottom: 10, textDecoration: "none" }}>
          ⭐ {t(lang, "rateOnTrustpilot")}
        </a>
        <button className="btn-ghost" data-testid="review-not-now" onClick={onClose} style={{ padding: "10px 18px", fontSize: 13 }}>
          {t(lang, "notNow")}
        </button>
      </div>
    </div>
  );
}



// ---------- Snap Evidence (camera + upload + video record) ----------
function SnapEvidenceModal({ lang, country, onClose }) {
  const [files, setFiles] = useState([]); // [{ file, preview }]
  const [evidenceType, setEvidenceType] = useState("auto");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);
  const [results, setResults] = useState([]); // [{ filename, analysis, id }]
  const [videoResult, setVideoResult] = useState(null); // {transcript, analysis, evidence_hash}
  const [recordedBlob, setRecordedBlob] = useState(null);
  const [recordedUrl, setRecordedUrl] = useState(null);
  const cameraRef = useRef(null);
  const libraryRef = useRef(null);
  const videoFileRef = useRef(null);      // capture="environment" → opens device camera to record
  const videoLibraryRef = useRef(null);   // no capture → opens gallery / file picker

  // Open the native OS camera app to record video. This is the most reliable approach across:
  // - iOS Safari (any version since iOS 6)
  // - Android Chrome (Camera or Gallery picker)
  // - Desktop browsers (file chooser to upload an existing video)
  // We deliberately AVOID MediaRecorder because (a) iOS Safari support is patchy until 16+,
  // and (b) the Emergent preview iframe blocks getUserMedia permission prompts.
  const openCameraToRecord = () => {
    if (!videoFileRef.current) return;
    videoFileRef.current.click();
  };
  // Pick an existing video file from the device's library (for evidence already recorded earlier)
  const openVideoLibrary = () => {
    if (!videoLibraryRef.current) return;
    videoLibraryRef.current.click();
  };

  // Native file-input handler — fires when the user finishes recording in iOS/Android camera, or picks a video file
  const onVideoFile = (e) => {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (!f) return;
    setRecordedBlob(f);
    setRecordedUrl(URL.createObjectURL(f));
  };

  // Send the recorded video's audio track to /api/video/analyze.
  // Browsers can't strip audio cheaply, so we send the whole file — backend extracts via Whisper.
  const analyzeVideo = async () => {
    if (!recordedBlob) return;
    setBusy(true);
    try {
      // Optional GPS stamp
      let loc = null;
      if (localStorage.getItem("aa_locstamp") === "1" && navigator.geolocation) {
        try {
          loc = await new Promise((resolve) =>
            navigator.geolocation.getCurrentPosition(
              (p) => resolve(`${p.coords.latitude.toFixed(5)},${p.coords.longitude.toFixed(5)}`),
              () => resolve(null),
              { timeout: 4000 }));
        } catch {}
      }
      const fd = new FormData();
      fd.append("audio", recordedBlob, recordedBlob.name || `video-${Date.now()}.mp4`);
      fd.append("language", lang);
      fd.append("country", country);
      if (loc) fd.append("location", loc);
      const { data } = await api.post("/video/analyze", fd);
      setVideoResult(data);
    } catch (e) {
      aaToast(e?.response?.data?.detail || e.message || "Analysis failed", "error");
    } finally {
      setBusy(false);
    }
  };

  const resetVideo = () => {
    if (recordedUrl) URL.revokeObjectURL(recordedUrl);
    setRecordedBlob(null); setRecordedUrl(null); setVideoResult(null);
  };

  useEffect(() => {
    return () => {
      if (recordedUrl) URL.revokeObjectURL(recordedUrl);
    };
  // eslint-disable-next-line
  }, []);

  const addFiles = (fileList) => {
    const arr = Array.from(fileList || []).slice(0, 10 - files.length); // max 10
    const next = arr.map(f => ({ file: f, preview: f.type?.startsWith("image/") ? URL.createObjectURL(f) : null, id: `${f.name}_${f.size}_${Date.now()}_${Math.random()}` }));
    setFiles(prev => [...prev, ...next]);
  };
  const onFile = (e) => { addFiles(e.target.files); e.target.value = ""; };
  const removeFile = (id) => setFiles(prev => prev.filter(f => f.id !== id));

  const submit = async () => {
    if (files.length === 0) return;
    setBusy(true);
    const out = [];
    for (const f of files) {
      try {
        const fd = new FormData();
        fd.append("file", f.file);
        fd.append("evidence_type", evidenceType);
        fd.append("description", description);
        fd.append("language", lang);
        fd.append("country", country);
        const { data } = await api.post("/evidence/analyze", fd);
        out.push(data);
      } catch (e) {
        out.push({ filename: f.file.name, analysis: `Error analysing this file: ${e?.response?.data?.detail || e.message}` });
      }
    }
    setResults(out);
    setBusy(false);
  };

  const types = [
    { v: "auto", k: "evidenceTypeAuto" },
    { v: "contract", k: "evidenceTypeContract" },
    { v: "parking_ticket", k: "evidenceTypeTicket" },
    { v: "scene", k: "evidenceTypeScene" },
    { v: "document", k: "evidenceTypeDocument" },
    { v: "signage", k: "evidenceTypeSignage" },
  ];

  return (
    <div className="modal-bg" data-testid="evidence-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "snapEvidence")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>
        {results.length === 0 && !videoResult && !recordedUrl ? (
          <div style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 10 }}>
              <button data-testid="evidence-camera-btn" onClick={() => cameraRef.current?.click()}
                style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14, padding: 18, color: "var(--gold)", cursor: "pointer", display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
                <Camera size={28} /><span style={{ fontSize: 12, color: "var(--text)" }}>{t(lang, "takePhoto")}</span>
              </button>
              <button data-testid="evidence-library-btn" onClick={() => libraryRef.current?.click()}
                style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14, padding: 18, color: "var(--gold)", cursor: "pointer", display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
                <ImageIcon size={28} /><span style={{ fontSize: 12, color: "var(--text)" }}>{t(lang, "addMultiplePhotos")}</span>
              </button>
              <button data-testid="evidence-record-video-btn" onClick={openCameraToRecord}
                style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14, padding: 16, color: "var(--gold)", cursor: "pointer", display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
                <Video size={26} /><span style={{ fontSize: 12, color: "var(--text)" }}>{t(lang, "recordVideo")}</span>
              </button>
              <button data-testid="evidence-video-library-btn" onClick={openVideoLibrary}
                style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14, padding: 16, color: "var(--gold)", cursor: "pointer", display: "flex", flexDirection: "column", alignItems: "center", gap: 6 }}>
                <Folder size={26} /><span style={{ fontSize: 12, color: "var(--text)" }}>{t(lang, "pickVideo")}</span>
              </button>
              <input ref={cameraRef} data-testid="evidence-camera-input" type="file" accept="image/*" capture="environment" onChange={onFile} style={{ display: "none" }} />
              <input ref={libraryRef} data-testid="evidence-library-input" type="file" accept="image/*,.pdf,.docx" multiple onChange={onFile} style={{ display: "none" }} />
              <input ref={videoFileRef} data-testid="evidence-video-input" type="file" accept="video/*" capture="environment" onChange={onVideoFile} style={{ display: "none" }} />
              <input ref={videoLibraryRef} data-testid="evidence-video-library-input" type="file" accept="video/*" onChange={onVideoFile} style={{ display: "none" }} />
            </div>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 14, padding: "0 4px", lineHeight: 1.5 }}>
              {t(lang, "videoLegalNote")}
            </div>

            {files.length > 0 && (
              <>
                <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>{t(lang, "filesSelectedMax", { n: files.length })}</div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginBottom: 14 }}>
                  {files.map(f => (
                    <div key={f.id} style={{ position: "relative", borderRadius: 10, overflow: "hidden", border: "1px solid var(--line)", aspectRatio: "1 / 1", background: "#0a0a0a" }}>
                      {f.preview ? (
                        <img src={f.preview} alt="" style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                      ) : (
                        <div style={{ padding: 10, fontSize: 10, color: "var(--text-dim)", display: "flex", alignItems: "center", justifyContent: "center", height: "100%", textAlign: "center", wordBreak: "break-all" }}>{f.file.name}</div>
                      )}
                      <button onClick={() => removeFile(f.id)} data-testid={`remove-file-${f.id.slice(0,12)}`}
                        style={{ position: "absolute", top: 4, right: 4, background: "rgba(0,0,0,0.8)", border: "1px solid var(--line)", color: "var(--text)", borderRadius: "50%", width: 24, height: 24, cursor: "pointer", padding: 0, display: "flex", alignItems: "center", justifyContent: "center" }}>
                        <X size={12} />
                      </button>
                    </div>
                  ))}
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 12 }}>
                  {types.map(typ => (
                    <button key={typ.v} data-testid={`evtype-${typ.v}`} onClick={() => setEvidenceType(typ.v)}
                      style={{
                        padding: "6px 12px", borderRadius: 16, fontSize: 12, cursor: "pointer",
                        background: evidenceType === typ.v ? "var(--gold)" : "transparent",
                        color: evidenceType === typ.v ? "#1a1300" : "var(--gold)",
                        border: "1px solid var(--gold-deep)",
                      }}>{t(lang, typ.k)}</button>
                  ))}
                </div>
                <textarea className="input" data-testid="evidence-note" rows={3} placeholder={t(lang, "addNote")}
                  value={description} onChange={(e) => setDescription(e.target.value)} />
                <button className="btn-gold w-full" data-testid="evidence-analyze-btn" disabled={busy} onClick={submit} style={{ marginTop: 12 }}>
                  {busy ? <span className="spinner" /> : t(lang, "analyseNFiles", { n: files.length })}
                </button>
              </>
            )}
          </div>
        ) : recordedUrl && !videoResult ? (
          <div data-testid="video-preview" style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
            <video src={recordedUrl} controls playsInline data-testid="video-preview-player"
                   style={{ width: "100%", borderRadius: 12, marginBottom: 12, maxHeight: "40vh", background: "#000" }} />
            <div className="flex gap-2" style={{ marginBottom: 10 }}>
              <button className="btn-gold" disabled={busy} onClick={analyzeVideo} data-testid="analyze-video-btn" style={{ flex: 2, padding: 14 }}>
                {busy ? <span className="spinner" /> : `🧠 ${t(lang, "analyseNFiles", { n: 1 })}`}
              </button>
              <button className="btn-ghost" onClick={resetVideo} data-testid="discard-video-btn" style={{ flex: 1, padding: 14 }}>
                {t(lang, "cancel")}
              </button>
            </div>
            <div style={{ fontSize: 11, color: "var(--text-muted)", lineHeight: 1.5, padding: "0 4px" }}>
              {t(lang, "videoLegalNote")}
            </div>
          </div>
        ) : videoResult ? (
          <div data-testid="video-result" style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
            <h3 className="gold" style={{ fontSize: 16, marginBottom: 10 }}>🎥 {t(lang, "videoEvidenceTitle")}</h3>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 10 }}>
              {t(lang, "evidenceHash")}: <code style={{ background: "#0a0a0a", padding: "2px 6px", borderRadius: 4 }}>{(videoResult.evidence_hash || "").slice(0, 24)}…</code>
            </div>
            <div style={{ color: "var(--gold)", fontWeight: 600, marginBottom: 6, fontSize: 13 }}>{t(lang, "transcript")}</div>
            <div style={{ background: "#0a0a0a", padding: 10, borderRadius: 8, color: "var(--text-dim)", fontSize: 12, lineHeight: 1.5, marginBottom: 14, maxHeight: 200, overflowY: "auto", whiteSpace: "pre-wrap" }}>
              {videoResult.transcript}
            </div>
            <div style={{ color: "var(--gold)", fontWeight: 600, marginBottom: 6, fontSize: 13 }}>{t(lang, "lexAnalysis")}</div>
            <div style={{ background: "#0a0a0a", padding: 10, borderRadius: 8, color: "var(--text)", fontSize: 13, lineHeight: 1.55, marginBottom: 14, whiteSpace: "pre-wrap" }}>
              {videoResult.analysis}
            </div>
            <button className="btn-gold w-full" data-testid="record-another-video-btn" onClick={resetVideo}>{t(lang, "recordAnother")}</button>
          </div>
        ) : (
          <div style={{ overflowY: "auto", flex: 1, minHeight: 0 }}>
            {results.map((r, i) => (
              <div key={i} data-testid={`result-${i}`} style={{ marginBottom: 18, paddingBottom: 14, borderBottom: i < results.length - 1 ? "1px solid var(--line)" : "none" }}>
                <div style={{ color: "var(--gold)", fontWeight: 600, marginBottom: 6, fontSize: 13 }}>{r.filename || `File ${i + 1}`}</div>
                <div style={{ whiteSpace: "pre-wrap", fontSize: 13, lineHeight: 1.55, color: "var(--text-dim)" }}>{r.analysis}</div>
                {r.id && (
                  <button className="btn-ghost" data-testid={`result-pdf-${i}`} onClick={() => pdfForFile(r.id, r.filename || "evidence")} style={{ marginTop: 8, padding: "6px 12px", fontSize: 12 }}>
                    <Download size={12} style={{ display: "inline", marginRight: 4 }} />PDF
                  </button>
                )}
              </div>
            ))}
            <button className="btn-gold w-full" onClick={() => { setResults([]); setFiles([]); setDescription(""); }}>
              {t(lang, "analyseMore")}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Find a Lawyer ----------
function LawyersModal({ lang, country, user, onClose, openAdvertise }) {
  const [firms, setFirms] = useState([]);
  const [tab, setTab] = useState("nearby"); // nearby | all
  const [busy, setBusy] = useState(true);
  const [selected, setSelected] = useState(null);
  const [inquiry, setInquiry] = useState({ name: user.full_name || "", email: user.email, phone: "", message: "" });
  const [sent, setSent] = useState(false);
  const [coords, setCoords] = useState(null); // { lat, lng, address? }
  const [postcode, setPostcode] = useState("");
  const [geoState, setGeoState] = useState("idle"); // idle | requesting | denied | ok | unsupported
  const [radiusKm, setRadiusKm] = useState(20);

  const requestGeo = useCallback(() => {
    if (!navigator.geolocation) { setGeoState("unsupported"); return; }
    setGeoState("requesting");
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude });
        setGeoState("ok");
      },
      () => setGeoState("denied"),
      { enableHighAccuracy: false, timeout: 8000, maximumAge: 5 * 60 * 1000 }
    );
  }, []);

  const lookupPostcode = useCallback(async () => {
    const pc = postcode.trim();
    if (!pc) return;
    setBusy(true);
    try {
      const { data } = await api.get("/lawfirms/nearby", { params: { postcode: pc, radius_km: radiusKm } });
      setFirms(data.results || []);
      setCoords({ lat: data.lat, lng: data.lng, address: data.resolved_address });
      setGeoState("ok");
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Couldn't find that location", "error");
    } finally { setBusy(false); }
  }, [postcode, radiusKm]);

  const load = useCallback(async () => {
    setBusy(true);
    try {
      if (tab === "all") {
        const params = {};
        if (country) params.country = country;
        const { data } = await api.get("/lawfirms", { params });
        setFirms(data);
        return;
      }
      // nearby tab: use real-time Google Places via /lawfirms/nearby
      if (coords?.lat && coords?.lng) {
        const { data } = await api.get("/lawfirms/nearby", {
          params: { lat: coords.lat, lng: coords.lng, radius_km: radiusKm },
        });
        setFirms(data.results || []);
      } else {
        setFirms([]);
      }
    } catch (e) { /* ignore */ }
    finally { setBusy(false); }
  }, [tab, coords?.lat, coords?.lng, country, radiusKm]);

  // Auto-request geolocation when switching to nearby tab
  useEffect(() => {
    if (tab === "nearby" && geoState === "idle" && !coords) {
      // Try device geolocation OR fall back to any cached user location
      if (user.location_enabled && user.latitude && user.longitude) {
        setCoords({ lat: user.latitude, lng: user.longitude });
        setGeoState("ok");
      } else {
        requestGeo();
      }
    }
  }, [tab, geoState, coords, user.location_enabled, user.latitude, user.longitude, requestGeo]);

  useEffect(() => { load(); }, [load]);

  const sendInquiry = async () => {
    try {
      await api.post("/lawfirms/inquiry", { firm_id: selected.id, ...inquiry });
      setSent(true);
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
  };

  return (
    <div className="modal-bg" data-testid="lawyers-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "findLawyer")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>

        {!selected ? (
          <>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12 }}>{t(lang, "seekAdvice")}</p>
            <div style={{ display: "flex", gap: 6, marginBottom: 12 }}>
              <button data-testid="tab-nearby" onClick={() => setTab("nearby")}
                style={{ flex: 1, padding: "8px 12px", borderRadius: 10, cursor: "pointer",
                  background: tab === "nearby" ? "var(--gold)" : "transparent",
                  color: tab === "nearby" ? "#1a1300" : "var(--gold)", border: "1px solid var(--gold-deep)" }}>
                {t(lang, "nearbyLawyers")}
              </button>
              <button data-testid="tab-all" onClick={() => setTab("all")}
                style={{ flex: 1, padding: "8px 12px", borderRadius: 10, cursor: "pointer",
                  background: tab === "all" ? "var(--gold)" : "transparent",
                  color: tab === "all" ? "#1a1300" : "var(--gold)", border: "1px solid var(--gold-deep)" }}>
                {t(lang, "allFirms")}
              </button>
            </div>

            {tab === "nearby" && (
              <>
                {geoState === "requesting" && (
                  <div className="trial-banner" style={{ marginBottom: 12, fontSize: 13, textAlign: "center" }}>
                    <span className="spinner" style={{ marginRight: 6 }} /> Getting your location…
                  </div>
                )}
                {(geoState === "denied" || geoState === "unsupported") && !coords && (
                  <div style={{ marginBottom: 12, padding: 12, borderRadius: 10, background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)" }}>
                    <div style={{ fontSize: 13, color: "var(--text)", marginBottom: 8 }}>
                      Location {geoState === "denied" ? "blocked" : "unavailable"}. Enter a UK postcode or city to find nearby lawyers:
                    </div>
                    <div style={{ display: "flex", gap: 6 }}>
                      <input
                        className="input"
                        data-testid="lawyers-postcode-input"
                        placeholder="e.g. SW1A 1AA or Manchester"
                        value={postcode}
                        onChange={(e) => setPostcode(e.target.value)}
                        onKeyDown={(e) => { if (e.key === "Enter") lookupPostcode(); }}
                        style={{ flex: 1 }}
                      />
                      <button className="btn-gold" data-testid="lawyers-postcode-go" onClick={lookupPostcode} disabled={!postcode.trim() || busy} style={{ padding: "8px 14px" }}>
                        Search
                      </button>
                    </div>
                    <button className="btn-ghost" onClick={requestGeo} style={{ marginTop: 8, fontSize: 12, padding: "6px 10px" }}>
                      Try device location again
                    </button>
                  </div>
                )}
                {coords && (
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10, fontSize: 12, color: "var(--text-muted)" }}>
                    <span><MapPin size={12} style={{ display: "inline", marginRight: 4 }} />
                      {coords.address || `${coords.lat.toFixed(3)}, ${coords.lng.toFixed(3)}`}
                    </span>
                    <select
                      data-testid="lawyers-radius-select"
                      value={radiusKm}
                      onChange={(e) => setRadiusKm(Number(e.target.value))}
                      style={{ background: "var(--bg-card)", color: "var(--text)", border: "1px solid var(--gold-deep)", borderRadius: 8, padding: "4px 8px", fontSize: 12 }}
                    >
                      <option value={5}>5 km</option>
                      <option value={10}>10 km</option>
                      <option value={20}>20 km</option>
                      <option value={50}>50 km</option>
                    </select>
                  </div>
                )}
              </>
            )}

            <div style={{ overflowY: "auto", flex: 1 }}>
              {busy && <div style={{ textAlign: "center", padding: 24 }}><span className="spinner" /></div>}
              {!busy && firms.length === 0 && tab === "all" && (
                <p data-testid="partner-firms-empty" style={{ color: "var(--text-muted)", textAlign: "center", padding: 20, fontSize: 13, lineHeight: 1.6 }}>
                  Our partner firm directory is launching soon. For now, use the Nearby tab to find real local solicitors, or search the{" "}
                  <a href="https://solicitors.lawsociety.org.uk/" target="_blank" rel="noopener noreferrer" style={{ color: "var(--gold)" }}>Law Society's Find a Solicitor</a>.
                </p>
              )}
              {!busy && firms.length === 0 && tab !== "all" && <p style={{ color: "var(--text-muted)", textAlign: "center", padding: 20 }}>{t(lang, "noFirmsFound")}</p>}
              {firms.map(f => (
                <button key={f.id} data-testid={`firm-${f.id}`} onClick={() => { setSelected(f); setSent(false); }} className="w-full"
                  style={{ background: "var(--bg-card)", border: f.sponsored ? "1px solid var(--gold)" : "1px solid var(--line)", borderRadius: 12, padding: 14, marginBottom: 10, color: "var(--text)", textAlign: "left", cursor: "pointer", position: "relative" }}>
                  {f.sponsored && (
                    <span style={{ position: "absolute", top: -8, right: 12, background: "var(--gold)", color: "#1a1300", fontSize: 10, padding: "2px 8px", borderRadius: 6, fontWeight: 600 }}>
                      {t(lang, "sponsored")}
                    </span>
                  )}
                  {f.open_now === true && (
                    <span style={{ position: "absolute", top: -8, left: 12, background: "#10b981", color: "white", fontSize: 10, padding: "2px 8px", borderRadius: 6, fontWeight: 600 }}>
                      Open now
                    </span>
                  )}
                  <div style={{ color: "var(--gold)", fontWeight: 600, fontSize: 15 }}>{f.name}</div>
                  <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 2 }}>
                    <MapPin size={12} style={{ display: "inline", marginRight: 4 }} />
                    {f.address || `${f.city || ""}${f.city && f.country ? ", " : ""}${f.country || ""}`}
                    {f.distance_km != null ? ` · ${t(lang, "distanceAway", { n: f.distance_km })}` : ""}
                  </div>
                  {(f.specialties || []).length > 0 && (
                    <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 6 }}>
                      {(f.specialties || []).slice(0, 3).join(" · ")}
                    </div>
                  )}
                  <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 6, flexWrap: "wrap" }}>
                    {f.rating != null && (
                      <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                        <Star size={12} style={{ color: "var(--gold)" }} fill="currentColor" />
                        <span style={{ fontSize: 12, color: "var(--gold-soft)" }}>
                          {Number(f.rating).toFixed(1)}{f.rating_count ? ` (${f.rating_count})` : ""}
                        </span>
                      </span>
                    )}
                    {f.source === "google_places" && (
                      <span style={{ fontSize: 10, color: "var(--text-muted)", padding: "1px 6px", borderRadius: 4, border: "1px solid var(--line)" }}>via Google</span>
                    )}
                  </div>
                </button>
              ))}
            </div>

            <button className="btn-ghost w-full" data-testid="advertise-btn" onClick={openAdvertise} style={{ marginTop: 10 }}>
              <Building2 size={16} style={{ display: "inline", marginRight: 6 }} />
              {t(lang, "listLawFirm")}
            </button>
          </>
        ) : sent ? (
          <div style={{ textAlign: "center", padding: 30 }}>
            <Check size={48} style={{ color: "var(--gold)" }} />
            <h3 style={{ color: "var(--gold)", marginTop: 12 }}>{t(lang, "messageSent")}</h3>
            <p style={{ color: "var(--text-dim)", fontSize: 14 }}>{selected.name} will get back to you soon.</p>
            <button className="btn-ghost w-full" onClick={() => { setSelected(null); setSent(false); }} style={{ marginTop: 16 }}>{t(lang, "backToList")}</button>
          </div>
        ) : (
          <div style={{ overflowY: "auto" }}>
            <button className="btn-ghost" data-testid="back-firms" onClick={() => setSelected(null)} style={{ marginBottom: 12, padding: "6px 12px" }}>
              <ArrowLeft size={14} style={{ display: "inline" }} /> Back
            </button>
            <h3 style={{ color: "var(--gold)" }}>{selected.name}</h3>
            <div style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 8 }}>{selected.address}</div>
            {selected.description && <p style={{ color: "var(--text-dim)", fontSize: 14 }}>{selected.description}</p>}
            {(selected.specialties || []).length > 0 && (
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 8 }}>
                {(selected.specialties || []).map(s => (
                  <span key={s} style={{ fontSize: 11, padding: "3px 9px", borderRadius: 12, background: "rgba(247,201,72,0.1)", color: "var(--gold)", border: "1px solid var(--gold-deep)" }}>{s}</span>
                ))}
              </div>
            )}
            {selected.rating != null && (
              <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 10, fontSize: 13 }}>
                <Star size={14} style={{ color: "var(--gold)" }} fill="currentColor" />
                <span style={{ color: "var(--gold-soft)" }}>
                  {Number(selected.rating).toFixed(1)}
                  {selected.rating_count ? ` · ${selected.rating_count} reviews on Google` : ""}
                </span>
              </div>
            )}
            <div style={{ display: "flex", gap: 8, marginTop: 14, flexWrap: "wrap" }}>
              {selected.phone && (
                <a href={`tel:${selected.phone}`} className="btn-ghost" style={{ flex: "1 1 30%", textAlign: "center", textDecoration: "none", padding: "10px 12px" }}>
                  <Phone size={14} style={{ display: "inline", marginRight: 4 }} />{t(lang, "call")}
                </a>
              )}
              {selected.website && (
                <a href={selected.website} target="_blank" rel="noreferrer" className="btn-ghost" style={{ flex: "1 1 30%", textAlign: "center", textDecoration: "none", padding: "10px 12px" }}>
                  <ExternalLink size={14} style={{ display: "inline", marginRight: 4 }} />{t(lang, "visit")}
                </a>
              )}
              {(selected.google_maps_url || (selected.lat && selected.lng)) && (
                <a
                  href={selected.google_maps_url || `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(selected.name)}&query_place_id=${selected.google_place_id || ""}`}
                  target="_blank" rel="noreferrer"
                  data-testid="open-in-maps"
                  className="btn-ghost"
                  style={{ flex: "1 1 30%", textAlign: "center", textDecoration: "none", padding: "10px 12px" }}
                >
                  <MapPin size={14} style={{ display: "inline", marginRight: 4 }} />Open in Maps
                </a>
              )}
            </div>
            {selected.source === "google_places" ? (
              <div style={{ marginTop: 18, padding: 12, borderRadius: 10, background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", fontSize: 13, color: "var(--text-dim)" }}>
                Listed via Google Maps. Contact the firm directly using the buttons above. AI Advocate does not endorse third-party firms.
              </div>
            ) : (
              <>
                <h4 style={{ color: "var(--gold)", marginTop: 18 }}>{t(lang, "inquireTitle")}</h4>
                <input className="input" data-testid="inq-name" value={inquiry.name} onChange={(e) => setInquiry({ ...inquiry, name: e.target.value })} placeholder={t(lang, "name")} style={{ marginBottom: 8 }} />
                <input className="input" data-testid="inq-email" value={inquiry.email} onChange={(e) => setInquiry({ ...inquiry, email: e.target.value })} placeholder={t(lang, "email")} style={{ marginBottom: 8 }} />
                <input className="input" data-testid="inq-phone" value={inquiry.phone} onChange={(e) => setInquiry({ ...inquiry, phone: e.target.value })} placeholder={t(lang, "phoneOptional")} style={{ marginBottom: 8 }} />
                <textarea className="input" data-testid="inq-message" rows={3} value={inquiry.message} onChange={(e) => setInquiry({ ...inquiry, message: e.target.value })} placeholder={t(lang, "yourMessage")} />
                <button className="btn-gold w-full" data-testid="send-inquiry-btn" onClick={sendInquiry} disabled={!inquiry.name || !inquiry.email || !inquiry.message} style={{ marginTop: 10 }}>
                  {t(lang, "sendInquiry")}
                </button>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Advertise (Law firm signup) ----------
function AdvertiseModal({ lang, onClose }) {
  const [form, setForm] = useState({ firm_name: "", contact_name: "", email: "", phone: "", country: "GB", city: "", specialties: "", website: "", notes: "" });
  const [busy, setBusy] = useState(false); const [done, setDone] = useState(false);
  const submit = async () => {
    setBusy(true);
    try {
      await api.post("/lawfirms/advertise", { ...form, specialties: form.specialties.split(",").map(s => s.trim()).filter(Boolean) });
      setDone(true);
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
    finally { setBusy(false); }
  };
  return (
    <div className="modal-bg" data-testid="advertise-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "advertiseTitle")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>
        {done ? (
          <div style={{ textAlign: "center", padding: 30 }}>
            <Check size={48} style={{ color: "var(--gold)" }} />
            <h3 style={{ color: "var(--gold)", marginTop: 12 }}>{t(lang, "appReceived")}</h3>
          </div>
        ) : (
          <div style={{ overflowY: "auto" }}>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12 }}>{t(lang, "advertiseSubtitle")}</p>
            <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 8, marginBottom: 14 }}>
              <div style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 4 }}>
                  <span style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700, letterSpacing: "0.05em", textTransform: "uppercase" }}>Featured</span>
                  <span style={{ color: "var(--text)", fontSize: 18, fontWeight: 700 }}>£49<span style={{ fontSize: 11, color: "var(--text-muted)" }}>/mo</span></span>
                </div>
                <div style={{ color: "var(--text-muted)", fontSize: 11, lineHeight: 1.5 }}>Directory listing · Top of search · Sponsored badge · Direct client enquiries</div>
              </div>
              <div style={{ background: "linear-gradient(135deg, rgba(247,201,72,0.12), rgba(247,201,72,0.02))", border: "1px solid var(--gold)", borderRadius: 12, padding: 12, position: "relative" }}>
                <div style={{ position: "absolute", top: -8, right: 12, background: "var(--gold)", color: "#1a1300", fontSize: 9, padding: "2px 8px", borderRadius: 6, fontWeight: 700, letterSpacing: "0.05em" }}>MOST POPULAR</div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 4 }}>
                  <span style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700, letterSpacing: "0.05em", textTransform: "uppercase" }}>Premium</span>
                  <span style={{ color: "var(--text)", fontSize: 18, fontWeight: 700 }}>£199<span style={{ fontSize: 11, color: "var(--text-muted)" }}>/mo</span></span>
                </div>
                <div style={{ color: "var(--text-muted)", fontSize: 11, lineHeight: 1.5 }}>Everything in Featured · Verified badge · <strong style={{ color: "var(--gold)" }}>Secure client portal (25 engagements)</strong> · 100 Lex AI assists/mo</div>
              </div>
              <div style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 4 }}>
                  <span style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700, letterSpacing: "0.05em", textTransform: "uppercase" }}>Practice</span>
                  <span style={{ color: "var(--text)", fontSize: 18, fontWeight: 700 }}>£499<span style={{ fontSize: 11, color: "var(--text-muted)" }}>/mo</span></span>
                </div>
                <div style={{ color: "var(--text-muted)", fontSize: 11, lineHeight: 1.5 }}>Everything in Premium · <strong style={{ color: "var(--gold)" }}>Unlimited engagements</strong> · 5 lawyer seats · 1,000 Lex AI assists/mo · Priority support</div>
              </div>
            </div>
            <a href="/firm-portal" data-testid="adv-firm-portal-link" target="_blank" rel="noreferrer"
               style={{ display: "block", textAlign: "center", padding: "10px", background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 10, color: "var(--gold)", fontSize: 12, fontWeight: 600, marginBottom: 14, textDecoration: "none" }}>
              Already a customer? Sign in to the Firm Portal →
            </a>
            <input className="input" data-testid="adv-firm" placeholder={t(lang, "firmName")} value={form.firm_name} onChange={(e) => setForm({ ...form, firm_name: e.target.value })} style={{ marginBottom: 8 }} />
            <input className="input" data-testid="adv-contact" placeholder={t(lang, "contactName")} value={form.contact_name} onChange={(e) => setForm({ ...form, contact_name: e.target.value })} style={{ marginBottom: 8 }} />
            <input className="input" data-testid="adv-email" type="email" placeholder={t(lang, "email")} value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} style={{ marginBottom: 8 }} />
            <input className="input" data-testid="adv-phone" placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} style={{ marginBottom: 8 }} />
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
              <select className="input" data-testid="adv-country" value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })}>
                {COUNTRIES.map(c => <option key={c.code} value={c.code}>{c.name}</option>)}
              </select>
              <input className="input" data-testid="adv-city" placeholder="City" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
            </div>
            <input className="input" data-testid="adv-spec" placeholder="Specialties (comma-separated, e.g. employment, property)" value={form.specialties} onChange={(e) => setForm({ ...form, specialties: e.target.value })} style={{ marginBottom: 8 }} />
            <input className="input" data-testid="adv-website" placeholder="Website" value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} style={{ marginBottom: 8 }} />
            <textarea className="input" data-testid="adv-notes" rows={3} placeholder="Tell us about your firm" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
            <button className="btn-gold w-full" data-testid="adv-submit-btn" disabled={busy || !form.firm_name || !form.email || !form.contact_name} onClick={submit} style={{ marginTop: 12 }}>
              {busy ? <span className="spinner" /> : t(lang, "apply")}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Settings ----------
function SettingsModal({ lang, country, user, onClose, onUpdate, setLang, setCountry }) {
  const [ccOpen, setCcOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [locOn, setLocOn] = useState(!!user.location_enabled);
  // Proper React state for each Settings toggle — fixes stale-localStorage render bug
  const [wakeOn, setWakeOn] = useState(localStorage.getItem("aa_wake") === "1");
  const [autoDetectOn, setAutoDetectOn] = useState(localStorage.getItem("aa_autodetect") !== "0");
  const [locStampOn, setLocStampOn] = useState(localStorage.getItem("aa_locstamp") === "1");
  const [smartLocOn, setSmartLocOn] = useState(localStorage.getItem("aa_loc_safety") !== "0");
  // 📊 Analytics + crash reporting opt-outs — promised in cookie consent banner.
  // analyticsOn drives PostHog (already gated via aa_cookie_consent), crashOn drives Sentry.
  // window globals are checked at runtime by /src/analytics.js and /src/sentry.js.
  const [analyticsOn, setAnalyticsOn] = useState(() => {
    try { return localStorage.getItem("aa_cookie_consent") === "accepted" && localStorage.getItem("aa_analytics_off") !== "1"; }
    catch (e) { return false; }
  });
  const [crashOn, setCrashOn] = useState(() => {
    try { return localStorage.getItem("aa_crash_off") !== "1" && (IS_NATIVE || localStorage.getItem("aa_cookie_consent") === "accepted" || localStorage.getItem("aa_crash_consent") === "1"); }
    catch (e) { return true; }
  });
  const toggleAnalytics = () => {
    const next = !analyticsOn;
    setAnalyticsOn(next);
    try {
      if (next) {
        localStorage.setItem("aa_cookie_consent", "accepted");
        localStorage.removeItem("aa_analytics_off");
        window.__aa_analytics_off = false;
        initSentry();
      } else {
        localStorage.setItem("aa_analytics_off", "1");
        window.__aa_analytics_off = true;
        // Best-effort: also tell PostHog to stop capturing this session
        try { if (window.posthog && window.posthog.opt_out_capturing) window.posthog.opt_out_capturing(); } catch (e) {}
      }
    } catch (e) {}
  };
  const toggleCrash = () => {
    const next = !crashOn;
    setCrashOn(next);
    try {
      if (next) { localStorage.removeItem("aa_crash_off"); localStorage.setItem("aa_crash_consent", "1"); initSentry(); }
      else localStorage.setItem("aa_crash_off", "1");
      // Tell Sentry to drop subsequent events without a reload
      if (window.Sentry && window.Sentry.getClient) {
        const client = window.Sentry.getClient();
        if (client) client.getOptions().enabled = next;
      }
    } catch (e) {}
  };
  const [legalDoc, setLegalDoc] = useState(null);   // "tos" | "privacy" | null
  const [showManage, setShowManage] = useState(false);

  const toggleLocation = async () => {
    if (locOn) {
      // Turn OFF — simple
      setBusy(true);
      try {
        const { data } = await api.patch("/auth/preferences", { location_enabled: false });
        onUpdate(data); setLocOn(false);
        aaToast("Location disabled", "info");
      } catch (e) { aaToast(t(lang, "failed"), "error"); }
      finally { setBusy(false); }
      return;
    }

    // Turn ON — robust multi-step flow:
    //   1. Always check IP-geo for current country (works in every browser,
    //      no permission needed, bypasses Brave Shields entirely)
    //   2. If detected country ≠ profile, prompt user to switch jurisdiction
    //      (this is the user's main expectation — "the app should know I'm in France")
    //   3. Try GPS in the background for the "Find lawyers near you" feature
    //   4. Enable location_enabled EVEN IF GPS is denied/timed out — that way
    //      the toggle reflects user intent and the jurisdiction switch sticks
    //
    // This fixes BOTH known issues:
    //   • Brave on iOS denies geolocation API even when iOS permission is on →
    //     toggle wouldn't enable. Now: enables anyway, uses IP-geo for country.
    //   • Safari toggle works but country didn't update → now it does.

    setBusy(true);

    // Step 1: IP-geo country detection (always works)
    let detectedCountry = null;
    try {
      const r = await api.get("/profile/auto-jurisdiction");
      detectedCountry = r.data?.suggestion?.detected_country || r.data?.detected_country || null;
    } catch (e) { /* no-op — IP geo is best-effort */ }

    // Step 2: Try GPS (best-effort, with high→low accuracy fallback)
    const coords = await new Promise((resolve) => {
      if (!navigator.geolocation) { resolve(null); return; }
      let settled = false;
      const finish = (val) => { if (!settled) { settled = true; resolve(val); } };
      navigator.geolocation.getCurrentPosition(
        (pos) => finish({ latitude: pos.coords.latitude, longitude: pos.coords.longitude }),
        () => {
          // Retry low-accuracy
          navigator.geolocation.getCurrentPosition(
            (pos) => finish({ latitude: pos.coords.latitude, longitude: pos.coords.longitude }),
            () => finish(null),
            { enableHighAccuracy: false, timeout: 8000, maximumAge: 120000 }
          );
        },
        { enableHighAccuracy: true, timeout: 6000, maximumAge: 60000 }
      );
    });

    // Step 3: If detected country differs, offer to switch jurisdiction
    if (detectedCountry && detectedCountry !== country) {
      const detectedName = COUNTRIES.find(c => c.code === detectedCountry)?.name || detectedCountry;
      const currentName = COUNTRIES.find(c => c.code === country)?.name || country;
      const ok = await aaConfirm({
        title: `Looks like you're in ${detectedName}`,
        message: `Switch Lex to apply ${detectedName} law instead of ${currentName}? You can change this any time in Settings → Country.`,
        confirmLabel: `Switch to ${detectedName}`,
        cancelLabel: `Keep ${currentName}`,
      });
      if (ok) {
        try {
          await api.post("/profile/jurisdiction/accept", { country: detectedCountry });
          setCountry(detectedCountry);
          aaToast(`Switched to ${detectedName} law`, "success");
        } catch (e) { /* no-op */ }
      }
    }

    // Step 4: Save location_enabled (with coords if we got them, without if not)
    try {
      const payload = { location_enabled: true };
      if (coords) { payload.latitude = coords.latitude; payload.longitude = coords.longitude; }
      const { data } = await api.patch("/auth/preferences", payload);
      onUpdate(data); setLocOn(true);
      if (coords) {
        aaToast("Location enabled", "success");
      } else if (detectedCountry) {
        aaToast("Location enabled (using approximate location — precise GPS unavailable in this browser)", "info");
      } else {
        aaToast("Location enabled, but we couldn't detect your country. Tap your Country in Settings to set it manually.", "info");
      }
    } catch (e) { aaToast(t(lang, "failedToSave"), "error"); }
    finally { setBusy(false); }
  };

  const setCountryAndSave = async (c) => {
    setCountry(c);
    try { const { data } = await api.patch("/auth/preferences", { country: c }); onUpdate(data); }
    catch {}
    // 🧹 Clear UK-internal jurisdiction when switching away from GB so Lex
    // doesn't keep applying Scots/Welsh law to a US/EU user who once lived there.
    if (c !== "GB" && user.jurisdiction) {
      try { await api.patch("/auth/preferences", { jurisdiction: null }); } catch {}
      onUpdate({ ...user, jurisdiction: null });
    }
  };

  return (
    <>
    <div className="modal-bg" data-testid="settings-modal">
      <div className="modal-card" style={{ padding: 22, display: "flex", flexDirection: "column" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 18, flexShrink: 0 }}>
          <h2 className="brand-font gold" style={{ fontSize: 22 }}>{t(lang, "settings")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>
        <div style={{ flex: 1, overflowY: "auto" }}>
        {/* Subscription */}
        <div data-testid="settings-subscription" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
            <Star size={18} style={{ color: "var(--gold)" }} fill="currentColor" />
            <span style={{ fontWeight: 600 }}>{t(lang, "subscription")}</span>
          </div>
          <div style={{ fontSize: 13, color: "var(--text-dim)" }}>
            {t(lang, "currentPlan")}: <strong style={{ color: "var(--gold)" }}>{(user.tier || "free").toUpperCase()}</strong>
            {user.subscription_status === "active" && <span style={{ marginLeft: 8, fontSize: 11, color: "#16a34a" }}>● {t(lang, "active")}</span>}
            {user.subscription_status === "past_due" && <span style={{ marginLeft: 8, fontSize: 11, color: "#dc2626" }}>● {t(lang, "pastDue")}</span>}
            {user.tier === "trial_pro" && <span style={{ marginLeft: 8, fontSize: 11, color: "var(--gold)" }}>{t(lang, "trialLeft", { n: user.trial_days_remaining })}</span>}
          </div>
          <div style={{ display: "flex", gap: 8, marginTop: 10 }}>
            {!IS_NATIVE && (
              <button className="btn-gold" data-testid="settings-upgrade-btn"
                onClick={() => { onClose(); window.dispatchEvent(new CustomEvent("aa:open-subscribe", { detail: { preset: "pro" } })); }}
                style={{ flex: 1, padding: "8px 12px", fontSize: 13 }}>
                {user.tier === "free" ? t(lang, "upgrade") : t(lang, "changePlan")}
              </button>
            )}
            {IS_NATIVE && (
              <a href="https://aiadvocate.co.uk/subscribe" data-testid="settings-upgrade-web-link"
                 style={{ flex: 1, padding: "8px 12px", fontSize: 12, background: "var(--bg-card)", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 10, textAlign: "center", textDecoration: "none" }}>
                {t(lang, "manageOnWeb")}
              </a>
            )}
            {user.stripe_customer_id && !IS_NATIVE && (
              <button className="btn-ghost" data-testid="settings-portal-btn"
                onClick={async () => { try { const { data } = await api.post("/subscription/portal"); window.location.href = data.portal_url; } catch (e) { aaToast(e?.response?.data?.detail || t(lang, "failed"), "error"); } }}
                style={{ flex: 1, padding: "8px 12px", fontSize: 13 }}>
                {t(lang, "manageBilling")}
              </button>
            )}
          </div>
        </div>

        {/* Location */}
        <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <MapPin size={18} style={{ color: "var(--gold)" }} />
                <span style={{ fontWeight: 500 }}>{t(lang, "locationServices")}</span>
              </div>
              <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4 }}>
                {locOn ? t(lang, "locationOn") : t(lang, "locationOff")}
              </div>
            </div>
            <button data-testid="loc-toggle" onClick={toggleLocation} disabled={busy}
              style={{ width: 50, height: 28, borderRadius: 14, border: "none", cursor: "pointer",
                background: locOn ? "var(--gold)" : "#333", position: "relative", transition: "background 200ms" }}>
              <span style={{ position: "absolute", top: 3, left: locOn ? 25 : 3, width: 22, height: 22, borderRadius: "50%", background: "#fff", transition: "left 200ms" }} />
            </button>
          </div>
          {!locOn && (
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 8 }}>
              {t(lang, "enableLocation")}
            </div>
          )}
        </div>

        {/* Country */}
        <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 6 }}>{t(lang, "country")}</div>
          <select className="input" data-testid="settings-country" value={country} onChange={(e) => setCountryAndSave(e.target.value)}>
            {COUNTRIES.map(c => <option key={c.code} value={c.code}>{c.name}</option>)}
          </select>
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 6 }}>
            {t(lang, "countryLawApplied")}
          </div>
        </div>

        {/* 🏴 UK-INTERNAL JURISDICTION — only shown when country = GB.
            Distinct legal systems within the UK diverge sharply for housing, family,
            and civil court matters. This pin tells Lex which statutes/courts/terminology
            to use. Persists via POST /api/profile/uk-jurisdiction. */}
        {country === "GB" && (
          <div data-testid="settings-uk-jurisdiction" style={{
            background: "var(--bg-card)", border: "1px solid var(--line)",
            borderRadius: 14, padding: 16, marginBottom: 12
          }}>
            <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 6 }}>
              UK legal system
            </div>
            <select
              className="input"
              data-testid="settings-uk-jurisdiction-select"
              value={user.jurisdiction || "england"}
              onChange={async (e) => {
                const j = e.target.value;
                try {
                  await api.post("/profile/uk-jurisdiction", { jurisdiction: j });
                  onUpdate({ ...user, jurisdiction: j });
                  aaToast(`Lex will now apply ${j.replace("_", " ")} law`, "success");
                } catch (err) {
                  aaToast(err?.response?.data?.detail || "Couldn't save", "error");
                }
              }}
            >
              <option value="england">🏴󠁧󠁢󠁥󠁮󠁧󠁿 England (Housing Act, England & Wales courts)</option>
              <option value="wales">🏴󠁧󠁢󠁷󠁬󠁳󠁿 Wales (Renting Homes (Wales) Act 2016)</option>
              <option value="scotland">🏴󠁧󠁢󠁳󠁣󠁴󠁿 Scotland (Sheriff Court, PRT, Scots law)</option>
              <option value="northern_ireland">🇮🇪 Northern Ireland (NI statutes, NICTS)</option>
            </select>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 6 }}>
              Lex will cite the correct statutes and courts for your home nation. Scots law in particular is a separate legal system.
            </div>
          </div>
        )}

        {/* "Hey Lex" wake word toggle — hidden pre-launch.
            Re-enable when SiriKit Shortcuts arrive in the Capacitor iOS wrap. */}
        {false && (
        <div data-testid="settings-heylex" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Mic size={18} style={{ color: "var(--gold)" }} />
              <span style={{ fontWeight: 600 }}>{t(lang, "heyLexWake")}</span>
            </div>
            <label style={{ position: "relative", display: "inline-block", width: 48, height: 26, cursor: "pointer" }}>
              <input type="checkbox" data-testid="heylex-toggle" checked={wakeOn}
                onChange={async (e) => {
                  const v = e.target.checked;
                  if (v) {
                    try {
                      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                      stream.getTracks().forEach(tr => tr.stop());
                    } catch (err) {
                      aaToast(t(lang, "micPermDenied"), "error");
                      return;
                    }
                  }
                  setWakeOn(v);
                  localStorage.setItem("aa_wake", v ? "1" : "0");
                  window.dispatchEvent(new CustomEvent("aa:wake-toggle", { detail: { enabled: v } }));
                }}
                style={{ opacity: 0, width: 0, height: 0 }} />
              <span style={{ position: "absolute", inset: 0, background: wakeOn ? "var(--gold)" : "var(--line)",
                             borderRadius: 13, transition: "0.2s" }}>
                <span style={{ position: "absolute", height: 20, width: 20, left: wakeOn ? 25 : 3, top: 3,
                               background: "#000", borderRadius: "50%", transition: "0.2s" }} />
              </span>
            </label>
          </div>
          <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5 }}>
            {t(lang, "heyLexDesc")}
            <br/><strong style={{ color: "var(--gold-soft)" }}>{t(lang, "heyLexIosNote")}</strong>
          </div>
        </div>
        )}

        {/* Customise Quick Nav — first bottom-nav slot is user-pickable */}
        <div data-testid="settings-nav-slot1" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <SettingsIcon size={18} style={{ color: "var(--gold)" }} />
            <span style={{ fontWeight: 600 }}>Customise quick nav</span>
          </div>
          <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 10 }}>
            Choose which shortcut sits next to Lex in the bottom bar.
          </div>
          <NavSlotPicker lang={lang} />
        </div>

        {/* Microphone Access — explicit opt-in, replaces the implicit startup prompt */}
        <div data-testid="settings-mic-access" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <Mic size={18} style={{ color: "var(--gold)" }} />
            <span style={{ fontWeight: 600 }}>Microphone access</span>
          </div>
          <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 10 }}>
            Lex uses your microphone for voice questions, the Hearing Recorder, and live transcription. Tap below to grant or test access.
          </div>
          <MicAccessButton />
        </div>

        {/* 🚨 Emergency Contacts + Lawyer Standby + Watch SOS — life-safety section */}
        <EmergencyContactsCard lang={lang} user={user} />

        {/* 🛡 Admin-only widgets are wrapped in an error boundary so a crash in
            any one card cannot blank the entire Settings modal (defense-in-depth). */}
        <SecuritySettingsCard api={api} onToken={(tk) => { if (tk) { localStorage.setItem("aa_token", tk); setAuthHeader(tk); } }} />
        {user?.is_owner && (
          <div data-testid="settings-control-centre" style={{ background: "var(--bg-card)", border: "1px solid rgba(247,201,72,0.35)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
            <div style={{ fontWeight: 700, color: "var(--gold)", marginBottom: 4 }}>Business Control Centre</div>
            <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10 }}>Customers, billing, reports, automation, legal monitoring and all admin tools.</div>
            <button className="btn-gold" data-testid="open-control-centre-btn" onClick={() => setCcOpen(true)} style={{ padding: "9px 16px" }}>Open Control Centre</button>
          </div>
        )}
        {user?.is_owner && ccOpen && (
          <AdminSafeBoundary>
            <ControlCentre api={api} toast={aaToast} prompt={aaPrompt} confirm={aaConfirm} onClose={() => setCcOpen(false)} slots={{
              compPro: <CompProAdminCard lang={lang} />, suggestions: <AdminSuggestionsCard lang={lang} />,
              solicitorBrief: <AdminSolicitorBriefCard lang={lang} />, compFirm: <CompFirmAdminCard lang={lang} />,
              commissions: <AdminCommissionsCard />, priceAudit: <AdminStripePriceAuditCard />,
              testimonials: <AdminTestimonialsCard api={api} toast={aaToast} />, subscribers: <AdminSubscribersCard api={api} toast={aaToast} />,
              emailPrefs: <AdminEmailPreferencesCard api={api} toast={aaToast} />, lawMonitoring: <LawMonitoringCard api={api} />,
              research: <ResearchHealthCard api={api} />, fairUse: <AdminFairUseCard api={api} toast={aaToast} prompt={aaPrompt} confirm={aaConfirm} />,
              finance: <AdminFinanceCard api={api} toast={aaToast} />, stripeResync: <AdminStripeResyncCard api={api} toast={aaToast} />,
              founderFinance: <AdminFounderFinanceCard />, signature: <AdminFounderSignatureCard />,
            }} />
          </AdminSafeBoundary>
        )}

        {/* Auto-detect language toggle */}
        <div data-testid="settings-autodetect" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Languages size={18} style={{ color: "var(--gold)" }} />
              <span style={{ fontWeight: 600 }}>{t(lang, "autoDetectLang")}</span>
            </div>
            <label style={{ position: "relative", display: "inline-block", width: 48, height: 26, cursor: "pointer" }}>
              <input type="checkbox" data-testid="autodetect-toggle" checked={autoDetectOn}
                onChange={(e) => { setAutoDetectOn(e.target.checked); localStorage.setItem("aa_autodetect", e.target.checked ? "1" : "0"); }}
                style={{ opacity: 0, width: 0, height: 0 }} />
              <span style={{ position: "absolute", inset: 0, background: autoDetectOn ? "var(--gold)" : "var(--line)",
                             borderRadius: 13, transition: "0.2s" }}>
                <span style={{ position: "absolute", height: 20, width: 20, left: autoDetectOn ? 25 : 3, top: 3,
                               background: "#000", borderRadius: "50%", transition: "0.2s" }} />
              </span>
            </label>
          </div>
          <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5 }}>
            {t(lang, "autoDetectDesc")}
          </div>
        </div>

        {/* Location stamping toggle for evidence */}
        <div data-testid="settings-location-stamp" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 8 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <MapPin size={18} style={{ color: "var(--gold)" }} />
              <span style={{ fontWeight: 600 }}>{t(lang, "locationStamp")}</span>
            </div>
            <label style={{ position: "relative", display: "inline-block", width: 48, height: 26, cursor: "pointer" }}>
              <input type="checkbox" data-testid="locstamp-toggle" checked={locStampOn}
                onChange={(e) => { setLocStampOn(e.target.checked); localStorage.setItem("aa_locstamp", e.target.checked ? "1" : "0"); }}
                style={{ opacity: 0, width: 0, height: 0 }} />
              <span style={{ position: "absolute", inset: 0, background: locStampOn ? "var(--gold)" : "var(--line)",
                             borderRadius: 13, transition: "0.2s" }}>
                <span style={{ position: "absolute", height: 20, width: 20, left: locStampOn ? 25 : 3, top: 3,
                               background: "#000", borderRadius: "50%", transition: "0.2s" }} />
              </span>
            </label>
          </div>
          <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5 }}>
            {t(lang, "locationStampDesc")}
          </div>
        </div>

        {/* Cloud Backup — Plus+ data export */}
        <div data-testid="settings-cloud-backup" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <Folder size={18} style={{ color: "var(--gold)" }} />
            <span style={{ fontWeight: 600 }}>{t(lang, "cloudBackup")}</span>
          </div>
          <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 10 }}>
            {t(lang, "cloudBackupDesc")}
          </div>
          <button data-testid="export-backup-btn" className="btn-ghost" style={{ width: "100%", padding: "10px", fontSize: 13 }}
            onClick={async () => {
              try {
                const r = await api.get("/backup/export", { responseType: "blob" });
                const url = URL.createObjectURL(r.data);
                const a = document.createElement("a"); a.href = url; a.download = `ai-advocate-backup-${Date.now()}.json`; a.click();
                URL.revokeObjectURL(url);
              } catch (e) {
                aaToast(e?.response?.data?.detail || t(lang, "failed"), "error");
              }
            }}>
            📥 {t(lang, "downloadBackup")}
          </button>
        </div>

        <EmailPreferences api={api} toast={aaToast} />

        {/* 🤝 Referral programme transparency — SRA / CMA compliance (2026-02) */}
        <div data-testid="settings-referral-transparency" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <Share2 size={18} style={{ color: "var(--gold)" }} />
            <span style={{ fontWeight: 600 }}>Referral programme</span>
          </div>
          <div style={{ fontSize: 12, color: "var(--text-dim)", lineHeight: 1.55 }}>
            AI Advocate operates a paid referral programme. Some partner organisations, Citizens Advice branches, and law firms receive a fee (typically 20–30% of the first subscription payment, or a fixed onboarding bonus) when a user signs up with their partner code.
            <br /><br />
            <strong style={{ color: "var(--gold-soft)" }}>What this means for you:</strong> the referral fee is paid by AI Advocate out of our margin — you never pay extra because you were referred. Your subscription price is identical whether you sign up directly or via a partner.
            <br /><br />
            If a partner code is currently linked to your account it will be shown below. Referral fees never influence the legal information Lex gives you.
          </div>
          {user?.partner_code ? (
            <div data-testid="settings-referral-partner-code"
                 style={{ marginTop: 10, padding: "8px 10px", background: "rgba(247,201,72,0.06)",
                          border: "1px solid var(--gold-deep)", borderRadius: 10,
                          fontSize: 11.5, color: "var(--gold-soft)" }}>
              🤝 Referred by partner code: <strong style={{ color: "var(--gold)" }}>{user.partner_code}</strong>
            </div>
          ) : (
            <div data-testid="settings-referral-none"
                 style={{ marginTop: 10, fontSize: 11, color: "var(--text-muted)", fontStyle: "italic" }}>
              No partner referral is linked to your account.
            </div>
          )}
        </div>


        {/* Contact & Support */}
        <div data-testid="settings-contact" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
            <MessageCircle size={18} style={{ color: "var(--gold)" }} />
            <span style={{ fontWeight: 600 }}>{t(lang, "contactSupport")}</span>
          </div>
          {[
            { label: t(lang, "customerSupport"), email: "support@aiadvocate.co.uk" },
            { label: "Law-firm partnerships", email: "firms@aiadvocate.co.uk" },
            { label: "Data Protection Officer (GDPR)", email: "dpo@aiadvocate.co.uk" },
            { label: t(lang, "businessPartnerships"), email: "admin@aiadvocate.co.uk" },
            { label: t(lang, "pressEnquiries"), email: "press@aiadvocate.co.uk" },
            { label: t(lang, "generalInfo"), email: "info@aiadvocate.co.uk" },
          ].map(c => (
            <a key={c.email} href={`mailto:${c.email}`} data-testid={`contact-${c.email.split("@")[0]}`}
              style={{ display: "flex", justifyContent: "space-between", padding: "8px 0", borderBottom: "1px solid var(--line)",
                       textDecoration: "none", color: "var(--text)" }}>
              <span style={{ fontSize: 13 }}>{c.label}</span>
              <span style={{ fontSize: 12, color: "var(--gold)" }}>{c.email}</span>
            </a>
          ))}
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 8 }}>
            {t(lang, "replyWithin24h")}
          </div>
        </div>

        {/* Rate us on Trustpilot */}
        <a href="https://www.trustpilot.com/review/aiadvocate.co.uk" target="_blank" rel="noreferrer" data-testid="settings-trustpilot"
          style={{ display: "block", textAlign: "center", padding: "10px 12px", background: "var(--bg-card)",
                   border: "1px solid var(--gold-deep)", borderRadius: 12, color: "var(--gold)",
                   textDecoration: "none", fontSize: 13, marginBottom: 12 }}>
          ⭐ {t(lang, "rateOnTrustpilot")}
        </a>

        {/* Smart location safety toggle */}
        <div data-testid="loc-safety-row" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 12, padding: 12, marginBottom: 10, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ flex: 1, paddingRight: 10 }}>
            <div style={{ fontSize: 13, color: "var(--text)", fontWeight: 600 }}>{t(lang, "locSafetyTitle")}</div>
            <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 3 }}>{t(lang, "locSafetyBody")}</div>
          </div>
          <button onClick={() => { const next = !smartLocOn; setSmartLocOn(next); localStorage.setItem("aa_loc_safety", next ? "1" : "0"); }}
                  data-testid="loc-safety-toggle"
                  style={{ width: 44, height: 24, borderRadius: 12, background: smartLocOn ? "var(--gold)" : "var(--line)", border: "none", cursor: "pointer", position: "relative" }}>
            <span style={{ position: "absolute", top: 2, left: smartLocOn ? 22 : 2, width: 20, height: 20, borderRadius: 10, background: "#fff", transition: "left 0.18s ease" }}></span>
          </button>
        </div>

        <DeadlineEmailsRow user={user} api={api} toast={aaToast} onUpdate={onUpdate} />

        {/* 📊 Privacy & analytics — opt-outs promised in cookie consent banner */}
        <div data-testid="privacy-analytics-section" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 12, padding: 10, marginBottom: 12 }}>
          <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 8, paddingLeft: 4 }}>
            Privacy &amp; analytics
          </div>
          <div data-testid="analytics-row" style={{ padding: 10, display: "flex", alignItems: "center", justifyContent: "space-between", borderBottom: "1px solid var(--line)" }}>
            <div style={{ flex: 1, paddingRight: 10 }}>
              <div style={{ fontSize: 13, color: "var(--text)", fontWeight: 600 }}>Anonymous usage analytics</div>
              <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 3, lineHeight: 1.45 }}>
                Helps us see which features people actually use. No content, no names, no chat text. Powered by PostHog (EU servers).
              </div>
            </div>
            <button onClick={toggleAnalytics} data-testid="analytics-toggle"
                    style={{ width: 44, height: 24, borderRadius: 12, background: analyticsOn ? "var(--gold)" : "var(--line)", border: "none", cursor: "pointer", position: "relative", flexShrink: 0 }}>
              <span style={{ position: "absolute", top: 2, left: analyticsOn ? 22 : 2, width: 20, height: 20, borderRadius: 10, background: "#fff", transition: "left 0.18s ease" }}></span>
            </button>
          </div>
          <div data-testid="crash-row" style={{ padding: 10, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div style={{ flex: 1, paddingRight: 10 }}>
              <div style={{ fontSize: 13, color: "var(--text)", fontWeight: 600 }}>Crash &amp; error reporting</div>
              <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 3, lineHeight: 1.45 }}>
                Sends technical error reports to Sentry so we can fix bugs. Includes the page you were on, never the content you typed.
              </div>
            </div>
            <button onClick={toggleCrash} data-testid="crash-toggle"
                    style={{ width: 44, height: 24, borderRadius: 12, background: crashOn ? "var(--gold)" : "var(--line)", border: "none", cursor: "pointer", position: "relative", flexShrink: 0 }}>
              <span style={{ position: "absolute", top: 2, left: crashOn ? 22 : 2, width: 20, height: 20, borderRadius: 10, background: "#fff", transition: "left 0.18s ease" }}></span>
            </button>
          </div>
          {!analyticsOn && !crashOn && (
            <div style={{ fontSize: 10.5, color: "var(--text-muted)", padding: "0 12px 8px", lineHeight: 1.5 }}>
              ✓ Both off. Restart the app to apply fully (existing browser sessions stop on next page load).
            </div>
          )}

          {/* 🗑 GDPR — Delete all my analytics data (PostHog + Sentry server-side wipe). */}
          <DeleteAnalyticsDataRow lang={lang} />
        </div>

        {/* Legal & data section */}
        <div data-testid="legal-section" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 12, padding: 10, marginBottom: 12 }}>
          <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 8, paddingLeft: 4 }}>
            {t(lang, "legalAndData")}
          </div>
          <button onClick={() => setLegalDoc("tos")} data-testid="open-tos" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", width: "100%", padding: "10px 12px", background: "transparent", border: "none", color: "var(--text)", fontSize: 13, cursor: "pointer", borderRadius: 8 }}>
            <span>📜 {t(lang, "tosTitle")}</span> <ExternalLink size={14} style={{ color: "var(--text-dim)" }} />
          </button>
          <button onClick={() => setLegalDoc("privacy")} data-testid="open-privacy" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", width: "100%", padding: "10px 12px", background: "transparent", border: "none", color: "var(--text)", fontSize: 13, cursor: "pointer", borderRadius: 8 }}>
            <span>🔒 {t(lang, "privacyTitle")}</span> <ExternalLink size={14} style={{ color: "var(--text-dim)" }} />
          </button>
          <button onClick={() => setShowManage(true)} data-testid="open-manage-data" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", width: "100%", padding: "10px 12px", background: "transparent", border: "none", color: "var(--text)", fontSize: 13, cursor: "pointer", borderRadius: 8 }}>
            <span>🗂️ {t(lang, "manageDataTitle")}</span> <ExternalLink size={14} style={{ color: "var(--text-dim)" }} />
          </button>
          {/* App Store 5.1.1(v) — clear in-app account deletion entry */}
          <button onClick={() => setShowManage(true)} data-testid="open-delete-account"
                  style={{ display: "flex", justifyContent: "space-between", alignItems: "center", width: "100%", padding: "10px 12px", background: "transparent", border: "none", color: "#fca5a5", fontSize: 13, cursor: "pointer", borderRadius: 8, marginTop: 4 }}>
            <span>🗑️ {t(lang, "deleteAccountSettings")}</span> <ExternalLink size={14} style={{ color: "#fca5a5" }} />
          </button>
        </div>
        </div>
      </div>
    </div>
    {legalDoc && <LegalDocModal kind={legalDoc} lang={lang} onClose={() => setLegalDoc(null)} />}
    {showManage && <ManageDataModal lang={lang} onClose={() => setShowManage(false)} onAccountDeleted={() => { setShowManage(false); window.location.reload(); }} />}
    </>
  );
}


// ---------- Subscribe Modal ----------
function SubscribeModal({ lang, user, onClose, onActivated, presetPlan }) {
  const [busy, setBusy] = useState(false);
  const [tiers, setTiers] = useState([]);
  const [picked, setPicked] = useState(presetPlan || "plus");
  // Tabs: "subs" (recurring subscriptions) vs "topups" (one-time packs)
  // Top-ups are hidden on native iOS to comply with Apple's Reader-App rules.
  const [tab, setTab] = useState("subs");
  const [topups, setTopups] = useState({ packs: [], active: null, loaded: false });
  const [buyingPack, setBuyingPack] = useState(null);

  useEffect(() => { api.get("/subscription/tiers").then(r => setTiers(r.data.tiers)).catch(() => {}); }, []);

  // Lazy-fetch top-up packs on first tab switch (also on mount so the badge/active state is fresh)
  useEffect(() => {
    if (IS_NATIVE) return;
    api.get("/topups/packs").then(r => setTopups({ packs: r.data.packs || [], active: r.data.active, queued: r.data.queued || [], loaded: true }))
      .catch(() => setTopups({ packs: [], active: null, loaded: true }));
  }, []);

  const checkout = async (plan) => {
    setBusy(true);
    try {
      const { data } = await api.post("/subscription/checkout", { plan });
      track("subscription_checkout_started", { plan });
      if (data.subscription_updated) {
        // 🔁 In-place plan change — Stripe modified the existing subscription
        // with proration. No checkout redirect needed.
        aaToast(`Plan updated to ${plan.toUpperCase()} — Stripe will prorate this billing cycle.`, "success");
        track("subscription_plan_changed", { plan });
        // Refresh user so the new tier is reflected immediately in the UI
        try { const me = await api.get("/auth/me"); onActivated({ user: me.data }); } catch (e) { /* webhook will update */ }
        setBusy(false);
        return;
      }
      if (data.already_on_plan) {
        aaToast("You're already on this plan", "info");
        setBusy(false);
        return;
      }
      window.location.href = data.checkout_url;
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); setBusy(false); }
  };
  const openPortal = async () => {
    setBusy(true);
    try { const { data } = await api.post("/subscription/portal"); window.location.href = data.portal_url; }
    catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); setBusy(false); }
  };
  const buyTopup = async (pack) => {
    if (!pack.configured) {
      aaToast("This top-up is coming soon — Stripe price not yet configured.", "error");
      return;
    }
    setBuyingPack(pack.id);
    try {
      const { data } = await api.post("/topups/checkout", { pack_id: pack.id });
      track("topup_checkout_started", { pack: pack.id, price_gbp: pack.price_gbp });
      window.location.href = data.checkout_url;
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Could not start checkout. Please try again.", "error");
      setBuyingPack(null);
    }
  };

  // 🎁 In-app gift flow — opens a modal pre-filled with the user's email as gifter,
  // posts to /topups/gift/checkout, redirects to Stripe. Same backend as /gift.html.
  const [giftPack, setGiftPack] = useState(null); // selected pack to gift
  const [giftForm, setGiftForm] = useState({ recipient_email: "", message: "", gifter_name: "", busy: false, err: "" });

  const openGift = (pack) => {
    setGiftPack(pack);
    setGiftForm({ recipient_email: "", message: "", gifter_name: user?.full_name || "", busy: false, err: "" });
  };

  const submitGift = async () => {
    if (!giftPack) return;
    const rec = giftForm.recipient_email.trim().toLowerCase();
    if (!rec || !rec.includes("@")) {
      setGiftForm(f => ({ ...f, err: "Please enter a valid recipient email." })); return;
    }
    if (rec === (user?.email || "").toLowerCase()) {
      setGiftForm(f => ({ ...f, err: "You can't gift to your own email — use Buy instead." })); return;
    }
    setGiftForm(f => ({ ...f, busy: true, err: "" }));
    try {
      const { data } = await api.post("/topups/gift/checkout", {
        pack_id: giftPack.id,
        recipient_email: rec,
        gifter_email: user?.email || "",
        gifter_name: giftForm.gifter_name.trim(),
        message: giftForm.message.trim(),
      });
      track("topup_gift_started", { pack: giftPack.id });
      window.location.href = data.checkout_url;
    } catch (e) {
      setGiftForm(f => ({ ...f, busy: false, err: e?.response?.data?.detail || "Could not start checkout." }));
    }
  };

  const onTier = user.tier || "free";
  const isCurrent = (id) => onTier === id || (onTier === "yearly" && id === "yearly")
                              || (onTier === "trial_pro" && id === "pro");

  return (
    <div className="modal-bg" data-testid="subscribe-modal">
      <div className="modal-card" style={{ padding: 18, height: "94vh", display: "flex", flexDirection: "column" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 10, flexShrink: 0 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "chooseYourPlan")}</h2>
          <button onClick={onClose} data-testid="subscribe-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>
        <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 12, flexShrink: 0 }}>
          You're on <strong style={{ color: "var(--gold)" }}>{onTier === "trial_pro" ? "Free Trial (Pro features)" : onTier.toUpperCase()}</strong>.
          {onTier !== "free" && onTier !== "trial_pro" && (
            <button onClick={openPortal} data-testid="manage-sub-btn" style={{ marginLeft: 8, background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 14, padding: "3px 10px", fontSize: 11, cursor: "pointer" }}>{t(lang, "manageSubscription")}</button>
          )}
        </div>

        {/* Tab switcher — only show top-ups option on web (Apple Reader-App compliance) */}
        {!IS_NATIVE && (
          <div data-testid="subscribe-tab-switcher" style={{
            display: "flex", gap: 6, background: "var(--bg-card)",
            border: "1px solid var(--line)", borderRadius: 12, padding: 4, marginBottom: 12, flexShrink: 0,
          }}>
            <button data-testid="tab-subs-btn" onClick={() => setTab("subs")}
              style={{
                flex: 1, padding: "8px 10px", fontSize: 12.5, fontWeight: 700, borderRadius: 9,
                border: "none", cursor: "pointer",
                background: tab === "subs" ? "var(--gold)" : "transparent",
                color: tab === "subs" ? "#1a1300" : "var(--text-dim)",
              }}>
              Subscriptions
            </button>
            <button data-testid="tab-topups-btn" onClick={() => setTab("topups")}
              style={{
                flex: 1, padding: "8px 10px", fontSize: 12.5, fontWeight: 700, borderRadius: 9,
                border: "none", cursor: "pointer",
                background: tab === "topups" ? "var(--gold)" : "transparent",
                color: tab === "topups" ? "#1a1300" : "var(--text-dim)",
              }}>
              One-time top-ups
            </button>
          </div>
        )}

        {tab === "topups" && !IS_NATIVE ? (
          <div data-testid="topups-panel" style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: 12 }}>
            <ExtraCreditsCard api={api} />
            {topups.active && (
              <div data-testid="topup-active-banner" style={{
                background: "linear-gradient(135deg, rgba(247,201,72,0.20), rgba(247,201,72,0.05))",
                border: "1px solid var(--gold-deep)", borderRadius: 12, padding: "10px 12px",
              }}>
                <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 800, letterSpacing: "0.05em" }}>
                  ACTIVE TOP-UP
                </div>
                <div style={{ fontSize: 13, color: "#fff", marginTop: 2 }}>
                  {topups.active.label} · grants <strong style={{ color: "var(--gold)" }}>{(topups.active.grants_tier || "plus").toUpperCase()}</strong>
                  {typeof user.topup_active?.hours_remaining === "number" && (
                    <span style={{ color: "var(--text-muted)" }}> · {user.topup_active.hours_remaining}h remaining</span>
                  )}
                </div>
              </div>
            )}
            <QueuedPassesList queued={topups.queued} />
            <div style={{ fontSize: 12, color: "var(--text-muted)", lineHeight: 1.4 }}>
              Need help right now but don't want to subscribe? Buy a one-off pack. No auto-renew.
              {topups.active ? " Buying another pass now queues it — it starts automatically when your current pass ends, with its full time and allowance." : ""}
            </div>
            {!topups.loaded && <div style={{ textAlign: "center", color: "var(--text-muted)", padding: 20 }}><span className="spinner" /></div>}
            {topups.loaded && topups.packs.map(pack => {
              const isPro = pack.grants_tier === "pro";
              return (
                <div key={pack.id} data-testid={`topup-card-${pack.id}`}
                  style={{
                    background: "var(--bg-card)",
                    border: `2px solid ${isPro ? "var(--gold)" : "var(--line)"}`,
                    borderRadius: 14, padding: 14, position: "relative",
                    opacity: pack.configured ? 1 : 0.55,
                  }}>
                  {isPro && (
                    <div style={{ position: "absolute", top: -10, right: 14, background: "var(--gold)", color: "#1a1300", padding: "2px 10px", fontSize: 10.5, borderRadius: 8, fontWeight: 800 }}>
                      PRO FEATURES
                    </div>
                  )}
                  <div className="flex items-center justify-between">
                    <div style={{ fontSize: 16, color: "var(--gold)", fontWeight: 700, fontFamily: "Cinzel, serif" }}>{pack.label}</div>
                    <div style={{ textAlign: "right" }}>
                      <span style={{ fontSize: 20, color: "var(--gold)", fontWeight: 600 }}>£{pack.price_gbp}</span>
                      <span style={{ fontSize: 11, color: "var(--text-muted)", marginLeft: 4 }}>one-off</span>
                    </div>
                  </div>
                  <div style={{ fontSize: 12.5, color: "var(--text-dim)", marginTop: 6, lineHeight: 1.4 }}>
                    {pack.tagline}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 4 }}>
                    {!pack.duration_hours ? "Never expires." : <>Valid for {pack.duration_hours >= 24 ? `${Math.round(pack.duration_hours / 24)} day${pack.duration_hours >= 48 ? "s" : ""}` : `${pack.duration_hours}h`} after purchase.</>}
                  </div>
                  <button
                    data-testid={`buy-topup-${pack.id}-btn`}
                    onClick={() => buyTopup(pack)}
                    disabled={buyingPack === pack.id || !pack.configured}
                    className="btn-gold w-full"
                    style={{ marginTop: 10, padding: "8px 12px", fontSize: 13 }}>
                    {buyingPack === pack.id ? <span className="spinner" /> : pack.configured ? `Buy — £${pack.price_gbp}` : "Coming soon"}
                  </button>
                  {pack.configured && (
                    <button
                      data-testid={`gift-topup-${pack.id}-btn`}
                      onClick={() => openGift(pack)}
                      style={{ marginTop: 6, width: "100%", padding: "8px 12px", fontSize: 12.5,
                               background: "transparent", color: "var(--gold-soft)",
                               border: "1px dashed var(--gold-deep)", borderRadius: 10,
                               cursor: "pointer", display: "inline-flex", alignItems: "center",
                               justifyContent: "center", gap: 6 }}>
                      🎁 Gift this to someone
                    </button>
                  )}
                </div>
              );
            })}
            <div style={{ fontSize: 10.5, color: "var(--text-muted)", textAlign: "center", marginTop: 4, lineHeight: 1.4 }}>
              Top-ups stack on top of your current plan. One-off payment — no auto-renew. Powered by Stripe.
            </div>
          </div>
        ) : (
        <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: 12 }}>
          {tiers.map(t => {
            const selected = picked === t.id;
            const current = isCurrent(t.id);
            return (
              <div key={t.id} data-testid={`tier-card-${t.id}`}
                onClick={() => setPicked(t.id)}
                style={{
                  background: "var(--bg-card)",
                  border: `2px solid ${selected ? "var(--gold)" : t.best_value ? "var(--gold-deep)" : "var(--line)"}`,
                  borderRadius: 16, padding: 14, position: "relative", cursor: "pointer",
                  boxShadow: selected ? "0 0 18px rgba(247,201,72,0.35)" : "none",
                }}>
                {t.best_value && (
                  <div style={{ position: "absolute", top: -10, right: 14, background: "var(--gold)", color: "#1a1300", padding: "2px 10px", fontSize: 11, borderRadius: 8, fontWeight: 700 }}>
                    BEST VALUE · {t.savings_pct}% off
                  </div>
                )}
                {current && (
                  <div style={{ position: "absolute", top: -10, left: 14, background: "#16a34a", color: "#fff", padding: "2px 10px", fontSize: 11, borderRadius: 8, fontWeight: 700 }}>
                    YOUR PLAN
                  </div>
                )}
                <div className="flex items-center justify-between">
                  <div style={{ fontSize: 17, color: "var(--gold)", fontWeight: 700, fontFamily: "Cinzel, serif" }}>{t.name}</div>
                  <div style={{ textAlign: "right" }}>
                    {t.price_gbp === 0 ? (
                      <>
                        <span style={{ fontSize: 22, color: "var(--gold)", fontWeight: 600 }}>£0</span>
                        <span style={{ fontSize: 12, color: "var(--text-muted)" }}> /forever</span>
                      </>
                    ) : (
                      <>
                        <span style={{ fontSize: 22, color: "var(--gold)", fontWeight: 600 }}>£{t.price_gbp}</span>
                        <span style={{ fontSize: 12, color: "var(--text-muted)" }}>/{t.period === "year" ? "yr" : t.period === "month" ? "mo" : ""}</span>
                      </>
                    )}
                  </div>
                </div>
                <ul style={{ marginTop: 8, paddingLeft: 0, listStyle: "none" }}>
                  {t.highlights.map((h, i) => (
                    <li key={i} style={{ fontSize: 12.5, color: "var(--text-dim)", padding: "3px 0", display: "flex", gap: 8 }}>
                      <Check size={13} style={{ color: "var(--gold)", flexShrink: 0, marginTop: 2 }} />
                      <span>{h}</span>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })}
        </div>
        )}

        {tab === "subs" && (
        <div style={{ flexShrink: 0, marginTop: 12 }}>
          {picked === "free" ? (
            <button className="btn-ghost w-full" data-testid="stay-free-btn" onClick={onClose}>
              Stay on Free
            </button>
          ) : (
            <button className="btn-gold w-full" data-testid={`checkout-${picked}-btn`} onClick={() => checkout(picked)} disabled={busy}>
              {busy ? <span className="spinner" /> : `Subscribe — £${tiers.find(x => x.id === picked)?.price_gbp || ""}/${tiers.find(x => x.id === picked)?.period === "year" ? "yr" : "mo"}`}
            </button>
          )}
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 8, textAlign: "center" }}>
            Cancel any time. Powered by Stripe. Subscribing on the web saves you the Apple/Google fee.
          </div>
          <FairUseFootnote testid="subscribe-fair-use-note" style={{ marginTop: 6, textAlign: "center" }} />
        </div>
        )}
      </div>

      {/* 🎁 Gift modal — fires when user taps 'Gift this to someone' on a topup card */}
      {giftPack && (
        <div className="modal-bg" data-testid="gift-modal" onClick={() => !giftForm.busy && setGiftPack(null)}
             style={{ zIndex: 12000 }}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}
               style={{ padding: 22, maxWidth: 440 }}>
            <h2 className="brand-font gold" style={{ fontSize: 19, margin: "0 0 6px" }}>
              🎁 Gift {giftPack.label}
            </h2>
            <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginBottom: 14, lineHeight: 1.5 }}>
              You pay £{giftPack.price_gbp} now. The pack activates the moment your loved one signs in
              (or instantly if they already have an account).
            </div>
            <label style={{ display: "block", fontSize: 11, color: "var(--text-muted)", letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 4 }}>Recipient email</label>
            <input className="input" data-testid="gift-recipient-input" type="email"
                   placeholder="their.email@example.com" autoFocus
                   value={giftForm.recipient_email}
                   onChange={(e) => setGiftForm(f => ({ ...f, recipient_email: e.target.value, err: "" }))}
                   style={{ marginBottom: 12 }} />
            <label style={{ display: "block", fontSize: 11, color: "var(--text-muted)", letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 4 }}>Your name (shown on the gift)</label>
            <input className="input" data-testid="gift-name-input" type="text"
                   placeholder="e.g. Mum"
                   value={giftForm.gifter_name}
                   onChange={(e) => setGiftForm(f => ({ ...f, gifter_name: e.target.value }))}
                   style={{ marginBottom: 12 }} />
            <label style={{ display: "block", fontSize: 11, color: "var(--text-muted)", letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 4 }}>Personal message (optional)</label>
            <textarea className="input" data-testid="gift-message-input"
                      placeholder="Thinking of you — hope this helps."
                      value={giftForm.message} maxLength={280} rows={3}
                      onChange={(e) => setGiftForm(f => ({ ...f, message: e.target.value }))}
                      style={{ marginBottom: 6, resize: "vertical" }} />
            <div style={{ fontSize: 10.5, color: "var(--text-muted)", textAlign: "right", marginBottom: 12 }}>
              {giftForm.message.length}/280
            </div>
            {giftForm.err && (
              <div style={{ color: "#fca5a5", fontSize: 12.5, marginBottom: 10 }} data-testid="gift-error">
                {giftForm.err}
              </div>
            )}
            <button className="btn-gold w-full" data-testid="gift-submit-btn"
                    onClick={submitGift} disabled={giftForm.busy || !giftForm.recipient_email.trim()}>
              {giftForm.busy ? <span className="spinner" /> : `Gift £${giftPack.price_gbp} — pay now →`}
            </button>
            <button data-testid="gift-cancel-btn"
                    onClick={() => !giftForm.busy && setGiftPack(null)}
                    style={{ marginTop: 8, width: "100%", background: "transparent", border: "none",
                             color: "var(--text-muted)", fontSize: 12.5, cursor: "pointer" }}>
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

// ---------- Bottom Navigation ----------
// ---------- Case Timeline (cross-thread visual map) ----------
function CaseTimeline({ lang, onClose, onOpenChat, onOpenReminders, onOpenCase }) {
  const [data, setData] = useState({ items: [], stats: { total_chats: 0, open_deadlines: 0, cases: 0, vault_items: 0 } });
  const [busy, setBusy] = useState(true);
  const [savedAt, setSavedAt] = useState(null);   // last successful save timestamp (this session)
  const [unsavedChanges, setUnsavedChanges] = useState(false);

  const load = () => {
    setBusy(true);
    api.get("/timeline").then(r => {
      setData(r.data || { items: [], stats: {} });
      setUnsavedChanges(true);   // any newly-loaded data hasn't been snapshotted yet
    }).catch(() => {}).finally(() => setBusy(false));
  };
  useEffect(() => { load(); }, []);

  // Save a snapshot to My Legal Files so the user can recover the timeline later
  // (and export it as PDF, save to Vault, etc.). Resets the "unsaved" flag.
  const saveSnapshot = async () => {
    setBusy(true);
    try {
      await api.post("/timeline/snapshot");
      setSavedAt(new Date());
      setUnsavedChanges(false);
      aaToast("Timeline saved to My Legal Files", "success");
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed to save snapshot", "error"); }
    finally { setBusy(false); }
  };

  // Clear timeline: soft-deletes all conversation history + reminders (cases preserved).
  // If the user hasn't saved a snapshot first, we prompt to save before clearing.
  const clearTimeline = async () => {
    if (unsavedChanges) {
      const saveFirst = await aaConfirm({
        title: "Save before clearing?",
        message: "You haven't saved this timeline yet. Save a copy to My Legal Files first so you can recover it later?",
        confirmLabel: "Save & clear",
        cancelLabel: "Cancel",
      });
      if (!saveFirst) return;
      try { await api.post("/timeline/snapshot"); }
      catch (e) { aaToast("Save failed — aborting clear", "error"); return; }
    }
    const ok = await aaConfirm({
      title: "Clear timeline?",
      message: "Chats & deadlines move to Recycle Bin for 30 days. Cases are kept.",
      confirmLabel: "Clear",
      danger: true,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api.delete("/timeline");
      load();
      aaToast("Timeline cleared", "success");
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed to clear", "error"); }
    finally { setBusy(false); }
  };

  const iconFor = (kind, cat) => {
    if (kind === "deadline") return "/icons/reminder.png";
    if (kind === "case") return "/icons/files.png";
    if (kind === "chat") {
      if (cat === "employment") return "/icons/employment.png";
      if (cat === "property") return "/icons/property.png";
      if (cat === "immigration") return "/icons/immigration.png";
      if (cat === "medical_negligence" || cat === "medical") return "/icons/medical.png";
      return "/icons/ask_lex.png";
    }
    return "/icons/ask_lex.png";
  };

  // 🗑 Per-item delete — user can prune a single chat / deadline / case instead
  // of clearing the whole timeline. Soft-delete (recoverable from Recycle Bin).
  const deleteItem = async (it) => {
    const labelByKind = { chat: "this chat", deadline: "this deadline", case: "this case" };
    const ok = await aaConfirm({
      title: `Delete ${labelByKind[it.kind] || "this item"}?`,
      message: "It will move to Recycle Bin for 30 days. You can restore it from there.",
      confirmLabel: "Delete",
      danger: true,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api.delete("/timeline/item", { params: { kind: it.kind, item_id: it.id } });
      aaToast("Deleted", "success");
      load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Failed to delete", "error");
    } finally {
      setBusy(false);
    }
  };

  // 📂 Manual "Save as Case File" — calls /api/cases/from-session and reloads
  // the timeline so the row flips from button → "✓ Filed under Case Files".
  const saveAsCase = async (sessionId, suggestedTitle) => {
    setBusy(true);
    try {
      const r = await api.post("/cases/from-session", { session_id: sessionId });
      const caseName = r.data?.case?.name || suggestedTitle || "case";
      aaToast(`Saved as Case File: ${caseName}`, "success");
      load(); // refresh — row will now show "Filed under Case Files"
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Failed to save as case", "error");
    } finally {
      setBusy(false);
    }
  };

  // Route a timeline tap → its source surface
  const handleItemClick = (it) => {
    if (it.kind === "chat" && onOpenChat) onOpenChat(it.id);
    else if (it.kind === "deadline" && onOpenReminders) onOpenReminders();
    else if (it.kind === "case" && onOpenCase) onOpenCase(it.id);
  };

  const fmtDate = (iso) => {
    if (!iso) return "";
    try {
      const d = new Date(iso);
      const now = new Date();
      const diff = (now - d) / 1000;
      if (diff < 60) return "just now";
      if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
      if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
      if (diff < 86400 * 7) return `${Math.floor(diff / 86400)}d ago`;
      return d.toLocaleDateString();
    } catch { return ""; }
  };

  return (
    <div className="modal-bg" data-testid="case-timeline" style={{ zIndex: 100 }}>
      <div className="modal-card" style={{ padding: 0, maxWidth: 720, width: "100%", height: "92vh", display: "flex", flexDirection: "column" }}>
        {/* Header */}
        <div style={{ padding: 18, borderBottom: "1px solid var(--line)", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <img src="/icons/files.png" alt="" style={{ width: 36, height: 36, objectFit: "contain" }} />
            <div>
              <h2 style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 17, margin: 0, letterSpacing: "0.06em" }}>{t(lang, "caseTimeline")}</h2>
              <div style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 2 }}>Your whole legal life in one view</div>
            </div>
          </div>
          <button onClick={onClose} data-testid="timeline-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={20} /></button>
        </div>

        {/* Action strip — Save + Clear */}
        <div style={{ display: "flex", gap: 8, padding: "10px 18px 0" }}>
          <button data-testid="timeline-save-btn" disabled={busy || data.items.length === 0} onClick={saveSnapshot}
                  className="btn-gold" style={{ flex: 1, padding: "8px 12px", fontSize: 12 }}>
            <Download size={13} style={{ display: "inline", marginRight: 6 }} />
            {savedAt && !unsavedChanges ? "Saved ✓" : "Save timeline"}
          </button>
          <button data-testid="timeline-clear-btn" disabled={busy || data.items.length === 0} onClick={clearTimeline}
                  className="btn-ghost" style={{ flex: 1, padding: "8px 12px", fontSize: 12, color: "#fca5a5" }}>
            <Trash2 size={13} style={{ display: "inline", marginRight: 6 }} />Clear timeline
          </button>
        </div>

        {/* Stat strip */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 8, padding: "14px 18px 0" }}>
          {[
            { n: data.stats?.total_chats || 0,    l: "Chats" },
            { n: data.stats?.open_deadlines || 0, l: "Open deadlines" },
            { n: data.stats?.cases || 0,          l: "Case files" },
            { n: data.stats?.vault_items || 0,    l: "Vault items" },
          ].map((s, i) => (
            <div key={i} style={{ background: "var(--bg-elev)", border: "1px solid var(--line)", borderRadius: 10, padding: "10px 12px", textAlign: "center" }}>
              <div style={{ color: "var(--gold)", fontSize: 18, fontWeight: 700, lineHeight: 1 }}>{s.n}</div>
              <div style={{ color: "var(--text-muted)", fontSize: 9, marginTop: 4, letterSpacing: "0.06em", textTransform: "uppercase" }}>{s.l}</div>
            </div>
          ))}
        </div>

        {/* Timeline */}
        <div data-testid="timeline-list" style={{ flex: 1, overflowY: "auto", padding: "14px 18px 24px" }}>
          {busy && (
            <div style={{ textAlign: "center", color: "var(--text-muted)", padding: 40 }}>
              <span className="aa-typing-dots"><span/><span/><span/></span> Loading your timeline…
            </div>
          )}
          {!busy && data.items.length === 0 && (
            <div style={{ textAlign: "center", color: "var(--text-muted)", padding: 40, fontSize: 13 }}>
              Nothing yet. Ask Lex a question, add a deadline, or open a case file — they'll all appear here.
            </div>
          )}
          {data.items.map((it, idx) => {
            const clickable = it.kind === "chat" || it.kind === "deadline" || it.kind === "case";
            return (
            <div key={it.id || idx} data-testid={`timeline-item-${idx}`}
                 onClick={() => clickable && handleItemClick(it)}
                 style={{
                   display: "flex", gap: 12, padding: "12px 0",
                   borderBottom: idx < data.items.length - 1 ? "1px solid var(--line)" : "none",
                   cursor: clickable ? "pointer" : "default",
                 }}>
              {/* Time-rail dot */}
              <div style={{ position: "relative", width: 28, flexShrink: 0, display: "flex", justifyContent: "center" }}>
                <div style={{
                  position: "absolute", top: 6, width: 10, height: 10, borderRadius: "50%",
                  background: it.kind === "deadline" && !it.completed ? "var(--gold)"
                            : it.kind === "deadline" && it.completed ? "#22c55e"
                            : "var(--gold-deep)",
                  boxShadow: it.kind === "deadline" && !it.completed ? "0 0 8px rgba(247,201,72,0.6)" : "none",
                }} />
                {idx < data.items.length - 1 && (
                  <div style={{ position: "absolute", top: 16, left: "50%", marginLeft: -1, width: 2, bottom: -12, background: "var(--line)" }} />
                )}
              </div>
              {/* Icon */}
              <img src={iconFor(it.kind, it.category)} alt="" style={{ width: 32, height: 32, objectFit: "contain", marginTop: 2, flexShrink: 0 }} />
              {/* Body */}
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                  <span style={{
                    fontSize: 9, padding: "2px 7px", borderRadius: 999, letterSpacing: "0.06em", textTransform: "uppercase",
                    background: it.kind === "deadline" ? "rgba(247,201,72,0.15)" : it.kind === "case" ? "rgba(247,201,72,0.08)" : "rgba(255,255,255,0.05)",
                    border: "1px solid var(--line)", color: "var(--gold-soft)",
                  }}>{it.kind}</span>
                  <span style={{ fontSize: 10, color: "var(--text-muted)" }}>{fmtDate(it.updated_at || it.due_at)}</span>
                  {it.kind === "chat" && it.turns > 1 && (
                    <span style={{ fontSize: 10, color: "var(--text-muted)" }}>· {it.turns} turns</span>
                  )}
                  {it.kind === "deadline" && it.completed && (
                    <span style={{ fontSize: 10, color: "#22c55e" }}>✓ done</span>
                  )}
                  {clickable && (
                    <span style={{ fontSize: 10, color: "var(--gold)", marginLeft: "auto" }}>open →</span>
                  )}
                  {/* 🗑 Per-item delete — sits at the far right of the row meta */}
                  <button
                    data-testid={`timeline-delete-${idx}`}
                    onClick={(e) => { e.stopPropagation(); deleteItem(it); }}
                    disabled={busy}
                    title="Delete this item"
                    aria-label="Delete this item"
                    style={{
                      marginLeft: clickable ? 8 : "auto",
                      background: "transparent",
                      border: "1px solid var(--line)",
                      borderRadius: 6,
                      color: "#fca5a5",
                      padding: "2px 6px",
                      cursor: "pointer",
                      display: "inline-flex",
                      alignItems: "center",
                      lineHeight: 1,
                    }}
                    onMouseEnter={(e) => {
                      e.currentTarget.style.background = "rgba(239,68,68,0.10)";
                      e.currentTarget.style.borderColor = "#ef4444";
                    }}
                    onMouseLeave={(e) => {
                      e.currentTarget.style.background = "transparent";
                      e.currentTarget.style.borderColor = "var(--line)";
                    }}
                  >
                    <Trash2 size={11} />
                  </button>
                </div>
                <div style={{ color: "var(--text)", fontSize: 13, marginTop: 4, lineHeight: 1.4, overflow: "hidden", textOverflow: "ellipsis", display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical" }}>
                  {it.title}
                </div>
                {/* 📂 Save as Case File — appears for chat rows that aren't already
                    linked to a case. Auto-promote also fires server-side at 3+ turns,
                    so this button mostly serves shorter conversations the user wants
                    to keep as a formal matter. */}
                {it.kind === "chat" && !it.linked_case_id && (
                  <button
                    data-testid={`save-as-case-btn-${idx}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      saveAsCase(it.id, it.title);
                    }}
                    disabled={busy}
                    style={{
                      marginTop: 8, padding: "5px 10px",
                      background: "rgba(247,201,72,0.08)",
                      border: "1px solid var(--gold-deep)", borderRadius: 8,
                      color: "var(--gold)", fontSize: 10.5, fontWeight: 700,
                      letterSpacing: "0.03em", cursor: "pointer",
                      display: "inline-flex", alignItems: "center", gap: 6,
                    }}>
                    📂 Save as Case File
                  </button>
                )}
                {it.kind === "chat" && it.linked_case_id && (
                  <div style={{ marginTop: 6, fontSize: 10.5, color: "var(--text-muted)", fontStyle: "italic" }}>
                    ✓ Filed under Case Files
                  </div>
                )}
              </div>
            </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

// ---------- Sponsor Footer (single firm partnership, opt-out via /api/sponsor) ----------
// Discreet "In partnership with [Firm Name]" line above the bottom nav on the home screen.
// Renders nothing if no active sponsor is configured server-side.
function SponsorFooter() {
  const [sponsor, setSponsor] = useState(null);
  useEffect(() => {
    let cancelled = false;
    api.get("/sponsor").then(r => { if (!cancelled && r.data?.active) setSponsor(r.data); }).catch(() => {});
    return () => { cancelled = true; };
  }, []);
  if (!sponsor) return null;
  const inner = (
    <div data-testid="sponsor-footer" style={{
      display: "inline-flex", alignItems: "center", gap: 10,
      padding: "8px 14px",
      background: "rgba(247,201,72,0.05)",
      border: "1px solid var(--gold-deep)",
      borderRadius: 999,
      color: "var(--gold-soft)",
      fontSize: 11,
      letterSpacing: "0.04em",
      textDecoration: "none",
    }}>
      <span style={{ opacity: 0.75 }}>{sponsor.tagline || "In partnership with"}</span>
      {sponsor.logo_url && (
        <img src={sponsor.logo_url} alt={sponsor.name} style={{ height: 16, objectFit: "contain", filter: "brightness(1.1)" }} />
      )}
      <strong style={{ color: "var(--gold)", letterSpacing: "0.08em" }}>{sponsor.name}</strong>
    </div>
  );
  return (
    <div style={{ display: "flex", justifyContent: "center", margin: "8px 0 80px" }}>
      {sponsor.url ? (
        <a href={sponsor.url} target="_blank" rel="noopener noreferrer" style={{ textDecoration: "none" }}>{inner}</a>
      ) : inner}
    </div>
  );
}

// Bottom-nav slot storage. Up to 4 items; LEX is always pinned centre.
// First 2 entries render LEFT of LEX, last 2 entries render RIGHT.
const NAV_SLOT_MAX = 4;
function loadNavSlots() {
  try {
    const raw = localStorage.getItem("aa_nav_slots");
    if (raw) {
      const arr = JSON.parse(raw);
      if (Array.isArray(arr)) {
        // dedupe + cap
        const seen = new Set();
        const out = [];
        for (const k of arr) {
          if (typeof k === "string" && !seen.has(k)) { seen.add(k); out.push(k); }
          if (out.length >= NAV_SLOT_MAX) break;
        }
        return out;
      }
    }
  } catch (e) { /* fall through */ }
  // Migrate the old single-slot key (which caused the duplication bug)
  const legacy = localStorage.getItem("aa_nav_slot1");
  const def = ["reminders", "vault", "lawyers", "cases"];
  if (legacy && !def.includes(legacy)) def[0] = legacy;
  localStorage.removeItem("aa_nav_slot1");
  localStorage.setItem("aa_nav_slots", JSON.stringify(def));
  return def;
}
function saveNavSlots(arr) {
  localStorage.setItem("aa_nav_slots", JSON.stringify(arr));
  window.dispatchEvent(new CustomEvent("aa:nav-slots", { detail: { slots: arr } }));
}

function NavSlotPicker({ lang }) {
  const OPTIONS = [
    { k: "reminders", lbl: t(lang, "reminders") || "Reminders" },
    { k: "vault",     lbl: t(lang, "vault") || "Vault" },
    { k: "cases",     lbl: t(lang, "cases") || "Cases" },
    { k: "lawyers",   lbl: t(lang, "lawyers") || "Lawyers" },
    { k: "hearing",   lbl: t(lang, "hearingRecorder") || "Hearings" },
    { k: "letter",    lbl: "Letters" },
    { k: "contracts", lbl: "Contracts" },
    { k: "legal_aid", lbl: t(lang, "freeLegalAid") || "Legal Aid" },
  ];
  const [slots, setSlots] = useState(() => loadNavSlots());
  const toggle = (k) => {
    const has = slots.includes(k);
    let next;
    if (has) {
      next = slots.filter(x => x !== k);
    } else {
      if (slots.length >= NAV_SLOT_MAX) return;
      next = [...slots, k];
    }
    setSlots(next);
    saveNavSlots(next);
  };
  return (
    <div data-testid="nav-slots-picker">
      <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 10 }}>
        Pick up to {NAV_SLOT_MAX} · <strong style={{ color: "var(--gold)" }}>{slots.length}/{NAV_SLOT_MAX}</strong> selected · tap to add or remove
      </div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
        {OPTIONS.map(o => {
          const sel = slots.includes(o.k);
          const idx = slots.indexOf(o.k);
          const disabled = !sel && slots.length >= NAV_SLOT_MAX;
          return (
            <button key={o.k} data-testid={`nav-slot-opt-${o.k}`} onClick={() => toggle(o.k)} disabled={disabled}
              style={{
                padding: "6px 12px", borderRadius: 999,
                cursor: disabled ? "not-allowed" : "pointer",
                background: sel ? "var(--gold)" : "transparent",
                color: sel ? "#1a1300" : (disabled ? "var(--text-muted)" : "var(--gold-soft)"),
                border: `1px solid ${sel ? "var(--gold)" : "var(--line)"}`,
                fontSize: 12, fontWeight: 600,
                opacity: disabled ? 0.45 : 1,
                display: "inline-flex", alignItems: "center", gap: 6,
              }}>
              {sel && <span style={{
                background: "#1a1300", color: "var(--gold)",
                borderRadius: "50%", width: 16, height: 16, fontSize: 9,
                display: "inline-flex", alignItems: "center", justifyContent: "center",
              }}>{idx + 1}</span>}
              {o.lbl}
            </button>
          );
        })}
      </div>
    </div>
  );
}

// 🗑 RecycleBinModal — full-screen modal opened from the dashboard tile. Lists every
// soft-deleted item across kinds (legal_files, cases, case_items, conversations, reminders,
// hearings). 30-day window with auto-purge sweeper on the backend.
function RecycleBinModal({ lang, onClose }) {
  const [items, setItems] = useState([]);
  const [busy, setBusy] = useState(false);

  const load = () => {
    setBusy(true);
    api.get("/recycle-bin").then(r => setItems(r.data?.items || [])).catch(() => {}).finally(() => setBusy(false));
  };
  useEffect(() => { load(); }, []);

  const restore = async (it) => {
    setBusy(true);
    try {
      await api.post(`/recycle-bin/restore/${it.kind}/${it.id}`);
      load();
      aaToast(`Restored "${it.label}"`, "success");
    } catch (e) { aaToast(e?.response?.data?.detail || "Restore failed", "error"); }
    finally { setBusy(false); }
  };
  const purge = async (it) => {
    const ok = await aaConfirm({
      title: "Delete permanently?",
      message: `"${it.label}" will be gone forever. This can't be undone.`,
      confirmLabel: "Delete forever",
      danger: true,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api.delete(`/recycle-bin/${it.kind}/${it.id}`);
      load();
      aaToast("Permanently deleted", "success");
    } catch (e) { aaToast(e?.response?.data?.detail || "Delete failed", "error"); }
    finally { setBusy(false); }
  };
  const emptyAll = async () => {
    const ok = await aaConfirm({
      title: "Empty Recycle Bin?",
      message: `All ${items.length} item${items.length === 1 ? "" : "s"} will be deleted forever. This can't be undone.`,
      confirmLabel: "Empty bin",
      danger: true,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api.delete("/recycle-bin");
      load();
      aaToast("Recycle Bin emptied", "success");
    } catch (e) { aaToast(e?.response?.data?.detail || "Empty failed", "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="recycle-bin-modal">
      <div className="modal-card" style={{ padding: 20, overflowY: "auto" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 10 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20, display: "flex", alignItems: "center", gap: 10 }}>
            <RecycleIcon size={26} />
            {t(lang, "recycleBin")}
          </h2>
          <button onClick={onClose} data-testid="recycle-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>
        <p style={{ fontSize: 12, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 14 }}>
          Deleted items stay here for <strong style={{ color: "var(--gold-soft)" }}>30 days</strong>. Tap restore to bring them back, or empty the bin to permanently delete now.
        </p>
        {items.length > 0 && (
          <button data-testid="recycle-empty-btn" disabled={busy} onClick={emptyAll}
            style={{ background: "transparent", border: "1px solid #7f1d1d", color: "#fca5a5", borderRadius: 10, padding: "10px 14px", width: "100%", marginBottom: 14, fontSize: 13, cursor: "pointer" }}>
            <Trash2 size={13} style={{ display: "inline", marginRight: 6 }} />
            Empty bin permanently ({items.length})
          </button>
        )}
        {busy && items.length === 0 && (
          <div style={{ color: "var(--text-muted)", fontSize: 13, textAlign: "center", padding: 30 }}>
            <span className="aa-typing-dots"><span/><span/><span/></span> Loading…
          </div>
        )}
        {!busy && items.length === 0 && (
          <div style={{ color: "var(--text-muted)", fontSize: 13, textAlign: "center", padding: 30, border: "1px dashed var(--line)", borderRadius: 12 }}>
            Recycle bin is empty. Anything you delete from Files, Cases, Hearings, Reminders or Chats will appear here for 30 days.
          </div>
        )}
        {items.map(it => (
          <div key={`${it.kind}-${it.id}`} data-testid={`recycle-item-${it.id}`}
            style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 12, padding: 12, marginBottom: 10 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
              <span style={{ background: "var(--gold-deep)", color: "#1a1300", padding: "2px 7px", borderRadius: 6, fontSize: 9, fontWeight: 700, letterSpacing: "0.05em", textTransform: "uppercase" }}>
                {it.kind.replace("_", " ")}
              </span>
              <span style={{ color: "var(--gold)", fontSize: 13.5, fontWeight: 600, flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {it.label}
              </span>
            </div>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 10 }}>
              Deleted {new Date(it.deleted_at).toLocaleDateString()} ·
              <span style={{ color: it.days_left < 7 ? "#fca5a5" : "var(--text-muted)", marginLeft: 4 }}>
                {it.days_left}d left
              </span>
            </div>
            <div style={{ display: "flex", gap: 8 }}>
              <button data-testid={`recycle-restore-${it.id}`} disabled={busy} onClick={() => restore(it)}
                className="btn-gold" style={{ flex: 1, padding: "8px 12px", fontSize: 12 }}>Restore</button>
              <button data-testid={`recycle-purge-${it.id}`} disabled={busy} onClick={() => purge(it)}
                style={{ background: "transparent", border: "1px solid #7f1d1d", color: "#fca5a5", borderRadius: 8, padding: "8px 14px", fontSize: 12, cursor: "pointer" }}>
                <Trash2 size={12} />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// 🏛 CompFirmAdminCard — grant Featured/Premium/Practice trial days to law firms.
// Same mental model as CompProAdminCard but operates on `firm_accounts` and lets
// the owner pick which tier the trial grants (default Featured).

// 📬 AdminSuggestionsCard — inbox for user-submitted "Missing a legal area?" suggestions.
// Reads from /api/admin/suggestions. Owner can mark resolved, delete, or
// pop open their preferred mail client to reply (Zoho / Gmail / Outlook / default).
function AdminSuggestionsCard({ lang }) {
  const [items, setItems] = useState([]);
  const [openCount, setOpenCount] = useState(0);
  const [filter, setFilter] = useState("open"); // open | resolved | all
  const [busy, setBusy] = useState(false);
  const [expanded, setExpanded] = useState(false);
  // User-selected reply provider — persisted so the admin's preference sticks.
  // "zoho" by default since the user's company mail is on Zoho.
  const [mailProvider, setMailProvider] = useState(
    () => localStorage.getItem("aa_admin_mail_provider") || "zoho"
  );
  useEffect(() => { localStorage.setItem("aa_admin_mail_provider", mailProvider); }, [mailProvider]);

  const load = async () => {
    setBusy(true);
    try {
      const q = filter === "all" ? "" : `?status=${filter}`;
      const r = await api.get(`/admin/suggestions${q}`);
      setItems(r.data?.suggestions || []);
      setOpenCount(r.data?.open_count || 0);
    } catch (e) { /* non-fatal */ }
    finally { setBusy(false); }
  };
  useEffect(() => { if (expanded) load(); }, [filter, expanded]); // eslint-disable-line react-hooks/exhaustive-deps
  // Always fetch the badge count on first mount, even before expanding.
  useEffect(() => {
    api.get("/admin/suggestions?status=open")
       .then(r => setOpenCount(r.data?.open_count || 0))
       .catch(() => {});
  }, []);

  const toggleResolved = async (item) => {
    setBusy(true);
    try {
      const resolved = !item.resolved_at;
      await api.patch(`/admin/suggestions/${item.id}`, { resolved });
      await load();
    } catch (e) { /* non-fatal */ }
    finally { setBusy(false); }
  };

  const removeItem = async (item) => {
    // aaConfirm uses an in-app modal — works on iOS Safari + Capacitor wraps
    // where window.confirm() is silently blocked by Safari's "Suppress Alerts"
    // mode after the user dismisses one alert.
    const ok = await aaConfirm({
      title: "Delete suggestion?",
      message: "This permanently removes the message from your inbox.",
      confirmLabel: "Delete",
      danger: true,
    });
    if (!ok) return;
    setBusy(true);
    try {
      await api.delete(`/admin/suggestions/${item.id}`);
      await load();
      aaToast("Suggestion deleted", "success");
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Delete failed", "error");
    } finally { setBusy(false); }
  };

  // Open the user's chosen mail provider with a reply pre-filled.
  // Each provider exposes a "compose" URL that accepts query-string params.
  const replyViaEmail = (item) => {
    const to = item.user_email || "";
    const subject = "Re: your AI Advocate suggestion";
    const body =
      `Hi,\n\nThanks for your suggestion to AI Advocate:\n\n"${(item.text || "").slice(0, 500)}"\n\n— The AI Advocate team`;
    const sEnc = encodeURIComponent(subject);
    const bEnc = encodeURIComponent(body);
    let url;
    switch (mailProvider) {
      case "zoho":
        url = `https://mail.zoho.com/zm/#compose?to=${encodeURIComponent(to)}&subject=${sEnc}&body=${bEnc}`;
        break;
      case "gmail":
        url = `https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(to)}&su=${sEnc}&body=${bEnc}`;
        break;
      case "outlook":
        url = `https://outlook.office.com/mail/deeplink/compose?to=${encodeURIComponent(to)}&subject=${sEnc}&body=${bEnc}`;
        break;
      default:
        url = `mailto:${to}?subject=${sEnc}&body=${bEnc}`;
    }
    // Open in a new tab for webmail providers so the inbox stays open.
    if (mailProvider === "zoho" || mailProvider === "gmail" || mailProvider === "outlook") {
      window.open(url, "_blank", "noopener,noreferrer");
    } else {
      window.location.href = url;
    }
  };

  const copyEmail = async (item) => {
    try {
      await navigator.clipboard.writeText(item.user_email || "");
      aaToast("Email copied", "success");
    } catch { aaToast("Copy failed", "error"); }
  };

  return (
    <div data-testid="admin-suggestions-card" style={{
      background: "var(--bg-card)", border: "1px solid var(--gold-deep)",
      borderRadius: 14, padding: 16, marginBottom: 12,
    }}>
      <button onClick={() => setExpanded(e => !e)} data-testid="admin-suggestions-toggle"
              style={{ display: "flex", justifyContent: "space-between", alignItems: "center",
                       width: "100%", background: "transparent", border: "none", color: "var(--text)",
                       cursor: "pointer", padding: 0 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 14, letterSpacing: "0.04em" }}>
            📬 Suggestions Inbox
          </span>
          {openCount > 0 && (
            <span style={{ background: "#ef4444", color: "#fff", borderRadius: 999, padding: "2px 8px",
                           fontSize: 11, fontWeight: 700 }}>{openCount} new</span>
          )}
        </div>
        <span style={{ color: "var(--gold-soft)", fontSize: 12 }}>{expanded ? "▾" : "▸"}</span>
      </button>

      {expanded && (
        <div style={{ marginTop: 14 }}>
          {/* Reply-with selector — persisted to localStorage. */}
          <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 10, fontSize: 11, color: "var(--text-muted)" }}>
            <span>Reply with:</span>
            <select data-testid="admin-sugg-mail-provider"
                    value={mailProvider}
                    onChange={(e) => setMailProvider(e.target.value)}
                    style={{ background: "var(--bg-card)", color: "var(--text)",
                             border: "1px solid var(--line)", borderRadius: 6,
                             padding: "4px 8px", fontSize: 11 }}>
              <option value="zoho">Zoho Mail (web)</option>
              <option value="gmail">Gmail (web)</option>
              <option value="outlook">Outlook (web)</option>
              <option value="system">System default (mailto)</option>
            </select>
          </div>

          <div style={{ display: "flex", gap: 6, marginBottom: 12 }}>
            {["open", "resolved", "all"].map(f => (
              <button key={f} data-testid={`admin-sugg-filter-${f}`}
                      onClick={() => setFilter(f)}
                      style={{ flex: 1, padding: "6px 10px",
                               background: filter === f ? "var(--gold)" : "transparent",
                               color: filter === f ? "#1a1300" : "var(--text)",
                               border: "1px solid " + (filter === f ? "var(--gold)" : "var(--line)"),
                               borderRadius: 8, fontSize: 11, fontWeight: 600, cursor: "pointer",
                               textTransform: "capitalize" }}>{f}</button>
            ))}
          </div>

          {busy && <div style={{ color: "var(--text-muted)", fontSize: 12, textAlign: "center", padding: 12 }}>Loading…</div>}
          {!busy && items.length === 0 && (
            <div style={{ color: "var(--text-muted)", fontSize: 12, textAlign: "center", padding: 18 }}>
              {filter === "open" ? "Inbox zero — no open suggestions." : `No ${filter} suggestions yet.`}
            </div>
          )}

          {items.map(item => (
            <div key={item.id} data-testid={`admin-sugg-${item.id}`}
                 style={{ background: "rgba(0,0,0,0.4)", border: "1px solid var(--line)",
                          borderRadius: 10, padding: 12, marginBottom: 8,
                          opacity: item.resolved_at ? 0.55 : 1 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8, marginBottom: 6 }}>
                <button onClick={() => copyEmail(item)}
                        data-testid={`admin-sugg-copy-email-${item.id}`}
                        style={{ background: "transparent", border: "none", color: "var(--gold-soft)",
                                 fontSize: 11, fontWeight: 600, cursor: "pointer", padding: 0,
                                 textDecoration: "underline dotted" }}
                        title="Click to copy email">
                  {item.user_email || "(anonymous)"}
                </button>
                <span style={{ color: "var(--text-muted)", fontSize: 10 }}>
                  {item.created_at ? new Date(item.created_at).toLocaleString(document.documentElement.lang || "en-GB") : ""}
                </span>
              </div>
              <div style={{ color: "var(--text)", fontSize: 13, lineHeight: 1.4, marginBottom: 8, whiteSpace: "pre-wrap" }}>
                {item.text}
              </div>
              {item.resolved_at && (
                <div style={{ color: "#86efac", fontSize: 10, marginBottom: 6 }}>
                  ✓ Resolved by {item.resolved_by || "admin"} on {new Date(item.resolved_at).toLocaleDateString()}
                </div>
              )}
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                <button data-testid={`admin-sugg-resolve-${item.id}`}
                        disabled={busy}
                        onClick={() => toggleResolved(item)}
                        style={{ flex: "1 1 auto", padding: "6px 10px", fontSize: 11,
                                 background: item.resolved_at ? "transparent" : "var(--gold)",
                                 color: item.resolved_at ? "var(--text)" : "#1a1300",
                                 border: "1px solid " + (item.resolved_at ? "var(--line)" : "var(--gold)"),
                                 borderRadius: 8, cursor: "pointer", fontWeight: 600 }}>
                  {item.resolved_at ? "Reopen" : "Mark resolved"}
                </button>
                {item.user_email && (
                  <button data-testid={`admin-sugg-reply-${item.id}`}
                          onClick={() => replyViaEmail(item)}
                          style={{ padding: "6px 10px", fontSize: 11, background: "transparent",
                                   color: "var(--gold)", border: "1px solid var(--gold-deep)",
                                   borderRadius: 8, cursor: "pointer" }}>
                    Reply
                  </button>
                )}
                <button data-testid={`admin-sugg-delete-${item.id}`}
                        disabled={busy}
                        onClick={() => removeItem(item)}
                        style={{ padding: "6px 10px", fontSize: 11, background: "transparent",
                                 color: "#fca5a5", border: "1px solid #7f1d1d",
                                 borderRadius: 8, cursor: "pointer" }}>
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}


// 📄 AdminSolicitorBriefCard — one-tap download of the pre-launch legal-review
// brief PDF that you send to your UK solicitor. Regenerated server-side on
// every download so the date is always current.
function AdminSolicitorBriefCard({ lang }) {
  const [busy, setBusy] = useState(false);
  const [busyFounder, setBusyFounder] = useState(false);
  const [busyAgr, setBusyAgr] = useState(false);
  const [agrFirm, setAgrFirm] = useState("");
  const [agrSra, setAgrSra] = useState("");
  const [agrAddress, setAgrAddress] = useState("");
  const [agrContact, setAgrContact] = useState("");
  const [agrEmail, setAgrEmail] = useState("");

  // ⭐ Founding Firm Agreement — e-sign flow state
  const [aaSignature, setAaSignature] = useState("");          // base64 data URL of the founder's drawn signature
  const [sendingAgr, setSendingAgr] = useState(false);
  const [agreements, setAgreements] = useState([]);             // list of sent / signed agreements
  const sigCanvasRef = useRef(null);
  const sigDrawingRef = useRef(false);
  const sigLastRef = useRef(null);

  // Inline tiny signature pad — keeps the dependency footprint at zero.
  useEffect(() => {
    const cv = sigCanvasRef.current; if (!cv) return;
    const ctx = cv.getContext("2d");
    const dpr = window.devicePixelRatio || 1;
    cv.width = 460 * dpr; cv.height = 110 * dpr;
    cv.style.width = "460px"; cv.style.height = "110px";
    ctx.scale(dpr, dpr);
    ctx.strokeStyle = "#1a1a1a";
    ctx.lineWidth = 2; ctx.lineCap = "round"; ctx.lineJoin = "round";
  }, []);
  const sigPos = (e) => {
    const cv = sigCanvasRef.current; const r = cv.getBoundingClientRect();
    const t = e.touches ? e.touches[0] : e;
    return { x: t.clientX - r.left, y: t.clientY - r.top };
  };
  const sigStart = (e) => { e.preventDefault(); sigDrawingRef.current = true; sigLastRef.current = sigPos(e); };
  const sigMove = (e) => {
    if (!sigDrawingRef.current) return;
    e.preventDefault();
    const p = sigPos(e);
    const ctx = sigCanvasRef.current.getContext("2d");
    ctx.beginPath(); ctx.moveTo(sigLastRef.current.x, sigLastRef.current.y); ctx.lineTo(p.x, p.y); ctx.stroke();
    sigLastRef.current = p;
  };
  const sigEnd = () => {
    if (!sigDrawingRef.current) return;
    sigDrawingRef.current = false;
    if (sigCanvasRef.current) setAaSignature(sigCanvasRef.current.toDataURL("image/png"));
  };
  const sigClear = () => {
    const cv = sigCanvasRef.current; if (!cv) return;
    const ctx = cv.getContext("2d"); ctx.clearRect(0, 0, cv.width, cv.height);
    setAaSignature("");
  };

  const loadAgreements = async () => {
    try {
      const { data } = await api.get("/admin/firm-agreements");
      setAgreements(data.agreements || []);
    } catch (e) { /* no-op */ }
  };
  useEffect(() => { loadAgreements(); }, []);

  const sendForSignature = async () => {
    if (!agrFirm || !agrContact || !agrEmail) {
      aaToast("Firm name, contact and email are required to send for signature", "error"); return;
    }
    if (!aaSignature) {
      aaToast("Please draw your signature before sending", "error"); return;
    }
    setSendingAgr(true);
    try {
      // 🌟 Persist this signature as the default so auto-Founding-Firm-Agreements
      // can be triggered on every new firm signup without the admin having to draw
      // it again. Backend stores in app_settings.founder_signature.
      try { await api.post("/admin/founder-signature", { data_url: aaSignature }); } catch (e) { /* non-fatal */ }
      const { data } = await api.post("/admin/firm-agreements/send", {
        firm_name: agrFirm, sra: agrSra, address: agrAddress,
        contact_name: agrContact, contact_email: agrEmail,
        aa_signature_data_url: aaSignature,
      });
      aaToast(`Sent! Signing link emailed to ${agrEmail}`, "success");
      // Copy link to clipboard for convenience
      try { await navigator.clipboard.writeText(data.signing_url); aaToast("Signing link also copied to clipboard", "info"); } catch (e) { /* no-op */ }
      // Reset & reload list
      setAgrFirm(""); setAgrSra(""); setAgrAddress(""); setAgrContact(""); setAgrEmail("");
      sigClear();
      loadAgreements();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Send failed", "error");
    } finally { setSendingAgr(false); }
  };

  const download = async () => {
    setBusy(true);
    try {
      const r = await api.get("/admin/solicitor-brief.pdf", { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([r.data], { type: "application/pdf" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = "AI_Advocate_Solicitor_Brief.pdf";
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      aaToast("Solicitor brief downloaded", "success");
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Download failed", "error");
    } finally { setBusy(false); }
  };

  const downloadFounderBriefing = async () => {
    setBusyFounder(true);
    try {
      const r = await api.get("/admin/founder-briefing.pdf", { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([r.data], { type: "application/pdf" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = "AI_Advocate_Founder_Briefing.pdf";
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      aaToast("Founder briefing downloaded", "success");
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Download failed", "error");
    } finally { setBusyFounder(false); }
  };

  return (
    <div data-testid="admin-solicitor-brief-card" style={{
      background: "var(--bg-card)", border: "1px solid var(--gold-deep)",
      borderRadius: 14, padding: 16, marginBottom: 12,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
        <span style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 14, letterSpacing: "0.04em" }}>
          📄 Solicitor Brief
        </span>
      </div>
      <p style={{ fontSize: 12, color: "var(--text-dim)", margin: "0 0 12px", lineHeight: 1.5 }}>
        Ready-to-send PDF to email your UK solicitor for the pre-launch legal opinion (Terms, Privacy Policy, DPIA sign-off, UPL compliance).
      </p>
      <button data-testid="admin-download-solicitor-brief"
              disabled={busy}
              onClick={download}
              className="btn-gold w-full"
              style={{ fontSize: 13 }}>
        {busy ? <span className="spinner" /> : "⬇️ Download brief (PDF)"}
      </button>

      <div style={{ marginTop: 14, paddingTop: 14, borderTop: "1px solid var(--line)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
          <span style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 14, letterSpacing: "0.04em" }}>
            🎯 Founder Briefing
          </span>
        </div>
        <p style={{ fontSize: 12, color: "var(--text-dim)", margin: "0 0 12px", lineHeight: 1.5 }}>
          Everything you need to confidently pitch AI Advocate in client meetings — features, pricing, tech stack, automation honesty, talking points, tough-question cheat sheet.
        </p>
        <button data-testid="admin-download-founder-briefing"
                disabled={busyFounder}
                onClick={downloadFounderBriefing}
                className="btn-gold w-full"
                style={{ fontSize: 13 }}>
          {busyFounder ? <span className="spinner" /> : "⬇️ Download founder briefing (PDF)"}
        </button>
      </div>

      <div style={{ marginTop: 14, paddingTop: 14, borderTop: "1px solid var(--line)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
          <span style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 14, letterSpacing: "0.04em" }}>
            ⭐ Founding Firm Agreement
          </span>
        </div>
        <p style={{ fontSize: 12, color: "var(--text-dim)", margin: "0 0 10px", lineHeight: 1.5 }}>
          One-page lifetime-£199 contract to send each of the first 20 founding firms. Fill in their details below or leave blank for a template.
        </p>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <input data-testid="agr-firm-name" placeholder="Firm name"
                 value={agrFirm} onChange={(e) => setAgrFirm(e.target.value)}
                 style={{ padding: 8, borderRadius: 6, border: "1px solid var(--line)", background: "var(--bg-2)", color: "var(--text)", fontSize: 12 }} />
          <input data-testid="agr-sra" placeholder="SRA number"
                 value={agrSra} onChange={(e) => setAgrSra(e.target.value)}
                 style={{ padding: 8, borderRadius: 6, border: "1px solid var(--line)", background: "var(--bg-2)", color: "var(--text)", fontSize: 12 }} />
          <input data-testid="agr-address" placeholder="Firm address" style={{ gridColumn: "1 / -1", padding: 8, borderRadius: 6, border: "1px solid var(--line)", background: "var(--bg-2)", color: "var(--text)", fontSize: 12 }}
                 value={agrAddress} onChange={(e) => setAgrAddress(e.target.value)} />
          <input data-testid="agr-contact" placeholder="Primary contact (Name, Job Title)"
                 value={agrContact} onChange={(e) => setAgrContact(e.target.value)}
                 style={{ padding: 8, borderRadius: 6, border: "1px solid var(--line)", background: "var(--bg-2)", color: "var(--text)", fontSize: 12 }} />
          <input data-testid="agr-email" placeholder="Firm email"
                 value={agrEmail} onChange={(e) => setAgrEmail(e.target.value)}
                 style={{ padding: 8, borderRadius: 6, border: "1px solid var(--line)", background: "var(--bg-2)", color: "var(--text)", fontSize: 12 }} />
        </div>

        {/* ✍️ Founder signature canvas — drawn once per firm, embedded in the PDF when sent */}
        <div style={{ background: "rgba(247,201,72,0.04)", border: "1px dashed var(--gold-deep)", borderRadius: 8, padding: 10, marginBottom: 10 }}>
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 6, fontWeight: 600 }}>
            Your signature (Samuel Malick) — draw with mouse or finger:
          </div>
          <div style={{ position: "relative", display: "inline-block" }}>
            <canvas ref={sigCanvasRef}
                    onMouseDown={sigStart} onMouseMove={sigMove} onMouseUp={sigEnd} onMouseLeave={sigEnd}
                    onTouchStart={sigStart} onTouchMove={sigMove} onTouchEnd={sigEnd}
                    style={{ background: "#fff", border: "1px solid var(--gold-deep)", borderRadius: 6, touchAction: "none", cursor: "crosshair", display: "block", maxWidth: "100%" }}
                    data-testid="admin-aa-signature-canvas" />
            <button type="button" onClick={sigClear} data-testid="admin-aa-signature-clear"
                    style={{ position: "absolute", top: 4, right: 4, background: "rgba(0,0,0,0.04)", color: "#888", border: "1px solid #ddd", borderRadius: 4, padding: "2px 6px", fontSize: 10, cursor: "pointer" }}>
              Clear
            </button>
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
          <button data-testid="admin-send-founding-agreement"
                  disabled={sendingAgr || !aaSignature}
                  onClick={sendForSignature}
                  className="btn-gold"
                  style={{ fontSize: 13 }}>
            {sendingAgr ? <span className="spinner" /> : "📧 Send for e-signature"}
          </button>
          <button data-testid="admin-download-founding-agreement"
                  disabled={busyAgr}
                  onClick={async () => {
                  setBusyAgr(true);
                  try {
                    const params = new URLSearchParams();
                    if (agrFirm) params.set("firm_name", agrFirm);
                    if (agrSra) params.set("sra", agrSra);
                    if (agrAddress) params.set("address", agrAddress);
                    if (agrContact) params.set("contact", agrContact);
                    if (agrEmail) params.set("email", agrEmail);
                    const r = await api.get(`/admin/founding-firm-agreement.pdf?${params.toString()}`, { responseType: "blob" });
                    const url = window.URL.createObjectURL(new Blob([r.data], { type: "application/pdf" }));
                    const a = document.createElement("a");
                    a.href = url;
                    a.download = `AI_Advocate_Founding_Firm_Agreement_${(agrFirm || "Template").replace(/\s/g, "_")}.pdf`;
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                    window.URL.revokeObjectURL(url);
                    aaToast("Founding firm agreement downloaded", "success");
                  } catch (e) {
                    aaToast(e?.response?.data?.detail || "Download failed", "error");
                  } finally { setBusyAgr(false); }
                }}
                  className="btn-ghost"
                  style={{ fontSize: 12 }}>
            {busyAgr ? <span className="spinner" /> : "⬇️ Or download unsigned"}
          </button>
        </div>

        {/* 📋 Sent agreements status list */}
        {agreements.length > 0 && (
          <div data-testid="firm-agreements-list" style={{ marginTop: 12, paddingTop: 10, borderTop: "1px solid var(--line)" }}>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 6, fontWeight: 600, letterSpacing: "0.04em" }}>
              SENT AGREEMENTS ({agreements.length})
            </div>
            <div style={{ maxHeight: 160, overflowY: "auto" }}>
              {agreements.map(a => (
                <div key={a.token} data-testid={`firm-agreement-row-${a.token.slice(0,8)}`}
                     style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "6px 8px", borderRadius: 6, marginBottom: 4, background: a.status === "signed" ? "rgba(74,222,128,0.08)" : "rgba(247,201,72,0.04)", fontSize: 12 }}>
                  <div style={{ flex: 1, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis" }}>
                    <div style={{ color: "var(--text)", fontWeight: 600 }}>{a.firm_name}</div>
                    <div style={{ color: "var(--text-muted)", fontSize: 10.5 }}>{a.contact_email} · {(a.sent_at || "").slice(0, 10)}</div>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <span style={{
                      padding: "2px 7px", borderRadius: 999, fontSize: 10, fontWeight: 700, letterSpacing: "0.04em",
                      background: a.status === "signed" ? "#16a34a" : "#b8860b", color: "#fff",
                    }}>{a.status === "signed" ? "SIGNED" : "PENDING"}</span>
                    {a.status !== "signed" && (
                      <button data-testid={`firm-agreement-resend-${a.token.slice(0,8)}`}
                              onClick={async () => {
                                try {
                                  await api.post(`/admin/firm-agreements/${a.token}/resend`);
                                  aaToast(`Reminder re-sent to ${a.contact_email}`, "success");
                                } catch (e) {
                                  aaToast(e?.response?.data?.detail || "Resend failed", "error");
                                }
                              }}
                              title="Resend signing link"
                              style={{ background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 6, padding: "2px 8px", fontSize: 10.5, cursor: "pointer", fontWeight: 600 }}>
                        Resend
                      </button>
                    )}
                    {a.status === "signed" && (
                      <button data-testid={`firm-agreement-revoke-${a.token.slice(0,8)}`}
                              onClick={async () => {
                                const ok = await aaConfirm({
                                  title: "Revoke this firm's trial?",
                                  message: `Cancel the lifetime Premium trial for ${a.firm_name} (${a.contact_email})?\n\n⚠️ Note: this only removes their portal trial — if they're paying via Stripe, you must cancel the Stripe subscription separately (Dashboard → Subscriptions). They will NOT receive an automatic email.`,
                                  confirmLabel: "Revoke trial",
                                  cancelLabel: "Cancel",
                                  danger: true,
                                });
                                if (!ok) return;
                                try {
                                  await api.post("/admin/firms/uncomp", {
                                    email: a.contact_email, days: 1, tier: "featured",
                                    reason: `Founder revoked — Founding Firm Agreement ${a.token.slice(0,8)}`,
                                  });
                                  aaToast(`Trial revoked for ${a.firm_name}`, "success");
                                } catch (e) {
                                  aaToast(e?.response?.data?.detail || "Revoke failed", "error");
                                }
                              }}
                              title="Revoke the firm's trial (this firm only)"
                              style={{ background: "transparent", border: "1px solid #7f1d1d", color: "#fca5a5", borderRadius: 6, padding: "2px 8px", fontSize: 10.5, cursor: "pointer", fontWeight: 600 }}>
                        Revoke
                      </button>
                    )}
                    <button data-testid={`firm-agreement-delete-${a.token.slice(0,8)}`}
                            onClick={async () => {
                              const ok = await aaConfirm({
                                title: "Delete this agreement?",
                                message: `Permanently delete the agreement for ${a.firm_name}? ${a.status === "signed" ? "Note: this does NOT remove the firm's lifetime trial — revoke that separately from the Firm Trial list." : ""}`,
                                confirmLabel: "Delete",
                                cancelLabel: "Cancel",
                                danger: true,
                              });
                              if (!ok) return;
                              try {
                                await api.delete(`/admin/firm-agreements/${a.token}`);
                                aaToast(`Agreement for ${a.firm_name} deleted`, "info");
                                loadAgreements();
                              } catch (e) {
                                aaToast(e?.response?.data?.detail || "Delete failed", "error");
                              }
                            }}
                            title="Delete this agreement"
                            style={{ background: "transparent", border: "1px solid #dc2626", color: "#fca5a5", borderRadius: 6, padding: "2px 8px", fontSize: 10.5, cursor: "pointer", fontWeight: 600 }}>
                      Delete
                    </button>
                    <a href={`/firm-sign/${a.token}`} target="_blank" rel="noreferrer"
                       style={{ color: "var(--gold)", fontSize: 11, textDecoration: "none" }} title="Open signing page">↗</a>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// =============================== ADMIN — ERROR BOUNDARY ===============================
// Wraps the owner-only admin cards so that a runtime crash in ANY one card never
// blanks the Settings modal for the founder. Shows a small recoverable banner
// with the error message + a "Retry" button.
class AdminSafeBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { err: null };
  }
  static getDerivedStateFromError(err) {
    return { err };
  }
  componentDidCatch(err, info) {
    // Surface to Sentry if it's on; safe no-op otherwise.
    try {
      // eslint-disable-next-line no-console
      console.error("[AdminSafeBoundary]", err, info?.componentStack);
    } catch (e) { /* no-op */ }
  }
  retry = () => this.setState({ err: null });
  render() {
    if (this.state.err) {
      return (
        <div data-testid="admin-cards-error-boundary"
             style={{ background: "rgba(239,68,68,0.06)", border: "1px solid rgba(239,68,68,0.4)",
                      borderRadius: 12, padding: 14, marginBottom: 12 }}>
          <div style={{ color: "#fca5a5", fontSize: 13, fontWeight: 700, marginBottom: 6 }}>
            ⚠ Admin panel hit an unexpected error
          </div>
          <div style={{ color: "var(--text-dim)", fontSize: 11.5, marginBottom: 10, lineHeight: 1.5 }}>
            One of the owner-only cards crashed — your Settings menu is still safe to use.
            <div style={{ marginTop: 6, fontFamily: "monospace", fontSize: 10.5,
                          color: "var(--text-muted)", wordBreak: "break-word" }}>
              {String(this.state.err?.message || this.state.err).slice(0, 240)}
            </div>
          </div>
          <button onClick={this.retry} data-testid="admin-cards-retry"
                  style={{ background: "var(--gold)", border: "none", color: "#1a1300",
                           padding: "6px 14px", borderRadius: 8, fontSize: 12, fontWeight: 700,
                           cursor: "pointer" }}>
            Retry
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}



// =============================== PRIVACY — DELETE ANALYTICS DATA ===============================
// UK GDPR Art. 17 "Right to erasure" applied to PostHog + Sentry data.
// • Calls backend which wipes the user's PostHog person + events (best-effort).
// • Client-side: resets PostHog distinct_id and flips local opt-outs to on.
function DeleteAnalyticsDataRow({ lang }) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);

  const doDelete = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/privacy/delete-analytics-data");
      try { resetAnalytics(); } catch (e) { /* no-op */ }
      try {
        localStorage.setItem("aa_analytics_off", "1");
        localStorage.setItem("aa_crash_off", "1");
        window.__aa_analytics_off = true;
      } catch (e) { /* no-op */ }
      setDone(data);
      setConfirming(false);
      aaToast("Your analytics data has been deleted.", "success");
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Couldn't complete the deletion. Please try again.", "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div data-testid="privacy-delete-analytics-row" style={{ padding: 12, borderTop: "1px solid var(--line)" }}>
      {!confirming && !done && (
        <>
          <button data-testid="privacy-delete-analytics-btn" onClick={() => setConfirming(true)}
                  style={{ background: "transparent", border: "1px solid #fca5a5",
                           color: "#fca5a5", padding: "8px 14px", borderRadius: 8,
                           fontSize: 12.5, cursor: "pointer", fontWeight: 600 }}>
            🗑 Delete all my analytics data
          </button>
          <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 6, lineHeight: 1.5 }}>
            Permanently removes every product-analytics event we hold for you. Stops all future tracking too.
            Does not delete your AI Advocate account — use "Delete account" below for that.
          </div>
        </>
      )}

      {confirming && (
        <div style={{ background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.45)",
                      borderRadius: 10, padding: 12 }}>
          <div style={{ color: "#fca5a5", fontSize: 13, fontWeight: 700, marginBottom: 6 }}>
            Permanently delete your analytics data?
          </div>
          <div style={{ color: "var(--text-dim)", fontSize: 12, marginBottom: 12, lineHeight: 1.5 }}>
            We will:
            <ul style={{ margin: "6px 0 0 18px", padding: 0 }}>
              <li>Delete every PostHog event linked to your account.</li>
              <li>Reset your anonymous tracking ID on this device.</li>
              <li>Switch off analytics + crash reporting from now on.</li>
            </ul>
            This cannot be undone. Your account, files, chats and case notes are untouched.
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <button data-testid="privacy-delete-analytics-confirm" onClick={doDelete} disabled={busy}
                    style={{ background: "#ef4444", border: "none", color: "#fff",
                             padding: "8px 16px", borderRadius: 8, fontSize: 12.5,
                             fontWeight: 700, cursor: busy ? "default" : "pointer", flex: 1 }}>
              {busy ? "Deleting…" : "Yes, delete it"}
            </button>
            <button data-testid="privacy-delete-analytics-cancel" onClick={() => setConfirming(false)}
                    disabled={busy} style={{ background: "transparent", border: "1px solid var(--line)",
                                              color: "var(--text)", padding: "8px 16px", borderRadius: 8,
                                              fontSize: 12.5, cursor: "pointer" }}>
              Cancel
            </button>
          </div>
        </div>
      )}

      {done && (
        <div data-testid="privacy-delete-analytics-done"
             style={{ background: "rgba(34,197,94,0.08)", border: "1px solid rgba(34,197,94,0.4)",
                      borderRadius: 10, padding: 12 }}>
          <div style={{ color: "#86efac", fontSize: 13, fontWeight: 700, marginBottom: 6 }}>
            ✓ Done — your analytics data is gone.
          </div>
          <div style={{ color: "var(--text-dim)", fontSize: 11.5, lineHeight: 1.6 }}>
            <div>• PostHog: <strong>{done.posthog?.status}</strong>
              {typeof done.posthog?.persons_deleted === "number"
                  ? ` (${done.posthog.persons_deleted} record${done.posthog.persons_deleted === 1 ? "" : "s"} removed)`
                  : ""}
            </div>
            <div>• Sentry: per-user delete must be requested via Sentry support — we've logged your request and will action it within 30 days.</div>
            <div>• Future tracking: switched off on this device.</div>
          </div>
        </div>
      )}
    </div>
  );
}



// =============================== ADMIN — FOUNDER COST DASHBOARD ===============================
// Admin-only. Aggregated, never per-user. Shows MRR by tier, 30-day Stripe gross/net,
// estimated LLM burn, per-feature cost, and net margin %. Refresh on demand.
function AdminFounderFinanceCard() {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");

  const load = async () => {
    setBusy(true); setErr("");
    try {
      const { data: r } = await api.get("/admin/founder-finance");
      setData(r);
    } catch (e) {
      setErr(e?.response?.data?.detail || "Couldn't load founder finance");
    } finally { setBusy(false); }
  };

  const fmt = n => `£${Number(n || 0).toFixed(2)}`;
  const m = data?.margin || {};
  const marginGreen = (m.net_margin_pct || 0) >= 70;

  return (
    <div data-testid="admin-founder-finance-card" style={{
      background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12,
    }}>
      <button onClick={() => { setOpen(o => !o); if (!data) load(); }} data-testid="admin-founder-finance-toggle"
              style={{ display: "flex", alignItems: "center", justifyContent: "space-between", width: "100%",
                       background: "transparent", border: "none", padding: 0, cursor: "pointer", color: "var(--gold)" }}>
        <span style={{ fontWeight: 700, fontSize: 14 }}>
          💷 Founder cost dashboard
          {data && (
            <span style={{ marginLeft: 8, fontSize: 11, padding: "2px 8px", borderRadius: 999,
                           background: marginGreen ? "rgba(34,197,94,0.18)" : "rgba(239,68,68,0.18)",
                           color: marginGreen ? "#86efac" : "#fca5a5", fontWeight: 700 }}>
              {fmt(m.net_30d)} net · {m.net_margin_pct}% margin (30d)
            </span>
          )}
        </span>
        <span style={{ color: "var(--text-dim)" }}>{open ? "▾" : "▸"}</span>
      </button>

      {open && (
        <div style={{ marginTop: 14 }}>
          <div style={{ fontSize: 12, color: "var(--text-dim)", marginBottom: 10, lineHeight: 1.55 }}>
            Aggregated only — no per-user spending shown. LLM costs are estimates;
            real spend visible in your <b>Emergent Universal Key</b> balance.
          </div>

          <button onClick={load} disabled={busy} data-testid="admin-founder-finance-refresh"
                  style={{ background: "var(--gold)", border: "none", color: "#1a1300",
                           padding: "7px 14px", borderRadius: 8, fontSize: 12.5, fontWeight: 700,
                           cursor: busy ? "default" : "pointer", marginBottom: 12 }}>
            {busy ? "Refreshing…" : data ? "Refresh" : "Load"}
          </button>

          {err && <div style={{ color: "#fca5a5", fontSize: 12, marginBottom: 8 }}>{err}</div>}

          {data && (
            <>
              {/* 💷 LIVE 24h LLM SPEND — auto-refreshes; red banner if over budget */}
              <LiveLLMSpendStrip />

              {/* HERO — net margin */}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 12 }}>
                <KPIBox label="Gross revenue (30d)" value={fmt(m.gross_30d)} />
                <KPIBox label="Net (30d)" value={fmt(m.net_30d)} accent={marginGreen ? "green" : "red"} />
                <KPIBox label="MRR" value={fmt(data.mrr_total)} />
                <KPIBox label="Net margin" value={`${m.net_margin_pct}%`} accent={marginGreen ? "green" : "red"} />
              </div>

              {/* TIER MIX */}
              <div style={{ fontSize: 11, color: "var(--gold)", letterSpacing: "0.08em", textTransform: "uppercase", marginTop: 6, marginBottom: 6 }}>Tier mix · {data.users_total} users</div>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12, marginBottom: 14 }}>
                <thead>
                  <tr style={{ color: "var(--text-dim)" }}>
                    <th style={{ textAlign: "left", padding: "4px 6px" }}>Tier</th>
                    <th style={{ textAlign: "right", padding: "4px 6px" }}>Users</th>
                    <th style={{ textAlign: "right", padding: "4px 6px" }}>MRR</th>
                  </tr>
                </thead>
                <tbody>
                  {data.tiers.map(t => (
                    <tr key={t.tier} style={{ borderTop: "1px solid var(--line)" }}>
                      <td style={{ padding: "4px 6px", color: "var(--text)" }}>{t.tier}</td>
                      <td style={{ padding: "4px 6px", textAlign: "right", color: "var(--text)" }}>{t.count}</td>
                      <td style={{ padding: "4px 6px", textAlign: "right", color: "var(--text)" }}>{fmt(t.mrr)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {/* COST BREAKDOWN */}
              <div style={{ fontSize: 11, color: "var(--gold)", letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 6 }}>30-day cost breakdown</div>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12, marginBottom: 14 }}>
                <tbody>
                  <tr style={{ borderTop: "1px solid var(--line)" }}>
                    <td style={{ padding: "4px 6px", color: "var(--text-dim)" }}>Stripe fees (1.5% + 20p)</td>
                    <td style={{ padding: "4px 6px", textAlign: "right", color: "var(--text)" }}>– {fmt(m.stripe_fees)}</td>
                  </tr>
                  <tr style={{ borderTop: "1px solid var(--line)" }}>
                    <td style={{ padding: "4px 6px", color: "var(--text-dim)" }}>LLM (Emergent Universal Key)</td>
                    <td style={{ padding: "4px 6px", textAlign: "right", color: "var(--text)" }}>– {fmt(m.llm_cost)}</td>
                  </tr>
                  <tr style={{ borderTop: "1px solid var(--line)" }}>
                    <td style={{ padding: "4px 6px", color: "var(--text-dim)" }}>Hosting (Emergent flat)</td>
                    <td style={{ padding: "4px 6px", textAlign: "right", color: "var(--text)" }}>– {fmt(m.hosting)}</td>
                  </tr>
                  <tr style={{ borderTop: "1px solid var(--gold-deep)", background: "rgba(247,201,72,0.04)" }}>
                    <td style={{ padding: "6px 6px", color: "var(--gold)", fontWeight: 700 }}>Net (30d)</td>
                    <td style={{ padding: "6px 6px", textAlign: "right", color: "var(--gold)", fontWeight: 700 }}>{fmt(m.net_30d)}</td>
                  </tr>
                </tbody>
              </table>

              {/* TOP COSTLY FEATURES */}
              <div style={{ fontSize: 11, color: "var(--gold)", letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 6 }}>Top LLM-burn features (30d)</div>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12, marginBottom: 8 }}>
                <thead>
                  <tr style={{ color: "var(--text-dim)" }}>
                    <th style={{ textAlign: "left", padding: "4px 6px" }}>Feature</th>
                    <th style={{ textAlign: "right", padding: "4px 6px" }}>Calls</th>
                    <th style={{ textAlign: "right", padding: "4px 6px" }}>Est. cost</th>
                  </tr>
                </thead>
                <tbody>
                  {data.top_costly_features.map(f => (
                    <tr key={f.feature} style={{ borderTop: "1px solid var(--line)" }}>
                      <td style={{ padding: "4px 6px", color: "var(--text)" }}>{f.feature}</td>
                      <td style={{ padding: "4px 6px", textAlign: "right", color: "var(--text)" }}>{f.calls_30d}</td>
                      <td style={{ padding: "4px 6px", textAlign: "right", color: "var(--text)" }}>{fmt(f.est_cost_gbp)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {/* ONE-OFF REVENUE */}
              {(data.oneoff_30d.sanity_checks.count + data.oneoff_30d.doc_packs.count) > 0 && (
                <>
                  <div style={{ fontSize: 11, color: "var(--gold)", letterSpacing: "0.08em", textTransform: "uppercase", marginTop: 10, marginBottom: 6 }}>One-off purchases (30d)</div>
                  <div style={{ fontSize: 12, color: "var(--text)" }}>
                    <div>👩‍⚖ Solicitor Sanity Check (£49): <b>{data.oneoff_30d.sanity_checks.count}</b> · {fmt(data.oneoff_30d.sanity_checks.revenue_gbp)}</div>
                    <div>📎 Doc Pack (£4.99): <b>{data.oneoff_30d.doc_packs.count}</b> · {fmt(data.oneoff_30d.doc_packs.revenue_gbp)}</div>
                  </div>
                </>
              )}

              <div style={{ marginTop: 14, padding: 10, background: "rgba(247,201,72,0.04)", border: "1px solid var(--gold-deep)", borderRadius: 8, fontSize: 10.5, color: "var(--text-dim)", lineHeight: 1.5 }}>
                {data.disclaimer}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}

function KPIBox({ label, value, accent }) {
  const color = accent === "green" ? "#86efac" : accent === "red" ? "#fca5a5" : "var(--gold)";
  return (
    <div style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 10, padding: "10px 12px" }}>
      <div style={{ fontSize: 10, color: "var(--text-dim)", letterSpacing: "0.04em", textTransform: "uppercase" }}>{label}</div>
      <div style={{ fontSize: 18, color, fontWeight: 800, marginTop: 2 }}>{value}</div>
    </div>
  );
}


// =============================== ADMIN — LIVE 24h LLM SPEND STRIP ===============================
// Polls /api/admin/llm-spend?hours=24 every 60s. Shows a green strip when under
// budget and a red banner with the top spender when over. The £30 default budget
// is configurable via backend env var `AA_DAILY_LLM_BUDGET_GBP`.
function LiveLLMSpendStrip() {
  const [data, setData] = useState(null);
  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const { data: r } = await api.get("/admin/llm-spend", { params: { hours: 24 } });
        if (!cancelled) setData(r);
      } catch { /* fail silently — strip just doesn't render */ }
    };
    load();
    const id = setInterval(load, 60 * 1000);
    return () => { cancelled = true; clearInterval(id); };
  }, []);
  if (!data) return null;
  const over = data.over_threshold;
  const topSpender = (data.top_users || [])[0];
  const fmt = n => `£${Number(n || 0).toFixed(2)}`;
  const pct = Math.min(100, Math.round((data.total_gbp / Math.max(data.threshold_gbp, 0.01)) * 100));
  return (
    <div data-testid="admin-llm-spend-strip" style={{
      marginBottom: 12, padding: "10px 12px", borderRadius: 10,
      background: over ? "rgba(239,68,68,0.08)" : "rgba(34,197,94,0.06)",
      border: `1px solid ${over ? "#ef4444" : "rgba(34,197,94,0.45)"}`,
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
        <div style={{ fontSize: 12, color: over ? "#fca5a5" : "#86efac", fontWeight: 700 }}>
          {over ? "⚠ Over budget" : "✓ Within budget"} · last 24h
        </div>
        <div style={{ fontSize: 13, color: "var(--text)", fontWeight: 700 }}>
          {fmt(data.total_gbp)} / {fmt(data.threshold_gbp)}
          <span style={{ color: "var(--text-dim)", fontWeight: 400, marginLeft: 8, fontSize: 11 }}>
            ({data.calls} calls · {pct}%)
          </span>
        </div>
      </div>
      <div style={{ marginTop: 6, height: 4, background: "var(--bg-2)", borderRadius: 2, overflow: "hidden" }}>
        <div style={{ width: `${pct}%`, height: "100%",
                      background: over ? "#ef4444" : "#22c55e",
                      transition: "width 0.5s ease" }} />
      </div>
      {over && topSpender && (
        <div style={{ marginTop: 8, fontSize: 11, color: "var(--text-dim)" }}>
          Top spender: <b style={{ color: "var(--text)" }}>{topSpender.email}</b> ({topSpender.tier}) — {fmt(topSpender.spend)} across {topSpender.calls} calls
        </div>
      )}
    </div>
  );
}


// =============================== ADMIN — STRIPE PRICE AUDIT ===============================
// Verifies every STRIPE_PRICE_* env var resolves to the right product + amount in Stripe.
// Run after editing a price ID in .env. Returns 11 rows with ✅ ok / ⚠ mismatch / ❌ error.
function AdminStripePriceAuditCard() {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");

  const run = async () => {
    setBusy(true); setErr("");
    try {
      const { data: r } = await api.get("/admin/stripe-price-audit");
      setData(r);
    } catch (e) {
      setErr(e?.response?.data?.detail || "Couldn't run the audit. Check Stripe API key.");
    } finally {
      setBusy(false);
    }
  };

  const summary = data?.summary || {};
  const allOk = data && summary.mismatch === 0 && summary.missing === 0 && summary.error === 0;

  return (
    <div data-testid="admin-stripe-audit-card" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
      <button onClick={() => setOpen(o => !o)} data-testid="admin-stripe-audit-toggle"
              style={{ display: "flex", alignItems: "center", justifyContent: "space-between", width: "100%",
                       background: "transparent", border: "none", padding: 0, cursor: "pointer", color: "var(--gold)" }}>
        <span style={{ fontWeight: 700, fontSize: 14 }}>
          💰 Stripe price audit
          {data && (
            <span style={{ marginLeft: 8, fontSize: 11, padding: "2px 8px", borderRadius: 999,
                           background: allOk ? "rgba(34,197,94,0.18)" : "rgba(239,68,68,0.18)",
                           color: allOk ? "#86efac" : "#fca5a5", fontWeight: 700 }}>
              {allOk ? `✓ all ${summary.ok} prices match` : `⚠ ${summary.mismatch + summary.error + summary.missing} need attention`}
            </span>
          )}
        </span>
        <span style={{ color: "var(--text-dim)" }}>{open ? "▾" : "▸"}</span>
      </button>

      {open && (
        <div style={{ marginTop: 12 }}>
          <div style={{ fontSize: 12, color: "var(--text-dim)", marginBottom: 10, lineHeight: 1.55 }}>
            Resolves every <code style={{ background: "rgba(247,201,72,0.1)", padding: "1px 5px", borderRadius: 4 }}>STRIPE_PRICE_*</code> env var
            to the live product + amount in Stripe. Run this after editing any price ID — it's the only way to be sure customers
            are being charged the right amount.
          </div>

          <button data-testid="admin-stripe-audit-run" onClick={run} disabled={busy}
                  style={{ background: "var(--gold)", border: "none", color: "#1a1300",
                           padding: "8px 16px", borderRadius: 8, fontSize: 12.5, fontWeight: 700,
                           cursor: busy ? "default" : "pointer" }}>
            {busy ? "Checking Stripe…" : data ? "Re-run audit" : "Run audit"}
          </button>

          {err && <div style={{ color: "#fca5a5", fontSize: 12, marginTop: 8 }}>{err}</div>}

          {data && (
            <div style={{ marginTop: 12, overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                <thead>
                  <tr style={{ color: "var(--gold)", fontWeight: 600, textAlign: "left",
                               borderBottom: "1px solid var(--line)" }}>
                    <th style={{ padding: "6px 6px" }}>Tier</th>
                    <th style={{ padding: "6px 6px" }}>Expected</th>
                    <th style={{ padding: "6px 6px" }}>Actual</th>
                    <th style={{ padding: "6px 6px" }}>Product</th>
                    <th style={{ padding: "6px 6px" }}>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.rows.map((r, i) => {
                    const ok = r.status === "ok";
                    return (
                      <tr key={i} data-testid={`stripe-audit-row-${r.env_var}`} style={{ borderBottom: "1px solid rgba(255,255,255,0.04)" }}>
                        <td style={{ padding: "6px 6px", color: "var(--text)" }}>
                          <div style={{ fontWeight: 600 }}>{r.expected_label}</div>
                          <div style={{ fontSize: 10, color: "var(--text-dim)" }}>{r.env_var}</div>
                        </td>
                        <td style={{ padding: "6px 6px", color: "var(--text-dim)" }}>
                          £{r.expected_gbp?.toFixed(2)}<br />
                          <span style={{ fontSize: 10 }}>{r.expected_interval}</span>
                        </td>
                        <td style={{ padding: "6px 6px", color: ok ? "#86efac" : "#fca5a5", fontWeight: 600 }}>
                          {typeof r.actual_gbp === "number"
                            ? <>£{r.actual_gbp.toFixed(2)}{r.actual_currency && r.actual_currency !== "GBP" ? ` ${r.actual_currency}` : ""}<br />
                                <span style={{ fontSize: 10, fontWeight: 400 }}>{r.actual_interval}</span></>
                            : <span style={{ color: "#fca5a5" }}>—</span>}
                        </td>
                        <td style={{ padding: "6px 6px", color: "var(--text-dim)", fontSize: 11 }}>
                          {r.actual_product_name || "—"}
                        </td>
                        <td style={{ padding: "6px 6px" }}>
                          <span style={{ fontSize: 10.5, padding: "2px 7px", borderRadius: 999, fontWeight: 700,
                                          background: ok ? "rgba(34,197,94,0.18)"
                                                          : r.status === "missing" ? "rgba(148,163,184,0.2)"
                                                          : "rgba(239,68,68,0.18)",
                                          color: ok ? "#86efac"
                                                    : r.status === "missing" ? "#94a3b8"
                                                    : "#fca5a5" }}>
                            {ok ? "✓ OK" : r.status === "missing" ? "MISSING" : r.status === "error" ? "ERROR" : "MISMATCH"}
                          </span>
                          {r.error && <div style={{ fontSize: 10, color: "#fca5a5", marginTop: 4 }}>{r.error}</div>}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>

              <div style={{ marginTop: 12, fontSize: 11, color: "var(--text-dim)", lineHeight: 1.55 }}>
                Summary: <strong style={{ color: "#86efac" }}>{summary.ok} OK</strong>
                {summary.mismatch ? <> · <strong style={{ color: "#fca5a5" }}>{summary.mismatch} mismatch</strong></> : ""}
                {summary.missing ? <> · <strong style={{ color: "#94a3b8" }}>{summary.missing} missing</strong></> : ""}
                {summary.error ? <> · <strong style={{ color: "#fca5a5" }}>{summary.error} error</strong></> : ""}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}


// =============================== ADMIN — FOUNDER SIGNATURE ===============================
// Persists the founder's signature in app_settings so auto-Founding-Firm-Agreements
// fire on every new firm signup (first 20 only).
function AdminFounderSignatureCard() {
  const [state, setState] = useState({ is_set: false, saved_at: null, data_url: "" });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const canvasRef = useRef(null);
  const drawingRef = useRef(false);
  const lastRef = useRef({ x: 0, y: 0 });
  const [hasInk, setHasInk] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/founder-signature");
      setState(data);
    } catch (e) { /* no-op */ }
    finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  useEffect(() => {
    const cv = canvasRef.current; if (!cv) return;
    const ctx = cv.getContext("2d");
    const dpr = window.devicePixelRatio || 1;
    cv.width = 460 * dpr; cv.height = 110 * dpr;
    cv.style.width = "460px"; cv.style.height = "110px";
    ctx.scale(dpr, dpr);
    ctx.strokeStyle = "#1a1a1a"; ctx.lineWidth = 2; ctx.lineCap = "round"; ctx.lineJoin = "round";
  }, []);

  const pos = (e) => { const cv = canvasRef.current; const r = cv.getBoundingClientRect(); const t = e.touches ? e.touches[0] : e; return { x: t.clientX - r.left, y: t.clientY - r.top }; };
  const start = (e) => { e.preventDefault(); drawingRef.current = true; lastRef.current = pos(e); };
  const move = (e) => {
    if (!drawingRef.current) return;
    e.preventDefault();
    const p = pos(e); const ctx = canvasRef.current.getContext("2d");
    ctx.beginPath(); ctx.moveTo(lastRef.current.x, lastRef.current.y); ctx.lineTo(p.x, p.y); ctx.stroke();
    lastRef.current = p;
    setHasInk(true);
  };
  const end = () => { drawingRef.current = false; };
  const clear = () => { const cv = canvasRef.current; if (!cv) return; cv.getContext("2d").clearRect(0,0,cv.width,cv.height); setHasInk(false); };

  const save = async () => {
    if (!hasInk) { aaToast("Please draw your signature first", "error"); return; }
    setBusy(true);
    try {
      const dataUrl = canvasRef.current.toDataURL("image/png");
      await api.post("/admin/founder-signature", { data_url: dataUrl });
      aaToast("Default signature saved. Auto-Founding-Firm-Agreements are now live.", "success");
      await load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Save failed", "error");
    } finally { setBusy(false); }
  };

  const clearSaved = async () => {
    if (!aaConfirm("Clear your saved default signature? New firm signups will no longer auto-receive the Founding Firm Agreement.")) return;
    setBusy(true);
    try {
      await api.delete("/admin/founder-signature");
      aaToast("Default signature cleared. Auto-fire disabled.", "info");
      await load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Clear failed", "error");
    } finally { setBusy(false); }
  };

  return (
    <div data-testid="admin-founder-signature-card" style={{
      background: "var(--bg-card)", border: "1px solid var(--gold-deep)",
      borderRadius: 14, padding: 16, marginBottom: 12,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 6 }}>
        <span style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 14, letterSpacing: "0.04em" }}>
          ✍️ Default founder signature
        </span>
        {state.is_set && <span style={{ fontSize: 10, fontWeight: 700, padding: "2px 8px", borderRadius: 6, background: "rgba(34,197,94,0.15)", color: "#86efac", letterSpacing: "0.04em" }}>AUTO-FIRE ON</span>}
      </div>
      <p style={{ fontSize: 12, color: "var(--text-dim)", margin: "0 0 12px", lineHeight: 1.5 }}>
        Save your signature once. Every new firm signup (until we hit 20) will automatically receive a personalised Founding Firm Agreement to sign — no manual drawing per firm.
      </p>

      {loading ? (
        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Loading…</div>
      ) : state.is_set ? (
        <div style={{ background: "#fff", border: "1px solid var(--line)", borderRadius: 8, padding: 10, marginBottom: 10, textAlign: "center" }}>
          <img src={state.data_url} alt="Saved signature" style={{ maxHeight: 80, maxWidth: "100%" }} data-testid="founder-sig-preview" />
          <div style={{ fontSize: 10, color: "#666", marginTop: 6 }}>Saved {state.saved_at ? new Date(state.saved_at).toLocaleString(document.documentElement.lang || "en-GB") : ""}</div>
        </div>
      ) : null}

      <div style={{ background: "rgba(247,201,72,0.04)", border: "1px dashed var(--gold-deep)", borderRadius: 8, padding: 10, marginBottom: 10 }}>
        <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 6, fontWeight: 600 }}>
          {state.is_set ? "Re-draw to update:" : "Draw with mouse or finger:"}
        </div>
        <div style={{ position: "relative", display: "inline-block" }}>
          <canvas ref={canvasRef}
            onMouseDown={start} onMouseMove={move} onMouseUp={end} onMouseLeave={end}
            onTouchStart={start} onTouchMove={move} onTouchEnd={end}
            style={{ background: "#fff", border: "1px solid var(--gold-deep)", borderRadius: 6, touchAction: "none", cursor: "crosshair", display: "block", maxWidth: "100%" }}
            data-testid="admin-default-sig-canvas" />
          <button type="button" onClick={clear} data-testid="admin-default-sig-clear"
            style={{ position: "absolute", top: 4, right: 4, background: "rgba(0,0,0,0.04)", color: "#888", border: "1px solid #ddd", borderRadius: 4, padding: "2px 6px", fontSize: 10, cursor: "pointer" }}>
            Clear
          </button>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: state.is_set ? "1fr 1fr" : "1fr", gap: 8 }}>
        <button data-testid="admin-save-default-sig" onClick={save} disabled={busy || !hasInk}
                className="btn-gold" style={{ fontSize: 13 }}>
          {busy ? <span className="spinner" /> : state.is_set ? "Update default signature" : "Save & enable auto-fire"}
        </button>
        {state.is_set && (
          <button data-testid="admin-clear-default-sig" onClick={clearSaved} disabled={busy}
                  style={{ padding: "10px 14px", borderRadius: 8, border: "1px solid var(--line)", background: "transparent", color: "var(--text-dim)", fontSize: 13, cursor: "pointer" }}>
            Clear & disable
          </button>
        )}
      </div>
    </div>
  );
}


// =============================== ADMIN — COMMISSIONS PANEL ===============================
// Monthly view of every firm's commission ledger. Lets you issue Stripe invoices
// per-firm or in bulk for the whole month with one click.
function AdminCommissionsCard() {
  const todayMonth = new Date().toISOString().slice(0, 7);
  const [month, setMonth] = useState(todayMonth);
  const [summary, setSummary] = useState({ by_firm: [], grand_total_commission_gbp: 0 });
  const [loading, setLoading] = useState(false);
  const [busyId, setBusyId] = useState("");
  const [bulkBusy, setBulkBusy] = useState(false);
  // Hybrid auto-billing: drafts + schedule
  const [drafts, setDrafts] = useState([]);
  const [draftsTotal, setDraftsTotal] = useState(0);
  const [draftsFlagged, setDraftsFlagged] = useState(0);
  const [schedule, setSchedule] = useState(null);
  const [draftBusy, setDraftBusy] = useState("");
  const [genBusy, setGenBusy] = useState(false);

  const load = async (m = month) => {
    setLoading(true);
    try {
      const [s, d, sch] = await Promise.all([
        api.get(`/admin/commissions/summary?month=${encodeURIComponent(m)}`),
        api.get(`/admin/commissions/drafts?month=${encodeURIComponent(m)}`),
        api.get(`/admin/commissions/schedule`),
      ]);
      setSummary(s.data);
      setDrafts(d.data.drafts || []);
      setDraftsTotal(d.data.total_gbp || 0);
      setDraftsFlagged(d.data.flagged_count || 0);
      setSchedule(sch.data);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Load failed", "error");
    } finally { setLoading(false); }
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, []);

  const issueOne = async (firm_id, firm_name) => {
    if (!aaConfirm(`Issue Stripe invoice IMMEDIATELY to ${firm_name || firm_id} for ${month}? Skips the 48-hour draft review window.`)) return;
    setBusyId(firm_id);
    try {
      const { data } = await api.post("/admin/commissions/issue-invoice", { firm_id, month });
      if (data.skipped) {
        aaToast(`Skipped — ${data.reason}`, "info");
      } else {
        aaToast(`Invoice issued: £${data.total_commission_gbp.toFixed(2)} (${data.engagements_count} engagement${data.engagements_count === 1 ? "" : "s"})`, "success");
      }
      await load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Invoice failed", "error");
    } finally { setBusyId(""); }
  };

  const issueAll = async () => {
    if (!aaConfirm(`Issue Stripe invoices IMMEDIATELY to ALL firms with unpaid commission for ${month}? This skips the 48-hour draft review window — use the "Generate drafts" flow for the safer path.`)) return;
    setBulkBusy(true);
    try {
      const { data } = await api.post("/admin/commissions/issue-all", { month });
      const ok = (data.results || []).filter(r => !r.error && !r.skipped).length;
      aaToast(`Issued ${ok} invoice${ok === 1 ? "" : "s"} for ${data.month}.`, "success");
      await load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Bulk invoice failed", "error");
    } finally { setBulkBusy(false); }
  };

  const grand = summary.grand_total_commission_gbp || 0;
  const totalUnpaid = (summary.by_firm || []).reduce((s, r) => s + (r.unpaid_commission_gbp || 0), 0);

  // ---- Hybrid auto-billing handlers ----
  const generateDrafts = async () => {
    if (!aaConfirm(`Create DRAFT Stripe invoices for every firm with unpaid commission in ${month}? They sit in draft for 48 hours — you can review, approve or void each one before they're sent.`)) return;
    setGenBusy(true);
    try {
      const { data } = await api.post("/admin/commissions/run-monthly-drafts", { month });
      const real = (data.results || []).filter(r => !r.skipped && !r.error);
      aaToast(`Created ${real.length} draft${real.length === 1 ? "" : "s"} · ${data.flagged_count || 0} flagged for review`, "success");
      await load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Draft generation failed", "error");
    } finally { setGenBusy(false); }
  };

  const approveDraft = async (inv_id, firm_name, total) => {
    if (!aaConfirm(`Approve and send invoice to ${firm_name} for £${total.toFixed(2)}? This is irreversible — Stripe will email the firm with the payment link.`)) return;
    setDraftBusy(inv_id);
    try {
      await api.post(`/admin/commissions/drafts/${inv_id}/approve`);
      aaToast(`Invoice sent to ${firm_name}`, "success");
      await load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Approve failed", "error");
    } finally { setDraftBusy(""); }
  };

  const voidDraft = async (inv_id, firm_name) => {
    if (!aaConfirm(`Void this draft for ${firm_name}? The engagements will return to "unpaid" so they're picked up next cycle.`)) return;
    setDraftBusy(inv_id);
    try {
      await api.post(`/admin/commissions/drafts/${inv_id}/void`);
      aaToast(`Draft voided`, "info");
      await load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Void failed", "error");
    } finally { setDraftBusy(""); }
  };

  const approveAllClean = async () => {
    const clean = drafts.filter(d => !d.requires_review).length;
    if (clean === 0) { aaToast("No non-flagged drafts to send.", "info"); return; }
    if (!aaConfirm(`Approve and send all ${clean} non-flagged drafts? Flagged drafts (${draftsFlagged}) stay in review.`)) return;
    setDraftBusy("all");
    try {
      const { data } = await api.post("/admin/commissions/drafts/approve-all");
      aaToast(`Sent ${data.sent} invoice${data.sent === 1 ? "" : "s"}`, "success");
      await load();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Bulk approve failed", "error");
    } finally { setDraftBusy(""); }
  };

  const fmtDate = (iso) => {
    if (!iso) return "—";
    try { return new Date(iso).toLocaleString("en-GB", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }); }
    catch (e) { return iso; }
  };

  return (
    <div data-testid="admin-commissions-card" style={{
      background: "var(--bg-card)", border: "1px solid var(--gold-deep)",
      borderRadius: 14, padding: 16, marginBottom: 12,
    }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, marginBottom: 8, flexWrap: "wrap" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontFamily: "'Cinzel', serif", color: "var(--gold)", fontSize: 14, letterSpacing: "0.04em" }}>
            💷 Firm referral commissions
          </span>
        </div>
        <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
          <input type="month" data-testid="admin-comm-month" value={month}
            onChange={(e) => { setMonth(e.target.value); load(e.target.value); }}
            style={{ padding: "6px 8px", borderRadius: 6, border: "1px solid var(--line)", background: "var(--bg-2)", color: "var(--text)", fontSize: 12 }} />
        </div>
      </div>
      <p style={{ fontSize: 12, color: "var(--text-dim)", margin: "0 0 12px", lineHeight: 1.5 }}>
        30% of every closed AI Advocate referral. Firms log fees in their portal; the scheduler generates drafts on the 1st, you review for 48h, then they auto-send on the 3rd.
      </p>

      {/* 🤖 Auto-billing schedule banner */}
      {schedule && (
        <div data-testid="auto-billing-schedule" style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 10, padding: "10px 12px", marginBottom: 12, fontSize: 11.5, lineHeight: 1.6 }}>
          <div style={{ color: "var(--gold)", fontWeight: 600, marginBottom: 4, fontSize: 11, textTransform: "uppercase", letterSpacing: "0.05em" }}>🤖 Auto-billing schedule</div>
          <div style={{ color: "var(--text-dim)" }}>
            Heads-up emails: <strong>{fmtDate(schedule.next_headsup_at)}</strong> · Draft invoices: <strong>{fmtDate(schedule.next_drafts_at)}</strong> · Auto-send (non-flagged): <strong>{fmtDate(schedule.next_autosend_at)}</strong>
          </div>
        </div>
      )}

      {/* 📝 Pending drafts review */}
      {drafts.length > 0 && (
        <div data-testid="admin-drafts-section" style={{ background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 12, marginBottom: 14 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10, gap: 8, flexWrap: "wrap" }}>
            <div>
              <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 13 }}>
                📝 {drafts.length} draft invoice{drafts.length === 1 ? "" : "s"} pending review · £{draftsTotal.toFixed(2)}
              </div>
              {draftsFlagged > 0 && (
                <div style={{ fontSize: 11, color: "#fca5a5", marginTop: 2 }}>
                  ⚠ {draftsFlagged} flagged as anomalies — these will NOT auto-send on day 3
                </div>
              )}
            </div>
            <button data-testid="admin-approve-all-drafts" onClick={approveAllClean}
              disabled={draftBusy === "all" || drafts.length === draftsFlagged}
              className="btn-gold" style={{ fontSize: 12, padding: "8px 14px" }}>
              {draftBusy === "all" ? <span className="spinner" /> : `📧 Approve & send all non-flagged`}
            </button>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {drafts.map(d => (
              <div key={d.stripe_invoice_id} data-testid={`draft-${d.stripe_invoice_id}`}
                   style={{ background: "var(--bg-2)", border: `1px solid ${d.requires_review ? "rgba(252,165,165,0.4)" : "var(--line)"}`, borderRadius: 8, padding: 10, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                <div style={{ minWidth: 0, flex: 1 }}>
                  <div style={{ fontSize: 13, fontWeight: 600, color: "var(--text)" }}>
                    {d.firm_name || d.firm_email}
                    {d.requires_review && <span style={{ marginLeft: 8, fontSize: 10, padding: "2px 6px", borderRadius: 4, background: "rgba(252,165,165,0.15)", color: "#fca5a5" }}>⚠ REVIEW</span>}
                  </div>
                  <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>
                    £{d.total_gbp.toFixed(2)} · {d.engagements_count} engagement{d.engagements_count === 1 ? "" : "s"}
                    {d.rolling_avg_gbp > 0 && <> · 3-mo avg £{d.rolling_avg_gbp.toFixed(2)}</>}
                    {(d.anomaly_flags || []).length > 0 && <> · <span style={{ color: "#fca5a5" }}>{d.anomaly_flags.join(", ")}</span></>}
                  </div>
                </div>
                <div style={{ display: "flex", gap: 6 }}>
                  <button data-testid={`draft-approve-${d.stripe_invoice_id}`}
                    onClick={() => approveDraft(d.stripe_invoice_id, d.firm_name || d.firm_email, d.total_gbp)}
                    disabled={draftBusy === d.stripe_invoice_id}
                    style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--gold-deep)", background: "var(--gold)", color: "#1a1300", fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
                    {draftBusy === d.stripe_invoice_id ? "…" : "Approve & send"}
                  </button>
                  <button data-testid={`draft-void-${d.stripe_invoice_id}`}
                    onClick={() => voidDraft(d.stripe_invoice_id, d.firm_name || d.firm_email)}
                    disabled={draftBusy === d.stripe_invoice_id}
                    style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--line)", background: "transparent", color: "#fca5a5", fontSize: 11, cursor: "pointer" }}>
                    Void
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 12 }}>
        <div style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 8, padding: 10 }}>
          <div style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>{month} commission</div>
          <div style={{ fontSize: 18, fontWeight: 700, color: "var(--gold)" }}>£{grand.toFixed(2)}</div>
        </div>
        <div style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 8, padding: 10 }}>
          <div style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>Unpaid</div>
          <div style={{ fontSize: 18, fontWeight: 700, color: totalUnpaid > 0 ? "#fca5a5" : "var(--text)" }}>£{totalUnpaid.toFixed(2)}</div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 12 }}>
        <button data-testid="admin-generate-drafts" onClick={generateDrafts} disabled={genBusy || totalUnpaid <= 0}
                className="btn-gold" style={{ fontSize: 13, opacity: totalUnpaid > 0 ? 1 : 0.4 }}>
          {genBusy ? <span className="spinner" /> : `📝 Generate drafts (recommended)`}
        </button>
        <button data-testid="admin-issue-all-commissions" onClick={issueAll} disabled={bulkBusy || totalUnpaid <= 0}
                style={{ padding: "10px 14px", borderRadius: 8, border: "1px solid var(--line)", background: "transparent", color: "var(--text-dim)", fontSize: 12, cursor: totalUnpaid > 0 ? "pointer" : "not-allowed", opacity: totalUnpaid > 0 ? 1 : 0.4 }}>
          {bulkBusy ? <span className="spinner" /> : `Send all immediately (skip review)`}
        </button>
      </div>

      {loading ? (
        <div style={{ fontSize: 12, color: "var(--text-muted)", textAlign: "center" }}>Loading…</div>
      ) : (summary.by_firm || []).length === 0 ? (
        <div style={{ fontSize: 12, color: "var(--text-muted)", textAlign: "center", padding: 14, border: "1px dashed var(--line)", borderRadius: 8 }}>
          No commission entries for {month} yet.
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          {summary.by_firm.map(r => (
            <div key={r.firm_id} data-testid={`admin-firm-comm-${r.firm_id}`} style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 8, padding: 10, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
              <div style={{ minWidth: 0, flex: 1 }}>
                <div style={{ fontSize: 13, fontWeight: 600, color: "var(--text)" }}>{r.firm_name || r.firm_email}</div>
                <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                  {r.engagements_count} engagement{r.engagements_count === 1 ? "" : "s"} · Fees £{r.total_fees_gbp.toFixed(2)} · Commission £{r.total_commission_gbp.toFixed(2)}
                </div>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                <span style={{ fontSize: 11, fontWeight: 600, color: r.unpaid_commission_gbp > 0 ? "#fca5a5" : "#86efac" }}>
                  £{r.unpaid_commission_gbp.toFixed(2)} unpaid
                </span>
                <button data-testid={`admin-issue-${r.firm_id}`} onClick={() => issueOne(r.firm_id, r.firm_name)}
                        disabled={busyId === r.firm_id || r.unpaid_commission_gbp <= 0}
                        style={{ padding: "6px 10px", borderRadius: 6, border: "1px solid var(--gold-deep)", background: "transparent", color: "var(--gold)", fontSize: 11, cursor: r.unpaid_commission_gbp > 0 ? "pointer" : "not-allowed", opacity: r.unpaid_commission_gbp > 0 ? 1 : 0.4 }}>
                  {busyId === r.firm_id ? "…" : "Invoice"}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}




function CompFirmAdminCard({ lang }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);
  const [days, setDays] = useState(30);
  const [tier, setTier] = useState("featured");
  const [reason, setReason] = useState("");
  const [activeComps, setActiveComps] = useState([]);
  const [showActive, setShowActive] = useState(false);
  // 🎁 Direct firm grant by email — works even before the firm signs up
  const [directGrantEmail, setDirectGrantEmail] = useState("");
  const [feedback, setFeedback] = useState(null);

  const directGrant = async () => {
    const em = (directGrantEmail || "").trim().toLowerCase();
    if (!em.includes("@")) return;
    setActionBusy(true); setFeedback(null);
    try {
      const r = await api.post("/admin/firms/comp", { email: em, days, tier, reason });
      const msg = r.data.pending
        ? `✓ ${em} queued — ${r.data.days_granted} days ${r.data.trial_tier} will auto-apply on firm signup`
        : `✓ ${r.data.days_granted} days ${r.data.trial_tier} granted to ${em}`;
      setFeedback({ ok: true, msg });
      setDirectGrantEmail("");
      loadActive();
    } catch (e) {
      setFeedback({ ok: false, msg: e?.response?.data?.detail || "Could not grant." });
    } finally { setActionBusy(false); setTimeout(() => setFeedback(null), 5000); }
  };

  const search = async (q) => {
    setQuery(q);
    if (!q.trim()) { setResults([]); return; }
    setSearching(true);
    try {
      const r = await api.get(`/admin/firms/search?q=${encodeURIComponent(q)}`);
      setResults(r.data?.firms || []);
    } catch (e) { setResults([]); }
    finally { setSearching(false); }
  };

  const loadActive = async () => {
    try {
      const r = await api.get("/admin/firms/comps/active");
      setActiveComps(r.data?.firms || []);
    } catch (e) {}
  };
  useEffect(() => { if (showActive) loadActive(); }, [showActive]);

  const grant = async (email) => {
    setActionBusy(true);
    try {
      const r = await api.post("/admin/firms/comp", { email, days, tier, reason });
      aaToast(`Trial granted: ${r.data.days_granted}d ${tier.toUpperCase()} → ${r.data.firm_name}`, "success");
      setQuery(""); setResults([]); setReason("");
      if (showActive) loadActive();
    } catch (e) { aaToast(e?.response?.data?.detail || "Grant failed", "error"); }
    finally { setActionBusy(false); }
  };

  const revoke = async (email) => {
    const ok = await aaConfirm({ title: "Revoke firm trial?", message: `End the trial for "${email}" immediately?`, danger: true, confirmLabel: "Revoke" });
    if (!ok) return;
    setActionBusy(true);
    try {
      await api.post("/admin/firms/uncomp", { email, days: 1, tier: "featured", reason: "Owner revoked" });
      aaToast("Trial revoked", "success");
      loadActive();
    } catch (e) { aaToast(e?.response?.data?.detail || "Revoke failed", "error"); }
    finally { setActionBusy(false); }
  };

  return (
    <div data-testid="admin-comp-firm-card" style={{
      background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14,
      padding: 16, marginBottom: 12,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
        <LawyerIcon size={20} />
        <span style={{ color: "var(--gold)", fontWeight: 700, fontSize: 14, letterSpacing: "0.04em" }}>
          🏛 Firm trial / founding-firm comps
        </span>
        <span style={{ background: "var(--gold-deep)", color: "#1a1300", fontSize: 9, fontWeight: 700, padding: "2px 7px", borderRadius: 999, letterSpacing: "0.05em" }}>OWNER</span>
      </div>
      <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 12 }}>
        Grant 30 / 60 / 90 days of Featured, Premium, or Practice tier free to selected firms.
        New firms automatically get a <strong style={{ color: "var(--gold-soft)" }}>14-day Featured trial</strong> on signup.
      </div>

      <input data-testid="admin-firm-search"
        placeholder="Search firm by email, name, or city…"
        value={query} onChange={(e) => search(e.target.value)}
        style={{ width: "100%", padding: "9px 12px", background: "rgba(0,0,0,0.4)", border: "1px solid var(--line)", borderRadius: 10, color: "var(--text)", fontSize: 13, marginBottom: 8 }} />

      {searching && <div style={{ fontSize: 11, color: "var(--text-muted)", padding: 6 }}>Searching…</div>}
      {results.length > 0 && (
        <div style={{ marginBottom: 10, maxHeight: 240, overflowY: "auto", border: "1px solid var(--line)", borderRadius: 10 }}>
          {results.map(f => (
            <div key={f.id} style={{ padding: 10, borderBottom: "1px solid var(--line)" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", marginBottom: 4 }}>
                <span style={{ color: "var(--gold)", fontWeight: 600, fontSize: 12.5 }}>{f.firm_name || "(no name)"}</span>
                <span style={{ fontSize: 10, color: "var(--text-muted)" }}>{f.email}</span>
                {f.city && <span style={{ fontSize: 10, color: "var(--text-muted)" }}>· {f.city}</span>}
                {f.trial_until && new Date(f.trial_until) > new Date() && (
                  <span style={{ background: "rgba(247,201,72,0.18)", color: "var(--gold)", fontSize: 9, fontWeight: 700, padding: "1px 6px", borderRadius: 6 }}>
                    ON {(f.trial_tier || "").toUpperCase()} TRIAL
                  </span>
                )}
              </div>
              <button data-testid={`admin-firm-grant-${f.email}`} disabled={actionBusy} onClick={() => grant(f.email)}
                className="btn-gold" style={{ padding: "6px 10px", fontSize: 11 }}>
                + Grant {days >= 36500 ? "Lifetime" : `${days}d`} {tier.charAt(0).toUpperCase()+tier.slice(1)}
              </button>
            </div>
          ))}
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 6, marginBottom: 8 }}>
        {["featured", "premium", "practice"].map(t => (
          <button key={t} data-testid={`admin-firm-tier-${t}`} onClick={() => setTier(t)}
            style={{
              padding: "8px 6px", borderRadius: 8, fontSize: 11, fontWeight: 700, cursor: "pointer",
              background: tier === t ? "var(--gold)" : "transparent",
              color: tier === t ? "#0a0a0a" : "var(--gold)",
              border: `1px solid ${tier === t ? "var(--gold)" : "var(--gold-deep)"}`,
              letterSpacing: "0.04em", textTransform: "uppercase",
            }}>
            {t}
          </button>
        ))}
      </div>
      <div style={{ display: "flex", gap: 6, marginBottom: 8, flexWrap: "wrap" }}>
        {[
          { d: 14, lbl: "14d" }, { d: 30, lbl: "30d" }, { d: 60, lbl: "60d" }, { d: 90, lbl: "90d" },
          { d: 36500, lbl: "Lifetime" },
        ].map(opt => (
          <button key={opt.d} data-testid={`admin-firm-days-${opt.d}`} onClick={() => setDays(opt.d)}
            style={{
              flex: 1, minWidth: 60, padding: "8px 4px", borderRadius: 8, fontSize: 11, fontWeight: 700, cursor: "pointer",
              background: days === opt.d ? "var(--gold-deep)" : "transparent",
              color: days === opt.d ? "#0a0a0a" : "var(--gold)",
              border: `1px solid ${days === opt.d ? "var(--gold-deep)" : "var(--line)"}`,
              whiteSpace: "nowrap",
            }}>
            {opt.lbl}
          </button>
        ))}
      </div>
      <input data-testid="admin-firm-reason" placeholder="Reason (founding cohort / customer service…)"
        value={reason} onChange={(e) => setReason(e.target.value)}
        style={{ width: "100%", padding: "8px 12px", background: "rgba(0,0,0,0.3)", border: "1px solid var(--line)", borderRadius: 10, color: "var(--text)", fontSize: 12, marginBottom: 10 }} />

      {/* 🎁 Direct firm grant by email — pre-comp BEFORE the firm even signs up.
          Tier + days set above. Auto-applies when the firm creates their portal account. */}
      <div data-testid="firm-direct-grant-card"
           style={{ background: "rgba(247,201,72,0.05)", border: "1px solid var(--gold-deep)",
                    borderRadius: 10, padding: 10, marginBottom: 12 }}>
        <div style={{ fontSize: 10.5, color: "var(--gold)", fontWeight: 700, letterSpacing: "0.06em",
                      textTransform: "uppercase", marginBottom: 6 }}>
          🏛 Quick Grant Firm — type email + tap
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          <input data-testid="firm-direct-grant-email"
                 placeholder="firm@example.co.uk"
                 value={directGrantEmail}
                 onChange={(e) => setDirectGrantEmail(e.target.value)}
                 onKeyDown={(e) => { if (e.key === "Enter" && directGrantEmail.includes("@")) directGrant(); }}
                 style={{ flex: 1, padding: "8px 12px", background: "rgba(0,0,0,0.3)", border: "1px solid var(--line)", borderRadius: 10, color: "var(--text)", fontSize: 12 }} />
          <button data-testid="firm-direct-grant-btn"
                  onClick={directGrant}
                  disabled={actionBusy || !directGrantEmail.includes("@")}
                  style={{ padding: "0 14px", fontSize: 11.5, fontWeight: 700,
                           background: "linear-gradient(135deg,#f7c948,#d6a017)",
                           color: "#1a1300", border: "none", borderRadius: 10,
                           cursor: actionBusy ? "wait" : "pointer", whiteSpace: "nowrap",
                           opacity: (!directGrantEmail.includes("@") || actionBusy) ? 0.5 : 1 }}>
            + Grant {days >= 36500 ? "Lifetime" : `${days}d`} {tier}
          </button>
        </div>
        <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 6, lineHeight: 1.4 }}>
          Works even if the firm hasn't signed up — comp auto-applies on first portal signup.
        </div>
      </div>

      <button data-testid="admin-firm-active-toggle" onClick={() => setShowActive(s => !s)}
        style={{ background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 8, padding: "6px 10px", fontSize: 11, cursor: "pointer" }}>
        {showActive ? "▲ Hide" : "▼ Show"} active firm trials
      </button>
      {feedback && (
        <div data-testid="firm-comp-feedback"
             style={{ marginTop: 10, padding: "8px 10px", borderRadius: 8, fontSize: 11.5,
                      background: feedback.ok ? "rgba(34,197,94,0.08)" : "rgba(239,68,68,0.08)",
                      border: `1px solid ${feedback.ok ? "#166534" : "#7f1d1d"}`,
                      color: feedback.ok ? "#86efac" : "#fca5a5", lineHeight: 1.4 }}>
          {feedback.msg}
        </div>
      )}
      {showActive && (
        <div style={{ marginTop: 10, maxHeight: 280, overflowY: "auto", border: "1px solid var(--line)", borderRadius: 10 }}>
          {activeComps.length === 0 && (
            <div style={{ padding: 12, fontSize: 11, color: "var(--text-muted)", textAlign: "center" }}>
              No firms currently on trial.
            </div>
          )}
          {activeComps.map(f => (
            <div key={f.id} style={{ padding: 10, borderBottom: "1px solid var(--line)" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", marginBottom: 4 }}>
                <span style={{ color: "var(--gold)", fontWeight: 600, fontSize: 12.5, flex: 1, minWidth: 100 }}>{f.firm_name || "(no name)"}</span>
                <span style={{ background: "var(--gold)", color: "#0a0a0a", fontSize: 9, fontWeight: 700, padding: "1px 6px", borderRadius: 6, letterSpacing: "0.05em" }}>
                  {(f.trial_tier || "").toUpperCase()}
                </span>
                <span style={{ fontSize: 10, color: f.days_remaining < 7 ? "#fca5a5" : "var(--text-muted)" }}>
                  {f.days_remaining >= 365 * 25 ? "Lifetime" : `${f.days_remaining}d left`}
                </span>
              </div>
              <div style={{ fontSize: 10, color: "var(--text-muted)", marginBottom: 4 }}>{f.email}{f.city ? ` · ${f.city}` : ""}</div>
              <button data-testid={`admin-firm-revoke-${f.email}`} disabled={actionBusy} onClick={() => revoke(f.email)}
                style={{ background: "transparent", border: "1px solid #7f1d1d", color: "#fca5a5", borderRadius: 8, padding: "5px 10px", fontSize: 10, cursor: "pointer" }}>
                Revoke
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}


function CompProAdminCard({ lang }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [searching, setSearching] = useState(false);
  const [actionBusy, setActionBusy] = useState(false);
  const [days, setDays] = useState(30);
  const [reason, setReason] = useState("");
  const [activeComps, setActiveComps] = useState([]);
  const [feedback, setFeedback] = useState(null);    // {ok:true, msg} | {ok:false, msg}
  // 🌟 Founding-100 cohort queue
  const [founding, setFounding] = useState({ users: [], slots_taken: 0, slots_total: 100, pending: 0 });
  // 🎁 Direct grant by email — works whether the user signed up or not
  const [directGrantEmail, setDirectGrantEmail] = useState("");
  const [pendingGrants, setPendingGrants] = useState([]);
  // 🔄 Collapsible sections — list views can get long once we have hundreds of users.
  // All three start COLLAPSED so the admin panel opens compact; tap the header to expand.
  const [showRecent, setShowRecent] = useState(false);   // Recent users list
  const [showActive, setShowActive] = useState(false);   // Active Pro Comps list
  const [showDeleted, setShowDeleted] = useState(false); // Restore Deleted users
  const [deletedUsers, setDeletedUsers] = useState([]);  // Soft-deleted users that can be restored

  // Load soft-deleted users when the "Show deleted" section is expanded
  const loadDeleted = async () => {
    try {
      const { data } = await api.get("/admin/users/deleted");
      setDeletedUsers(data.users || []);
    } catch (e) { /* no-op */ }
  };
  useEffect(() => { if (showDeleted) loadDeleted(); }, [showDeleted]);

  // 🔁 Restore a previously-deleted user. Their Pro comp (if any) is preserved
  // server-side, so a restore brings them back in full — they reappear in Recent
  // Users + Active Pro Comps (if still under their comp date).
  const restoreUser = async (email) => {
    setActionBusy(true);
    try {
      await api.post("/admin/users/restore", { email });
      setFeedback({ ok: true, msg: `✓ ${email} restored — appears back in your lists` });
      setDeletedUsers(ds => ds.filter(u => u.email !== email));
      loadRecent(); loadComps();
    } catch (e) {
      setFeedback({ ok: false, msg: e?.response?.data?.detail || "Could not restore." });
    } finally { setActionBusy(false); setTimeout(() => setFeedback(null), 4000); }
  };

  // 🗑 Permanently purge a soft-deleted user from the database. Use sparingly —
  // this also wipes their chat history, case files, vault items etc. There is
  // NO undo. Confirmation modal is required before calling this.
  const purgeUser = async (email) => {
    const ok = await aaConfirm({
      title: "Permanently delete?",
      message: `This will permanently delete ${email} from the database along with all their chat history, case files, vault items, and other data. This action CANNOT be undone.\n\nProceed only if you're sure this is a test/spam account.`,
      confirmLabel: "Delete forever",
      cancelLabel: "Cancel",
      danger: true,
    });
    if (!ok) return;
    setActionBusy(true);
    try {
      await api.post("/admin/users/purge", { email });
      setFeedback({ ok: true, msg: `🗑 ${email} permanently deleted` });
      setDeletedUsers(ds => ds.filter(u => u.email !== email));
    } catch (e) {
      setFeedback({ ok: false, msg: e?.response?.data?.detail || "Could not purge." });
    } finally { setActionBusy(false); setTimeout(() => setFeedback(null), 4000); }
  };

  const directGrant = async () => {
    const em = (directGrantEmail || "").trim().toLowerCase();
    if (!em.includes("@")) return;
    setActionBusy(true); setFeedback(null);
    try {
      const r = await api.post("/admin/users/comp", { email: em, days, reason });
      if (r.data.pending) {
        setFeedback({ ok: true, msg: `✓ ${em} queued — ${r.data.days_granted} days Pro will auto-apply when they sign up` });
      } else if (r.data.is_lifetime) {
        setFeedback({ ok: true, msg: `✓ Lifetime Pro granted to ${em}` });
      } else {
        setFeedback({ ok: true, msg: `✓ ${r.data.days_granted} days Pro granted to ${em} (until ${(r.data.comp_pro_until||"").slice(0,10)})` });
      }
      setDirectGrantEmail("");
      loadComps();
      loadRecent();
    } catch (e) {
      setFeedback({ ok: false, msg: e?.response?.data?.detail || "Could not grant." });
    } finally { setActionBusy(false); setTimeout(() => setFeedback(null), 5000); }
  };

  const cancelPending = async (email) => {
    if (!await aaConfirm({
      title: "Cancel pending comp?",
      message: `Cancel pending comp for ${email}?`,
      danger: true,
      confirmLabel: "Cancel comp",
      cancelLabel: "Keep",
    })) return;
    setActionBusy(true);
    try {
      await api.post("/admin/users/comp-cancel-pending", { email });
      setPendingGrants(g => g.filter(p => p.email !== email));
      setFeedback({ ok: true, msg: `✓ Pending comp for ${email} cancelled` });
    } catch (e) {
      setFeedback({ ok: false, msg: e?.response?.data?.detail || "Could not cancel." });
    } finally { setActionBusy(false); setTimeout(() => setFeedback(null), 4000); }
  };

  const loadComps = () => {
    api.get("/admin/users/comps").then(r => {
      setActiveComps(r.data?.comps || []);
      setPendingGrants(r.data?.pending || []);
    }).catch(() => {});
  };
  const loadFounding = () => {
    api.get("/admin/founding-100").then(r => setFounding(r.data || { users: [], slots_taken: 0, slots_total: 100, pending: 0 })).catch(() => {});
  };
  const [listGroup, setListGroup] = useState("genuine");
  const [listPage, setListPage] = useState(1);
  const [listMeta, setListMeta] = useState({ total: 0, has_more: false });
  const [signupStats, setSignupStats] = useState(null);
  const loadRecent = async (group = listGroup, page = 1) => {
    try {
      const r = await api.get(`/admin/signups/list?group=${group}&page=${page}&page_size=25`);
      const rows = r.data?.users || [];
      setResults(prev => (page > 1 ? [...prev, ...rows] : rows));
      setListPage(page);
      setListMeta({ total: r.data?.total || 0, has_more: !!r.data?.has_more });
    } catch (e) { /* no-op */ }
  };
  const loadSignupStats = () => api.get("/admin/signups/stats").then(r => setSignupStats(r.data)).catch(() => {});
  useEffect(() => { loadComps(); loadRecent(); loadFounding(); loadSignupStats(); }, []);

  const search = async () => {
    if (!query.trim()) { loadRecent(); return; }
    if (query.trim().length < 2) { return; }
    setSearching(true);
    try {
      const r = await api.get(`/admin/users/search?q=${encodeURIComponent(query.trim())}`);
      setResults(r.data?.users || []);
    } catch (e) { setResults([]); }
    finally { setSearching(false); }
  };
  // Live search — debounce keystrokes so we hit the API at most every 350ms
  useEffect(() => {
    const t = setTimeout(() => search(), 350);
    return () => clearTimeout(t);
  // eslint-disable-next-line
  }, [query]);

  const grantComp = async (email) => {
    setActionBusy(true); setFeedback(null);
    try {
      const r = await api.post("/admin/users/comp", { email, days, reason });
      setFeedback({ ok: true, msg: r.data.is_lifetime
        ? `✓ Lifetime Pro granted to ${email}`
        : `✓ ${r.data.days_granted} days Pro granted to ${email} (until ${r.data.comp_pro_until.slice(0,10)})` });
      loadComps();
      loadFounding();
      // Refresh visible list with the new status
      if (query) search(); else loadRecent();
    } catch (e) {
      setFeedback({ ok: false, msg: e?.response?.data?.detail || "Could not grant." });
    } finally { setActionBusy(false); setTimeout(() => setFeedback(null), 4000); }
  };

  const revokeComp = async (email) => {
    const ok = await aaConfirm({
      title: "Revoke Pro trial?",
      message: `Revoke Pro for ${email} and reset them back to the Free tier?\n\nThey stay in the admin list — you can grant them a different trial length afterwards. Use Delete to permanently remove them from the list.`,
      confirmLabel: "Revoke trial",
      danger: true,
    });
    if (!ok) return;
    setActionBusy(true); setFeedback(null);
    try {
      // keep:true → revoke the Pro comp but leave the user on the admin list
      // so the owner can grant a different trial length without re-adding them.
      await api.post("/admin/users/uncomp", { email, reason: "Owner revoked trial", keep: true });
      setFeedback({ ok: true, msg: `✓ ${email} reset to Free — pick a new trial length below` });
      loadComps();
      loadFounding();
      // Refresh so the row shows "free" and the "Grant 30d" button comes back
      if (query) search(); else loadRecent();
    } catch (e) {
      setFeedback({ ok: false, msg: e?.response?.data?.detail || "Could not revoke." });
      if (query) search(); else loadRecent();
      loadComps();
    } finally { setActionBusy(false); setTimeout(() => setFeedback(null), 4000); }
  };

  // 🗑 Permanently remove a user from every admin list (soft delete server-side).
  // Used for cleaning up test accounts / family-test signups. Protected emails
  // (admin, reviewer, demo) are blocked server-side.
  const deleteUser = async (email) => {
    const ok = await aaConfirm({
      title: "Delete from all lists?",
      message: `Permanently remove ${email} from every admin list?\n\nHides them from comp / recent / founding views. They can still log in if they have an account — this is purely list-cleanup.`,
      confirmLabel: "Delete",
      danger: true,
    });
    if (!ok) return;
    setActionBusy(true); setFeedback(null);
    setResults(rs => rs.filter(u => u.email !== email));
    setActiveComps(cs => cs.filter(c => c.email !== email));
    setFounding(f => ({ ...f, users: f.users.filter(u => u.email !== email), pending: Math.max(0, (f.pending || 0) - 1) }));
    try {
      await api.post("/admin/users/delete", { email, reason: "List cleanup" });
      setFeedback({ ok: true, msg: `✓ ${email} removed from all lists` });
    } catch (e) {
      setFeedback({ ok: false, msg: e?.response?.data?.detail || "Could not delete." });
      if (query) search(); else loadRecent();
      loadComps(); loadFounding();
    } finally { setActionBusy(false); setTimeout(() => setFeedback(null), 4000); }
  };

  return (
    <div data-testid="settings-comp-pro" style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
        <Sparkles size={18} style={{ color: "var(--gold)" }} />
        <span style={{ fontWeight: 600, color: "var(--gold)" }}>Owner tool — Comp Pro Access</span>
      </div>
      <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 12 }}>
        Grant free Pro access to family, friends, or unhappy customers. Every grant is logged. Pick a duration, then tap "Grant" next to any user — or use the search to filter.
      </div>

      {/* Days preset row */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 6, marginBottom: 10 }}>
        {[
          { d: 7, lbl: "7d" }, { d: 30, lbl: "1m" }, { d: 90, lbl: "3m" }, { d: 365, lbl: "1yr" }, { d: 0, lbl: "Lifetime" }
        ].map(opt => {
          const sel = days === opt.d;
          return (
            <button key={opt.d} data-testid={`comp-days-${opt.d}`} onClick={() => setDays(opt.d)}
              style={{
                padding: "8px 4px", borderRadius: 8, cursor: "pointer",
                background: sel ? "var(--gold)" : "transparent",
                color: sel ? "#1a1300" : "var(--gold-soft)",
                border: `1px solid ${sel ? "var(--gold)" : "var(--line)"}`,
                fontSize: 11, fontWeight: 700,
              }}>{opt.lbl}</button>
          );
        })}
      </div>
      <input className="input" data-testid="comp-reason" placeholder="Reason (e.g. 'Family — brother', 'Goodwill — complaint about Lex')"
        value={reason} onChange={(e) => setReason(e.target.value)} style={{ marginBottom: 10 }} />

      {/* 🎁 Direct Grant by Email — works whether the user already signed up OR not.
          If they haven't signed up yet, the comp queues as a pending grant and
          auto-applies the moment they create an account with this email. */}
      <div data-testid="direct-grant-card"
           style={{ background: "rgba(247,201,72,0.05)", border: "1px solid var(--gold-deep)",
                    borderRadius: 10, padding: 10, marginBottom: 14 }}>
        <div style={{ fontSize: 10.5, color: "var(--gold)", fontWeight: 700, letterSpacing: "0.06em",
                      textTransform: "uppercase", marginBottom: 6 }}>
          🎁 Quick Grant — type email + tap
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          <input className="input" data-testid="direct-grant-email"
                 placeholder="family@example.com"
                 value={directGrantEmail}
                 onChange={(e) => setDirectGrantEmail(e.target.value)}
                 onKeyDown={(e) => { if (e.key === "Enter" && directGrantEmail.includes("@")) directGrant(); }}
                 style={{ flex: 1 }} />
          <button data-testid="direct-grant-btn"
                  onClick={directGrant}
                  disabled={actionBusy || !directGrantEmail.includes("@")}
                  className="btn-gold"
                  style={{ padding: "0 16px", fontSize: 12, fontWeight: 700, whiteSpace: "nowrap",
                           opacity: (!directGrantEmail.includes("@") || actionBusy) ? 0.5 : 1 }}>
            + Grant {days === 0 ? "Lifetime" : `${days}d`}
          </button>
        </div>
        <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 6, lineHeight: 1.4 }}>
          Works even if they haven't signed up yet — comp auto-applies on first signup.
        </div>
      </div>

      {/* User search */}
      <div style={{ display: "flex", gap: 6, marginBottom: 8 }}>
        <input className="input" data-testid="comp-search" placeholder="Filter by email or name…"
          value={query} onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && search()} style={{ flex: 1 }} />
        {query && (
          <button className="btn-ghost" data-testid="comp-search-clear" onClick={() => setQuery("")}
            style={{ padding: "0 10px", fontSize: 12 }}>✕</button>
        )}
      </div>

      {/* Results header — clickable to collapse the list. Hides Recent Users
          when there are many — keeps the admin panel compact. */}
      <button data-testid="comp-recent-toggle"
              onClick={() => setShowRecent(s => !s)}
              style={{ width: "100%", background: "transparent", border: "none", padding: 0, marginBottom: 6,
                       display: "flex", justifyContent: "space-between", alignItems: "center", cursor: "pointer" }}>
        <span style={{ fontSize: 10.5, color: "var(--text-muted)", fontWeight: 600, letterSpacing: "0.04em", textTransform: "uppercase" }}>
          {showRecent ? "▼" : "▶"} {query ? `${results.length} match${results.length === 1 ? "" : "es"}` : `${{ genuine: "Genuine users", test: "Test accounts", internal: "Internal accounts" }[listGroup]} · ${listMeta.total}`}
        </span>
        {searching && <span style={{ color: "var(--gold)", fontSize: 10.5 }}>Searching…</span>}
      </button>

      {signupStats && <SignupStatsLine stats={signupStats} />}
      {showRecent && !query && <SignupGroupTabs group={listGroup} stats={signupStats}
        onChange={(g) => { setListGroup(g); loadRecent(g, 1); }} />}

      {/* Search / recent results — tappable list */}
      {showRecent && results.length > 0 ? (
        <div data-testid="comp-search-results" style={{ marginBottom: 12, display: "flex", flexDirection: "column", gap: 6, maxHeight: 360, overflowY: "auto", paddingRight: 4 }}>
          {results.map(u => {
            const hasComp = u.comp_pro_until && new Date(u.comp_pro_until) > new Date();
            return (
              <div key={u.id} data-testid={`comp-row-${u.id}`}
                onClick={(e) => {
                  // Tapping the row body fills the search box with the email so the user knows what's selected
                  if (e.target.tagName !== "BUTTON") setQuery(u.email);
                }}
                style={{ background: "rgba(0,0,0,0.3)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, cursor: "pointer", transition: "background 120ms" }}
                onMouseEnter={(e) => { e.currentTarget.style.background = "rgba(247,201,72,0.08)"; }}
                onMouseLeave={(e) => { e.currentTarget.style.background = "rgba(0,0,0,0.3)"; }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 12.5, color: "var(--text)", fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{u.email}</div>
                  <div style={{ fontSize: 10.5, color: "var(--text-muted)" }}>
                    {u.created_at && <span data-testid={`signup-date-${u.id}`}>{String(u.created_at).slice(0, 10)} · </span>}
                    {u.full_name || "—"} · {u.tier || "free"}{u.subscription_status && u.subscription_status !== (u.tier || "free") ? ` · ${u.subscription_status}` : ""}
                    {hasComp && <span style={{ color: "var(--gold)" }}> · comp until {u.comp_pro_until.slice(0,10)}</span>}
                  </div>
                </div>
                {hasComp ? (
                  <button data-testid={`comp-revoke-${u.id}`} onClick={(e) => { e.stopPropagation(); revokeComp(u.email); }} disabled={actionBusy}
                    style={{ background: "transparent", border: "1px solid #fca5a5", color: "#fca5a5", borderRadius: 8, padding: "5px 10px", fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
                    Revoke
                  </button>
                ) : (
                  <button data-testid={`comp-grant-${u.id}`} onClick={(e) => { e.stopPropagation(); grantComp(u.email); }} disabled={actionBusy}
                    style={{ background: "var(--gold)", border: "none", color: "#1a1300", borderRadius: 8, padding: "5px 12px", fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
                    Grant {days === 0 ? "lifetime" : `${days}d`}
                  </button>
                )}
                <button data-testid={`comp-delete-${u.id}`} onClick={(e) => { e.stopPropagation(); deleteUser(u.email); }} disabled={actionBusy}
                  title="Permanently remove from all admin lists (test accounts, family signups, etc.)"
                  style={{ background: "transparent", border: "1px solid #ef4444", color: "#ef4444", borderRadius: 8, padding: "5px 9px", fontSize: 11, fontWeight: 700, cursor: "pointer", marginLeft: 4 }}>
                  Delete
                </button>
              </div>
            );
          })}
          {!query && listMeta.has_more && (
            <button data-testid="signup-load-more" className="btn-ghost" onClick={() => loadRecent(listGroup, listPage + 1)}
              style={{ padding: "8px 10px", fontSize: 12 }}>
              Load more ({results.length} of {listMeta.total})
            </button>
          )}
        </div>
      ) : showRecent ? (
        <div style={{ fontSize: 12, color: "var(--text-muted)", padding: "14px 8px", marginBottom: 12, textAlign: "center", border: "1px dashed var(--line)", borderRadius: 8 }}>
          {query ? `No users match "${query}"` : "No users found"}
        </div>
      ) : null}

      {feedback && (
        <div data-testid="comp-feedback" style={{
          padding: 8, borderRadius: 8, marginBottom: 10, fontSize: 12,
          background: feedback.ok ? "rgba(34,197,94,0.10)" : "rgba(220,38,38,0.10)",
          border: `1px solid ${feedback.ok ? "#22c55e" : "#fca5a5"}`,
          color: feedback.ok ? "#86efac" : "#fca5a5",
        }}>{feedback.msg}</div>
      )}

      {/* ⏳ Pending pre-signup comps — queued grants for users who haven't signed up yet */}
      {pendingGrants.length > 0 && (
        <div style={{ borderTop: "1px solid var(--line)", paddingTop: 14, marginTop: 4 }}>
          <div style={{ fontSize: 11, color: "var(--gold)", marginBottom: 8, fontWeight: 700, letterSpacing: "0.06em", textTransform: "uppercase" }}>
            ⏳ Pending pre-signup grants ({pendingGrants.length})
          </div>
          <div data-testid="comp-pending-list" style={{ display: "flex", flexDirection: "column", gap: 6, marginBottom: 4 }}>
            {pendingGrants.map(p => (
              <div key={p.email} data-testid={`pending-grant-${p.email}`}
                   style={{ background: "rgba(255,193,7,0.06)", border: "1px dashed var(--gold-deep)",
                            borderRadius: 10, padding: "8px 10px", display: "flex",
                            alignItems: "center", justifyContent: "space-between", gap: 8 }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 12, color: "var(--text)", fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                    {p.email}
                  </div>
                  <div style={{ fontSize: 10.5, color: "var(--text-muted)" }}>
                    {p.days >= 365 * 25 ? "Lifetime" : `${p.days} days`} · queued {p.queued_at?.slice(0,10)} · auto-applies on signup
                  </div>
                </div>
                <button data-testid={`pending-cancel-${p.email}`}
                        onClick={() => cancelPending(p.email)} disabled={actionBusy}
                        style={{ background: "transparent", border: "1px solid #fca5a5",
                                 color: "#fca5a5", borderRadius: 8, padding: "5px 10px",
                                 fontSize: 11, fontWeight: 600, cursor: "pointer", whiteSpace: "nowrap" }}>
                  Cancel
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Active comps dashboard — clearer list with prominent Revoke buttons, matches the firm trial UI pattern.
          Header is clickable to collapse the list for compact admin panel views. */}
      {activeComps.length > 0 && (
        <div style={{ borderTop: "1px solid var(--line)", paddingTop: 14, marginTop: 4 }}>
          <button data-testid="comp-active-toggle"
                  onClick={() => setShowActive(s => !s)}
                  style={{ width: "100%", background: "transparent", border: "none", padding: 0, marginBottom: 8,
                           display: "flex", alignItems: "center", cursor: "pointer" }}>
            <span style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, letterSpacing: "0.06em", textTransform: "uppercase" }}>
              {showActive ? "▼" : "▶"} ⭐ Active Pro comps ({activeComps.length})
            </span>
          </button>
          {showActive && (
          <div data-testid="comp-active-list" style={{ display: "flex", flexDirection: "column", gap: 8, maxHeight: 280, overflowY: "auto" }}>
            {activeComps.map(c => {
              const isLifetime = c.comp_pro_until && new Date(c.comp_pro_until).getFullYear() > 2050;
              return (
                <div key={c.id} data-testid={`active-comp-${c.id}`}
                     style={{ background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)",
                              borderRadius: 10, padding: 10, display: "flex", alignItems: "center",
                              justifyContent: "space-between", gap: 8 }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontSize: 12.5, color: "var(--text)", fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                      {c.email}
                    </div>
                    <div style={{ fontSize: 10.5, color: isLifetime ? "var(--gold)" : "var(--text-muted)" }}>
                      {isLifetime ? "Lifetime access" : `Pro until ${(c.comp_pro_until || "").slice(0,10)}`}
                    </div>
                  </div>
                  <button data-testid={`active-comp-revoke-${c.id}`}
                          onClick={() => revokeComp(c.email)}
                          disabled={actionBusy}
                          style={{ background: "transparent", border: "1px solid #fca5a5",
                                   color: "#fca5a5", borderRadius: 8, padding: "6px 12px",
                                   fontSize: 11.5, fontWeight: 700, cursor: "pointer",
                                   whiteSpace: "nowrap" }}>
                    Revoke
                  </button>
                  <button data-testid={`active-comp-delete-${c.id}`}
                          onClick={() => deleteUser(c.email)}
                          disabled={actionBusy}
                          title="Permanently remove from all admin lists"
                          style={{ background: "transparent", border: "1px solid #ef4444",
                                   color: "#ef4444", borderRadius: 8, padding: "6px 10px",
                                   fontSize: 11.5, fontWeight: 700, cursor: "pointer",
                                   whiteSpace: "nowrap", marginLeft: 4 }}>
                    Delete
                  </button>
                </div>
              );
            })}
          </div>
          )}

          {/* 🔁 Restore deleted users — separate collapsible section so the founder
              can recover accounts deleted by mistake. Hidden by default. */}
          <button data-testid="comp-deleted-toggle"
                  onClick={() => setShowDeleted(s => !s)}
                  style={{ width: "100%", background: "transparent", border: "none", padding: "10px 0 4px",
                           display: "flex", alignItems: "center", cursor: "pointer" }}>
            <span style={{ fontSize: 10.5, color: "var(--text-muted)", fontWeight: 600, letterSpacing: "0.04em", textTransform: "uppercase" }}>
              {showDeleted ? "▼" : "▶"} 🗑 Recently deleted ({deletedUsers.length})
            </span>
          </button>
          {showDeleted && (
            <div data-testid="comp-deleted-list" style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 6, maxHeight: 240, overflowY: "auto" }}>
              {deletedUsers.length === 0 ? (
                <div style={{ fontSize: 11.5, color: "var(--text-muted)", padding: "10px", textAlign: "center", border: "1px dashed var(--line)", borderRadius: 8 }}>
                  No deleted users to restore.
                </div>
              ) : deletedUsers.map(d => {
                const stillHasComp = d.comp_pro_until && new Date(d.comp_pro_until) > new Date();
                return (
                  <div key={d.id} data-testid={`deleted-user-${d.id}`}
                       style={{ background: "rgba(120,120,120,0.06)", border: "1px dashed var(--line)",
                                borderRadius: 10, padding: 8, display: "flex", alignItems: "center",
                                justifyContent: "space-between", gap: 8 }}>
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ fontSize: 12, color: "var(--text)", fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {d.email}
                      </div>
                      <div style={{ fontSize: 10.5, color: "var(--text-muted)" }}>
                        {d.full_name || "—"} · deleted {(d.deleted_at || "").slice(0, 10)}
                        {stillHasComp && <span style={{ color: "var(--gold)" }}> · Pro until {d.comp_pro_until.slice(0,10)}</span>}
                      </div>
                    </div>
                    <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                    <button data-testid={`deleted-restore-${d.id}`}
                            onClick={() => restoreUser(d.email)} disabled={actionBusy}
                            style={{ background: "var(--gold)", border: "none", color: "#1a1300",
                                     borderRadius: 8, padding: "5px 12px", fontSize: 11, fontWeight: 700,
                                     cursor: "pointer", whiteSpace: "nowrap" }}>
                      Restore
                    </button>
                    <button data-testid={`deleted-purge-${d.id}`}
                            onClick={() => purgeUser(d.email)} disabled={actionBusy}
                            title="Permanently delete from database (cannot be undone)"
                            style={{ background: "transparent", border: "1px solid #ef4444",
                                     color: "#ef4444", borderRadius: 8, padding: "5px 10px",
                                     fontSize: 11, fontWeight: 700, cursor: "pointer", whiteSpace: "nowrap" }}>
                      Delete
                    </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function MicAccessButton() {
  // Three states the user can be in:
  //   • "idle"    — never asked yet
  //   • "granted" — browser permission granted AND the user hasn't soft-disabled in the app
  //   • "denied"  — browser blocked it (must be re-enabled in browser/OS settings)
  //   • "soft_disabled" — browser permission still there, but the user clicked "Disable"
  //                       in the app. We store an `aa_mic_disabled` flag in localStorage
  //                       and the rest of the app respects it. To re-enable in-app we just
  //                       clear the flag. To FULLY revoke the OS permission, the user has
  //                       to do it in browser settings — we surface clear instructions.
  const [state, setState] = useState("idle");
  const [showHardDisableHelp, setShowHardDisableHelp] = useState(false);

  // Read current permission + the soft-disable flag on mount and on visibility change
  // (so revoking it in browser settings is reflected when they come back to the tab).
  const refresh = async () => {
    const softDisabled = localStorage.getItem("aa_mic_disabled") === "1";
    if (!navigator.permissions || !navigator.permissions.query) {
      setState(softDisabled ? "soft_disabled" : "idle"); return;
    }
    try {
      const p = await navigator.permissions.query({ name: "microphone" });
      if (p.state === "denied") setState("denied");
      else if (p.state === "granted") setState(softDisabled ? "soft_disabled" : "granted");
      else setState(softDisabled ? "soft_disabled" : "idle");
    } catch { setState(softDisabled ? "soft_disabled" : "idle"); }
  };
  useEffect(() => {
    refresh();
    const onVis = () => { if (document.visibilityState === "visible") refresh(); };
    document.addEventListener("visibilitychange", onVis);
    return () => document.removeEventListener("visibilitychange", onVis);
  }, []);

  const request = async () => {
    if (!navigator.mediaDevices?.getUserMedia) { setState("unsupported"); return; }
    try {
      const s = await navigator.mediaDevices.getUserMedia({ audio: true });
      s.getTracks().forEach(tr => tr.stop());
      localStorage.removeItem("aa_mic_disabled");
      setState("granted");
      aaToast("Microphone enabled", "success");
    } catch { setState("denied"); aaToast("Microphone permission denied", "error"); }
  };

  const softDisable = () => {
    // App-level disable. Lex won't trigger any mic flows while this flag is set.
    // The browser-level permission stays granted (we can't revoke it programmatically) —
    // we surface a "Want to fully revoke?" helper for users who care.
    localStorage.setItem("aa_mic_disabled", "1");
    setState("soft_disabled");
    setShowHardDisableHelp(true);
    aaToast("Microphone disabled in AI Advocate", "info");
  };

  const reEnable = () => {
    localStorage.removeItem("aa_mic_disabled");
    setShowHardDisableHelp(false);
    refresh();
    aaToast("Microphone re-enabled", "success");
  };

  if (state === "unsupported") {
    return (
      <div style={{ padding: "10px 16px", borderRadius: 10, background: "rgba(120,120,120,0.1)",
                    color: "var(--text-muted)", fontSize: 13, textAlign: "center" }}>
        Not supported on this device
      </div>
    );
  }
  if (state === "denied") {
    return (
      <div>
        <div style={{ padding: "10px 16px", borderRadius: 10, background: "rgba(239,68,68,0.12)",
                      border: "1px solid #ef4444", color: "#fca5a5", fontSize: 12, textAlign: "center", marginBottom: 8 }}>
          Blocked by your browser
        </div>
        <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5 }}>
          To enable: tap the lock/aA icon in your browser's address bar → Site Settings → Microphone → Allow.
          On iPhone, also check Settings → Privacy &amp; Security → Microphone is ON for your browser.
        </div>
      </div>
    );
  }
  if (state === "granted") {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        <div data-testid="mic-status-granted"
             style={{ padding: "10px 16px", borderRadius: 10,
                      background: "rgba(34,197,94,0.15)", border: "1px solid #22c55e",
                      color: "#22c55e", fontSize: 13, fontWeight: 700, textAlign: "center" }}>
          ✓ Microphone enabled
        </div>
        <button data-testid="mic-disable-btn" onClick={softDisable}
          style={{ padding: "8px 14px", borderRadius: 10, cursor: "pointer",
                   background: "transparent", color: "#fca5a5", border: "1px solid #7f1d1d",
                   fontSize: 12, fontWeight: 600, width: "100%" }}>
          Disable microphone
        </button>
      </div>
    );
  }
  if (state === "soft_disabled") {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        <div style={{ padding: "10px 16px", borderRadius: 10,
                      background: "rgba(120,120,120,0.10)", border: "1px solid #555",
                      color: "var(--text-muted)", fontSize: 13, fontWeight: 700, textAlign: "center" }}>
          ✕ Microphone disabled
        </div>
        <button data-testid="mic-reenable-btn" onClick={reEnable}
          style={{ padding: "10px 16px", borderRadius: 10, cursor: "pointer",
                   background: "var(--gold)", color: "#1a1300", border: "none",
                   fontSize: 13, fontWeight: 700, width: "100%" }}>
          Re-enable microphone
        </button>
        {showHardDisableHelp && (
          <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5, padding: "8px 4px 0" }}>
            We've stopped Lex from using your mic. To <strong>fully revoke</strong> the OS permission,
            open your browser address bar → tap the lock/aA icon → Microphone → set to Deny.
            On iPhone you can also revoke it via Settings → Privacy &amp; Security → Microphone.
          </div>
        )}
      </div>
    );
  }
  // idle
  return (
    <button data-testid="mic-access-btn" onClick={request}
      style={{ padding: "10px 16px", borderRadius: 10, cursor: "pointer",
               background: "var(--gold)", color: "#1a1300", border: "none",
               fontSize: 13, fontWeight: 700, width: "100%" }}>
      Enable microphone
    </button>
  );
}

// Emergency Contacts + Lawyer Standby + Watch SOS setup — Settings section.
// This is the life-safety configuration the user fills in BEFORE they ever need it.
function EmergencyContactsCard({ lang, user }) {
  const [contacts, setContacts] = useState([]);
  const [standby, setStandby] = useState(false);
  const [radius, setRadius] = useState(25);
  const [sosMsg, setSosMsg] = useState("");
  const [watchToken, setWatchToken] = useState(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [showWatch, setShowWatch] = useState(false);
  const [trackWindow, setTrackWindow] = useState(60);   // minutes

  useEffect(() => {
    api.get("/emergency/contacts").then(r => {
      setContacts(r.data?.contacts || []);
      setStandby(!!r.data?.lawyer_standby_enabled);
      setRadius(r.data?.lawyer_standby_radius_km || 25);
      setSosMsg(r.data?.sos_message || "");
      setWatchToken(r.data?.watch_token || null);
      setTrackWindow(r.data?.tracking_window_minutes || 60);
    }).catch(() => {});
  }, []);

  const addContact = () => {
    setContacts(c => [...c, { name: "", relationship: "", phone: "", include_in_sos: true, is_lawyer: false }]);
  };
  const updateContact = (i, patch) => {
    setContacts(c => c.map((x, idx) => idx === i ? { ...x, ...patch } : x));
  };
  const removeContact = async (i) => {
    // Persist the deletion immediately so re-opening Settings doesn't show the row again.
    // Previously we only mutated local state, which let stale contacts re-appear after refresh.
    const next = contacts.filter((_, idx) => idx !== i);
    setContacts(next);
    try {
      await api.post("/emergency/contacts", {
        contacts: next.filter(c => c.name && c.phone),
        lawyer_standby_enabled: standby,
        lawyer_standby_radius_km: radius,
        sos_message: sosMsg,
        tracking_window_minutes: trackWindow,
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 1500);
    } catch (e) {
      // Don't roll back UI — user can re-save. Just surface a soft hint.
      console.warn("Auto-save after remove failed:", e);
    }
  };
  const save = async () => {
    setBusy(true); setSaved(false);
    try {
      await api.post("/emergency/contacts", {
        contacts: contacts.filter(c => c.name && c.phone),
        lawyer_standby_enabled: standby,
        lawyer_standby_radius_km: radius,
        sos_message: sosMsg,
        tracking_window_minutes: trackWindow,
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Could not save. Try again.", "error");
    } finally { setBusy(false); }
  };
  const generateWatchToken = async () => {
    try {
      const { data } = await api.post("/emergency/watch-token");
      setWatchToken(data.watch_token);
      setShowWatch(true);
      aaToast("Watch link generated", "success");
    } catch (e) { aaToast(e?.response?.data?.detail || "Could not generate watch link. Try again.", "error"); }
  };

  const apiOrigin = (process.env.REACT_APP_BACKEND_URL || "").replace(/\/$/, "");
  const watchUrl = watchToken ? `${apiOrigin}/api/emergency/silent-sos?wt=${watchToken}&src=watch` : "";

  return (
    <div data-testid="settings-emergency-contacts" style={{ background: "var(--bg-card)", border: "1px solid #7f1d1d", borderRadius: 14, padding: 16, marginBottom: 12 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
        <AlertTriangle size={18} style={{ color: "#fca5a5" }} />
        <span style={{ fontWeight: 600, color: "#fca5a5" }}>Emergency contacts & SOS</span>
      </div>
      <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 12 }}>
        These are the people Lex notifies the instant you press the red SOS button — family, your lawyer, anyone you trust. Star one as <strong>"My Lawyer"</strong>.
      </div>

      {contacts.length === 0 && (
        <div style={{ fontSize: 12, color: "var(--text-muted)", textAlign: "center", padding: 14, border: "1px dashed var(--line)", borderRadius: 10, marginBottom: 10 }}>
          No contacts yet. Add at least one trusted person.
        </div>
      )}
      {contacts.map((c, i) => (
        <div key={i} data-testid={`ec-row-${i}`} style={{ background: "rgba(0,0,0,0.3)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, marginBottom: 8 }}>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 6, marginBottom: 6 }}>
            <input className="input" data-testid={`ec-name-${i}`} placeholder="Name" value={c.name || ""} onChange={(e) => updateContact(i, { name: e.target.value })} />
            <input className="input" data-testid={`ec-rel-${i}`} placeholder="Relationship" value={c.relationship || ""} onChange={(e) => updateContact(i, { relationship: e.target.value })} />
          </div>
          <input className="input" data-testid={`ec-phone-${i}`} placeholder="+44…" value={c.phone || ""} onChange={(e) => updateContact(i, { phone: e.target.value })} style={{ marginBottom: 6 }} />
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
            <label style={{ display: "flex", alignItems: "center", gap: 6, cursor: "pointer", fontSize: 11.5 }}>
              <input type="checkbox" data-testid={`ec-lawyer-${i}`} checked={!!c.is_lawyer}
                onChange={(e) => {
                  // Only ONE can be lawyer — uncheck others
                  setContacts(cs => cs.map((x, idx) => ({ ...x, is_lawyer: idx === i ? e.target.checked : (e.target.checked ? false : x.is_lawyer) })));
                }} style={{ accentColor: "var(--gold)" }} />
              <Star size={12} style={{ color: c.is_lawyer ? "var(--gold)" : "var(--text-muted)" }} />
              My Lawyer
            </label>
            <label style={{ display: "flex", alignItems: "center", gap: 6, cursor: "pointer", fontSize: 11.5 }}>
              <input type="checkbox" data-testid={`ec-sos-${i}`} checked={!!c.include_in_sos}
                onChange={(e) => updateContact(i, { include_in_sos: e.target.checked })} style={{ accentColor: "var(--gold)" }} />
              SOS
            </label>
            <button data-testid={`ec-remove-${i}`} onClick={() => removeContact(i)}
              style={{ background: "transparent", border: "1px solid #7f1d1d", color: "#fca5a5", borderRadius: 8, padding: "4px 8px", fontSize: 11, cursor: "pointer" }}>
              <Trash2 size={11} />
            </button>
          </div>
        </div>
      ))}
      <button data-testid="ec-add" onClick={addContact} className="btn-ghost" style={{ width: "100%", marginTop: 4, fontSize: 12 }}>
        + Add another contact
      </button>

      <div style={{ borderTop: "1px solid var(--line)", margin: "14px 0 10px" }} />
      <label style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8, cursor: "pointer", marginBottom: 8 }}>
        <div>
          <div style={{ fontWeight: 600, fontSize: 13 }}>Lawyer Standby fallback</div>
          <div style={{ fontSize: 10.5, color: "var(--text-muted)" }}>If nobody acknowledges within 60s, alert the nearest 3 emergency-standby solicitors. <em>Pro only.</em></div>
        </div>
        <input type="checkbox" data-testid="ec-standby" checked={standby} onChange={(e) => setStandby(e.target.checked)}
          style={{ width: 38, height: 22, accentColor: "var(--gold)" }} />
      </label>
      {standby && (
        <div style={{ marginBottom: 10 }}>
          <label style={{ fontSize: 11, color: "var(--text-muted)" }}>Search radius: {radius}km</label>
          <input type="range" min={5} max={100} step={5} value={radius} onChange={(e) => setRadius(Number(e.target.value))} style={{ width: "100%", accentColor: "var(--gold)" }} />
        </div>
      )}
      <textarea className="input" data-testid="ec-sos-msg" rows={2} placeholder="Pre-written SOS message (e.g. 'I've been detained, please call my lawyer and embassy.')"
        value={sosMsg} onChange={(e) => setSosMsg(e.target.value)} style={{ marginBottom: 10 }} />

      {/* 📍 Live Location Tracking Window — how long the app keeps sharing location after SOS fires.
          Default 1h, max 24h Pro / 2h Free. Family taps the SMS link to watch live position. */}
      <div data-testid="ec-track-window" style={{ background: "rgba(34,211,238,0.05)", border: "1px solid #155e75", borderRadius: 10, padding: 10, marginBottom: 12 }}>
        <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 4, color: "#67e8f9" }}>📍 Live Location after SOS</div>
        <div style={{ fontSize: 11, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 10 }}>
          When you fire the SOS, your phone shares your live location for this long. Family taps the map link in the SMS to follow you in real-time. Auto-stops when the window ends — or stop it any time from the in-app banner.
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 6 }}>
          {[15, 60, 360, 720, 1440].map(min => {
            const label = min < 60 ? `${min}m` : min < 1440 ? `${min/60}h` : "24h";
            const sel = trackWindow === min;
            return (
              <button key={min} data-testid={`ec-track-${min}`} onClick={() => setTrackWindow(min)}
                style={{
                  padding: "8px 4px", borderRadius: 8, cursor: "pointer",
                  background: sel ? "#67e8f9" : "transparent",
                  color: sel ? "#012a36" : "#67e8f9",
                  border: `1px solid ${sel ? "#67e8f9" : "#155e75"}`,
                  fontSize: 12, fontWeight: 700,
                }}>
                {label}
              </button>
            );
          })}
        </div>
        <div style={{ fontSize: 10.5, color: "var(--text-muted)", marginTop: 8, lineHeight: 1.5 }}>
          Default: 1 hour. Hard maximum: 24 hours (GDPR proportionality). Available on every tier — life-safety should never be paywalled.
          <br />Lawful basis: vital interests (UK GDPR Art 6(1)(d)) — triggered only by your own SOS tap.
        </div>
      </div>

      <button onClick={save} disabled={busy} className="btn-gold w-full" data-testid="ec-save"
        style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 6, marginBottom: 12 }}>
        {busy ? <span className="spinner" /> : saved ? <Check size={14} /> : null}
        {saved ? "Saved" : "Save emergency settings"}
      </button>

      {/* WATCH SOS — covert smartwatch trigger */}
      <div style={{ borderTop: "1px solid var(--line)", paddingTop: 12 }}>
        <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 4, display: "flex", alignItems: "center", gap: 6 }}>
          ⌚ Covert Watch SOS
        </div>
        <div style={{ fontSize: 11, color: "var(--text-muted)", lineHeight: 1.5, marginBottom: 8 }}>
          For situations where you can't reach your phone — hostile interrogations abroad, abduction, intimidation. One-tap watch shortcut silently records the SOS and, if Lawyer Standby is on, pings the nearest 3 firms server-side.
          <br /><br />
          <strong style={{ color: "#fca5a5" }}>⚠ Limit:</strong> a watch-fired SOS does NOT send SMS to family — that requires your phone. For full family SMS dispatch, fire SOS from the phone's Emergency button. The watch is the silent backup that activates the law-firm fallback.
        </div>
        {!watchToken ? (
          <button onClick={generateWatchToken} className="btn-ghost w-full" data-testid="ec-watch-generate" style={{ fontSize: 12 }}>
            Generate covert watch link
          </button>
        ) : (
          <>
            <button onClick={() => setShowWatch(s => !s)} className="btn-ghost w-full" data-testid="ec-watch-toggle" style={{ fontSize: 12, marginBottom: 8 }}>
              {showWatch ? "Hide setup link" : "Show setup link"}
            </button>
            {showWatch && (
              <div data-testid="ec-watch-setup" style={{ background: "#0a0a0a", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 10, fontSize: 11, lineHeight: 1.6 }}>
                <div style={{ color: "var(--gold)", fontWeight: 700, marginBottom: 6 }}>YOUR PRIVATE SOS URL</div>
                <input className="input" readOnly value={watchUrl} onClick={(e) => e.target.select()} style={{ fontSize: 10.5, marginBottom: 8 }} data-testid="ec-watch-url" />
                <div style={{ color: "var(--text-dim)", marginBottom: 6 }}><strong>Apple Watch:</strong> on your iPhone, open <em>Shortcuts</em> → + → "Get Contents of URL" → paste the link above → set Method to GET → tap the share icon → "Add to Apple Watch". Now add the shortcut as a complication on your watch face. One tap = silent SOS.</div>
                {!IS_NATIVE && (
                  <div style={{ color: "var(--text-dim)", marginBottom: 6 }}><strong>Other smartwatches:</strong> use any HTTP shortcut app that supports GET requests to the URL above, then save it as a watch tile.</div>
                )}
                <div style={{ color: "#fca5a5", fontStyle: "italic", marginTop: 6 }}>⚠ Keep this URL private — anyone with it can fire an SOS as you. Regenerate any time to invalidate the old one.</div>
                <button onClick={generateWatchToken} className="btn-ghost" style={{ marginTop: 8, fontSize: 11, padding: "5px 10px" }} data-testid="ec-watch-rotate">
                  Rotate (invalidate old link)
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

function BottomNav({ lang, active = "home", onNav, hasAccess, requireSub, badges = {} }) {
  // LEX is always centred. Up to 4 user-customisable slots: 2 left + 2 right.
  // Lawyer icon uses the GAVEL (lawyer.png) so it matches the "Find a Lawyer"
  // dashboard tile — tapping nav Lawyers opens that same screen.
  const NAV_OPTIONS = {
    reminders: { icon: "/icons/reminder.png", lbl: t(lang, "reminders") || "Reminders" },
    vault:     { icon: "/icons/vault.png",    lbl: t(lang, "vault") || "Vault" },
    cases:     { icon: "/icons/files.png",    lbl: t(lang, "cases") || "Cases" },
    lawyers:   { icon: "/icons/lawyer.png",   lbl: t(lang, "lawyers") || "Lawyers" },
    hearing:   { icon: "/icons/hearing.png",  lbl: t(lang, "hearingRecorder") || "Hearings" },
    letter:    { icon: "/icons/letter.png",   lbl: "Letters" },
    contracts: { icon: "/icons/contract.png", lbl: "Contracts" },
    legal_aid: { icon: "/icons/aid.png",      lbl: t(lang, "freeLegalAid") || "Aid" },
  };
  const [slots, setSlots] = useState(() => loadNavSlots());
  useEffect(() => {
    const sync = () => setSlots(loadNavSlots());
    window.addEventListener("aa:nav-slots", sync);
    return () => window.removeEventListener("aa:nav-slots", sync);
  }, []);

  const handle = (k) => {
    if (k === "lex" && !hasAccess) { requireSub(); return; }
    onNav(k);
  };

  // Pad arrays to exactly 2 either side so LEX is geometrically centred.
  const left = slots.slice(0, 2);
  const right = slots.slice(2, 4);
  const leftPadded = [...left, ...Array(Math.max(0, 2 - left.length)).fill(null)];
  const rightPadded = [...right, ...Array(Math.max(0, 2 - right.length)).fill(null)];

  const renderSlot = (k, fallbackKey) => {
    if (!k) {
      // empty placeholder keeps the LEX button centred
      return <div key={fallbackKey} style={{ flex: 1 }} />;
    }
    const cfg = NAV_OPTIONS[k];
    if (!cfg) return <div key={fallbackKey} style={{ flex: 1 }} />;
    return (
      <button key={k} data-testid={`nav-${k}`} onClick={() => handle(k)}
              style={{ background: "transparent", border: "none", display: "flex", flexDirection: "column", alignItems: "center", gap: 3, flex: 1, cursor: "pointer", padding: 4, position: "relative" }}>
        <div style={{ position: "relative", display: "inline-flex" }}>
          <img src={cfg.icon} alt="" style={{
            width: 26, height: 26, objectFit: "contain",
            opacity: active === k ? 1 : 0.65,
            filter: active === k ? "drop-shadow(0 0 6px rgba(247,201,72,0.55))" : "none",
            transition: "opacity 150ms, filter 150ms",
          }} />
          {badges[k] > 0 && (
            <span data-testid={`nav-${k}-badge`} style={{
              position: "absolute", top: -4, right: -6,
              minWidth: 14, height: 14, padding: "0 4px",
              borderRadius: 7, background: "var(--gold)", color: "#1a1300",
              fontSize: 9, fontWeight: 800, display: "inline-flex",
              alignItems: "center", justifyContent: "center",
              boxShadow: "0 0 8px rgba(247,201,72,0.7)",
            }}>{badges[k] > 9 ? "9+" : badges[k]}</span>
          )}
        </div>
        <span style={{ fontSize: 10, color: active === k ? "var(--gold)" : "var(--gold-soft)", letterSpacing: "0.04em" }}>{cfg.lbl}</span>
      </button>
    );
  };

  return (
    <nav data-testid="bottom-nav" style={{
      position: "fixed", bottom: 0, left: 0, right: 0,
      display: "flex", justifyContent: "space-around", alignItems: "center",
      background: "rgba(8,8,8,0.92)", backdropFilter: "blur(12px)",
      borderTop: "1px solid var(--line)",
      padding: "8px 8px 14px", zIndex: 50,
    }}>
      {leftPadded.map((k, i) => renderSlot(k, `L${i}`))}
      <div key="lex" data-testid="nav-lex" onClick={() => handle("lex")}
           style={{ display: "flex", flexDirection: "column", alignItems: "center", flex: 1, cursor: "pointer" }}>
        <div data-testid="nav-lex-avatar" style={{
          width: 60, height: 60, borderRadius: "50%",
          background: "#000",
          border: "3px solid var(--gold)", marginTop: -22, overflow: "hidden",
          display: "flex", alignItems: "center", justifyContent: "center",
          boxShadow: "0 4px 22px rgba(247,201,72,0.55)",
        }}>
          <img src="/assets/lex.jpg" alt="Lex" style={{ width: "100%", height: "100%", objectFit: "cover", borderRadius: "50%", mixBlendMode: "lighten" }} />
        </div>
      </div>
      {rightPadded.map((k, i) => renderSlot(k, `R${i}`))}
    </nav>
  );
}

// ---------- Dashboard ----------
// 🎁 Gift banner for users granted free Pro by the owner. Persists until they
// dismiss it (per comp_pro_until timestamp so a re-grant shows it again).
function CompGiftBanner({ user, lang }) {
  const compUntil = user?.comp_pro_until;
  const isComp = !!user?.is_comp && !!compUntil;
  const dismissKey = `aa_comp_gift_seen_${compUntil || ""}`;
  const [dismissed, setDismissed] = useState(() => isComp && localStorage.getItem(dismissKey) === "1");

  if (!isComp || dismissed) return null;

  const daysLeft = user.comp_pro_days_remaining ?? 0;
  const isLifetime = compUntil && new Date(compUntil).getFullYear() > 2050;

  const dismiss = () => {
    localStorage.setItem(dismissKey, "1");
    setDismissed(true);
  };

  return (
    <div data-testid="comp-gift-banner" style={{
      position: "relative",
      background: "linear-gradient(135deg, rgba(247,201,72,0.30), rgba(247,201,72,0.10) 60%, rgba(220,38,38,0.12))",
      border: "2px solid var(--gold)",
      borderRadius: 14, padding: "14px 16px", marginBottom: 14,
      boxShadow: "0 0 30px rgba(247,201,72,0.30)",
      overflow: "hidden",
    }}>
      {/* Subtle shimmer overlay */}
      <div style={{
        position: "absolute", inset: 0, pointerEvents: "none",
        background: "radial-gradient(ellipse at top right, rgba(255,255,255,0.18), transparent 60%)",
      }} />
      <div style={{ display: "flex", alignItems: "center", gap: 12, position: "relative" }}>
        <div style={{ fontSize: 30, lineHeight: 1, flexShrink: 0 }}>🎁</div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 13, fontWeight: 800, color: "var(--gold)", letterSpacing: "0.05em", marginBottom: 2 }}>
            YOU'VE BEEN GIFTED PRO ACCESS
          </div>
          <div style={{ fontSize: 12.5, color: "#fff", lineHeight: 1.45 }}>
            {isLifetime
              ? "The AI Advocate team has gifted you full Pro features — for life. Welcome to the inner circle."
              : `The AI Advocate team has gifted you full Pro features for ${daysLeft} more day${daysLeft === 1 ? "" : "s"}. Enjoy.`}
          </div>
          <div style={{ fontSize: 10.5, color: "var(--gold-soft)", marginTop: 4, opacity: 0.85 }}>
            ✓ Deep Think · ✓ Translation Mode · ✓ Whisper Mode · ✓ Lawyer Standby · ✓ 24h SOS tracking
          </div>
        </div>
        <button data-testid="comp-gift-dismiss" onClick={dismiss}
          aria-label="Dismiss"
          style={{
            background: "transparent", border: "1px solid var(--gold-deep)",
            color: "var(--gold)", borderRadius: 8, padding: "5px 10px",
            fontSize: 11, fontWeight: 700, cursor: "pointer", flexShrink: 0,
          }}>
          Got it
        </button>
      </div>
    </div>
  );
}

// 🎁 Winback Day Pass banner — fires for free users who've hit the chat cap AND
// dismissed the upgrade modal twice. Lifetime once per account (backend enforces).
// Goal: turn a frustrated user into a paying user. Pampered users don't convert.
function WinbackGiftBanner({ user, lang, refreshUser }) {
  const [eligible, setEligible] = useState(false);
  const [claiming, setClaiming] = useState(false);
  const [dismissed, setDismissed] = useState(() => sessionStorage.getItem("aa_winback_dismissed") === "1");

  useEffect(() => {
    // Only check for free-tier users — saves a network call for everyone else.
    if (!user || user.tier !== "free" || dismissed) return;
    if (user.winback_gifted_at) return;  // already claimed once — never refire
    api.get("/winback/eligibility").then(r => {
      if (r.data?.eligible) setEligible(true);
    }).catch(() => {});
  }, [user, dismissed]);

  if (!eligible || dismissed) return null;

  const claim = async () => {
    setClaiming(true);
    try {
      await api.post("/winback/claim");
      sessionStorage.setItem("aa_winback_dismissed", "1");
      setDismissed(true);
      try { refreshUser && refreshUser(); } catch {}
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Could not claim the gift. Please try again.", "error");
    } finally { setClaiming(false); }
  };

  const dismiss = () => {
    sessionStorage.setItem("aa_winback_dismissed", "1");
    setDismissed(true);
  };

  return (
    <div data-testid="winback-gift-banner" style={{
      position: "relative",
      background: "linear-gradient(135deg, rgba(247,201,72,0.35), rgba(247,201,72,0.10) 60%, rgba(34,197,94,0.15))",
      border: "2px solid var(--gold)",
      borderRadius: 14, padding: "14px 16px", marginBottom: 14,
      boxShadow: "0 0 30px rgba(247,201,72,0.35)",
      overflow: "hidden",
    }}>
      <div style={{ position: "absolute", inset: 0, pointerEvents: "none",
        background: "radial-gradient(ellipse at top right, rgba(255,255,255,0.18), transparent 60%)",
      }} />
      <div style={{ display: "flex", alignItems: "center", gap: 12, position: "relative" }}>
        <div style={{ fontSize: 30, lineHeight: 1, flexShrink: 0 }}>🎁</div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ fontSize: 12.5, fontWeight: 800, color: "var(--gold)", letterSpacing: "0.05em", marginBottom: 2 }}>
            ON US — 24h DAY PASS, FREE
          </div>
          <div style={{ fontSize: 12.5, color: "#fff", lineHeight: 1.45 }}>
            Looks like you've been hitting the free limit. Here's a free 24h Plus pass — no card, no catch.
          </div>
          <div style={{ fontSize: 10.5, color: "var(--gold-soft)", marginTop: 4, opacity: 0.85 }}>
            ✓ 50 Lex messages · ✓ 5 evidence photos · ✓ Voice mode
          </div>
        </div>
      </div>
      <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
        <button data-testid="winback-claim-btn" onClick={claim} disabled={claiming}
          className="btn-gold" style={{ flex: 1, padding: "8px 12px", fontSize: 13 }}>
          {claiming ? <span className="spinner" /> : "Claim free Day Pass"}
        </button>
        <button data-testid="winback-dismiss-btn" onClick={dismiss}
          style={{ background: "transparent", border: "1px solid var(--gold-deep)",
                   color: "var(--gold)", borderRadius: 10, padding: "5px 12px",
                   fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
          No thanks
        </button>
      </div>
    </div>
  );
}

// =============================== SMART DOC ROUTER ===============================
// Hero banner on the home dashboard that asks ONE question — "what kind of document
// do you have?" — and routes the user to the right specialist tool. Eliminates
// the "do I use Contract Tools / Letter Reader / paperclip in chat?" paralysis.


function DocSmartRouter({ lang, onPickContract, onPickLetter, onPickOther }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        data-testid="doc-smart-router-open"
        onClick={() => setOpen(true)}
        style={{
          width: "100%",
          margin: "0 0 14px",
          padding: "16px 14px",
          background: "linear-gradient(135deg, rgba(247,201,72,0.18), rgba(247,201,72,0.05))",
          border: "1px solid var(--gold-deep)",
          borderRadius: 14,
          color: "var(--text)",
          textAlign: "left",
          cursor: "pointer",
          display: "flex", alignItems: "center", gap: 12,
        }}>
        <span style={{ fontSize: 28, lineHeight: 1 }}>📎</span>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: 14, fontWeight: 800, color: "var(--gold)", letterSpacing: "0.02em" }}>
            I have a document — help me
          </div>
          <div style={{ fontSize: 11.5, color: "var(--text-dim)", marginTop: 2, lineHeight: 1.4 }}>
            Contract, solicitor letter, or anything else — we'll point you to the right tool in one tap.
          </div>
        </div>
        <span style={{ color: "var(--gold)", fontSize: 18 }}>→</span>
      </button>

      {open && (
        <div data-testid="doc-smart-router-modal"
             onClick={(e) => { if (e.target === e.currentTarget) setOpen(false); }}
             style={{
               position: "fixed", inset: 0, background: "rgba(0,0,0,0.65)",
               display: "flex", alignItems: "flex-end", justifyContent: "center", zIndex: 1000,
             }}>
          <div style={{
            background: "var(--bg)", borderTopLeftRadius: 16, borderTopRightRadius: 16,
            padding: 20, width: "100%", maxWidth: 480, maxHeight: "80vh", overflow: "auto",
            border: "1px solid var(--gold-deep)", borderBottom: "none",
          }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <div style={{ fontSize: 16, fontWeight: 800, color: "var(--gold)" }}>
                What kind of document?
              </div>
              <button onClick={() => setOpen(false)} data-testid="doc-smart-router-close"
                      style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer" }}>
                <X size={18} />
              </button>
            </div>

            <button data-testid="doc-router-pick-contract"
                    onClick={() => { setOpen(false); onPickContract(); }}
                    style={{
                      width: "100%", textAlign: "left",
                      background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)",
                      borderRadius: 12, padding: 14, marginBottom: 10, color: "var(--text)", cursor: "pointer",
                      display: "flex", gap: 12, alignItems: "flex-start",
                    }}>
              <span style={{ fontSize: 26, lineHeight: 1 }}>📄</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 3, color: "var(--gold)" }}>
                  A contract or agreement
                </div>
                <div style={{ fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.45 }}>
                  Tenancy agreement, employment contract, NDA, service terms, lease, etc.
                  <br />→ <strong style={{ color: "var(--text)" }}>Contract Tools</strong> · clause-by-clause risk review + negotiation points
                </div>
              </div>
            </button>

            <button data-testid="doc-router-pick-letter"
                    onClick={() => { setOpen(false); onPickLetter(); }}
                    style={{
                      width: "100%", textAlign: "left",
                      background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)",
                      borderRadius: 12, padding: 14, marginBottom: 10, color: "var(--text)", cursor: "pointer",
                      display: "flex", gap: 12, alignItems: "flex-start",
                    }}>
              <span style={{ fontSize: 26, lineHeight: 1 }}>📬</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 3, color: "var(--gold)" }}>
                  A solicitor or official letter
                </div>
                <div style={{ fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.45 }}>
                  Letter before action, Section 21 notice, debt demand, employment dismissal, court summons.
                  <br />→ <strong style={{ color: "var(--text)" }}>Letter Reader</strong> · threat-meter (1–10) + reply drafted in three tones
                </div>
              </div>
            </button>

            <button data-testid="doc-router-pick-other"
                    onClick={() => { setOpen(false); onPickOther(); }}
                    style={{
                      width: "100%", textAlign: "left",
                      background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)",
                      borderRadius: 12, padding: 14, marginBottom: 6, color: "var(--text)", cursor: "pointer",
                      display: "flex", gap: 12, alignItems: "flex-start",
                    }}>
              <span style={{ fontSize: 26, lineHeight: 1 }}>📎</span>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 3, color: "var(--gold)" }}>
                  Something else — just chat about it
                </div>
                <div style={{ fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.45 }}>
                  Court papers, conveyance report, witness statement, divorce bundle, anything.
                  <br />→ <strong style={{ color: "var(--text)" }}>Ask Lex</strong> · attach via 📎 paperclip · ask any follow-up
                </div>
              </div>
            </button>

            <div style={{ fontSize: 10.5, color: "var(--text-muted)", textAlign: "center", marginTop: 10, lineHeight: 1.4 }}>
              Not sure? Pick "Something else" — Lex will read it and recommend the right tool.
            </div>
          </div>
        </div>
      )}
    </>
  );
}


function Dashboard({ user, lang, country, setLang, setCountry, onLogout, refreshUser }) {
  const [modal, setModal] = useState(null); // {type, title, category}
  const [showLang, setShowLang] = useState(false);
  const [showSub, setShowSub] = useState(false);
  const [subPreset, setSubPreset] = useState("plus");
  const [showSettings, setShowSettings] = useState(false);
  const [showSuggest, setShowSuggest] = useState(false);
  const [showTimeline, setShowTimeline] = useState(false);
  const [showAdvertise, setShowAdvertise] = useState(false);
  const [showEmergency, setShowEmergency] = useState(false);
  const [wakeOn, setWakeOn] = useState(() => localStorage.getItem("aa_wake") === "1");

  const tier = user.tier || "free";
  const TIER_RANK = { free: 0, plus: 1, pro: 2, yearly: 2, trial_pro: 2 };
  // Phase 4 (preview flag): Free opens every tile and pays in shared monthly units
  const [p4Open, setP4Open] = useState(false);
  useEffect(() => {
    if (tier !== "free") return;
    api.get("/subscription/usage").then(r => setP4Open(!!r.data?.phase4)).catch(() => {});
  }, [tier]);
  const hasTier = useCallback((req) => p4Open || TIER_RANK[tier] >= TIER_RANK[req], [tier, p4Open]);

  // Save the visitor's free pre-signup answer into their chats
  useEffect(() => {
    const tid = localStorage.getItem("aa_taster_id");
    if (!tid) return;
    localStorage.removeItem("aa_taster_id");
    api.post("/lex/taster/import", { taster_id: tid })
      .then(r => { if (r.data?.imported) aaToast("Your free answer from Lex is saved in your chats"); })
      .catch(() => {});
  }, []);

  // Allow other components (Settings) to open the Subscribe modal with a preset plan
  useEffect(() => {
    const handler = (e) => { setSubPreset(e?.detail?.preset || "pro"); setShowSub(true); };
    window.addEventListener("aa:open-subscribe", handler);
    const wakeHandler = (e) => setWakeOn(!!e?.detail?.enabled);
    window.addEventListener("aa:wake-toggle", wakeHandler);
    // Allow Courtroom Live Assist to hand off a session for full Lex review
    const seedHandler = (e) => {
      const seed = e?.detail?.seed || "";
      const category = e?.detail?.category || "ask_lex";
      const title = e?.detail?.title || "Lex";
      setModal({ type: "chat", category, title, _initialSeed: seed });
    };
    window.addEventListener("aa:open-lex-with-seed", seedHandler);
    // 💬 From CaseFilesModal: continue a case as a Lex chat (resumes the linked
    // session if one exists, otherwise opens a fresh chat with the case_id
    // prefilled so future turns auto-link).
    const continueCaseHandler = (e) => {
      const sid = e?.detail?.session_id || null;
      const caseId = e?.detail?.case_id || null;
      const seed = e?.detail?.seed || "";
      setModal({
        type: "chat", category: "ask_lex", title: "Lex",
        _resumeSession: sid, _caseId: caseId, _initialSeed: seed,
      });
    };
    window.addEventListener("aa:continue-case", continueCaseHandler);
    return () => {
      window.removeEventListener("aa:open-subscribe", handler);
      window.removeEventListener("aa:wake-toggle", wakeHandler);
      window.removeEventListener("aa:open-lex-with-seed", seedHandler);
      window.removeEventListener("aa:continue-case", continueCaseHandler);
    };
  }, []);

  const [voiceMode, setVoiceMode] = useState(null); // {initialText} | null
  const [reviewPrompt, setReviewPrompt] = useState(null); // {daysLeft}
  const [securityAlerts, setSecurityAlerts] = useState([]); // unread security events
  const [casesBadge, setCasesBadge] = useState(0); // # reminders due ≤3 days

  // Trustpilot pre-renewal nudge — once per session, only if backend says it's the right window
  useEffect(() => {
    if (sessionStorage.getItem("aa_review_checked")) return;
    sessionStorage.setItem("aa_review_checked", "1");
    api.get("/review/should-prompt").then(r => {
      if (r.data?.should_prompt) setReviewPrompt({ daysLeft: r.data.days_left });
    }).catch(() => {});
  }, []);

  // 🎟 Top-up success/cancel return from Stripe Checkout. We strip the params
  // after handling so a page refresh doesn't re-fire the toast.
  const [topupToast, setTopupToast] = useState(null); // {pack} | "cancel" | null
  useEffect(() => {
    try {
      const params = new URLSearchParams(window.location.search);
      const status = params.get("topup");
      if (!status) return;
      if (status === "success") {
        setTopupToast({ pack: params.get("pack") || "" });
        // Webhook may take a couple of seconds to land — re-fetch the user a few times
        let n = 0;
        const poll = setInterval(() => {
          n += 1;
          refreshUser && refreshUser();
          if (n >= 4) clearInterval(poll);
        }, 1500);
      } else if (status === "cancel") {
        setTopupToast("cancel");
      }
      // Clean the URL
      params.delete("topup"); params.delete("pack");
      const qs = params.toString();
      window.history.replaceState({}, "", window.location.pathname + (qs ? "?" + qs : ""));
    } catch (e) { /* no-op */ }
  }, []);

  // 🎖 Sanity Check post-checkout toast
  useEffect(() => {
    try {
      const params = new URLSearchParams(window.location.search);
      const status = params.get("sanity");
      if (!status) return;
      if (status === "success") {
        aaToast("🎖 Payment received! A verified UK solicitor will review your answer within 24 hours. You'll get the response by email.", "success");
      } else if (status === "cancel") {
        aaToast("Sanity Check cancelled — no charge.", "info");
      }
      params.delete("sanity"); params.delete("id");
      const qs = params.toString();
      window.history.replaceState({}, "", window.location.pathname + (qs ? "?" + qs : ""));
    } catch (e) { /* no-op */ }
  }, []);

  // Reminders badge — count items due within 3 days, sync to nav-dot + native app-icon
  useEffect(() => {
    let cancelled = false;
    const fetchBadge = async () => {
      try {
        const { data } = await api.get("/reminders/badge");
        if (cancelled) return;
        const n = Number(data?.count || 0);
        setCasesBadge(n);
        setAppIconBadge(n); // best-effort — silent if platform unsupported
      } catch (e) { /* no-op */ }
    };
    fetchBadge();
    const onVis = () => { if (document.visibilityState === "visible") fetchBadge(); };
    document.addEventListener("visibilitychange", onVis);
    const tick = setInterval(fetchBadge, 5 * 60 * 1000); // re-poll every 5 min
    return () => { cancelled = true; document.removeEventListener("visibilitychange", onVis); clearInterval(tick); };
  }, []);

  // If the user arrived via /engage/<token> deep-link, auto-open the Engagements modal
  useEffect(() => {
    if (sessionStorage.getItem("aa_pending_invite")) {
      setModal({ type: "engagements" });
    }
  }, []);

  // Fetch unread security events on mount (e.g. login-from-different-country alerts)
  useEffect(() => {
    api.get("/security/events").then(r => {
      const unread = (r.data?.events || []).filter(e => !e.acknowledged);
      setSecurityAlerts(unread);
    }).catch(() => {});
  }, []);
  // "Hey Lex" wake word — opens Siri-style Voice Mode (Plus+ only)
  const handleWake = useCallback((trailing) => {
    if (modal || voiceMode) return;
    if (!hasTier("plus")) { setSubPreset("plus"); setShowSub(true); return; }
    setVoiceMode({ initialText: trailing || "" });
  }, [modal, voiceMode, hasTier]);
  useHeyLex({ enabled: wakeOn && !modal && !voiceMode && hasTier("plus"), lang, onWake: handleWake });

  // Tier required per tile. "free" = available to all; emergency is separate.
  const tiles = [
    { id: "ask_lex", label: t(lang, "askLex"), Icon: AskLexIcon, cat: "ask_lex", req: "free" },
    { id: "courtroom", label: t(lang, "courtroomTrainer"), Icon: CourtIcon, req: "plus" },
    // Merged "Record" tile — opens RecordModal with two modes:
    // 🚔 Encounter (Plus tier, was the original "Record Legal Interaction")
    // 🏛 Hearing (Pro tier, was the "Hearing Recorder")
    // Uses the Hearing/vintage-mic icon per user preference.
    { id: "record", label: t(lang, "recordLegal"), Icon: HearingIcon, cat: "record", req: "plus" },
    { id: "snap", label: t(lang, "snapEvidence"), Icon: CameraIcon, req: "free" },
    { id: "letter_reader", label: t(lang, "letterReader"), Icon: LetterIcon, req: "free" },
    { id: "contracts", label: t(lang, "contractTools"), Icon: ContractIcon, req: "free" },
    { id: "engagements", label: t(lang, "mySolicitor"), sub: t(lang, "mySolicitorSub"), Icon: HandshakeIcon, req: "free" },
    { id: "vault", label: t(lang, "vaultTitle"), Icon: VaultIcon, req: "free" },
    { id: "outcome", label: t(lang, "predictOutcome"), Icon: OutcomeIcon, req: "pro" },
    { id: "cost", label: t(lang, "lawyerCost"), Icon: CostIcon, req: "free" },
    { id: "legal_aid", label: t(lang, "freeLegalAid"), sub: t(lang, "freeLegalAidSub"), Icon: AidIcon, req: "free" },
    { id: "lawyers", label: t(lang, "findLawyer"), Icon: LawyerIcon, req: "free" },
    { id: "files", label: t(lang, "myFiles"), Icon: FilesIcon, req: "free" },
    { id: "cases", label: t(lang, "caseFiles"), Icon: FilesIcon, req: "free" },
    { id: "reminders", label: t(lang, "reminders"), Icon: ReminderIcon, req: "free" },
    { id: "recycle", label: t(lang, "recycleBin"), Icon: RecycleIcon, req: "free" },
    { id: "letter", label: t(lang, "letterLibrary"), Icon: LetterIcon, req: "free" },
    { id: "et1", label: "ET1 Auto-Fill", sub: "Employment Tribunal claim", Icon: ContractIcon, req: "free", isNew: true },
    { id: "will", label: "Will Writer", sub: "Draft your will", Icon: DraftIcon, req: "plus", isNew: true },
    { id: "conveyancing", label: "Conveyancing", sub: "Buying or selling a home", Icon: PropertyIcon, req: "free", isNew: true },
    { id: "immigration", label: t(lang, "immigration"), Icon: ImmigrationIcon, cat: "immigration", req: "plus" },
    { id: "employment", label: t(lang, "employment"), Icon: EmploymentIcon, cat: "employment", req: "plus" },
    { id: "property", label: t(lang, "property"), Icon: PropertyIcon, cat: "property", req: "plus" },
    { id: "medical", label: t(lang, "medical"), Icon: MedicalIcon, cat: "medical_negligence", req: "plus" },
  ];

  const onTile = (tile) => {
    if (!hasTier(tile.req)) {
      setSubPreset(tile.req === "pro" ? "pro" : "plus");
      setShowSub(true);
      return;
    }
    if (tile.id === "files") setModal({ type: "files" });
    else if (tile.id === "cases") setModal({ type: "cases" });
    else if (tile.id === "reminders") setModal({ type: "reminders" });
    else if (tile.id === "recycle") setModal({ type: "recycle" });
    else if (tile.id === "letter") setModal({ type: "letter_lib" });
    else if (tile.id === "record") setModal({ type: "record" });
    else if (tile.id === "snap") setModal({ type: "snap" });
    else if (tile.id === "letter_reader") setModal({ type: "letter_reader" });
    else if (tile.id === "contracts") setModal({ type: "contracts" });
    else if (tile.id === "engagements") setModal({ type: "engagements" });
    else if (tile.id === "vault") setModal({ type: "vault" });
    else if (tile.id === "outcome") setModal({ type: "outcome" });
    else if (tile.id === "cost") setModal({ type: "cost" });
    else if (tile.id === "legal_aid") setModal({ type: "legal_aid" });
    else if (tile.id === "lawyers") setModal({ type: "lawyers" });
    else if (tile.id === "courtroom") setModal({ type: "courtroom" });
    else if (tile.id === "et1") setModal({ type: "et1" });
    else if (tile.id === "will") setModal({ type: "will" });
    else if (tile.id === "conveyancing") setModal({ type: "conveyancing" });
    else if (tile.id === "ask_lex") setModal({ type: "chat", title: t(lang, "askLex"), category: tile.cat });
    else setModal({ type: "chat", title: tile.label, category: tile.cat });
  };

  const langInfo = LANGS.find(l => l.code === lang) || LANGS[0];

  return (
    <div className="app-shell" style={{ padding: "20px 18px calc(150px + env(safe-area-inset-bottom, 0px))", maxWidth: 760, margin: "0 auto" }} data-testid="dashboard">
      {securityAlerts.length > 0 && (
        <div data-testid="security-alert-banner" style={{
          background: "linear-gradient(135deg,#3a1410,#2a0808)", border: "1px solid #7f1d1d",
          borderRadius: 12, padding: "12px 14px", marginBottom: 14,
          display: "flex", alignItems: "flex-start", gap: 12,
        }}>
          <AlertTriangle size={20} style={{ color: "#fca5a5", flexShrink: 0, marginTop: 2 }} />
          <div style={{ flex: 1 }}>
            <div style={{ fontSize: 13, fontWeight: 700, color: "#fca5a5", marginBottom: 4 }}>{t(lang, "secAlertTitle")}</div>
            {securityAlerts.slice(0, 1).map(a => (
              <div key={a.id} style={{ fontSize: 12, color: "#fecaca", lineHeight: 1.5 }}>
                {a.kind === "login_country_change"
                  ? t(lang, "secAlertCountryChange", { from: a.from_country, to: a.to_country })
                  : t(lang, "secAlertGeneric")}
              </div>
            ))}
            {securityAlerts.length > 1 && <div style={{ fontSize: 11, color: "#888", marginTop: 4 }}>+ {securityAlerts.length - 1} more</div>}
            <div style={{ display: "flex", gap: 10, marginTop: 8 }}>
              <button data-testid="security-ack-btn" onClick={async () => {
                for (const a of securityAlerts) {
                  try { await api.post(`/security/events/${a.id}/ack`); } catch (e) { /* no-op */ }
                }
                setSecurityAlerts([]);
              }} style={{ background: "#fca5a5", color: "#1a0808", border: "none", padding: "6px 12px", borderRadius: 6, fontSize: 11, fontWeight: 700, cursor: "pointer" }}>
                {t(lang, "secAlertItWasMe")}
              </button>
              <button data-testid="security-change-pwd-btn" onClick={() => setShowSettings(true)} style={{ background: "transparent", border: "1px solid #fca5a5", color: "#fca5a5", padding: "6px 12px", borderRadius: 6, fontSize: 11, fontWeight: 600, cursor: "pointer" }}>
                {t(lang, "secAlertChangePwd")}
              </button>
            </div>
          </div>
        </div>
      )}
      <div className="flex items-center justify-between" style={{ marginBottom: 16 }}>
        <div style={{ fontSize: 13, color: "var(--text-muted)" }}>{t(lang, "hi")}, <span style={{ color: "var(--gold)" }}>{user.full_name || user.email.split("@")[0]}</span></div>
        <div className="flex items-center gap-2">
          <button onClick={() => setShowSettings(true)} data-testid="settings-btn" title={t(lang, "settings")}
                  style={{ background: "transparent", border: "1px solid var(--line)", color: "var(--gold)", borderRadius: "50%", width: 34, height: 34, cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <SettingsIcon size={16} />
          </button>
          <button onClick={() => setShowLang(true)} data-testid="lang-toggle-btn"
                  style={{ background: "transparent", border: "1px solid var(--line)", color: "var(--gold)", borderRadius: 20, padding: "5px 10px", fontSize: 13, cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 6 }}>
            <Flag cc={langInfo.cc} size={14} />
            {langInfo.code.split("-")[0].toUpperCase()}
          </button>
          <button onClick={onLogout} data-testid="logout-btn" title={t(lang, "logout")}
                  style={{ background: "transparent", border: "1px solid var(--line)", color: "var(--text-dim)", borderRadius: "50%", width: 34, height: 34, cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center" }}>
            <LogOut size={16} />
          </button>
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", alignItems: "center", marginTop: 6, marginBottom: 14 }}>
        <Logo lang={lang} />
      </div>

      <DailyTipCard lang={lang} country={country} />

      <button data-testid="emergency-btn" onClick={() => setShowEmergency(true)}
        style={{ width: "100%", padding: "12px 16px", marginBottom: 14, borderRadius: 14,
                 background: "linear-gradient(135deg, #b91c1c 0%, #7f1d1d 100%)",
                 border: "1px solid #fca5a5", color: "#fff", fontWeight: 700,
                 letterSpacing: "0.04em", fontSize: 14, cursor: "pointer",
                 boxShadow: "0 0 18px rgba(220,38,38,0.55)", display: "flex",
                 alignItems: "center", justifyContent: "center", gap: 8,
                 fontFamily: "Cinzel, serif", textTransform: "uppercase" }}>
        <span style={{ fontSize: 18 }}>⚠</span> {t(lang, "arrestedBtn")}
      </button>

      {tier === "free" && !IS_NATIVE && (
        <div className="trial-banner" data-testid="trial-banner-free" style={{ marginBottom: 14, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span>{t(lang, "freePlanUnlock")}</span>
          <button className="btn-gold" data-testid="open-subscribe-btn" onClick={() => { setSubPreset("plus"); setShowSub(true); }} style={{ padding: "8px 14px", fontSize: 13 }}>
            {t(lang, "upgrade")}
          </button>
        </div>
      )}
      {tier === "free" && IS_NATIVE && (
        <div className="trial-banner" data-testid="trial-banner-free-native" style={{ marginBottom: 14, fontSize: 12 }}>
          <span>{t(lang, "freePlanUnlock")} — </span>
          <a href="https://aiadvocate.co.uk/subscribe" style={{ color: "var(--gold)", textDecoration: "underline" }}>aiadvocate.co.uk/subscribe</a>
        </div>
      )}
      {/* 🎁 Comp-Pro gift banner — fires once for users who've been comped by the owner.
          Tied to the specific `comp_pro_until` timestamp so re-comping shows it again. */}
      <CompGiftBanner user={user} lang={lang} />
      {/* 🎁 Winback Day Pass — fires once-per-account for free users who've hit the
          chat cap AND dismissed the upgrade modal twice. Goal: rescue a frustrated user. */}
      <WinbackGiftBanner user={user} lang={lang} refreshUser={refreshUser} />
      {tier === "trial_pro" && (
        <div className="trial-banner" data-testid="trial-banner" style={{ marginBottom: 14 }}>
          {t(lang, "trialDays", { n: user.trial_days_remaining })}
        </div>
      )}
      {tier === "plus" && (
        <div className="trial-banner" data-testid="tier-banner-plus" style={{ marginBottom: 14, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <span>{t(lang, "plusActiveUpgrade")}</span>
          <button className="btn-gold" data-testid="open-pro-upgrade-btn" onClick={() => { setSubPreset("pro"); setShowSub(true); }} style={{ padding: "8px 14px", fontSize: 13 }}>
            {t(lang, "goPro")}
          </button>
        </div>
      )}
      {(tier === "pro" || tier === "yearly") && user.subscription_status === "active" && (
        <div className="trial-banner" data-testid="tier-banner-pro" style={{ marginBottom: 14, opacity: 0.85 }}>
          {t(lang, "proActiveFull", { tier: tier === "yearly" ? t(lang, "yearlyPro") : t(lang, "pro") })}
        </div>
      )}
      {/* 🎟 Active one-off top-up status pill */}
      {user.topup_active && user.topup_active.expires_at && (
        <div data-testid="topup-active-pill" style={{
          marginBottom: 14, padding: "10px 12px",
          background: "linear-gradient(135deg, rgba(247,201,72,0.20), rgba(247,201,72,0.05))",
          border: "1px solid var(--gold-deep)", borderRadius: 12,
          display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10,
        }}>
          <div>
            <div style={{ fontSize: 10.5, color: "var(--gold)", fontWeight: 800, letterSpacing: "0.05em" }}>ACTIVE TOP-UP</div>
            <div style={{ fontSize: 12.5, color: "#fff" }}>
              {user.topup_active.label || "Pack"} · grants <strong style={{ color: "var(--gold)" }}>{(user.topup_active.grants_tier || "plus").toUpperCase()}</strong>
              {typeof user.topup_active.hours_remaining === "number" && (
                <span style={{ color: "var(--text-muted)" }}> · {user.topup_active.hours_remaining}h left</span>
              )}
            </div>
          </div>
        </div>
      )}

      {/* 📎 Smart document router — single hero CTA that asks one question
          ("what type of document?") and routes the user to the right specialist
          tool. Eliminates choice-paralysis between Contract Tools, Letter Reader
          and the in-chat paperclip uploader. */}
      <DocSmartRouter
        lang={lang}
        onPickContract={() => setModal({ type: "contracts" })}
        onPickLetter={() => setModal({ type: "letter_reader" })}
        onPickOther={() => setModal({ type: "chat", title: t(lang, "askLex"), category: "ask_lex" })}
      />

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 4, rowGap: 18 }}>
        {tiles.map(tile => {
          const locked = !hasTier(tile.req);
          return (
            <button key={tile.id} className="tile-clean" data-testid={`tile-${tile.id}`} onClick={() => onTile(tile)}
                    style={{ position: "relative", opacity: locked ? 0.55 : 1 }}>
              <tile.Icon size={48} />
              <div className="tile-clean-title">{tile.label}</div>
              {tile.sub && <div className="tile-clean-sub">{tile.sub}</div>}
              {locked && (
                <div data-testid={`lock-${tile.id}`} style={{
                  position: "absolute", top: 4, right: 4,
                  background: tile.req === "pro" ? "linear-gradient(135deg,#7f1d1d,#dc2626)" : "var(--gold)",
                  color: tile.req === "pro" ? "#fff" : "#1a1300",
                  fontSize: 9, fontWeight: 700, padding: "2px 6px", borderRadius: 6,
                  letterSpacing: "0.06em", textTransform: "uppercase",
                }}>
                  🔒 {tile.req}
                </div>
              )}
            </button>
          );
        })}
      </div>

      {/* StatsWall hidden until we have real user counts post-launch */}
      {/* <StatsWall lang={lang} /> */}

      {/* Suggest-a-feature inline link — captures user demand for new legal areas */}
      <div style={{ textAlign: "center", padding: "20px 16px 16px", display: "flex", flexDirection: "column", gap: 10, alignItems: "center" }}>
        <button data-testid="open-timeline-btn" onClick={() => setShowTimeline(true)}
                style={{ background: "linear-gradient(135deg, rgba(247,201,72,0.10), rgba(247,201,72,0.02))", border: "1px solid var(--gold)", borderRadius: 12, padding: "12px 22px", color: "var(--gold)", fontSize: 13, fontWeight: 600, cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 10, letterSpacing: "0.04em" }}>
          <img src="/icons/files.png" alt="" style={{ width: 18, height: 18, objectFit: "contain" }} /> {t(lang, "caseTimeline")}
        </button>
        <button data-testid="suggest-feature-btn" onClick={() => setShowSuggest(true)}
                style={{ background: "transparent", border: "1px dashed var(--gold-deep)", borderRadius: 10, padding: "10px 18px", color: "var(--gold)", fontSize: 12, cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 8 }}>
          <SuggestIcon size={14} /> {t(lang, "suggestPrompt")}
        </button>
      </div>

      {showSuggest && <SuggestFeatureModal lang={lang} onClose={() => setShowSuggest(false)} />}
      {showTimeline && <CaseTimeline lang={lang} onClose={() => setShowTimeline(false)}
        onOpenChat={(sid) => { setShowTimeline(false); setModal({ type: "chat", category: "ask_lex", title: "Lex", _resumeSession: sid }); }}
        onOpenReminders={() => { setShowTimeline(false); setModal({ type: "reminders" }); }}
        onOpenCase={(cid) => { setShowTimeline(false); setModal({ type: "cases", _openCaseId: cid }); }}
      />}

      <SponsorFooter />

      <BottomNav lang={lang} active="home"
        badges={{ reminders: casesBadge }}
        onNav={(k) => {
          if (k === "lex") {
            // Tapping Lex centre button → Voice Mode (Plus+); Free users get the text chat for their free questions
            if (!hasTier("plus")) { setModal({ type: "chat", title: t(lang, "askLex"), category: "ask_lex" }); return; }
            setVoiceMode({ initialText: "" });
          }
          else if (k === "vault") setModal({ type: "vault" });
          else if (k === "cases") setModal({ type: "cases" });
          else if (k === "lawyers") setModal({ type: "lawyers" });
          else if (k === "reminders") setModal({ type: "reminders" });
          else if (k === "hearing") setModal({ type: "hearing" });
          else if (k === "letter") setModal({ type: "letter_lib" });
          else if (k === "contracts") setModal({ type: "contracts" });
          else if (k === "legal_aid") setModal({ type: "legal_aid" });
        }} hasAccess={true} requireSub={() => setShowSub(true)} />

      {modal?.type === "chat" && <LexChat lang={lang} country={country} category={modal.category} title={modal.title} autoMic={!!modal.autoMic} initialSeed={modal._initialSeed || ""} resumeSessionId={modal._resumeSession || null} caseId={modal._caseId || null} tier={tier} onClose={() => setModal(null)} onSwitchTool={({ tool, doc }) => {
        // 🪄 Smart-route: chat detected a letter/contract — jump to the specialist
        // tool, preloading the same doc so the user doesn't re-upload.
        setModal({ type: tool, _initialDoc: doc });
      }} onSwitchCategory={(newCat) => {
        const labelByCat = { employment: t(lang, "employment"), property: t(lang, "property"), immigration: t(lang, "immigration"), medical_negligence: t(lang, "medical") };
        if (!hasTier("plus")) { setSubPreset("plus"); setShowSub(true); return; }
        setModal({ type: "chat", category: newCat, title: labelByCat[newCat] || "Lex" });
      }} />}
      {modal?.type === "courtroom" && <CourtroomModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "letter_lib" && <LetterLibraryModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "files" && <FilesModal lang={lang} onClose={() => setModal(null)} />}
      {modal?.type === "cases" && <CaseFilesModal lang={lang} openCaseId={modal._openCaseId} isPro={hasTier("pro")} onUpgrade={() => { setSubPreset("pro"); setShowSub(true); }} onClose={() => setModal(null)} />}
      {modal?.type === "reminders" && <RemindersModal lang={lang} onClose={() => setModal(null)} />}
      {modal?.type === "recycle" && <RecycleBinModal lang={lang} onClose={() => setModal(null)} />}
      {modal?.type === "letter" && <LegalLetterModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "record" && <RecordHub lang={lang} country={country} user={user} hasTier={hasTier} onUpsell={() => { setSubPreset("pro"); setShowSub(true); }} onClose={() => setModal(null)} />}
      {modal?.type === "snap" && <SnapEvidenceModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "letter_reader" && <LetterReaderModal lang={lang} country={country} initialDoc={modal._initialDoc || null} onClose={() => setModal(null)} />}
      {modal?.type === "contracts" && <ContractsHubModal lang={lang} country={country} initialDoc={modal._initialDoc || null} hasTier={hasTier} onUpsell={() => { setSubPreset("pro"); setShowSub(true); }} onClose={() => setModal(null)} />}
      {modal?.type === "vault" && <VaultModal lang={lang} hasTier={hasTier} onUpsell={() => { setSubPreset("pro"); setShowSub(true); }} onClose={() => setModal(null)} />}
      {modal?.type === "engagements" && <EngagementsModal lang={lang} country={country} user={user} onClose={() => setModal(null)} />}
      {modal?.type === "outcome" && <OutcomeModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "cost" && <CostEstimateModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "hearing" && <HearingRecorderModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "et1" && <ET1AutoFillModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "conveyancing" && <ConveyancingModal api={api} toast={aaToast} pdfInline={pdfInline} onUpsell={() => { setModal(null); setSubPreset("plus"); setShowSub(true); }} onClose={() => setModal(null)} />}
      {modal?.type === "will" && <WillWriterModal api={api} toast={aaToast} onUpsell={() => { setModal(null); setSubPreset("plus"); setShowSub(true); }} onClose={() => setModal(null)} />}
      {/* Legacy "hearing" tile id removed — merged into "record" via RecordHub. The
          modal route above stays for any external aa:open-modal events that still target it. */}
      {modal?.type === "legal_aid" && <LegalAidModal lang={lang} country={country} onClose={() => setModal(null)} />}
      {modal?.type === "lawyers" && <LawyersModal lang={lang} country={country} user={user} onClose={() => setModal(null)} openAdvertise={() => { setModal(null); setShowAdvertise(true); }} />}
      {showEmergency && <EmergencyModal lang={lang} country={country} user={user}
          onClose={() => setShowEmergency(false)}
          onAddContact={() => { setShowEmergency(false); setShowSettings(true); setTimeout(() => {
            const el = document.querySelector('[data-testid="settings-emergency-contacts"]');
            if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
          }, 350); }} />}
      {voiceMode && <VoiceModeOverlay lang={lang} country={country} category="ask_lex" initialText={voiceMode.initialText} onClose={() => setVoiceMode(null)} />}
      {showLang && <LanguagePicker initial={lang} lang={lang} onConfirm={(l) => { setLang(l); setShowLang(false); api.patch("/auth/preferences", { language: l }).catch(() => {}); }} />}
      {showSub && <SubscribeModal lang={lang} user={user} presetPlan={subPreset} onClose={() => {
        // Tally the dismissal so the winback Day Pass can fire after the 2nd one.
        // Fire-and-forget — the backend just $incs a counter.
        api.post("/winback/dismiss-upgrade").catch(() => {});
        setShowSub(false);
      }} onActivated={(u) => { refreshUser(u); setShowSub(false); }} />}
      {showSettings && <SettingsModal lang={lang} country={country} user={user} onClose={() => setShowSettings(false)} onUpdate={(u) => refreshUser(u)} setLang={setLang} setCountry={setCountry} />}
      {showAdvertise && <AdvertiseModal lang={lang} onClose={() => setShowAdvertise(false)} />}
      {reviewPrompt && <ReviewPrompt lang={lang} daysLeft={reviewPrompt.daysLeft} onClose={() => setReviewPrompt(null)} />}
      {topupToast && (
        <div data-testid="topup-toast" onClick={() => setTopupToast(null)}
          style={{
            position: "fixed", top: 16, left: "50%", transform: "translateX(-50%)",
            background: topupToast === "cancel" ? "rgba(80,10,10,0.95)" : "linear-gradient(135deg, rgba(247,201,72,0.95), rgba(220,175,40,0.95))",
            color: topupToast === "cancel" ? "#fff" : "#1a1300",
            border: `2px solid ${topupToast === "cancel" ? "#dc2626" : "var(--gold)"}`,
            borderRadius: 14, padding: "12px 18px", fontSize: 13, fontWeight: 700,
            boxShadow: "0 6px 30px rgba(0,0,0,0.4)", zIndex: 9999, cursor: "pointer",
            maxWidth: "92%", textAlign: "center",
          }}>
          {topupToast === "cancel"
            ? "Top-up cancelled — no charge was made."
            : `✓ Top-up activated! Your ${(topupToast.pack || "").replace(/_/g, " ")} is now live.`}
        </div>
      )}
    </div>
  );
}

// ---------- Outcome Predictor ----------
function OutcomeModal({ lang, country, onClose }) {
  const [summary, setSummary] = useState("");
  const [category, setCategory] = useState("");
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  const run = async () => {
    setBusy(true); setErr("");
    try {
      const { data } = await api.post("/outcome/predict", { case_summary: summary, category, language: lang, country });
      setR(data);
    } catch (e) { setErr(e?.response?.data?.detail || "Failed"); }
    finally { setBusy(false); }
  };
  const OUTLOOK = { stronger: ["Stronger position", "#22c55e"], balanced: ["Finely balanced", "#f7c948"],
                    weaker: ["Weaker position", "#ef4444"], unclear: ["Unclear — more facts needed", "#94a3b8"] };
  const [outlookLabel, ringColor] = OUTLOOK[r?.outlook] || OUTLOOK.unclear;
  return (
    <div className="modal-bg" data-testid="outcome-modal">
      <div className="modal-card" style={{ padding: 20, overflowY: "auto" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "outcomeTitle")}</h2>
          <button onClick={onClose} data-testid="outcome-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>
        {!r ? (
          <>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12 }}>Describe your case in your own words. Lex gives an honest outlook in words (no percentage guesses), checks the law against official sources and only lists similar cases it can verify.</p>
            <textarea className="input" rows={6} value={summary} onChange={(e) => setSummary(e.target.value)} data-testid="outcome-summary" placeholder="e.g. My landlord didn't protect my deposit in a scheme and only returned it 6 months after I moved out…" style={{ marginBottom: 8 }} />
            <input className="input" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Category (employment / property / immigration…)" data-testid="outcome-category" style={{ marginBottom: 8 }} />
            {err && <div style={{ color: "#fca5a5", fontSize: 13, marginBottom: 8 }}>{err}</div>}
            <button className="btn-gold w-full" disabled={busy || summary.trim().length < 20} onClick={run} data-testid="outcome-run-btn">
              {busy ? <span className="spinner" /> : "Predict outcome"}
            </button>
          </>
        ) : (
          <div data-testid="outcome-result">
            <div style={{ display: "flex", justifyContent: "center", marginBottom: 14 }}>
              <div data-testid="outcome-outlook" style={{ border: `2px solid ${ringColor}`, borderRadius: 999, padding: "8px 18px", textAlign: "center" }}>
                <div style={{ fontSize: 16, fontWeight: 700, color: ringColor }}>{outlookLabel}</div>
                <div style={{ fontSize: 11, color: "var(--text-muted)" }}>Outlook in words — no reliable percentage can be given</div>
              </div>
            </div>
            <div style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700, letterSpacing: "0.05em", textTransform: "uppercase", marginBottom: 6 }}>Strategy</div>
            <p style={{ color: "var(--text)", fontSize: 14, lineHeight: 1.6, marginBottom: 14 }}>{r.recommended_strategy}</p>
            <LegalVerificationNote v={r.legal_verification} testid="outcome-legal-verification" />
            {r.key_factors_for?.length > 0 && (
              <>
                <div style={{ color: "#22c55e", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "10px 0 6px" }}>Working for you</div>
                <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.6 }}>{r.key_factors_for.map((s, i) => <li key={i}>{s}</li>)}</ul>
              </>
            )}
            {r.key_factors_against?.length > 0 && (
              <>
                <div style={{ color: "#ef4444", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "10px 0 6px" }}>Risks</div>
                <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.6 }}>{r.key_factors_against.map((s, i) => <li key={i}>{s}</li>)}</ul>
              </>
            )}
            {r.similar_cases?.length > 0 && (
              <>
                <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "14px 0 6px" }}>Similar Past Cases</div>
                {r.similar_cases.map((c, i) => (
                  <div key={i} style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, marginBottom: 6 }}>
                    <div style={{ color: "var(--gold)", fontSize: 13, fontWeight: 600 }}>{c.name}</div>
                    <div style={{ color: "var(--text-dim)", fontSize: 12, marginTop: 2 }}>{c.outcome}</div>
                    {c.verified && <div data-testid={`outcome-case-verified-${i}`} style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 4 }}>{c.verified}</div>}
                  </div>
                ))}
              </>
            )}
            {r.cases_note && <div data-testid="outcome-cases-note" style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 6 }}>{r.cases_note}</div>}
            {r.missing_facts?.length > 0 && (
              <>
                <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "14px 0 6px" }}>Facts that could change this</div>
                <ul data-testid="outcome-missing-facts" style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.6 }}>{r.missing_facts.map((s, i) => <li key={i}>{s}</li>)}</ul>
              </>
            )}
            <button className="btn-ghost w-full" data-testid="outcome-predict-another" onClick={() => { setR(null); setSummary(""); setCategory(""); }} style={{ marginTop: 14 }}>Predict another case</button>
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Lawyer Cost Estimator ----------
function CostEstimateModal({ lang, country, onClose }) {
  const [summary, setSummary] = useState("");
  const [category, setCategory] = useState("");
  const [postcode, setPostcode] = useState("");
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState(null);
  const [tab, setTab] = useState("summary"); // summary | compare
  const run = async () => {
    setBusy(true);
    try { const { data } = await api.post("/cost/estimate", { case_summary: summary, category, country, language: lang, postcode: postcode.toUpperCase().trim() || null }); setR(data); }
    catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
    finally { setBusy(false); }
  };
  const Option = ({ k }) => {
    const c = r?.comparison?.[k]; if (!c) return null;
    const totalLow = c.total_low || 0; const totalHigh = c.total_high || 0;
    const isAA = k === "ai_advocate";
    return (
      <div data-testid={`cost-compare-${k}`} style={{
        background: isAA ? "linear-gradient(135deg, rgba(247,201,72,0.10), rgba(247,201,72,0.02))" : "var(--bg-card)",
        border: `1px solid ${isAA ? "var(--gold)" : "var(--line)"}`,
        borderRadius: 12, padding: 14, marginBottom: 10,
      }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 8 }}>
          <div style={{ color: isAA ? "var(--gold)" : "var(--text)", fontWeight: 700, fontSize: 14 }}>{c.label}</div>
          <div style={{ color: isAA ? "var(--gold)" : "var(--text)", fontSize: 16, fontWeight: 700, textAlign: "right" }}>
            {totalLow === totalHigh ? `£${totalLow.toLocaleString(document.documentElement.lang || "en-GB")}` : `£${totalLow.toLocaleString(document.documentElement.lang || "en-GB")} – £${totalHigh.toLocaleString(document.documentElement.lang || "en-GB")}`}
          </div>
        </div>
        {(c.pros || []).slice(0, 3).map((p, i) => (
          <div key={`p${i}`} style={{ color: "#86efac", fontSize: 11.5, marginBottom: 2 }}>✓ {p}</div>
        ))}
        {(c.cons || []).slice(0, 2).map((p, i) => (
          <div key={`c${i}`} style={{ color: "#fca5a5", fontSize: 11.5, marginBottom: 2 }}>✗ {p}</div>
        ))}
        <div style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 8, fontStyle: "italic", lineHeight: 1.4 }}>{c.downside}</div>
      </div>
    );
  };
  return (
    <div className="modal-bg" data-testid="cost-modal">
      <div className="modal-card" style={{ padding: 20, overflowY: "auto" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "costTitle")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>
        {!r ? (
          <>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12 }}>Find out roughly what a solicitor would charge for your matter — with postcode-aware regional uplift.</p>
            <textarea className="input" rows={5} value={summary} onChange={(e) => setSummary(e.target.value)} placeholder="Brief description of your case…" data-testid="cost-summary" style={{ marginBottom: 8 }} />
            <input className="input" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Category (optional)" data-testid="cost-category" style={{ marginBottom: 8 }} />
            <input className="input" value={postcode} onChange={(e) => setPostcode(e.target.value)} placeholder="UK postcode (optional, e.g. EC1A or SW1)" data-testid="cost-postcode" style={{ marginBottom: 8 }} maxLength={8} />
            <button className="btn-gold w-full" disabled={busy || summary.trim().length < 20} onClick={run} data-testid="cost-run-btn">
              {busy ? <span className="spinner" /> : "Estimate cost"}
            </button>
          </>
        ) : (
          <div data-testid="cost-result">
            {/* Tab pills */}
            <div style={{ display: "flex", gap: 4, marginBottom: 14, borderBottom: "1px solid var(--line)" }}>
              {[
                { v: "summary", label: "Summary" },
                { v: "compare", label: "Compare options" },
              ].map(b => (
                <button key={b.v} data-testid={`cost-tab-${b.v}`} onClick={() => setTab(b.v)}
                  style={{
                    padding: "8px 14px", borderRadius: "8px 8px 0 0", cursor: "pointer",
                    background: tab === b.v ? "var(--gold)" : "transparent",
                    color: tab === b.v ? "#1a1300" : "var(--gold)",
                    border: "1px solid var(--gold-deep)", borderBottom: "none",
                    fontWeight: 600, fontSize: 12,
                  }}>
                  {b.label}
                </button>
              ))}
            </div>

            {tab === "summary" && (
              <>
                <div style={{ textAlign: "center", margin: "8px 0 12px" }}>
                  <div style={{ color: "var(--text-muted)", fontSize: 12, textTransform: "uppercase", letterSpacing: "0.1em" }}>Likely solicitor fee</div>
                  <div style={{ color: "var(--gold)", fontSize: 32, fontWeight: 700, marginTop: 4 }}>£{r.low_estimate_gbp?.toLocaleString(document.documentElement.lang || "en-GB")} – £{r.high_estimate_gbp?.toLocaleString(document.documentElement.lang || "en-GB")}</div>
                  <div style={{ color: "var(--text-dim)", fontSize: 12, marginTop: 2 }}>+ court fees ≈ £{r.court_fees_gbp || 0}</div>
                  {r.postcode_region && r.postcode_multiplier !== 1.0 && (
                    <div data-testid="cost-region-badge" style={{ display: "inline-block", marginTop: 6, padding: "3px 10px", background: "rgba(247,201,72,0.12)", border: "1px solid var(--gold-deep)", borderRadius: 10, color: "var(--gold)", fontSize: 10.5, fontWeight: 600, letterSpacing: "0.04em" }}>
                      📍 {r.postcode_region} · ×{r.postcode_multiplier} uplift
                    </div>
                  )}
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 14 }}>
                  <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, textAlign: "center" }}>
                    <div style={{ color: "var(--text-muted)", fontSize: 11 }}>Typical hours</div>
                    <div style={{ color: "var(--text)", fontWeight: 600 }}>{r.typical_hours}</div>
                  </div>
                  <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, textAlign: "center" }}>
                    <div style={{ color: "var(--text-muted)", fontSize: 11 }}>Hourly rate</div>
                    <div style={{ color: "var(--text)", fontWeight: 600 }}>£{r.hourly_rate_range_gbp}</div>
                  </div>
                </div>
                {r.no_win_no_fee_available && (
                  <div style={{ background: "rgba(34,197,94,0.1)", border: "1px solid #22c55e", color: "#86efac", padding: 10, borderRadius: 10, fontSize: 13, marginBottom: 12 }}>
                    ✓ No Win No Fee may be available for this type of case.
                  </div>
                )}
                <p style={{ color: "var(--text-dim)", fontSize: 13, lineHeight: 1.6, marginBottom: 14 }}>{r.explanation}</p>
                <div style={{ background: "linear-gradient(135deg, rgba(247,201,72,0.12), rgba(247,201,72,0.02))", border: "1px solid var(--gold)", borderRadius: 12, padding: 12, fontSize: 13, color: "var(--text)" }}>
                  <strong style={{ color: "var(--gold)" }}>AI Advocate covers this from £19.99/mo</strong>
                  <div style={{ color: "var(--text-dim)", marginTop: 4 }}>{r.ai_advocate_saving}</div>
                  {r.aa_pro_saving_vs_solicitor_gbp > 0 && (
                    <div data-testid="cost-saving-banner" style={{ marginTop: 8, padding: 8, background: "rgba(34,197,94,0.10)", borderRadius: 8, color: "#86efac", fontSize: 12.5 }}>
                      💷 Save ≈ £{r.aa_pro_saving_vs_solicitor_gbp.toLocaleString(document.documentElement.lang || "en-GB")} ({r.aa_pro_saving_percent}%) vs full solicitor.
                    </div>
                  )}
                </div>
              </>
            )}

            {tab === "compare" && (
              <div data-testid="cost-compare-view">
                <p style={{ color: "var(--text-dim)", fontSize: 12.5, marginBottom: 12, lineHeight: 1.5 }}>
                  Side-by-side: doing it yourself vs using AI Advocate vs hiring a full-service solicitor. Total cost includes court fees.
                </p>
                <Option k="diy" />
                <Option k="ai_advocate" />
                <Option k="solicitor" />
                <p style={{ color: "var(--text-muted)", fontSize: 10.5, marginTop: 8, lineHeight: 1.5 }}>
                  Estimates are illustrative. Actual solicitor fees vary by firm, complexity, and outcome. AA Pro = £34.99/mo (£419.88/yr).
                </p>
              </div>
            )}

            <button className="btn-ghost w-full" onClick={() => { setR(null); setSummary(""); setPostcode(""); setTab("summary"); }} style={{ marginTop: 12 }} data-testid="cost-restart-btn">Estimate another</button>
          </div>
        )}
      </div>
    </div>
  );
}


// =============== 📋 ET1 Employment Tribunal Auto-Fill ===============
// Two-step flow: (1) collect minimal user inputs → POST /forms/et1/draft →
// (2) show structured result with download/print. Lex does the heavy lifting
// (chat history extraction + claim type detection + statute citations).
const ET1_EMPTY = {
  full_name: "", address: "", postcode: "", phone: "", email: "", dob: "",
  employer_name: "", employer_address: "",
  job_title: "", employment_start_date: "", employment_end_date: "",
  weekly_hours: "", gross_pay: "", net_pay: "", notice_period: "",
  acas_certificate_number: "", acas_received_date: "",
  extra_context: "",
};

function ET1AutoFillModal({ lang, country, onClose }) {
  const [step, setStep] = useState("input"); // input | result
  const [busy, setBusy] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState(null);
  const scanInputRef = useRef(null);
  const [form, setForm, draft] = useFormDraft("et1", ET1_EMPTY);
  const [result, setResult] = useState(null);

  const scanForm = async (e) => {
    const f = e.target.files?.[0]; e.target.value = "";
    if (!f) return;
    setScanning(true); setScanResult(null);
    try {
      const fd = new FormData(); fd.append("file", f); fd.append("language", lang);
      const { data } = await api.post("/forms/ocr/detect", fd);
      setScanResult(data);
      // Merge extracted fields into the form where keys match
      const ef = data.extracted_fields || {};
      const merged = { ...form };
      const map = {
        claimant_name: "full_name", claimant_address: "address", claimant_postcode: "postcode",
        claimant_phone: "phone", claimant_email: "email", claimant_dob: "dob",
        respondent_name: "employer_name", respondent_address: "employer_address",
        job_title: "job_title", start_date: "employment_start_date", end_date: "employment_end_date",
        weekly_hours: "weekly_hours", gross_pay: "gross_pay", net_pay: "net_pay",
        acas_number: "acas_certificate_number",
      };
      let filledCount = 0;
      for (const [src, dst] of Object.entries(map)) {
        if (ef[src] && !merged[dst]) {
          merged[dst] = String(ef[src]).replace(/^~/, "").trim();
          filledCount++;
        }
      }
      // Use raw text snippet to seed narrative if empty
      if (!merged.extra_context && data.raw_text) {
        merged.extra_context = `[Scanned from ${data.form_label || "form"}]\n` + data.raw_text.slice(0, 600);
      }
      setForm(merged);
      aaToast(filledCount > 0 ? `📋 ${filledCount} fields pre-filled from ${data.form_label || "scan"}` : "Scan complete — no matching fields found", filledCount > 0 ? "success" : "info");
    } catch (err) {
      aaToast(err?.response?.data?.detail || "OCR failed", "error");
    } finally { setScanning(false); }
  };

  const generate = async () => {
    if (form.extra_context.length < 40) {
      aaToast("Please describe what happened in more detail (at least a couple of sentences)", "error");
      return;
    }
    setBusy(true);
    try {
      const { data } = await api.post("/forms/et1/draft", { ...form, language: lang });
      setResult(data);
      draft.discard();
      setStep("result");
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Couldn't draft the ET1", "error");
    } finally { setBusy(false); }
  };

  const downloadPdf = async () => {
    try {
      const r = await fetch(`${API}/forms/et1/${result.draft_id}/pdf`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("aa_token")}` },
      });
      if (!r.ok) throw new Error("PDF failed");
      const blob = await r.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `ai-advocate-ET1-${result.draft_id.slice(0,8)}.pdf`;
      document.body.appendChild(a); a.click(); a.remove();
      URL.revokeObjectURL(url);
    } catch (e) { aaToast("PDF download failed", "error"); }
  };

  return (
    <div className="modal-bg" data-testid="et1-modal">
      <div className="modal-card" style={{ padding: 0, display: "flex", flexDirection: "column", maxHeight: "92%", maxWidth: 720 }}>
        <div className="flex items-center justify-between" style={{ padding: "18px 20px 12px", borderBottom: "1px solid var(--line)" }}>
          <div>
            <h2 className="brand-font gold" style={{ fontSize: 20, margin: 0 }}>📋 ET1 Auto-Fill</h2>
            <div style={{ fontSize: 11.5, color: "var(--text-muted)", marginTop: 2 }}>
              Employment Tribunal claim form · UK · ~30 sec
            </div>
          </div>
          <button onClick={onClose} data-testid="et1-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>

        <div style={{ padding: 20, overflowY: "auto", flex: 1 }}>
          {step === "input" && (
            <>
              <DraftNotice draft={draft} testid="et1-draft-notice" />
              {/* OCR Scan-a-form entry point */}
              <input ref={scanInputRef} type="file" accept="image/*,application/pdf" capture="environment"
                     onChange={scanForm} style={{ display: "none" }} data-testid="et1-scan-input" />
              <div style={{ marginBottom: 14, padding: 12, background: "linear-gradient(135deg, rgba(247,201,72,0.10), rgba(247,201,72,0.02))", border: "1px solid var(--gold-deep)", borderRadius: 10, display: "flex", alignItems: "center", gap: 12 }}>
                <div style={{ fontSize: 24 }}>📸</div>
                <div style={{ flex: 1 }}>
                  <div style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700, marginBottom: 2 }}>Got a paper form already?</div>
                  <div style={{ color: "var(--text-dim)", fontSize: 11.5, lineHeight: 1.4 }}>Snap the ET1 form, your dismissal letter, or any UK gov form — Lex extracts the fields automatically.</div>
                </div>
                <button onClick={() => scanInputRef.current?.click()} disabled={scanning} data-testid="et1-scan-btn"
                  className="btn-gold" style={{ fontSize: 12, padding: "8px 14px", whiteSpace: "nowrap" }}>
                  {scanning ? <span className="spinner" /> : "Scan form"}
                </button>
              </div>
              {scanResult && (
                <div data-testid="et1-scan-result" style={{ marginBottom: 14, padding: 10, background: "rgba(34,197,94,0.08)", border: "1px solid #22c55e", borderRadius: 10, fontSize: 12, color: "#86efac" }}>
                  ✓ Detected: <strong>{scanResult.form_label}</strong> ({Math.round((scanResult.confidence || 0) * 100)}% confidence)
                  {(scanResult.warnings || []).slice(0, 2).map((w, i) => (
                    <div key={i} style={{ color: "#fbbf24", fontSize: 11, marginTop: 4 }}>⚠ {w}</div>
                  ))}
                </div>
              )}

              <div style={{ background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 12, marginBottom: 14, fontSize: 12.5, color: "var(--text-dim)", lineHeight: 1.55 }}>
                <strong style={{ color: "var(--gold)" }}>How it works:</strong> Tell us what happened in plain English. Lex extracts the legal claims, identifies the right statutes, drafts the full ET1 narrative + remedy section, and produces a PDF you can use to fill out the official online form at <strong>employmenttribunal.service.gov.uk</strong>. You can leave any field blank — Lex inserts <code style={{ background: "var(--bg-2)", padding: "1px 5px", borderRadius: 3 }}>[PLACEHOLDER]</code> markers for you to fill in later.
              </div>

              <textarea className="input" rows={5} placeholder="What happened? E.g. 'I was made redundant on 15 March 2026 after 9 months maternity leave. My role went to a male colleague who joined 3 months before my leave...'"
                value={form.extra_context} onChange={(e) => setForm({ ...form, extra_context: e.target.value })}
                data-testid="et1-narrative" style={{ marginBottom: 12, resize: "vertical" }} />

              <div style={{ fontSize: 10.5, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>Your details</div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
                <input className="input" placeholder="Full legal name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} data-testid="et1-name" />
                <input className="input" placeholder="Date of birth (DD/MM/YYYY)" value={form.dob} onChange={(e) => setForm({ ...form, dob: e.target.value })} data-testid="et1-dob" />
              </div>
              <input className="input" placeholder="Address" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} data-testid="et1-address" style={{ marginBottom: 8 }} />
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginBottom: 12 }}>
                <input className="input" placeholder="Postcode" value={form.postcode} onChange={(e) => setForm({ ...form, postcode: e.target.value })} data-testid="et1-postcode" />
                <input className="input" placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} data-testid="et1-phone" />
                <input className="input" placeholder="Email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} data-testid="et1-email" />
              </div>

              <div style={{ fontSize: 10.5, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>Employer</div>
              <input className="input" placeholder="Employer name" value={form.employer_name} onChange={(e) => setForm({ ...form, employer_name: e.target.value })} data-testid="et1-employer-name" style={{ marginBottom: 8 }} />
              <input className="input" placeholder="Employer address" value={form.employer_address} onChange={(e) => setForm({ ...form, employer_address: e.target.value })} data-testid="et1-employer-address" style={{ marginBottom: 12 }} />

              <div style={{ fontSize: 10.5, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>Employment</div>
              <input className="input" placeholder="Job title" value={form.job_title} onChange={(e) => setForm({ ...form, job_title: e.target.value })} data-testid="et1-job" style={{ marginBottom: 8 }} />
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
                <input className="input" placeholder="Start date (DD/MM/YYYY)" value={form.employment_start_date} onChange={(e) => setForm({ ...form, employment_start_date: e.target.value })} data-testid="et1-start" />
                <input className="input" placeholder="End date (or blank if still employed)" value={form.employment_end_date} onChange={(e) => setForm({ ...form, employment_end_date: e.target.value })} data-testid="et1-end" />
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginBottom: 12 }}>
                <input className="input" placeholder="Hours / week" value={form.weekly_hours} onChange={(e) => setForm({ ...form, weekly_hours: e.target.value })} data-testid="et1-hours" />
                <input className="input" placeholder="Gross pay" value={form.gross_pay} onChange={(e) => setForm({ ...form, gross_pay: e.target.value })} data-testid="et1-gross" />
                <input className="input" placeholder="Net pay" value={form.net_pay} onChange={(e) => setForm({ ...form, net_pay: e.target.value })} data-testid="et1-net" />
              </div>

              <div style={{ background: "rgba(252,165,165,0.08)", border: "1px solid rgba(252,165,165,0.3)", borderRadius: 10, padding: 10, marginBottom: 8, fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.5 }}>
                ⚠ <strong>ACAS Early Conciliation is required before you can file an ET1.</strong> If you've already completed it, enter your certificate number below. If not, do that first at <a href="https://www.acas.org.uk/early-conciliation" target="_blank" rel="noreferrer" style={{ color: "var(--gold)" }}>acas.org.uk</a> (free, 30 days).
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 14 }}>
                <input className="input" placeholder="ACAS certificate number" value={form.acas_certificate_number} onChange={(e) => setForm({ ...form, acas_certificate_number: e.target.value })} data-testid="et1-acas" />
                <input className="input" placeholder="ACAS date received" value={form.acas_received_date} onChange={(e) => setForm({ ...form, acas_received_date: e.target.value })} data-testid="et1-acas-date" />
              </div>

              <button className="btn-gold w-full" disabled={busy || form.extra_context.length < 40} onClick={generate} data-testid="et1-generate">
                {busy ? <span className="spinner" /> : "✨ Draft my ET1 with Lex"}
              </button>
            </>
          )}

          {step === "result" && result && (
            <ET1Result result={result} onBack={() => setStep("input")} onDownload={downloadPdf} />
          )}
        </div>
      </div>
    </div>
  );
}


function ET1Result({ result, onBack, onDownload }) {
  const data = result.data || {};
  const claimLabels = {
    unfair_dismissal: "Unfair dismissal", discrimination: "Discrimination",
    redundancy_pay: "Redundancy pay", unauthorised_deductions: "Unauthorised deductions",
    breach_of_contract: "Breach of contract", equal_pay: "Equal pay",
    harassment: "Harassment", victimisation: "Victimisation",
    whistleblowing: "Whistleblowing (PIDA)", automatic_unfair_dismissal: "Automatic unfair dismissal",
    constructive_dismissal: "Constructive dismissal", other: "Other",
  };
  const discLabels = {
    age: "Age", disability: "Disability", gender_reassignment: "Gender reassignment",
    marriage_civil_partnership: "Marriage / civil partnership", pregnancy_maternity: "Pregnancy / maternity",
    race: "Race", religion_belief: "Religion or belief", sex: "Sex", sexual_orientation: "Sexual orientation",
  };

  return (
    <div data-testid="et1-result">
      <div style={{ background: "rgba(34,197,94,0.08)", border: "1px solid #22c55e", borderRadius: 10, padding: 12, marginBottom: 12, fontSize: 12.5, color: "#86efac" }}>
        ✓ <strong>ET1 draft ready.</strong> Review each section below, then download the PDF and use it as a fill-in companion when you complete the official form online.
      </div>

      <div style={{ display: "flex", gap: 8, marginBottom: 14, flexWrap: "wrap" }}>
        <button className="btn-gold" onClick={onDownload} data-testid="et1-download" style={{ flex: 1, minWidth: 140, display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 6 }}>
          <Download size={14} /> Download PDF
        </button>
        <a href={result.online_submission_url} target="_blank" rel="noreferrer" data-testid="et1-official"
          style={{ flex: 1, minWidth: 140, padding: "10px 14px", borderRadius: 8, border: "1px solid var(--gold-deep)", background: "transparent", color: "var(--gold)", fontSize: 12.5, textAlign: "center", textDecoration: "none", fontWeight: 600 }}>
          📄 File on gov.uk
        </a>
        <a href={result.acas_url} target="_blank" rel="noreferrer" data-testid="et1-acas-link"
          style={{ flex: 1, minWidth: 120, padding: "10px 14px", borderRadius: 8, border: "1px solid var(--line)", background: "transparent", color: "var(--text-dim)", fontSize: 12.5, textAlign: "center", textDecoration: "none" }}>
          ACAS
        </a>
      </div>

      <ET1Section title="Claim types identified">
        {(data.claim_types || []).length > 0 ? (
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {data.claim_types.map((c, i) => (
              <span key={i} style={{ background: "rgba(247,201,72,0.15)", color: "var(--gold)", border: "1px solid var(--gold-deep)", borderRadius: 14, padding: "4px 12px", fontSize: 11.5, fontWeight: 600 }}>
                ☑ {claimLabels[c] || c}
              </span>
            ))}
          </div>
        ) : <span style={{ color: "var(--text-muted)" }}>None identified</span>}
      </ET1Section>

      {(data.discrimination_grounds || []).length > 0 && (
        <ET1Section title="Protected characteristics (discrimination)">
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {data.discrimination_grounds.map((g, i) => (
              <span key={i} style={{ background: "rgba(239,68,68,0.1)", color: "#fca5a5", border: "1px solid rgba(239,68,68,0.3)", borderRadius: 14, padding: "4px 12px", fontSize: 11.5, fontWeight: 600 }}>
                ☑ {discLabels[g] || g}
              </span>
            ))}
          </div>
        </ET1Section>
      )}

      <ET1Section title="What happened (narrative)">
        <div style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 8, padding: 12, fontSize: 12.5, color: "var(--text)", lineHeight: 1.6, whiteSpace: "pre-wrap", maxHeight: 280, overflowY: "auto" }}>
          {data.narrative?.what_happened || "—"}
        </div>
      </ET1Section>

      {data.narrative?.why_unfair_or_unlawful && (
        <ET1Section title="Why this was unfair or unlawful (legal basis)">
          <div style={{ background: "rgba(247,201,72,0.05)", border: "1px solid var(--gold-deep)", borderRadius: 8, padding: 12, fontSize: 12.5, color: "var(--text)", lineHeight: 1.6, whiteSpace: "pre-wrap" }}>
            {data.narrative.why_unfair_or_unlawful}
          </div>
        </ET1Section>
      )}

      {(data.narrative?.key_dates_chronology || []).length > 0 && (
        <ET1Section title="Key dates">
          <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            {data.narrative.key_dates_chronology.map((c, i) => (
              <div key={i} style={{ display: "flex", gap: 10, fontSize: 12, padding: "6px 8px", background: "var(--bg-2)", borderRadius: 6 }}>
                <div style={{ color: "var(--gold)", fontWeight: 700, minWidth: 86 }}>{c.date}</div>
                <div style={{ color: "var(--text-dim)" }}>{c.event}</div>
              </div>
            ))}
          </div>
        </ET1Section>
      )}

      {data.remedy_sought && (
        <ET1Section title="What you're asking for (remedy)">
          <div style={{ fontSize: 12.5, color: "var(--text-dim)", lineHeight: 1.6 }}>
            {data.remedy_sought.compensation && <div>☑ Compensation {data.remedy_sought.compensation_amount_sought && <strong style={{ color: "var(--gold)" }}>· {data.remedy_sought.compensation_amount_sought}</strong>}</div>}
            {data.remedy_sought.reinstatement && <div>☑ Reinstatement</div>}
            {data.remedy_sought.reengagement && <div>☑ Re-engagement</div>}
            {data.remedy_sought.declaration && <div>☑ Declaration of breach</div>}
            {data.remedy_sought.recommendation && <div>☑ Tribunal recommendation</div>}
            {data.remedy_sought.explanation && <div style={{ marginTop: 6, fontStyle: "italic" }}>{data.remedy_sought.explanation}</div>}
          </div>
        </ET1Section>
      )}

      {(data.supporting_evidence_list || []).length > 0 && (
        <ET1Section title="Supporting documents to attach">
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, color: "var(--text-dim)", lineHeight: 1.7 }}>
            {data.supporting_evidence_list.map((e, i) => <li key={i}>{e}</li>)}
          </ul>
        </ET1Section>
      )}

      {(data.warnings_for_claimant || []).length > 0 && (
        <ET1Section title="⚠ Important — before you file">
          <div style={{ background: "rgba(252,165,165,0.08)", border: "1px solid rgba(252,165,165,0.3)", borderRadius: 8, padding: 12 }}>
            <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, color: "var(--text)", lineHeight: 1.7 }}>
              {data.warnings_for_claimant.map((w, i) => <li key={i}>{w}</li>)}
            </ul>
          </div>
        </ET1Section>
      )}

      <p style={{ color: "var(--text-muted)", fontSize: 10.5, marginTop: 14, lineHeight: 1.5 }}>{result.disclaimer}</p>
      <button className="btn-ghost w-full" onClick={onBack} style={{ marginTop: 8 }} data-testid="et1-back">← Edit and redraft</button>
    </div>
  );
}


function ET1Section({ title, children }) {
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 6 }}>{title}</div>
      {children}
    </div>
  );
}


// ---------- Legal Aid Finder ----------
function LegalAidModal({ lang, country, onClose }) {
  const [tab, setTab] = useState("check"); // check | advisers | draft

  return (
    <div className="modal-bg" data-testid="legal-aid-modal">
      <div className="modal-card" style={{ padding: 0, display: "flex", flexDirection: "column", maxHeight: "92%" }}>
        <div className="flex items-center justify-between" style={{ padding: "18px 20px 8px" }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "legalAidTitle")}</h2>
          <button onClick={onClose} data-testid="legal-aid-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>
        {/* 3-tab nav */}
        <div style={{ display: "flex", gap: 4, padding: "0 16px 8px", borderBottom: "1px solid var(--line)", flexWrap: "wrap" }}>
          {[
            { v: "check", label: "1 · Eligibility", icon: "✓" },
            { v: "draft", label: "2 · Draft application", icon: "✍️" },
            { v: "advisers", label: "3 · Find an adviser", icon: "📍" },
          ].map(b => (
            <button key={b.v} data-testid={`la-tab-${b.v}`} onClick={() => setTab(b.v)}
              style={{
                padding: "8px 14px", borderRadius: "8px 8px 0 0",
                background: tab === b.v ? "var(--gold)" : "transparent",
                color: tab === b.v ? "#1a1300" : "var(--gold)",
                border: "1px solid var(--gold-deep)", borderBottom: "none",
                fontWeight: 600, fontSize: 12, cursor: "pointer"
              }}>
              {b.icon} {b.label}
            </button>
          ))}
        </div>
        <div style={{ padding: 20, overflowY: "auto", flex: 1 }}>
          {tab === "check" && <LegalAidEligibilityTab lang={lang} country={country} />}
          {tab === "draft" && <LegalAidDraftTab lang={lang} country={country} />}
          {tab === "advisers" && <LegalAidAdvisersTab lang={lang} country={country} />}
        </div>
      </div>
    </div>
  );
}


// =============== TAB 1 — Eligibility check (existing logic, extracted) ===============
function LegalAidEligibilityTab({ lang, country }) {
  const [form, setForm] = useState({ monthly_income_gbp: "", savings_gbp: "", household_size: "", case_category: "" });
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState(null);
  const run = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/legal-aid/check", {
        monthly_income_gbp: parseFloat(form.monthly_income_gbp) || 0,
        savings_gbp: parseFloat(form.savings_gbp) || 0,
        household_size: parseInt(form.household_size) || 1,
        case_category: form.case_category, country, language: lang,
      });
      setR(data);
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed", "error"); }
    finally { setBusy(false); }
  };
  if (!r) return (
    <>
      <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12 }}>Quick check — are you eligible for free legal aid or pro-bono help? Indicative only.</p>
      <input className="input" type="number" placeholder="Monthly income (£)" value={form.monthly_income_gbp} onChange={(e) => setForm({ ...form, monthly_income_gbp: e.target.value })} data-testid="la-income" style={{ marginBottom: 8 }} />
      <input className="input" type="number" placeholder="Total savings (£)" value={form.savings_gbp} onChange={(e) => setForm({ ...form, savings_gbp: e.target.value })} data-testid="la-savings" style={{ marginBottom: 8 }} />
      <input className="input" type="number" placeholder="Household size" value={form.household_size} onChange={(e) => setForm({ ...form, household_size: e.target.value })} data-testid="la-household" style={{ marginBottom: 8 }} />
      <input className="input" placeholder="Case category (e.g. eviction)" value={form.case_category} onChange={(e) => setForm({ ...form, case_category: e.target.value })} data-testid="la-category" style={{ marginBottom: 8 }} />
      <button className="btn-gold w-full" disabled={busy || !form.monthly_income_gbp} onClick={run} data-testid="la-run-btn">
        {busy ? <span className="spinner" /> : "Check eligibility"}
      </button>
    </>
  );
  return (
    <div data-testid="legal-aid-result">
      <div style={{ background: r.qualifies ? "rgba(34,197,94,0.1)" : "rgba(247,201,72,0.1)", border: `1px solid ${r.qualifies ? "#22c55e" : "var(--gold-deep)"}`, borderRadius: 12, padding: 14, marginBottom: 14 }}>
        <div style={{ color: r.qualifies ? "#86efac" : "var(--gold)", fontWeight: 700, fontSize: 16, marginBottom: 4 }}>
          {r.qualifies ? "✓ Likely eligible" : "Probably not eligible"}
        </div>
        {(r.reasons || []).map((re, i) => <div key={i} style={{ color: "var(--text-dim)", fontSize: 13, marginTop: 4 }}>{re}</div>)}
      </div>
      <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", marginBottom: 8 }}>Free help near you</div>
      {(r.signposts || []).map((s, i) => (
        <a key={i} href={s.url} target="_blank" rel="noreferrer"
           style={{ display: "block", background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 12, marginBottom: 6, color: "var(--text)", textDecoration: "none" }}>
          <div style={{ color: "var(--gold)", fontWeight: 600, fontSize: 14 }}>{s.name}</div>
          <div style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 2 }}>{s.url}</div>
        </a>
      ))}
      <p style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 14, lineHeight: 1.5 }}>{r.disclaimer}</p>
      <button className="btn-ghost w-full" onClick={() => setR(null)} style={{ marginTop: 8 }} data-testid="la-rerun-btn">Run another check</button>
    </div>
  );
}


// =============== TAB 2 — Draft Statement in Support ===============
const LEGAL_AID_EMPTY = {
  case_type: "civil", case_category: "", situation: "",
  full_name: "", address: "", dob: "", nino: "",
  monthly_income_gbp: "", savings_gbp: "", household_size: "1",
};

function LegalAidDraftTab({ lang, country }) {
  const [form, setForm, draft] = useFormDraft("legal_aid", LEGAL_AID_EMPTY);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [copied, setCopied] = useState(false);

  const generate = async () => {
    if (!form.situation || form.situation.length < 30) {
      aaToast("Please describe your situation in at least a sentence or two", "error"); return;
    }
    setBusy(true);
    try {
      const { data } = await api.post("/legal-aid/draft-application", {
        ...form,
        monthly_income_gbp: parseFloat(form.monthly_income_gbp) || 0,
        savings_gbp: parseFloat(form.savings_gbp) || 0,
        household_size: parseInt(form.household_size) || 1,
        language: lang,
      });
      setResult(data);
      draft.discard();
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Couldn't draft the statement", "error");
    } finally { setBusy(false); }
  };

  const downloadPdf = async () => {
    try {
      const r = await fetch(`${API}/legal-aid/draft-application/pdf`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("aa_token")}` },
        body: JSON.stringify({
          ...form,
          monthly_income_gbp: parseFloat(form.monthly_income_gbp) || 0,
          savings_gbp: parseFloat(form.savings_gbp) || 0,
          household_size: parseInt(form.household_size) || 1,
          language: lang,
        }),
      });
      if (!r.ok) throw new Error("PDF failed");
      const blob = await r.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `ai-advocate-legal-aid-${form.case_type}.pdf`;
      document.body.appendChild(a); a.click(); a.remove();
      URL.revokeObjectURL(url);
    } catch (e) { aaToast("PDF download failed", "error"); }
  };

  const copyText = async () => {
    try {
      await navigator.clipboard.writeText(result.statement_markdown);
      setCopied(true); setTimeout(() => setCopied(false), 1800);
    } catch (e) { aaToast("Copy failed", "error"); }
  };

  if (result) return (
    <div data-testid="la-draft-result">
      <div style={{ background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 12, marginBottom: 12 }}>
        <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 13, marginBottom: 6 }}>✍️ Draft ready</div>
        <div style={{ fontSize: 12.5, color: "var(--text-dim)", lineHeight: 1.6 }}>
          Lex has drafted your <strong>Statement in Support</strong> for the <strong>{result.form_name}</strong>.
          Square-bracketed placeholders <code style={{ background: "var(--bg-2)", padding: "1px 5px", borderRadius: 4 }}>[LIKE THIS]</code> need your input before filing.
        </div>
      </div>
      <div style={{ display: "flex", gap: 8, marginBottom: 12, flexWrap: "wrap" }}>
        <button className="btn-gold" onClick={downloadPdf} data-testid="la-draft-download" style={{ flex: 1, minWidth: 140, display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 6 }}>
          <Download size={14} /> Download PDF
        </button>
        <button onClick={copyText} data-testid="la-draft-copy" style={{ flex: 1, minWidth: 120, padding: "10px 14px", borderRadius: 8, border: "1px solid var(--line)", background: "transparent", color: "var(--text)", fontSize: 13, cursor: "pointer", display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 6 }}>
          {copied ? <><Check size={14} /> Copied</> : <>📋 Copy text</>}
        </button>
        <a href={result.official_form_url} target="_blank" rel="noreferrer" data-testid="la-official-form"
          style={{ flex: 1, minWidth: 140, padding: "10px 14px", borderRadius: 8, border: "1px solid var(--gold-deep)", background: "transparent", color: "var(--gold)", fontSize: 12.5, textAlign: "center", textDecoration: "none", fontWeight: 600 }}>
          📄 Open gov.uk form
        </a>
      </div>
      <div style={{ background: "#fff", color: "#1a1300", borderRadius: 10, padding: 16, fontSize: 12.5, lineHeight: 1.7, maxHeight: 360, overflowY: "auto", whiteSpace: "pre-wrap", fontFamily: 'ui-monospace, "SF Mono", Menlo, monospace' }} data-testid="la-statement-text">
        {result.statement_markdown}
      </div>
      <div style={{ background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 10, padding: 12, marginTop: 12 }}>
        <div style={{ fontSize: 11, color: "var(--gold)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 6 }}>Next steps</div>
        <ol style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, color: "var(--text-dim)", lineHeight: 1.6 }}>
          {(result.next_steps || []).map((s, i) => <li key={i}>{s}</li>)}
        </ol>
      </div>
      <p style={{ color: "var(--text-muted)", fontSize: 10.5, marginTop: 10, lineHeight: 1.5 }}>{result.disclaimer}</p>
      <button className="btn-ghost w-full" onClick={() => setResult(null)} style={{ marginTop: 8 }} data-testid="la-draft-reset">Start a new draft</button>
    </div>
  );

  return (
    <div>
      <DraftNotice draft={draft} testid="legal-aid-draft-notice" />
      <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12, lineHeight: 1.5 }}>
        Lex will draft a formal <strong>Statement in Support</strong> to attach to your official CIVAPP1 (civil) or CRM14 (criminal) form. It cites the right UK statutes and uses LAA-friendly language.
      </p>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
        <select className="input" value={form.case_type} onChange={(e) => setForm({ ...form, case_type: e.target.value })} data-testid="la-draft-case-type">
          <option value="civil">Civil (housing, family, employment, immigration etc.)</option>
          <option value="criminal">Criminal (CRM14)</option>
        </select>
        <input className="input" placeholder="Case category (eviction, divorce, immigration…)" value={form.case_category}
          onChange={(e) => setForm({ ...form, case_category: e.target.value })} data-testid="la-draft-category" />
      </div>
      <textarea className="input" rows={4} placeholder="Describe your situation in your own words. The more detail you give, the better Lex's draft. (Names, dates, what happened, why you need legal help.)"
        value={form.situation} onChange={(e) => setForm({ ...form, situation: e.target.value })} data-testid="la-draft-situation" style={{ marginBottom: 8, resize: "vertical" }} />

      <div style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6, marginTop: 6 }}>Your details (optional — Lex will use placeholders if blank)</div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 8 }}>
        <input className="input" placeholder="Full legal name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} data-testid="la-draft-name" />
        <input className="input" placeholder="Date of birth (DD/MM/YYYY)" value={form.dob} onChange={(e) => setForm({ ...form, dob: e.target.value })} data-testid="la-draft-dob" />
      </div>
      <input className="input" placeholder="Address (incl. postcode)" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} data-testid="la-draft-address" style={{ marginBottom: 8 }} />
      <input className="input" placeholder="National Insurance number (optional)" value={form.nino} onChange={(e) => setForm({ ...form, nino: e.target.value })} data-testid="la-draft-nino" style={{ marginBottom: 8 }} />

      <div style={{ fontSize: 11, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6, marginTop: 4 }}>Financial details (for the means test)</div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 8, marginBottom: 10 }}>
        <input className="input" type="number" placeholder="Income / mo (£)" value={form.monthly_income_gbp} onChange={(e) => setForm({ ...form, monthly_income_gbp: e.target.value })} data-testid="la-draft-income" />
        <input className="input" type="number" placeholder="Savings (£)" value={form.savings_gbp} onChange={(e) => setForm({ ...form, savings_gbp: e.target.value })} data-testid="la-draft-savings" />
        <input className="input" type="number" placeholder="Household size" value={form.household_size} onChange={(e) => setForm({ ...form, household_size: e.target.value })} data-testid="la-draft-household" />
      </div>

      <button className="btn-gold w-full" disabled={busy || !form.situation || form.situation.length < 30} onClick={generate} data-testid="la-draft-generate">
        {busy ? <span className="spinner" /> : "✍️ Draft my Statement in Support"}
      </button>
    </div>
  );
}


// =============== TAB 3 — Find a legal aid adviser (gov.uk directory) ===============
function LegalAidAdvisersTab({ lang, country }) {
  const [postcode, setPostcode] = useState("");
  const [category, setCategory] = useState("general");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);

  const categories = [
    { v: "general", label: "General / consumer" },
    { v: "housing", label: "Housing / eviction" },
    { v: "family", label: "Family / divorce / children" },
    { v: "immigration", label: "Immigration / asylum" },
    { v: "debt", label: "Debt" },
    { v: "welfare", label: "Welfare benefits" },
    { v: "employment", label: "Employment" },
    { v: "crime", label: "Crime / police" },
    { v: "mental_health", label: "Mental health" },
    { v: "community_care", label: "Community care" },
    { v: "discrimination", label: "Discrimination" },
    { v: "education", label: "Education" },
    { v: "public_law", label: "Public law / judicial review" },
    { v: "actions_against_police", label: "Actions against police" },
    { v: "clinical_negligence", label: "Clinical negligence" },
    { v: "personal_injury", label: "Personal injury" },
  ];

  const search = async () => {
    if (!postcode.trim()) { aaToast("Enter a UK postcode", "error"); return; }
    setBusy(true);
    try {
      const { data } = await api.post("/legal-aid/find-advisers", {
        postcode: postcode.trim(), case_category: category, language: lang,
      });
      setResult(data);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Search failed — try again", "error");
    } finally { setBusy(false); }
  };

  return (
    <div data-testid="la-advisers-tab">
      <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12, lineHeight: 1.5 }}>
        Live results from the official <strong style={{ color: "var(--gold)" }}>gov.uk Legal Aid Agency</strong> directory. Phone numbers, addresses and matter categories — direct from source.
      </p>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 10 }}>
        <input className="input" placeholder="UK postcode (e.g. E15 4LJ)" value={postcode}
          onChange={(e) => setPostcode(e.target.value)} data-testid="la-advisers-postcode"
          onKeyDown={(e) => e.key === "Enter" && search()} />
        <select className="input" value={category} onChange={(e) => setCategory(e.target.value)} data-testid="la-advisers-category">
          {categories.map(c => <option key={c.v} value={c.v}>{c.label}</option>)}
        </select>
      </div>
      <button className="btn-gold w-full" disabled={busy || !postcode.trim()} onClick={search} data-testid="la-advisers-search" style={{ marginBottom: 12 }}>
        {busy ? <span className="spinner" /> : "📍 Find advisers near me"}
      </button>

      {result && (
        <>
          <div style={{ background: "rgba(34,197,94,0.08)", border: "1px solid #22c55e", borderRadius: 10, padding: 10, marginBottom: 10, fontSize: 12.5, color: "#86efac" }} data-testid="la-advisers-summary">
            ✓ <strong>{result.total_count}</strong> legal aid adviser{result.total_count === 1 ? "" : "s"} near <strong>{result.postcode}</strong> — showing nearest {result.advisers?.length || 0}.
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {(result.advisers || []).map((a, i) => (
              <div key={i} data-testid={`la-adviser-${i}`} style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: 8, marginBottom: 4 }}>
                  <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 14, flex: 1 }}>{a.name}</div>
                  {a.distance && (
                    <div style={{ fontSize: 10.5, color: "var(--text-muted)", whiteSpace: "nowrap" }}>📍 {a.distance}</div>
                  )}
                </div>
                {a.address && <div style={{ fontSize: 11.5, color: "var(--text-dim)", marginBottom: 4 }}>{a.address}</div>}
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: a.categories?.length ? 8 : 0 }}>
                  {a.telephone && (
                    <a href={`tel:${a.telephone.replace(/\s/g, "")}`} data-testid={`la-adviser-tel-${i}`}
                      style={{ background: "var(--gold)", color: "#1a1300", borderRadius: 6, padding: "4px 10px", fontSize: 12, fontWeight: 700, textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 4 }}>
                      📞 {a.telephone}
                    </a>
                  )}
                  {a.map_url && (
                    <a href={a.map_url} target="_blank" rel="noreferrer" data-testid={`la-adviser-map-${i}`}
                      style={{ background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 6, padding: "4px 10px", fontSize: 11, fontWeight: 600, textDecoration: "none", display: "inline-flex", alignItems: "center", gap: 4 }}>
                      🗺 Map
                    </a>
                  )}
                </div>
                {a.categories?.length > 0 && (
                  <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
                    {a.categories.map((c, j) => (
                      <span key={j} style={{ fontSize: 10, background: "var(--bg-2)", border: "1px solid var(--line)", borderRadius: 4, padding: "2px 7px", color: "var(--text-dim)" }}>{c}</span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
          <p style={{ color: "var(--text-muted)", fontSize: 10.5, marginTop: 10, lineHeight: 1.5 }}>
            {result.disclaimer} · <a href={result.source} target="_blank" rel="noreferrer" style={{ color: "var(--gold)" }}>View on gov.uk</a>
          </p>
        </>
      )}
    </div>
  );
}

// ---------- Hearing Recorder ----------
function HearingRecorderModal({ lang, country, onClose }) {
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState(null);
  const [recordingTitle, setRecordingTitle] = useState("");
  const fileRef = useRef(null);
  const { ensureConsent, GateModal } = useRecordingConsent({ lang, country, surface: "hearing", recordingTitle });

  // ---- Live recording state ----
  const [recording, setRecording] = useState(false);
  const [elapsed, setElapsed] = useState(0);    // seconds
  const mediaRecorderRef = useRef(null);
  const recChunksRef = useRef([]);
  const streamRef = useRef(null);
  const timerRef = useRef(null);

  const startRecording = async () => {
    if (recording) return;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "audio/webm";
      const mr = new MediaRecorder(stream, { mimeType: mime });
      recChunksRef.current = [];
      mr.ondataavailable = (ev) => { if (ev.data && ev.data.size > 0) recChunksRef.current.push(ev.data); };
      mr.onstop = () => {
        const blob = new Blob(recChunksRef.current, { type: mime });
        const f = new File([blob], `hearing-${Date.now()}.webm`, { type: mime });
        setFile(f);
        // stop the mic track so the red dot in browser goes away
        streamRef.current?.getTracks().forEach(t => t.stop());
        streamRef.current = null;
      };
      mediaRecorderRef.current = mr;
      mr.start();
      setRecording(true); setElapsed(0);
      timerRef.current = setInterval(() => setElapsed(e => e + 1), 1000);
    } catch (e) {
      aaToast(e?.message || "Microphone access denied", "error");
    }
  };

  const stopRecording = () => {
    if (!recording) return;
    setRecording(false);
    clearInterval(timerRef.current);
    try { mediaRecorderRef.current?.stop(); } catch (e) {}
  };

  // Cleanup when modal closes
  useEffect(() => () => {
    if (timerRef.current) clearInterval(timerRef.current);
    streamRef.current?.getTracks().forEach(t => t.stop());
  }, []);

  const fmtTime = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

  const upload = async () => {
    if (!file) return;
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("audio", file); fd.append("language", lang); fd.append("country", country);
      const { data } = await api.post("/hearing/transcribe", fd);
      setR(data);
    } catch (e) { aaToast(e?.response?.data?.detail || "Transcription failed", "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="hearing-modal">
      <div className="modal-card" style={{ padding: 20, overflowY: "auto" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "hearingTitle")}</h2>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>
        {!r ? (
          <>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12 }}>{t(lang, "hearingIntro")}</p>

            {/* LIVE RECORDING */}
            <div style={{ background: "var(--bg-card)", border: `1px solid ${recording ? "#ef4444" : "var(--line)"}`, borderRadius: 12, padding: 14, marginBottom: 12, textAlign: "center" }}>
              {recording ? (
                <>
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8, marginBottom: 8 }}>
                    <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#ef4444", display: "inline-block", animation: "pulse 1.5s infinite" }}></span>
                    <span style={{ color: "#ef4444", fontWeight: 700, fontSize: 13 }}>RECORDING</span>
                  </div>
                  <div style={{ color: "var(--gold)", fontFamily: "Cinzel, serif", fontSize: 28, marginBottom: 8 }}>{fmtTime(elapsed)}</div>
                  <button data-testid="hearing-rec-stop" className="btn-gold" onClick={stopRecording}
                          style={{ background: "#ef4444", color: "#fff", width: "100%", padding: 12 }}>
                    {t(lang, "stop") || "Stop recording"}
                  </button>
                </>
              ) : file ? (
                <>
                  <div style={{ color: "var(--gold)", fontSize: 13, marginBottom: 8 }}>
                    ✓ Recording ready ({(file.size / 1024 / 1024).toFixed(1)} MB)
                  </div>
                  <button data-testid="hearing-rec-restart" className="btn-ghost" onClick={() => { setFile(null); }} style={{ width: "100%", padding: 8, fontSize: 12 }}>
                    Discard & record again
                  </button>
                </>
              ) : (
                <button data-testid="hearing-rec-start" className="btn-gold" onClick={ensureConsent(startRecording)}
                        style={{ width: "100%", padding: 12 }}>
                  <Mic size={16} style={{ display: "inline", marginRight: 6 }} />
                  Record now
                </button>
              )}
            </div>

            {/* OR — upload an existing file */}
            {!recording && !file && (
              <>
                <div style={{ textAlign: "center", color: "var(--text-muted)", fontSize: 12, margin: "10px 0" }}>— or —</div>
                <input ref={fileRef} type="file" accept="audio/*,video/*" onChange={(e) => setFile(e.target.files?.[0])} style={{ display: "none" }} data-testid="hearing-file-input" />
                <button className="btn-ghost w-full" onClick={ensureConsent(() => fileRef.current?.click())} data-testid="hearing-pick-btn">
                  Upload existing audio file
                </button>
              </>
            )}

            {file && !busy && !recording && (
              <button className="btn-gold w-full" onClick={upload} data-testid="hearing-upload-btn" style={{ marginTop: 10 }}>
                {t(lang, "hearingUploadBtn")}
              </button>
            )}
            {busy && <div style={{ textAlign: "center", padding: 16 }}><span className="spinner" /><div style={{ color: "var(--text-dim)", marginTop: 8, fontSize: 13 }}>{t(lang, "hearingBusy") || "Transcribing — this can take a minute…"}</div></div>}
          </>
        ) : (
          <div data-testid="hearing-result">
            <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", marginBottom: 6 }}>{t(lang, "hearingSummary")}</div>
            <p style={{ color: "var(--text)", fontSize: 14, lineHeight: 1.6, marginBottom: 12 }}>{r.analysis?.summary}</p>
            {r.analysis?.favourable_moments?.length > 0 && (<>
              <div style={{ color: "#22c55e", fontSize: 12, fontWeight: 700, textTransform: "uppercase", marginBottom: 4 }}>{t(lang, "hearingWorked") || "Worked for you"}</div>
              <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.6 }}>{r.analysis.favourable_moments.map((s, i) => <li key={i}>{s}</li>)}</ul>
            </>)}
            {r.analysis?.unfavourable_moments?.length > 0 && (<>
              <div style={{ color: "#ef4444", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "10px 0 4px" }}>{t(lang, "hearingRisks") || "Risks"}</div>
              <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.6 }}>{r.analysis.unfavourable_moments.map((s, i) => <li key={i}>{s}</li>)}</ul>
            </>)}
            {r.analysis?.next_actions?.length > 0 && (<>
              <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "10px 0 4px" }}>{t(lang, "hearingNextActions") || "Next actions"}</div>
              <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.6 }}>{r.analysis.next_actions.map((s, i) => <li key={i}>{s}</li>)}</ul>
            </>)}
            <details style={{ marginTop: 14 }}>
              <summary style={{ color: "var(--gold)", fontSize: 13, cursor: "pointer" }}>{t(lang, "hearingFullTranscript") || "Full transcript"}</summary>
              <pre style={{ background: "#0a0a0a", padding: 10, borderRadius: 8, color: "var(--text-dim)", fontSize: 12, whiteSpace: "pre-wrap", marginTop: 8 }}>{r.transcript}</pre>
            </details>
            {/* Save the hearing's transcript + analysis bundle into the Vault. The
                transcribe endpoint already persisted a legal_file row (returned as r.id);
                we re-use that to wire up save-to-vault. */}
            <button data-testid="hearing-vault-save" className="btn-ghost w-full"
              onClick={async () => {
                if (!r?.id) { aaToast("Save unavailable — please re-transcribe.", "error"); return; }
                try {
                  const bundle = JSON.stringify({ transcript: r.transcript, analysis: r.analysis }, null, 2);
                  await api.post(`/legal-files/${r.id}/save-to-vault`, {
                    file_id: r.id,
                    encrypted_content: btoa(unescape(encodeURIComponent(bundle))),
                    iv: "hearing-shim",
                    label: `Hearing — ${new Date().toLocaleDateString()}`,
                  });
                  aaToast("Hearing saved to Vault", "success");
                } catch (e) { aaToast(e?.response?.data?.detail || "Save failed", "error"); }
              }}
              style={{ marginTop: 12, padding: "10px 14px", fontSize: 13 }}>
              <ShieldCheck size={14} style={{ display: "inline", marginRight: 6 }} />
              Save to Vault
            </button>
          </div>
        )}
      </div>
      {GateModal}
    </div>
  );
}


// ============================== LEX VAULT ==============================
// Zero-knowledge encrypted storage. PIN never leaves the device.

const VAULT_CATEGORIES = [
  { id: "evidence", label: "Evidence" },
  { id: "contracts", label: "Contracts" },
  { id: "letters", label: "Letters" },
  { id: "id", label: "ID Docs" },
  { id: "witness", label: "Witness" },
  { id: "court", label: "Court" },
  { id: "other", label: "Other" },
];

function VaultModal({ lang, hasTier, onUpsell, onClose }) {
  const VC = require("./vaultCrypto");
  const BIO = require("./vaultBiometric");
  const [stage, setStage] = useState("loading"); // loading | setup | locked | unlocked
  const [pinSalt, setPinSalt] = useState(null);
  const [pin, setPin] = useState("");
  const [pinConfirm, setPinConfirm] = useState("");
  const [err, setErr] = useState("");
  const [items, setItems] = useState([]);
  const [adding, setAdding] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newCategory, setNewCategory] = useState("evidence");
  const [newNotes, setNewNotes] = useState("");
  const [newFile, setNewFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [showWipeConfirm, setShowWipeConfirm] = useState(false);
  const uploadRef = useRef(null);
  const [decNotes, setDecNotes] = useState({});
  const [bioSupported, setBioSupported] = useState(false);
  const [bioEnabled, setBioEnabled] = useState(false);
  const [bioBusy, setBioBusy] = useState(false);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const supported = await BIO.isBiometricSupported();
        if (alive) { setBioSupported(supported); setBioEnabled(BIO.isBiometricEnabled()); }
        const { data } = await api.get("/vault/status");
        if (!alive) return;
        if (!data.setup) setStage("setup");
        else { setPinSalt(data.pin_salt); setStage("locked"); }
      } catch (e) { setErr("Could not load vault."); }
    })();
    return () => { alive = false; };
  }, []);

  const refreshItems = async () => {
    const { data } = await api.get("/vault/items");
    setItems(data.items || []);
  };

  // Attempts biometric unlock — verifies the recovered PIN against the server.
  const doBiometricUnlock = async () => {
    setErr(""); setBioBusy(true);
    try {
      const recoveredPin = await BIO.unlockWithBiometric();
      const verifier = await VC.pinVerifier(recoveredPin, pinSalt);
      await api.post("/vault/unlock", { pin_verifier: verifier });
      track("vault_unlocked", { method: "biometric" });
      setPin(recoveredPin);
      setStage("unlocked");
      await refreshItems();
    } catch (e) {
      // If the stored PIN no longer matches the server (e.g. user wiped+re-setup), clear bio
      if (e?.response?.status === 401) {
        BIO.disableBiometric();
        setBioEnabled(false);
        setErr("Biometric data is out of date. Please unlock with your PIN and re-enable.");
      } else {
        setErr(e?.message || "Biometric unlock failed");
      }
    } finally { setBioBusy(false); }
  };

  const doEnableBiometric = async () => {
    if (!pin) { aaToast("PIN unavailable — please re-unlock and try again.", "info"); return; }
    setBioBusy(true);
    try {
      await BIO.enableBiometric(pin);
      setBioEnabled(true);
    } catch (e) {
      aaToast(e?.message || "Could not enable biometric", "error");
    } finally { setBioBusy(false); }
  };

  const doDisableBiometric = async () => {
    if (!await aaConfirm({
      title: "Disable biometric unlock?",
      message: "You'll need your PIN next time.",
      confirmLabel: "Disable",
      cancelLabel: "Keep enabled",
    })) return;
    BIO.disableBiometric();
    setBioEnabled(false);
  };

  const doSetup = async () => {
    setErr("");
    if (pin.length < 4) { setErr("PIN must be at least 4 characters."); return; }
    if (pin !== pinConfirm) { setErr("PINs don't match."); return; }
    setBusy(true);
    try {
      const salt = VC.generateSalt();
      const verifier = await VC.pinVerifier(pin, salt);
      await api.post("/vault/setup", { pin_verifier: verifier, pin_salt: salt });
      setPinSalt(salt);
      setStage("unlocked");
      setPinConfirm("");
      await refreshItems();
    } catch (e) {
      setErr(e?.response?.data?.detail || "Setup failed.");
    } finally { setBusy(false); }
  };

  const doUnlock = async () => {
    setErr("");
    if (!pin) { setErr("Enter your PIN."); return; }
    setBusy(true);
    try {
      const verifier = await VC.pinVerifier(pin, pinSalt);
      await api.post("/vault/unlock", { pin_verifier: verifier });
      track("vault_unlocked", { method: "pin" });
      setStage("unlocked");
      await refreshItems();
    } catch (e) {
      setErr(e?.response?.status === 401 ? "Incorrect PIN." : "Unlock failed.");
      setPin("");
    } finally { setBusy(false); }
  };

  const handleFile = (e) => {
    const f = e.target.files?.[0]; e.target.value = "";
    if (!f) return;
    if (f.size > 12 * 1024 * 1024) { aaToast("Max file size is 12MB.", "info"); return; }
    setNewFile(f);
    if (!newTitle) setNewTitle(f.name.replace(/\.[^.]+$/, ""));
  };

  const addItem = async () => {
    if (!newFile || !newTitle) return;
    setBusy(true); setErr("");
    try {
      const { file_b64, file_iv } = await VC.encryptBlob(pin, pinSalt, newFile);
      let notesPayload = { notes: null, note_iv: null };
      if (newNotes) {
        const enc = await VC.encryptText(pin, pinSalt, newNotes);
        notesPayload = { notes: enc.ct, note_iv: enc.iv };
      }
      await api.post("/vault/items", {
        title: newTitle, category: newCategory, ...notesPayload,
        file_b64, file_iv,
        file_mime: newFile.type || "application/octet-stream",
        file_name: newFile.name, file_size_bytes: newFile.size,
      });
      setAdding(false); setNewFile(null); setNewTitle(""); setNewNotes(""); setNewCategory("evidence");
      await refreshItems();
    } catch (e) {
      setErr(e?.response?.data?.detail || "Add failed.");
    } finally { setBusy(false); }
  };

  const downloadItem = async (it) => {
    try {
      const { data } = await api.get(`/vault/items/${it.id}`);
      // Strip the server's outer "enc:v1:" prefix that decrypt_text removed; here the file_b64 came back already server-decrypted by the GET endpoint.
      const blob = await VC.decryptBlob(pin, pinSalt, data.file_b64, data.file_iv, data.file_mime);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = data.file_name || it.title || "vault-item";
      document.body.appendChild(a); a.click();
      setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 500);
    } catch (e) { aaToast("Could not decrypt file. Wrong PIN?", "error"); }
  };

  const decryptAndShowNote = async (it) => {
    if (!it.notes_enc) return;
    if (decNotes[it.id]) {
      setDecNotes((s) => { const n = { ...s }; delete n[it.id]; return n; });
      return;
    }
    const plain = await VC.decryptText(pin, pinSalt, it.notes_enc, it.note_iv);
    setDecNotes((s) => ({ ...s, [it.id]: plain }));
  };

  const removeItem = async (it) => {
    if (!await aaConfirm({
      title: `Delete "${it.title}"?`,
      message: "This cannot be undone.",
      danger: true,
      confirmLabel: "Delete",
    })) return;
    await api.delete(`/vault/items/${it.id}`);
    await refreshItems();
  };

  const doWipe = async () => {
    setBusy(true);
    try {
      await api.post("/vault/wipe");
      // Clear local biometric record too — server-side PIN no longer exists
      BIO.disableBiometric();
      setBioEnabled(false);
      setStage("setup"); setPin(""); setPinSalt(null); setItems([]);
      setShowWipeConfirm(false);
    } finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="vault-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20, display: "flex", alignItems: "center", gap: 8 }}>
            <ShieldCheck size={20} /> {t(lang, "vaultTitle")}
          </h2>
          <button onClick={onClose} data-testid="vault-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>

        {stage === "loading" && <div style={{ textAlign: "center", padding: 30 }}><span className="spinner" /></div>}

        {stage === "setup" && (
          <div data-testid="vault-setup">
            <div style={{ background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 12, marginBottom: 14 }}>
              <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", marginBottom: 6, display: "flex", alignItems: "center", gap: 6 }}>
                <KeyRound size={13} /> {t(lang, "vaultZK")}
              </div>
              <div style={{ color: "var(--text-dim)", fontSize: 13, lineHeight: 1.5 }}>
                {t(lang, "vaultZKBody")}
              </div>
            </div>
            <div style={{ color: "#fca5a5", fontSize: 12, background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.3)", borderRadius: 8, padding: 10, marginBottom: 14, display: "flex", gap: 8 }}>
              <AlertTriangle size={14} style={{ flexShrink: 0, marginTop: 1 }} />
              <span>{t(lang, "vaultLostPinWarning")}</span>
            </div>
            <input type="password" inputMode="numeric" className="input" placeholder={t(lang, "vaultPinNew")} value={pin} onChange={(e) => setPin(e.target.value)} data-testid="vault-pin-new" style={{ marginBottom: 10 }} />
            <input type="password" inputMode="numeric" className="input" placeholder={t(lang, "vaultPinConfirm")} value={pinConfirm} onChange={(e) => setPinConfirm(e.target.value)} data-testid="vault-pin-confirm" style={{ marginBottom: 10 }} />
            {err && <div style={{ color: "#fca5a5", fontSize: 13, marginBottom: 10 }}>{err}</div>}
            <button className="btn-gold w-full" onClick={doSetup} disabled={busy} data-testid="vault-setup-btn">
              {busy ? <span className="spinner" /> : (<><Lock size={14} style={{ display: "inline", marginRight: 6 }} />{t(lang, "vaultSetupCta")}</>)}
            </button>
          </div>
        )}

        {stage === "locked" && (
          <div data-testid="vault-locked">
            <div style={{ textAlign: "center", padding: "30px 20px 20px" }}>
              <Lock size={48} style={{ color: "var(--gold)", marginBottom: 14, opacity: 0.7 }} />
              <div style={{ color: "var(--text)", fontSize: 16, fontWeight: 600, marginBottom: 6 }}>{t(lang, "vaultLocked")}</div>
              <div style={{ color: "var(--text-dim)", fontSize: 13 }}>{t(lang, "vaultEnterPin")}</div>
            </div>

            {bioSupported && bioEnabled && (
              <button onClick={doBiometricUnlock} disabled={bioBusy} data-testid="vault-bio-unlock-btn"
                      style={{ width: "100%", padding: 14, marginBottom: 14, background: "linear-gradient(135deg, rgba(247,201,72,0.18), rgba(247,201,72,0.04))", border: "1px solid var(--gold)", borderRadius: 12, color: "var(--gold)", fontWeight: 600, cursor: "pointer", display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
                {bioBusy ? <span className="spinner" /> : (<><Fingerprint size={18} /> {t(lang, "vaultBioUnlock")}</>)}
              </button>
            )}

            <input type="password" inputMode="numeric" autoFocus className="input" placeholder={t(lang, "vaultPin")} value={pin}
                   onChange={(e) => setPin(e.target.value)} onKeyDown={(e) => e.key === "Enter" && doUnlock()}
                   data-testid="vault-pin-input" style={{ marginBottom: 10, textAlign: "center", fontSize: 18, letterSpacing: 4 }} />
            {err && <div style={{ color: "#fca5a5", fontSize: 13, marginBottom: 10, textAlign: "center" }}>{err}</div>}
            <button className="btn-gold w-full" onClick={doUnlock} disabled={busy} data-testid="vault-unlock-btn">
              {busy ? <span className="spinner" /> : (<><Unlock size={14} style={{ display: "inline", marginRight: 6 }} />{t(lang, "vaultUnlock")}</>)}
            </button>
            <button onClick={() => setShowWipeConfirm(true)} data-testid="vault-forgot-btn"
                    style={{ width: "100%", marginTop: 16, background: "transparent", border: "none", color: "var(--text-dim)", fontSize: 12, cursor: "pointer", textDecoration: "underline" }}>
              {t(lang, "vaultForgot")}
            </button>
          </div>
        )}

        {stage === "unlocked" && !adding && (
          <div data-testid="vault-unlocked">
            <div style={{ display: "flex", gap: 8, marginBottom: 14 }}>
              <button className="btn-gold" data-testid="vault-add-btn" onClick={() => setAdding(true)} style={{ flex: 1 }}>
                <Upload size={14} style={{ display: "inline", marginRight: 6 }} /> {t(lang, "vaultAddItem")}
              </button>
              <button className="btn-ghost" data-testid="vault-lock-btn" onClick={() => { setPin(""); setStage("locked"); setItems([]); setDecNotes({}); }}>
                <Lock size={14} />
              </button>
            </div>

            {bioSupported && (
              <div style={{ marginBottom: 14, padding: 10, background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, display: "flex", alignItems: "center", gap: 10 }}>
                <div style={{ width: 32, height: 32, borderRadius: 8, background: "rgba(247,201,72,0.12)", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                  <Fingerprint size={16} style={{ color: "var(--gold)" }} />
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ color: "var(--text)", fontSize: 12, fontWeight: 600 }}>{t(lang, "vaultBioTitle")}</div>
                  <div style={{ color: "var(--text-dim)", fontSize: 11 }}>
                    {bioEnabled ? t(lang, "vaultBioOn") : t(lang, "vaultBioOff")}
                  </div>
                </div>
                {bioEnabled ? (
                  <button onClick={doDisableBiometric} data-testid="vault-bio-disable-btn"
                          style={{ fontSize: 11, padding: "6px 10px", background: "transparent", color: "var(--text-dim)", border: "1px solid var(--line)", borderRadius: 6, cursor: "pointer" }}>
                    {t(lang, "vaultBioTurnOff")}
                  </button>
                ) : (
                  <button onClick={doEnableBiometric} disabled={bioBusy} data-testid="vault-bio-enable-btn"
                          style={{ fontSize: 11, padding: "6px 10px", background: "var(--gold)", color: "#1a1300", border: "none", borderRadius: 6, fontWeight: 700, cursor: "pointer" }}>
                    {bioBusy ? "…" : t(lang, "vaultBioTurnOn")}
                  </button>
                )}
              </div>
            )}

            {items.length === 0 ? (
              <div style={{ textAlign: "center", padding: "30px 10px", color: "var(--text-dim)", fontSize: 13 }}>
                <ShieldCheck size={40} style={{ margin: "0 auto 10px", display: "block", opacity: 0.4 }} />
                {t(lang, "vaultEmpty")}
              </div>
            ) : (
              <div>
                <div style={{ color: "var(--text-dim)", fontSize: 11, marginBottom: 8 }}>{items.length} {t(lang, "vaultItemCount")}</div>
                {items.map(it => (
                  <div key={it.id} data-testid={`vault-item-${it.id}`} style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 12, marginBottom: 8 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                      <div style={{ width: 36, height: 36, borderRadius: 8, background: "rgba(247,201,72,0.12)", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                        <Lock size={16} style={{ color: "var(--gold)" }} />
                      </div>
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ color: "var(--text)", fontSize: 13, fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{it.title}</div>
                        <div style={{ color: "var(--text-dim)", fontSize: 11, textTransform: "capitalize" }}>
                          {it.category} · {Math.round((it.file_size_bytes || 0) / 1024)} KB
                        </div>
                      </div>
                      <button onClick={() => downloadItem(it)} data-testid={`vault-dl-${it.id}`}
                              style={{ background: "transparent", border: "1px solid var(--gold-deep)", borderRadius: 8, padding: "6px 8px", color: "var(--gold)", cursor: "pointer" }}>
                        <Download size={14} />
                      </button>
                      <button onClick={() => removeItem(it)} data-testid={`vault-rm-${it.id}`}
                              style={{ background: "transparent", border: "1px solid rgba(239,68,68,0.4)", borderRadius: 8, padding: "6px 8px", color: "#fca5a5", cursor: "pointer" }}>
                        <Trash2 size={14} />
                      </button>
                    </div>
                    {it.notes_enc && (
                      <>
                        <button onClick={() => decryptAndShowNote(it)} data-testid={`vault-note-toggle-${it.id}`}
                                style={{ marginTop: 8, fontSize: 11, background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer", textDecoration: "underline" }}>
                          {decNotes[it.id] ? t(lang, "vaultHideNote") : t(lang, "vaultShowNote")}
                        </button>
                        {decNotes[it.id] && (
                          <div style={{ marginTop: 6, padding: 8, fontSize: 12, color: "var(--text-dim)", background: "#0a0a0a", border: "1px solid var(--line)", borderRadius: 8, whiteSpace: "pre-wrap" }}>
                            {decNotes[it.id]}
                          </div>
                        )}
                      </>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {stage === "unlocked" && adding && (
          <div data-testid="vault-add-form">
            <button className="btn-ghost" onClick={() => { setAdding(false); setNewFile(null); }} style={{ marginBottom: 12, padding: "6px 12px" }}>
              <ArrowLeft size={14} style={{ display: "inline", marginRight: 4 }} /> Back
            </button>

            <input type="file" ref={uploadRef} onChange={handleFile} style={{ display: "none" }}
                   accept="image/*,application/pdf,.doc,.docx,.txt,.zip" data-testid="vault-file-input" />
            <button className="btn-gold w-full" onClick={() => uploadRef.current?.click()} data-testid="vault-pick-file-btn" style={{ marginBottom: 10 }}>
              <Upload size={16} style={{ display: "inline", marginRight: 6 }} />
              {newFile ? `✓ ${newFile.name}` : t(lang, "vaultPickFile")}
            </button>
            {newFile && (
              <div style={{ fontSize: 11, color: "var(--text-dim)", marginBottom: 10, paddingLeft: 4 }}>
                {Math.round(newFile.size / 1024)} KB · {newFile.type || "file"} · Ready to encrypt and upload
              </div>
            )}

            <input className="input" placeholder={t(lang, "vaultItemTitle")} value={newTitle}
                   onChange={(e) => setNewTitle(e.target.value)} data-testid="vault-item-title" style={{ marginBottom: 10 }} />

            <div style={{ marginBottom: 10 }}>
              <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>
                {t(lang, "vaultCategory")}
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 6 }}>
                {VAULT_CATEGORIES.map(c => (
                  <button key={c.id} data-testid={`vault-cat-${c.id}`} onClick={() => setNewCategory(c.id)}
                          style={{ padding: 8, borderRadius: 8, fontSize: 11, cursor: "pointer",
                                   background: newCategory === c.id ? "rgba(247,201,72,0.15)" : "var(--bg-card)",
                                   border: newCategory === c.id ? "1px solid var(--gold)" : "1px solid var(--line)",
                                   color: newCategory === c.id ? "var(--gold)" : "var(--text)" }}>
                    {c.label}
                  </button>
                ))}
              </div>
            </div>

            <textarea className="input" rows={3} placeholder={t(lang, "vaultNotesPlaceholder")} value={newNotes}
                      onChange={(e) => setNewNotes(e.target.value)} data-testid="vault-notes" style={{ marginBottom: 12 }} />

            {err && <div style={{ color: "#fca5a5", fontSize: 13, marginBottom: 10 }}>{err}</div>}

            <button onClick={addItem} disabled={busy || !newFile || !newTitle} data-testid="vault-save-item-btn"
                    style={{
                      width: "100%", padding: "14px 16px", fontSize: 15, fontWeight: 700,
                      background: (busy || !newFile || !newTitle) ? "var(--bg-card)" : "linear-gradient(135deg,#f7c948,#d6a017)",
                      color: (busy || !newFile || !newTitle) ? "var(--text-dim)" : "#1a1300",
                      border: (busy || !newFile || !newTitle) ? "1px solid var(--line)" : "none",
                      borderRadius: 12, cursor: (busy || !newFile || !newTitle) ? "not-allowed" : "pointer",
                      boxShadow: (busy || !newFile || !newTitle) ? "none" : "0 4px 20px rgba(247,201,72,0.35)",
                      display: "flex", alignItems: "center", justifyContent: "center", gap: 8,
                    }}>
              {busy ? <span className="spinner" /> : (<>
                <Lock size={16} /> {newFile && newTitle ? t(lang, "vaultUploadBtn") : t(lang, "vaultUploadDisabled")}
              </>)}
            </button>
            {(!newFile || !newTitle) && (
              <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 8, textAlign: "center" }}>
                {!newFile ? "📎 Pick a file above to enable upload" : "✏️ Enter a title to enable upload"}
              </div>
            )}
          </div>
        )}

        {showWipeConfirm && (
          <div style={{ position: "absolute", inset: 0, background: "rgba(0,0,0,0.92)", borderRadius: 24, padding: 24, display: "flex", flexDirection: "column", justifyContent: "center" }}>
            <AlertTriangle size={40} style={{ color: "#ef4444", margin: "0 auto 14px", display: "block" }} />
            <div style={{ color: "var(--text)", fontWeight: 700, fontSize: 16, textAlign: "center", marginBottom: 8 }}>
              {t(lang, "vaultWipeTitle")}
            </div>
            <div style={{ color: "var(--text-dim)", fontSize: 13, textAlign: "center", lineHeight: 1.5, marginBottom: 18 }}>
              {t(lang, "vaultWipeBody")}
            </div>
            <button className="btn-ghost w-full" onClick={() => setShowWipeConfirm(false)} style={{ marginBottom: 8 }} data-testid="vault-wipe-cancel">
              {t(lang, "cancel")}
            </button>
            <button onClick={doWipe} data-testid="vault-wipe-confirm"
                    style={{ width: "100%", padding: 12, background: "linear-gradient(135deg,#7f1d1d,#dc2626)", color: "#fff", border: "none", borderRadius: 10, cursor: "pointer", fontWeight: 700 }}>
              {busy ? <span className="spinner" /> : t(lang, "vaultWipeConfirm")}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function SuggestFeatureModal({ lang, onClose }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const submit = async () => {
    const body = text.trim();
    if (body.length < 5) return;
    setBusy(true);
    // Best-effort: save to backend so the team has a record even if email never opens.
    // We deliberately don't fail the user-flow if this fails — they'll still get a mailto.
    try { await api.post("/feedback/suggest", { text: body }); } catch { /* non-fatal */ }
    // Primary path: open the user's email client pre-filled to support@aiadvocate.co.uk.
    // This gives them a copy in their Sent folder and means we don't have to run an
    // inbound mailbox for early reviewers.
    try {
      const subject = encodeURIComponent("AI Advocate — Missing legal area suggestion");
      const mailBody = encodeURIComponent(
        `${body}\n\n— Sent from AI Advocate (suggestion form)`
      );
      window.location.href = `mailto:support@aiadvocate.co.uk?subject=${subject}&body=${mailBody}`;
    } catch { /* ignore — we still show success below */ }
    setSent(true);
    setBusy(false);
  };
  return (
    <div className="modal-bg" data-testid="suggest-modal">
      <div className="modal-card" style={{ padding: 22 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 12 }}>
          <h2 className="brand-font gold" style={{ fontSize: 18 }}>{t(lang, "suggestPrompt")}</h2>
          <button onClick={onClose} data-testid="suggest-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>
        {sent ? (
          <div style={{ textAlign: "center", padding: 30 }}>
            <Check size={48} style={{ color: "#86efac", margin: "0 auto 14px", display: "block" }} />
            <div style={{ color: "var(--text)", fontSize: 14, marginBottom: 8 }}>{t(lang, "suggestThanks")}</div>
            <div style={{ color: "var(--text-muted)", fontSize: 12, lineHeight: 1.5 }}>
              We've opened your email app addressed to <strong style={{ color: "var(--gold-soft)" }}>support@aiadvocate.co.uk</strong> — just hit send to share with the team.
            </div>
            <button className="btn-ghost w-full" onClick={onClose} style={{ marginTop: 18 }}>Close</button>
          </div>
        ) : (
          <>
            <textarea className="input" rows={5} value={text} onChange={(e) => setText(e.target.value)}
                      placeholder={t(lang, "suggestPlaceholder")} data-testid="suggest-input" style={{ marginBottom: 8 }} />
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 12, lineHeight: 1.4 }}>
              We'll open your email app to send this to <strong style={{ color: "var(--gold-soft)" }}>support@aiadvocate.co.uk</strong>.
            </div>
            <button className="btn-gold w-full" onClick={submit} disabled={busy || text.trim().length < 5} data-testid="suggest-submit">
              {busy ? <span className="spinner" /> : t(lang, "suggestSubmit")}
            </button>
          </>
        )}
      </div>
    </div>
  );
}

// ============================== RECORDING CONSENT GATE ==============================
// Wraps every audio/video record button. Shows country-aware legal warning before
// recording starts. Stores a one-time global consent + per-session "know your rights"
// acknowledgement.

function RecordingConsentGate({ lang, country, surface, onProceed, onCancel }) {
  const { lawFor, tryGetLocationOnce, nearestCourtWithin } = require("./recordingLaw");
  const law = lawFor(country || "GB");
  const [globalConsent, setGlobalConsent] = useState(() => localStorage.getItem("aa_record_consent_v1") === "1");
  const [proximityState, setProximityState] = useState({ checking: false, near: null, asked: false });
  const [showAllLaw, setShowAllLaw] = useState(false);
  const [overrideCourt, setOverrideCourt] = useState(false);

  // One-shot proximity check on first render
  useEffect(() => {
    let alive = true;
    const wantsLocationCheck = localStorage.getItem("aa_loc_safety") !== "0"; // default on
    if (!wantsLocationCheck) { setProximityState((s) => ({ ...s, checking: false, asked: true })); return; }
    setProximityState({ checking: true, near: null, asked: false });
    (async () => {
      const loc = await tryGetLocationOnce();
      if (!alive) return;
      if (!loc) { setProximityState({ checking: false, near: null, asked: true }); return; }
      const hit = nearestCourtWithin(loc.lat, loc.lng, 150);
      setProximityState({ checking: false, near: hit, asked: true });
    })();
    return () => { alive = false; };
  }, []);

  const acceptAndProceed = () => {
    localStorage.setItem("aa_record_consent_v1", "1");
    setGlobalConsent(true);
    onProceed();
  };

  // BLOCK state: court proximity hit AND user hasn't overridden
  const isCourtBlocked = proximityState.near && !overrideCourt;

  return (
    <div className="modal-bg" data-testid="recording-consent-gate"
         style={{ alignItems: "center", zIndex: 99999, background: "rgba(0,0,0,0.92)", backdropFilter: "blur(10px)" }}>
      <div className="modal-card" style={{ padding: 22, maxWidth: 520, borderRadius: 20, zIndex: 100000, maxHeight: "92dvh" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 18, display: "flex", alignItems: "center", gap: 8 }}>
            <ShieldCheck size={18} /> {t(lang, "rcGateTitle")}
          </h2>
          <button onClick={onCancel} data-testid="rc-gate-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>

        {/* Location proximity result */}
        {proximityState.checking && (
          <div data-testid="rc-checking" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, marginBottom: 12, fontSize: 12, color: "var(--text-dim)", display: "flex", alignItems: "center", gap: 8 }}>
            <span className="spinner" style={{ width: 12, height: 12 }} /> {t(lang, "rcCheckingLocation")}
          </div>
        )}

        {proximityState.near && (
          <div data-testid="rc-court-warning" style={{ background: "rgba(239,68,68,0.12)", border: "1px solid #ef4444", borderRadius: 12, padding: 14, marginBottom: 14 }}>
            <div style={{ color: "#fca5a5", fontWeight: 700, fontSize: 13, marginBottom: 6, display: "flex", alignItems: "center", gap: 6 }}>
              <AlertTriangle size={14} /> {t(lang, "rcCourtNearTitle")}
            </div>
            <div style={{ color: "var(--text)", fontSize: 13, lineHeight: 1.5 }}>
              {t(lang, "rcCourtNearBody").replace("{court}", proximityState.near.court.n).replace("{m}", String(proximityState.near.distance_m))}
            </div>
            <div style={{ color: "var(--text-dim)", fontSize: 11, marginTop: 6 }}>
              {t(lang, "rcCourtPenalty")}
            </div>
            <div style={{ marginTop: 10, padding: 8, background: "rgba(0,0,0,0.3)", borderRadius: 8, display: "flex", alignItems: "center", gap: 8 }}>
              <input type="checkbox" id="rc-not-in-court" data-testid="rc-not-in-court" checked={overrideCourt}
                     onChange={(e) => setOverrideCourt(e.target.checked)} style={{ accentColor: "var(--gold)" }} />
              <label htmlFor="rc-not-in-court" style={{ fontSize: 12, color: "var(--text)", cursor: "pointer" }}>
                {t(lang, "rcConfirmNotInCourt")}
              </label>
            </div>
          </div>
        )}

        {/* Country-specific legal summary */}
        <div style={{ background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 14, marginBottom: 12 }}>
          <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 13, marginBottom: 8, display: "flex", alignItems: "center", gap: 6 }}>
            {law.flag} {t(lang, "rcCountryRulesFor").replace("{country}", law.countryName)}
          </div>
          <div style={{ color: "var(--text)", fontSize: 12, lineHeight: 1.5, marginBottom: 8 }}>
            <strong style={{ color: "var(--gold)" }}>{t(lang, "rcConsentLabel")}:</strong> {law.consent}
          </div>
          <div style={{ color: "var(--text)", fontSize: 12, lineHeight: 1.5, marginBottom: 8 }}>
            <strong style={{ color: "#fca5a5" }}>{t(lang, "rcCourtLabel")}:</strong> {law.court}
          </div>
          <button onClick={() => setShowAllLaw((v) => !v)} data-testid="rc-toggle-detail"
                  style={{ background: "transparent", border: "none", color: "var(--gold)", fontSize: 11, cursor: "pointer", padding: 0, textDecoration: "underline" }}>
            {showAllLaw ? t(lang, "rcHideDetail") : t(lang, "rcShowDetail")}
          </button>
          {showAllLaw && (
            <div style={{ marginTop: 10, fontSize: 12, color: "var(--text-dim)", lineHeight: 1.5 }}>
              <div style={{ marginBottom: 6 }}><strong style={{ color: "#86efac" }}>{t(lang, "rcUsuallyOk")}:</strong></div>
              <ul style={{ paddingLeft: 18, marginBottom: 8 }}>{law.ok.map((x, i) => <li key={i}>{x}</li>)}</ul>
              <div style={{ marginBottom: 6 }}><strong style={{ color: "#fca5a5" }}>{t(lang, "rcAvoid")}:</strong></div>
              <ul style={{ paddingLeft: 18 }}>{law.danger.map((x, i) => <li key={i}>{x}</li>)}</ul>
            </div>
          )}
        </div>

        {/* First-time consent — saved forever after first acceptance */}
        {!globalConsent && (
          <div data-testid="rc-first-time" style={{ fontSize: 12, color: "var(--text-dim)", padding: 10, background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 8, marginBottom: 12, lineHeight: 1.5 }}>
            {t(lang, "rcFirstTime")}
          </div>
        )}

        {/* Action buttons */}
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={onCancel} className="btn-ghost" data-testid="rc-cancel-btn" style={{ flex: 1 }}>
            {t(lang, "cancel")}
          </button>
          <button onClick={acceptAndProceed} disabled={isCourtBlocked} data-testid="rc-proceed-btn"
                  style={{
                    flex: 2, padding: 12, borderRadius: 10, fontWeight: 700, cursor: isCourtBlocked ? "not-allowed" : "pointer",
                    background: isCourtBlocked ? "rgba(247,201,72,0.2)" : "var(--gold)",
                    color: "#1a1300", border: "none", opacity: isCourtBlocked ? 0.5 : 1,
                  }}>
            {isCourtBlocked ? t(lang, "rcMustAcknowledge") : t(lang, "rcUnderstandProceed")}
          </button>
        </div>
      </div>
    </div>
  );
}

// Hook: wrap a recorder so that the first interaction shows the legality gate.
// The host modal uses const { ensureConsent, GateModal } = useRecordingConsent(...).
function useRecordingConsent({ lang, country, surface, recordingTitle }) {
  const [showGate, setShowGate] = useState(false);
  const [proceedFn, setProceedFn] = useState(null);
  const { containsCourtKeyword } = require("./recordingLaw");

  // Wrap a fn so that the gate fires first.
  const ensureConsent = (fn) => async () => {
    // Keyword-based block
    if (recordingTitle && containsCourtKeyword(recordingTitle)) {
      if (!await aaConfirm({
        title: "⚠ Are you in a courtroom?",
        message: "This recording title mentions a court. Recording in court is a criminal offence (Contempt of Court Act 1981 s.9 in the UK). Are you SURE this is not from a courtroom?",
        danger: true,
        confirmLabel: "I am NOT in court — proceed",
        cancelLabel: "Cancel",
      })) {
        return;
      }
    }
    setProceedFn(() => fn);
    setShowGate(true);
  };

  const GateModal = showGate ? (
    <RecordingConsentGate
      lang={lang} country={country} surface={surface}
      onCancel={() => { setShowGate(false); setProceedFn(null); }}
      onProceed={() => { setShowGate(false); if (proceedFn) proceedFn(); setProceedFn(null); }}
    />
  ) : null;

  return { ensureConsent, GateModal };
}



// ---------- Contract Reader ----------
function ContractReaderBody({ lang, country, onSwitchToNegotiate }) {
  const [file, setFile] = useState(null);
  const [extraFiles, setExtraFiles] = useState([]); // 📎 additional pages
  const [preview, setPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState(null); // 'reading' | 'drafting' for the 2-step progress bar
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  const cameraRef = useRef(null);
  const uploadRef = useRef(null);
  // 💾 Saved-contracts library — list endpoint returns rows w/o the base64
  // payload (light). Tap a row → fetch full record → re-render the same UI.
  const [savedList, setSavedList] = useState([]);
  const [savedLoading, setSavedLoading] = useState(false);

  const loadSaved = async () => {
    setSavedLoading(true);
    try {
      const { data } = await api.get("/contract/analyses");
      setSavedList(data?.analyses || []);
    } catch { /* silent — endpoint requires auth */ }
    finally { setSavedLoading(false); }
  };

  useEffect(() => { loadSaved(); }, []);

  const openSaved = async (id) => {
    setBusy(true); setErr("");
    try {
      const { data } = await api.get(`/contract/analyses/${id}`);
      // Re-attach the original file as a preview (data URL from base64)
      if (data.file_b64 && data.content_type) {
        const dataUrl = `data:${data.content_type};base64,${data.file_b64}`;
        setPreview(dataUrl);
        setFile({ name: data.filename || "contract", size: data.file_size || 0, type: data.content_type });
      }
      setR({ ...data.analysis, saved_id: data.id, _savedAt: data.created_at });
    } catch (e) {
      setErr(e?.response?.data?.detail || "Could not open saved analysis.");
    } finally { setBusy(false); }
  };

  const deleteSaved = async (id) => {
    const ok = await aaConfirm({
      title: "Delete saved contract?",
      message: "It'll be removed from your saved contracts list. This can't be undone from the app.",
      confirmLabel: "Delete",
      danger: true,
    });
    if (!ok) return;
    try {
      await api.delete(`/contract/analyses/${id}`);
      setSavedList(list => list.filter(s => s.id !== id));
      aaToast("Contract deleted", "success");
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Could not delete", "error");
    }
  };

  const choose = (e) => {
    const list = Array.from(e.target.files || []); e.target.value = "";
    if (!list.length) return;
    if (preview) URL.revokeObjectURL(preview);
    const [first, ...rest] = list;
    setFile(first); setPreview(URL.createObjectURL(first));
    setExtraFiles(rest);
    setR(null); setErr("");
  };

  const analyze = async () => {
    if (!file) return;
    setBusy(true); setErr(""); setStage("reading");
    try {
      // 📎 Multi-page path: upload extra pages via /lex/upload first
      if (extraFiles.length > 0) {
        const all = [file, ...extraFiles];
        // ⚡ Parallel OCR uploads for ~Nx faster multi-page analysis.
        const uploads = await Promise.all(all.map(f => {
          const fd = new FormData();
          fd.append("file", f);
          return api.post("/lex/upload", fd, { headers: { "Content-Type": "multipart/form-data" } })
                    .then(({ data }) => data?.doc_id).catch(() => null);
        }));
        const ids = uploads.filter(Boolean);
        if (!ids.length) throw new Error("Couldn't read any of those files.");
        setStage("drafting");
        const fd = new FormData();
        fd.append("doc_ids", ids.join(","));
        fd.append("language", lang);
        fd.append("country", country);
        const { data } = await api.post("/contract/analyze", fd);
        setR(data);
      } else {
        setTimeout(() => setStage("drafting"), 600);
        const fd = new FormData();
        fd.append("file", file);
        fd.append("language", lang);
        fd.append("country", country);
        const { data } = await api.post("/contract/analyze", fd);
        setR(data);
      }
      loadSaved();
    } catch (e) { setErr(e?.response?.data?.detail || e?.message || "Analysis failed"); }
    finally { setBusy(false); setStage(null); }
  };

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const VERDICT_STYLE = {
    green: { bg: "rgba(34,197,94,0.1)", border: "#22c55e", text: "#86efac", label: "SAFE TO SIGN" },
    amber: { bg: "rgba(247,201,72,0.1)", border: "var(--gold)", text: "var(--gold)", label: "PROCEED WITH CARE" },
    red: { bg: "rgba(239,68,68,0.1)", border: "#ef4444", text: "#fca5a5", label: "DO NOT SIGN YET" },
  };
  const RISK_DOT = { low: "#22c55e", medium: "#f7c948", high: "#ef4444" };

  return (
    <>
      {!r ? (
        <>
          <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 14 }}>
            {t(lang, "contractReaderIntro")}
          </p>

          {/* Hidden inputs */}
          <input ref={cameraRef} type="file" accept="image/*" capture="environment"
                 onChange={choose} style={{ display: "none" }} data-testid="contract-camera-input" />
          <input ref={uploadRef} type="file" accept="image/*,application/pdf,.doc,.docx,.txt" multiple
                 onChange={choose} style={{ display: "none" }} data-testid="contract-upload-input" />

          {/* Dual choice: Camera + Upload */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 12 }}>
            <button className="btn-gold" data-testid="contract-camera-btn" onClick={() => cameraRef.current?.click()}
                    style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6, padding: "18px 8px" }}>
              <Camera size={22} />
              <span style={{ fontSize: 13 }}>{t(lang, "contractTakePhoto")}</span>
            </button>
            <button className="btn-ghost" data-testid="contract-upload-btn" onClick={() => uploadRef.current?.click()}
                    style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6, padding: "18px 8px", border: "1px solid var(--gold-deep)" }}>
              <Upload size={22} />
              <span style={{ fontSize: 13 }}>{t(lang, "contractUploadFile")}</span>
            </button>
          </div>

          {file && (
            <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, marginBottom: 10, display: "flex", alignItems: "center", gap: 10 }}>
              <FileText size={18} style={{ color: "var(--gold)" }} />
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ color: "var(--text)", fontSize: 13, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{file.name}</div>
                <div style={{ color: "var(--text-dim)", fontSize: 11 }}>{(file.size / 1024).toFixed(1)} KB</div>
              </div>
              <button onClick={() => { if (preview) URL.revokeObjectURL(preview); setFile(null); setPreview(null); setExtraFiles([]); }}
                      style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer" }}>
                <X size={16} />
              </button>
            </div>
          )}

          {/* 📎 Additional pages */}
          {extraFiles.length > 0 && (
            <div data-testid="contract-extra-files" style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 10 }}>
              {extraFiles.map((f, i) => (
                <div key={i} style={{ display: "inline-flex", alignItems: "center", gap: 6,
                                       background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)",
                                       borderRadius: 999, padding: "4px 8px 4px 10px", fontSize: 11, color: "var(--text)",
                                       maxWidth: "100%" }}>
                  <FileText size={11} style={{ color: "var(--gold)", flexShrink: 0 }} />
                  <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 160 }}>
                    Page {i + 2} · {f.name}
                  </span>
                  <button onClick={() => setExtraFiles(prev => prev.filter((_, j) => j !== i))}
                          style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer", padding: 0 }}>
                    <X size={11} />
                  </button>
                </div>
              ))}
            </div>
          )}

          {preview && file?.type?.startsWith("image/") && (
            <div style={{ marginBottom: 10, borderRadius: 12, overflow: "hidden", border: "1px solid var(--line)" }}>
              <img src={preview} alt="Contract" style={{ width: "100%", display: "block", maxHeight: 280, objectFit: "contain", background: "#000" }} />
            </div>
          )}
          {file && !busy && (
            <button className="btn-gold w-full" data-testid="contract-analyze-btn" onClick={analyze} style={{ marginBottom: 8 }}>
              {t(lang, "contractReaderRead")}
            </button>
          )}
          {busy && <AnalysisProgress stage={stage} lang={lang} />}
          {err && <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", color: "#fca5a5", padding: 10, borderRadius: 10, fontSize: 13 }}>{err}</div>}

          {/* 💾 Saved contract analyses — tap to re-open. Hidden until at least one exists. */}
          {savedList.length > 0 && (
            <div data-testid="saved-contracts-section" style={{ marginTop: 22, paddingTop: 16, borderTop: "1px solid var(--line)" }}>
              <div style={{ fontSize: 11.5, color: "var(--text-muted)", letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 8, fontWeight: 700 }}>
                💾 My saved contracts ({savedList.length})
              </div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {savedList.map(s => {
                  const v = s.analysis?.overall_verdict || "amber";
                  const dot = v === "green" ? "#22c55e" : v === "red" ? "#ef4444" : "#f7c948";
                  return (
                    <div key={s.id} data-testid={`saved-contract-${s.id}`}
                         onClick={() => openSaved(s.id)}
                         style={{ background: "var(--bg-card)", border: "1px solid var(--line)",
                                  borderRadius: 10, padding: "10px 12px", cursor: "pointer",
                                  display: "flex", alignItems: "center", gap: 10,
                                  transition: "border-color 0.15s" }}
                         onMouseEnter={(e) => e.currentTarget.style.borderColor = "var(--gold-deep)"}
                         onMouseLeave={(e) => e.currentTarget.style.borderColor = "var(--line)"}>
                      <span style={{ width: 8, height: 8, borderRadius: "50%", background: dot, flexShrink: 0 }} />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ fontSize: 13, color: "var(--text)", fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                          {s.title || s.filename}
                        </div>
                        <div style={{ fontSize: 10.5, color: "var(--text-muted)", marginTop: 2, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                          {(s.analysis?.verdict_one_liner || "").slice(0, 70)}
                          {s.created_at && <> · {new Date(s.created_at).toLocaleDateString()}</>}
                        </div>
                      </div>
                      <button data-testid={`saved-contract-delete-${s.id}`}
                              onClick={(e) => { e.stopPropagation(); deleteSaved(s.id); }}
                              style={{ background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", padding: 4, flexShrink: 0 }}
                              title="Delete">
                        <Trash2 size={14} />
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
          {savedLoading && savedList.length === 0 && (
            <div style={{ fontSize: 11, color: "var(--text-muted)", textAlign: "center", marginTop: 14 }}>Loading saved contracts…</div>
          )}
        </>
      ) : (
        <div data-testid="contract-result">
          {(() => {
            const v = VERDICT_STYLE[r.overall_verdict] || VERDICT_STYLE.amber;
            return (
              <div style={{ background: v.bg, border: `1px solid ${v.border}`, borderRadius: 12, padding: 14, marginBottom: 14 }}>
                <div style={{ color: v.text, fontWeight: 700, fontSize: 13, letterSpacing: "0.1em", marginBottom: 4 }}>{v.label}</div>
                <div style={{ color: "var(--text)", fontSize: 14, lineHeight: 1.5 }}>{r.verdict_one_liner}</div>
              </div>
            );
          })()}
          <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em" }}>{t(lang, "contractReaderType")}</div>
          <div style={{ color: "var(--text)", fontSize: 14, textTransform: "capitalize", marginBottom: 10 }}>{r.contract_type?.replace(/_/g, " ")}</div>
          <p style={{ color: "var(--text-dim)", fontSize: 13, lineHeight: 1.6, marginBottom: 14 }}>{r.plain_english_summary}</p>

          {r.red_flags?.length > 0 && (
            <>
              <div style={{ color: "#ef4444", fontSize: 12, fontWeight: 700, textTransform: "uppercase", marginBottom: 6 }}>{t(lang, "contractRedFlags")}</div>
              {r.red_flags.map((f, i) => (
                <div key={i} style={{ background: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)", borderRadius: 8, padding: 8, marginBottom: 6, fontSize: 13, color: "var(--text)" }}>🔴 {f}</div>
              ))}
            </>
          )}
          {r.amber_flags?.length > 0 && (
            <>
              <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "10px 0 6px" }}>{t(lang, "contractAmberFlags")}</div>
              {r.amber_flags.map((f, i) => (
                <div key={i} style={{ background: "rgba(247,201,72,0.1)", border: "1px solid var(--gold-deep)", borderRadius: 8, padding: 8, marginBottom: 6, fontSize: 13, color: "var(--text)" }}>🟡 {f}</div>
              ))}
            </>
          )}
          {r.clauses?.length > 0 && (
            <details style={{ marginTop: 14 }}>
              <summary style={{ color: "var(--gold)", fontSize: 13, cursor: "pointer", fontWeight: 600 }}>{t(lang, "contractClauseBreakdown")} ({r.clauses.length})</summary>
              <div style={{ marginTop: 10 }}>
                {r.clauses.map((c, i) => (
                  <div key={i} style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, marginBottom: 6 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4 }}>
                      <span style={{ width: 8, height: 8, borderRadius: "50%", background: RISK_DOT[c.risk_level] || "#888" }}></span>
                      <span style={{ color: "var(--gold)", fontSize: 13, fontWeight: 600 }}>{c.title}</span>
                    </div>
                    <div style={{ color: "var(--text-dim)", fontSize: 12, lineHeight: 1.5 }}>{c.plain_english}</div>
                  </div>
                ))}
              </div>
            </details>
          )}
          {r.questions_to_ask?.length > 0 && (
            <>
              <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "14px 0 6px" }}>{t(lang, "contractQuestionsToAsk")}</div>
              <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.6 }}>{r.questions_to_ask.map((q, i) => <li key={i}>{q}</li>)}</ul>
            </>
          )}
          {r.solicitor_review_recommended && (
            <div style={{ background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 10, marginTop: 14, fontSize: 13, color: "var(--text)" }}>
              ⚖️ {t(lang, "contractSolicitorRecommended")}
            </div>
          )}
          {/* Negotiate upsell — appears when there are clauses worth pushing back on */}
          {((r.red_flags?.length > 0) || (r.amber_flags?.length > 0)) && onSwitchToNegotiate && (
            <button data-testid="read-to-negotiate-upsell" onClick={onSwitchToNegotiate}
                    style={{
                      width: "100%", marginTop: 14, padding: 14, borderRadius: 12,
                      background: "linear-gradient(135deg, rgba(247,201,72,0.18), rgba(247,201,72,0.06))",
                      border: "1px solid var(--gold)", color: "var(--text)",
                      cursor: "pointer", textAlign: "left", display: "flex", alignItems: "center", gap: 12,
                    }}>
              <div style={{ width: 38, height: 38, borderRadius: "50%", background: "rgba(247,201,72,0.2)", display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                <Scale size={20} style={{ color: "var(--gold)" }} />
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700, marginBottom: 2, display: "flex", alignItems: "center", gap: 6 }}>
                  {t(lang, "readUpsellTitle")}
                  <span style={{ fontSize: 9, fontWeight: 700, padding: "2px 6px", borderRadius: 5, background: "linear-gradient(135deg,#7f1d1d,#dc2626)", color: "#fff", letterSpacing: "0.05em" }}>
                    PRO
                  </span>
                </div>
                <div style={{ color: "var(--text-dim)", fontSize: 12, lineHeight: 1.4 }}>
                  {t(lang, "readUpsellSub")}
                </div>
              </div>
            </button>
          )}
          <button className="btn-ghost w-full" onClick={() => { setR(null); setFile(null); if (preview) URL.revokeObjectURL(preview); setPreview(null); }} style={{ marginTop: 14 }}>
            {t(lang, "contractAnother")}
          </button>
        </div>
      )}
    </>
  );
}

// ---------- Contract Drafter ----------
function ContractDrafterBody({ lang, country }) {
  const [step, setStep] = useState(1);   // 1: type, 2: party A, 3: party B, 4: terms, 5: result
  const [contractType, setContractType] = useState("employment");
  const [partyA, setPartyA] = useState({ name: "", address: "", registration_no: "", sector: "" });
  const [partyB, setPartyB] = useState({ name: "", address: "", role: "", email: "" });
  const [terms, setTerms] = useState({});
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState(null);

  const TYPES = [
    { v: "employment", label: t(lang, "ctEmployment") },
    { v: "contractor", label: t(lang, "ctContractor") },
    { v: "nda", label: t(lang, "ctNda") },
    { v: "lease", label: t(lang, "ctLease") },
    { v: "service", label: t(lang, "ctService") },
    { v: "consultancy", label: t(lang, "ctConsultancy") },
    { v: "sale", label: t(lang, "ctSale") },
    { v: "partnership", label: t(lang, "ctPartnership") },
  ];

  const generate = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/contract/draft", {
        contract_type: contractType, party_a: partyA, party_b: partyB,
        terms, additional_notes: notes, language: lang, country,
      });
      setR(data); setStep(5);
    } catch (e) { aaToast(e?.response?.data?.detail || "Generation failed", "error"); }
    finally { setBusy(false); }
  };

  const StepHeader = () => (
    <div style={{ display: "flex", gap: 6, marginBottom: 14 }}>
      {[1, 2, 3, 4].map(n => (
        <div key={n} style={{ flex: 1, height: 4, borderRadius: 2, background: step >= n ? "var(--gold)" : "var(--line)" }}></div>
      ))}
    </div>
  );

  return (
    <>
      {step <= 4 && <StepHeader />}

        {step === 1 && (
          <>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 12 }}>{t(lang, "contractDrafterStep1")}</p>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, marginBottom: 14 }}>
              {TYPES.map(ty => (
                <button key={ty.v} data-testid={`ct-type-${ty.v}`}
                        onClick={() => setContractType(ty.v)}
                        style={{ padding: 12, borderRadius: 10, fontSize: 13,
                                 background: contractType === ty.v ? "rgba(247,201,72,0.15)" : "var(--bg-card)",
                                 border: contractType === ty.v ? "1px solid var(--gold)" : "1px solid var(--line)",
                                 color: contractType === ty.v ? "var(--gold)" : "var(--text)", cursor: "pointer" }}>
                  {ty.label}
                </button>
              ))}
            </div>
            <button className="btn-gold w-full" onClick={() => setStep(2)} data-testid="ct-next-1">{t(lang, "next")}</button>
          </>
        )}

        {step === 2 && (
          <>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 10 }}>{t(lang, "contractDrafterStep2")}</p>
            <input className="input" placeholder={t(lang, "ctBusinessName")} value={partyA.name} onChange={(e) => setPartyA({ ...partyA, name: e.target.value })} data-testid="ct-pa-name" style={{ marginBottom: 8 }} />
            <input className="input" placeholder={t(lang, "ctAddress")} value={partyA.address} onChange={(e) => setPartyA({ ...partyA, address: e.target.value })} data-testid="ct-pa-addr" style={{ marginBottom: 8 }} />
            <input className="input" placeholder={t(lang, "ctRegistration")} value={partyA.registration_no} onChange={(e) => setPartyA({ ...partyA, registration_no: e.target.value })} data-testid="ct-pa-reg" style={{ marginBottom: 8 }} />
            <input className="input" placeholder={t(lang, "ctSector")} value={partyA.sector} onChange={(e) => setPartyA({ ...partyA, sector: e.target.value })} data-testid="ct-pa-sector" style={{ marginBottom: 8 }} />
            <div style={{ display: "flex", gap: 8 }}>
              <button className="btn-ghost" style={{ flex: 1 }} onClick={() => setStep(1)}>{t(lang, "back")}</button>
              <button className="btn-gold" style={{ flex: 2 }} onClick={() => setStep(3)} disabled={!partyA.name} data-testid="ct-next-2">{t(lang, "next")}</button>
            </div>
          </>
        )}

        {step === 3 && (
          <>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 10 }}>{t(lang, "contractDrafterStep3")}</p>
            <input className="input" placeholder={t(lang, "ctFullName")} value={partyB.name} onChange={(e) => setPartyB({ ...partyB, name: e.target.value })} data-testid="ct-pb-name" style={{ marginBottom: 8 }} />
            <input className="input" placeholder={t(lang, "ctAddress")} value={partyB.address} onChange={(e) => setPartyB({ ...partyB, address: e.target.value })} data-testid="ct-pb-addr" style={{ marginBottom: 8 }} />
            {contractType === "employment" || contractType === "contractor" || contractType === "consultancy" ? (
              <input className="input" placeholder={t(lang, "ctRole")} value={partyB.role} onChange={(e) => setPartyB({ ...partyB, role: e.target.value })} data-testid="ct-pb-role" style={{ marginBottom: 8 }} />
            ) : null}
            <input className="input" placeholder="Email" value={partyB.email} onChange={(e) => setPartyB({ ...partyB, email: e.target.value })} data-testid="ct-pb-email" style={{ marginBottom: 8 }} />
            <div style={{ display: "flex", gap: 8 }}>
              <button className="btn-ghost" style={{ flex: 1 }} onClick={() => setStep(2)}>{t(lang, "back")}</button>
              <button className="btn-gold" style={{ flex: 2 }} onClick={() => setStep(4)} disabled={!partyB.name} data-testid="ct-next-3">{t(lang, "next")}</button>
            </div>
          </>
        )}

        {step === 4 && (
          <>
            <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 10 }}>{t(lang, "contractDrafterStep4")}</p>
            {/* type-specific term fields */}
            {(contractType === "employment" || contractType === "contractor" || contractType === "consultancy") && (
              <>
                <input className="input" type="number" placeholder={contractType === "employment" ? t(lang, "ctSalary") : t(lang, "ctDayRate")} value={terms.salary_gbp || ""} onChange={(e) => setTerms({ ...terms, salary_gbp: e.target.value })} data-testid="ct-salary" style={{ marginBottom: 8 }} />
                <input className="input" type="date" placeholder={t(lang, "ctStartDate")} value={terms.start_date || ""} onChange={(e) => setTerms({ ...terms, start_date: e.target.value })} data-testid="ct-start-date" style={{ marginBottom: 8 }} />
                <input className="input" type="number" placeholder={t(lang, "ctHoursPerWeek")} value={terms.hours_per_week || ""} onChange={(e) => setTerms({ ...terms, hours_per_week: e.target.value })} style={{ marginBottom: 8 }} />
                <input className="input" type="number" placeholder={t(lang, "ctNoticeWeeks")} value={terms.notice_period_weeks || ""} onChange={(e) => setTerms({ ...terms, notice_period_weeks: e.target.value })} style={{ marginBottom: 8 }} />
              </>
            )}
            {contractType === "lease" && (
              <>
                <input className="input" type="number" placeholder={t(lang, "ctRentMonthly")} value={terms.rent_gbp || ""} onChange={(e) => setTerms({ ...terms, rent_gbp: e.target.value })} style={{ marginBottom: 8 }} />
                <input className="input" type="date" placeholder={t(lang, "ctStartDate")} value={terms.start_date || ""} onChange={(e) => setTerms({ ...terms, start_date: e.target.value })} style={{ marginBottom: 8 }} />
                <input className="input" type="number" placeholder={t(lang, "ctTermMonths")} value={terms.term_months || ""} onChange={(e) => setTerms({ ...terms, term_months: e.target.value })} style={{ marginBottom: 8 }} />
                <input className="input" placeholder={t(lang, "ctPropertyAddr")} value={terms.property_address || ""} onChange={(e) => setTerms({ ...terms, property_address: e.target.value })} style={{ marginBottom: 8 }} />
              </>
            )}
            {contractType === "nda" && (
              <>
                <input className="input" type="number" placeholder={t(lang, "ctDurationMonths")} value={terms.duration_months || ""} onChange={(e) => setTerms({ ...terms, duration_months: e.target.value })} style={{ marginBottom: 8 }} />
                <input className="input" placeholder={t(lang, "ctPurpose")} value={terms.purpose || ""} onChange={(e) => setTerms({ ...terms, purpose: e.target.value })} style={{ marginBottom: 8 }} />
              </>
            )}
            {(contractType === "service" || contractType === "sale" || contractType === "partnership") && (
              <>
                <textarea className="input" rows={3} placeholder={t(lang, "ctKeyTerms")} value={terms.summary || ""} onChange={(e) => setTerms({ ...terms, summary: e.target.value })} style={{ marginBottom: 8 }} />
                <input className="input" type="number" placeholder={t(lang, "ctValueGbp")} value={terms.value_gbp || ""} onChange={(e) => setTerms({ ...terms, value_gbp: e.target.value })} style={{ marginBottom: 8 }} />
              </>
            )}
            <textarea className="input" rows={2} placeholder={t(lang, "ctAnythingElse")} value={notes} onChange={(e) => setNotes(e.target.value)} data-testid="ct-notes" style={{ marginBottom: 8 }} />
            <div style={{ display: "flex", gap: 8 }}>
              <button className="btn-ghost" style={{ flex: 1 }} onClick={() => setStep(3)}>{t(lang, "back")}</button>
              <button className="btn-gold" style={{ flex: 2 }} onClick={generate} disabled={busy} data-testid="ct-generate-btn">
                {busy ? <span className="spinner" /> : t(lang, "contractDrafterGenerate")}
              </button>
            </div>
            {busy && <div style={{ textAlign: "center", color: "var(--text-dim)", fontSize: 12, marginTop: 10 }}>{t(lang, "contractDrafterBusy")}</div>}
          </>
        )}

        {step === 5 && r && (
          <div data-testid="contract-result">
            <div style={{ background: r.risk_level === "low" ? "rgba(34,197,94,0.1)" : r.risk_level === "high" ? "rgba(239,68,68,0.1)" : "rgba(247,201,72,0.1)",
                          border: `1px solid ${r.risk_level === "low" ? "#22c55e" : r.risk_level === "high" ? "#ef4444" : "var(--gold)"}`,
                          borderRadius: 12, padding: 12, marginBottom: 14, fontSize: 13, color: "var(--text)" }}>
              <strong>{r.contract_title}</strong>
              <div style={{ color: "var(--text-dim)", fontSize: 12, marginTop: 4 }}>
                {t(lang, "ctRiskLevel")}: <span style={{ textTransform: "uppercase" }}>{r.risk_level}</span>
                {r.statutory_clauses_included?.length > 0 && <span> · {r.statutory_clauses_included.length} {t(lang, "ctStatutoryClauses")}</span>}
              </div>
            </div>
            {r.solicitor_review_recommended && (
              <div style={{ background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 10, marginBottom: 10, fontSize: 13, color: "var(--text)" }}>
                ⚖️ {t(lang, "contractSolicitorRecommended")}
              </div>
            )}
            <textarea className="input" rows={14} value={r.full_contract_text}
                      onChange={(e) => setR({ ...r, full_contract_text: e.target.value })}
                      style={{ fontSize: 12, lineHeight: 1.5, fontFamily: "monospace" }} data-testid="contract-text-area" />
            {r.next_steps_for_user?.length > 0 && (
              <>
                <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "10px 0 4px" }}>{t(lang, "ctNextSteps")}</div>
                <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.6 }}>{r.next_steps_for_user.map((s, i) => <li key={i}>{s}</li>)}</ul>
              </>
            )}
            <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
              <button className="btn-ghost" onClick={() => { setStep(1); setR(null); setTerms({}); }} style={{ flex: 1 }}>{t(lang, "contractAnother")}</button>
            </div>
            <ShareActionsRow text={r.full_contract_text || ""} title={r.contract_title || "Contract draft"} api={api} toast={aaToast} testIdPrefix="contract" />
          </div>
        )}
    </>
  );
}

// ---------- Contracts Hub (Read + Draft + Negotiate in tabbed modal) ----------
function ContractsHubModal({ lang, country, hasTier, onUpsell, onClose }) {
  const [tab, setTab] = useState("read"); // "read" | "draft" | "negotiate"
  const canDraft = hasTier("pro");
  const canNegotiate = hasTier("pro");

  const switchTab = (next) => {
    if ((next === "draft" && !canDraft) || (next === "negotiate" && !canNegotiate)) {
      onUpsell();
      return;
    }
    setTab(next);
  };

  const TabBtn = ({ id, icon: Icon, label, locked }) => (
    <button data-testid={`contracts-tab-${id}`} onClick={() => switchTab(id)}
            style={{
              flex: 1, padding: "10px 6px", borderRadius: 9, cursor: "pointer", fontSize: 12, fontWeight: 600,
              background: tab === id ? "var(--gold)" : "transparent",
              color: tab === id ? "#1a1300" : "var(--text-dim)",
              border: "none", display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 5,
              position: "relative",
              whiteSpace: "nowrap",
            }}>
      <Icon size={13} /> {label}
      {locked && (
        <span style={{ fontSize: 8, fontWeight: 700, padding: "2px 4px", borderRadius: 4, background: "linear-gradient(135deg,#7f1d1d,#dc2626)", color: "#fff", marginLeft: 2, letterSpacing: "0.05em" }}>
          PRO
        </span>
      )}
    </button>
  );

  return (
    <div className="modal-bg" data-testid="contracts-hub-modal">
      <div className="modal-card" style={{ padding: 20, overflowY: "auto" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "contractTools")}</h2>
          <button onClick={onClose} data-testid="contracts-hub-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>

        {/* Tabs */}
        <div style={{ display: "flex", gap: 4, padding: 4, background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 12, marginBottom: 16 }}>
          <TabBtn id="read" icon={FileText} label={t(lang, "contractTabRead")} locked={false} />
          <TabBtn id="draft" icon={Gavel} label={t(lang, "contractTabDraft")} locked={!canDraft} />
          <TabBtn id="negotiate" icon={Scale} label={t(lang, "contractTabNegotiate")} locked={!canNegotiate} />
        </div>

        {tab === "read" && <ContractReaderBody lang={lang} country={country} onSwitchToNegotiate={() => switchTab("negotiate")} />}
        {tab === "draft" && canDraft && <ContractDrafterBody lang={lang} country={country} />}
        {tab === "negotiate" && canNegotiate && <ContractNegotiateBody lang={lang} country={country} />}
      </div>
    </div>
  );
}

// ---------- Contract Negotiate (Pro) ----------
function ContractNegotiateBody({ lang, country }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [priorities, setPriorities] = useState("");
  const [userRole, setUserRole] = useState("recipient");
  const [recipientEmail, setRecipientEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  const cameraRef = useRef(null);
  const uploadRef = useRef(null);

  const choose = (e) => {
    const f = e.target.files?.[0]; e.target.value = "";
    if (!f) return;
    if (preview) URL.revokeObjectURL(preview);
    setFile(f); setPreview(URL.createObjectURL(f)); setR(null); setErr("");
  };

  const analyze = async () => {
    if (!file) return;
    setBusy(true); setErr("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("priorities", priorities);
      fd.append("user_role", userRole);
      fd.append("language", lang);
      fd.append("country", country);
      const { data } = await api.post("/contract/negotiate", fd);
      setR(data);
    } catch (e) { setErr(e?.response?.data?.detail || "Negotiation analysis failed"); }
    finally { setBusy(false); }
  };

  const copyEmail = () => {
    if (!r?.ready_to_send_email) return;
    navigator.clipboard.writeText(r.ready_to_send_email);
    aaToast(t(lang, "copiedToClipboard"), "success");
  };

  // Parse "Subject: ..." from the first line and return { subject, body }
  const parseEmailParts = (raw) => {
    if (!raw) return { subject: "", body: "" };
    const lines = raw.split(/\r?\n/);
    let subject = "";
    let bodyStart = 0;
    const first = (lines[0] || "").trim();
    const m = first.match(/^subject:\s*(.+)$/i);
    if (m) {
      subject = m[1].trim();
      bodyStart = 1;
      // Skip a blank line directly after subject if present
      if ((lines[1] || "").trim() === "") bodyStart = 2;
    }
    return { subject, body: lines.slice(bodyStart).join("\n") };
  };

  const sendEmail = () => {
    if (!r?.ready_to_send_email) return;
    const { subject, body } = parseEmailParts(r.ready_to_send_email);
    const to = (recipientEmail || "").trim();
    const qs = new URLSearchParams();
    if (subject) qs.set("subject", subject);
    if (body) qs.set("body", body);
    const url = `mailto:${encodeURIComponent(to)}?${qs.toString()}`;
    // mailto: links may be blocked in some webviews — open in a way that works on iOS Safari + native wrappers
    window.location.href = url;
  };

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const PRIORITY_STYLE = {
    "must-fix": { bg: "rgba(239,68,68,0.12)", border: "#ef4444", text: "#fca5a5", label: t(lang, "negMustFix") },
    "should-fix": { bg: "rgba(247,201,72,0.12)", border: "var(--gold)", text: "var(--gold)", label: t(lang, "negShouldFix") },
    "nice-to-have": { bg: "rgba(255,255,255,0.05)", border: "var(--line)", text: "var(--text-dim)", label: t(lang, "negNiceToHave") },
  };
  const DIFFICULTY = {
    easy: { color: "#86efac", label: t(lang, "negDifficultyEasy") },
    moderate: { color: "var(--gold)", label: t(lang, "negDifficultyModerate") },
    hard: { color: "#fca5a5", label: t(lang, "negDifficultyHard") },
  };

  return (
    <>
      {!r ? (
        <>
          <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 14 }}>
            {t(lang, "negIntro")}
          </p>

          {/* Hidden inputs */}
          <input ref={cameraRef} type="file" accept="image/*" capture="environment"
                 onChange={choose} style={{ display: "none" }} data-testid="neg-camera-input" />
          <input ref={uploadRef} type="file" accept="image/*,application/pdf,.doc,.docx,.txt"
                 onChange={choose} style={{ display: "none" }} data-testid="neg-upload-input" />

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 12 }}>
            <button className="btn-gold" data-testid="neg-camera-btn" onClick={() => cameraRef.current?.click()}
                    style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6, padding: "18px 8px" }}>
              <Camera size={22} />
              <span style={{ fontSize: 13 }}>{t(lang, "contractTakePhoto")}</span>
            </button>
            <button className="btn-ghost" data-testid="neg-upload-btn" onClick={() => uploadRef.current?.click()}
                    style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6, padding: "18px 8px", border: "1px solid var(--gold-deep)" }}>
              <Upload size={22} />
              <span style={{ fontSize: 13 }}>{t(lang, "contractUploadFile")}</span>
            </button>
          </div>

          {file && (
            <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, marginBottom: 10, display: "flex", alignItems: "center", gap: 10 }}>
              <FileText size={18} style={{ color: "var(--gold)" }} />
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ color: "var(--text)", fontSize: 13, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{file.name}</div>
                <div style={{ color: "var(--text-dim)", fontSize: 11 }}>{(file.size / 1024).toFixed(1)} KB</div>
              </div>
              <button onClick={() => { if (preview) URL.revokeObjectURL(preview); setFile(null); setPreview(null); }}
                      style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer" }}>
                <X size={16} />
              </button>
            </div>
          )}

          {/* Role selector */}
          <div style={{ marginBottom: 12 }}>
            <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>
              {t(lang, "negYourRole")}
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              <button data-testid="neg-role-recipient" onClick={() => setUserRole("recipient")}
                      style={{ padding: 10, borderRadius: 10, fontSize: 12,
                               background: userRole === "recipient" ? "rgba(247,201,72,0.15)" : "var(--bg-card)",
                               border: userRole === "recipient" ? "1px solid var(--gold)" : "1px solid var(--line)",
                               color: userRole === "recipient" ? "var(--gold)" : "var(--text)", cursor: "pointer" }}>
                {t(lang, "negRoleRecipient")}
              </button>
              <button data-testid="neg-role-offerer" onClick={() => setUserRole("offerer")}
                      style={{ padding: 10, borderRadius: 10, fontSize: 12,
                               background: userRole === "offerer" ? "rgba(247,201,72,0.15)" : "var(--bg-card)",
                               border: userRole === "offerer" ? "1px solid var(--gold)" : "1px solid var(--line)",
                               color: userRole === "offerer" ? "var(--gold)" : "var(--text)", cursor: "pointer" }}>
                {t(lang, "negRoleOfferer")}
              </button>
            </div>
          </div>

          {/* Priorities */}
          <div style={{ marginBottom: 12 }}>
            <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>
              {t(lang, "negPriorities")}
            </div>
            <textarea className="input" rows={3} value={priorities} onChange={(e) => setPriorities(e.target.value)}
                      placeholder={t(lang, "negPrioritiesPlaceholder")} data-testid="neg-priorities-input" />
          </div>

          {file && !busy && (
            <button className="btn-gold w-full" data-testid="neg-analyze-btn" onClick={analyze} style={{ marginBottom: 8 }}>
              <Scale size={16} style={{ display: "inline", marginRight: 6 }} />
              {t(lang, "negAnalyzeBtn")}
            </button>
          )}
          {busy && <div style={{ textAlign: "center", padding: 16 }}><span className="spinner" /><div style={{ color: "var(--text-dim)", marginTop: 8, fontSize: 13 }}>{t(lang, "negBusy")}</div></div>}
          {err && <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", color: "#fca5a5", padding: 10, borderRadius: 10, fontSize: 13 }}>{err}</div>}
        </>
      ) : (
        <div data-testid="neg-result">
          {/* Leverage banner */}
          <div style={{ background: "rgba(247,201,72,0.1)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 12, marginBottom: 14 }}>
            <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, letterSpacing: "0.1em", marginBottom: 4, textTransform: "uppercase" }}>
              {t(lang, "negLeverage")}
            </div>
            <div style={{ color: "var(--text)", fontSize: 14, lineHeight: 1.5 }}>{r.leverage_assessment}</div>
            {r.estimated_negotiation_difficulty && DIFFICULTY[r.estimated_negotiation_difficulty] && (
              <div style={{ marginTop: 6, fontSize: 11, color: DIFFICULTY[r.estimated_negotiation_difficulty].color }}>
                {t(lang, "negDifficulty")}: <strong>{DIFFICULTY[r.estimated_negotiation_difficulty].label}</strong>
              </div>
            )}
          </div>

          {/* Worst clauses */}
          {r.worst_clauses?.length > 0 && (
            <>
              <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 8 }}>
                {t(lang, "negWorstClauses")} ({r.worst_clauses.length})
              </div>
              {r.worst_clauses.map((c, i) => {
                const ps = PRIORITY_STYLE[c.priority] || PRIORITY_STYLE["should-fix"];
                return (
                  <div key={i} data-testid={`neg-clause-${i}`}
                       style={{ background: ps.bg, border: `1px solid ${ps.border}`, borderRadius: 10, padding: 12, marginBottom: 10 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                      <div style={{ color: "var(--gold)", fontSize: 13, fontWeight: 700 }}>{c.clause_title}</div>
                      <span style={{ fontSize: 9, fontWeight: 700, padding: "2px 6px", borderRadius: 4, background: ps.border, color: "#000", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                        {ps.label}
                      </span>
                    </div>
                    {c.current_text_quote && (
                      <div style={{ fontSize: 12, color: "var(--text-dim)", fontStyle: "italic", borderLeft: "2px solid var(--line)", paddingLeft: 8, marginBottom: 8 }}>
                        "{c.current_text_quote}"
                      </div>
                    )}
                    <div style={{ fontSize: 13, color: "var(--text)", marginBottom: 8, lineHeight: 1.5 }}>
                      <strong style={{ color: "#fca5a5" }}>{t(lang, "negWhyBad")}:</strong> {c.why_its_bad_for_user}
                    </div>
                    {c.suggested_redline && (
                      <div style={{ background: "rgba(34,197,94,0.08)", border: "1px solid rgba(34,197,94,0.3)", borderRadius: 8, padding: 8, marginBottom: 6 }}>
                        <div style={{ fontSize: 11, color: "#86efac", fontWeight: 700, marginBottom: 4, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                          {t(lang, "negSuggestedRedline")}
                        </div>
                        <div style={{ fontSize: 12, color: "var(--text)", lineHeight: 1.5, fontFamily: "monospace" }}>{c.suggested_redline}</div>
                      </div>
                    )}
                    {c.fallback_position && (
                      <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 6 }}>
                        <strong style={{ color: "var(--gold)" }}>{t(lang, "negFallback")}:</strong> {c.fallback_position}
                      </div>
                    )}
                  </div>
                );
              })}
            </>
          )}

          {/* Missing protections */}
          {r.missing_protections?.length > 0 && (
            <>
              <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", margin: "14px 0 6px" }}>
                {t(lang, "negMissingProtections")}
              </div>
              <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.7 }}>
                {r.missing_protections.map((p, i) => <li key={i}>{p}</li>)}
              </ul>
            </>
          )}

          {/* Bottom line */}
          {r.do_not_compromise_on?.length > 0 && (
            <div style={{ background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.3)", borderRadius: 10, padding: 12, marginTop: 14 }}>
              <div style={{ color: "#fca5a5", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>
                ⚠ {t(lang, "negDoNotCompromise")}
              </div>
              <ul style={{ color: "var(--text)", fontSize: 13, paddingLeft: 18, lineHeight: 1.7, margin: 0 }}>
                {r.do_not_compromise_on.map((p, i) => <li key={i}>{p}</li>)}
              </ul>
            </div>
          )}

          {/* Walk away signals */}
          {r.walk_away_signals?.length > 0 && (
            <div style={{ marginTop: 14 }}>
              <div style={{ color: "#ef4444", fontSize: 12, fontWeight: 700, textTransform: "uppercase", marginBottom: 6 }}>
                🚪 {t(lang, "negWalkAway")}
              </div>
              <ul style={{ color: "var(--text-dim)", fontSize: 13, paddingLeft: 18, lineHeight: 1.7 }}>
                {r.walk_away_signals.map((p, i) => <li key={i}>{p}</li>)}
              </ul>
            </div>
          )}

          {/* Strategy */}
          {r.negotiation_strategy && (
            <div style={{ marginTop: 14, padding: 12, background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10 }}>
              <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6 }}>
                {t(lang, "negStrategy")}
              </div>
              <div style={{ color: "var(--text)", fontSize: 13, lineHeight: 1.6 }}>{r.negotiation_strategy}</div>
            </div>
          )}

          {/* Ready-to-send email */}
          {r.ready_to_send_email && (
            <div style={{ marginTop: 14 }}>
              <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: 6, display: "flex", alignItems: "center", gap: 6 }}>
                <Send size={13} /> {t(lang, "negReadyEmail")}
              </div>
              <textarea className="input" rows={10} value={r.ready_to_send_email}
                        onChange={(e) => setR({ ...r, ready_to_send_email: e.target.value })}
                        style={{ fontSize: 12, lineHeight: 1.6, fontFamily: "monospace" }} data-testid="neg-email-textarea" />

              {/* Recipient + Send */}
              <div style={{ marginTop: 10, padding: 12, background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10 }}>
                <label style={{ color: "var(--text-dim)", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em", display: "block", marginBottom: 6 }}>
                  {t(lang, "negRecipientEmail")}
                </label>
                <input type="email" className="input" value={recipientEmail}
                       onChange={(e) => setRecipientEmail(e.target.value)}
                       placeholder={t(lang, "negRecipientPlaceholder")}
                       data-testid="neg-recipient-input"
                       style={{ marginBottom: 8 }} />
                <button className="btn-gold w-full" onClick={sendEmail} data-testid="neg-send-email-btn"
                        style={{ display: "inline-flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
                  <Send size={16} />
                  {t(lang, "negSendEmail")}
                </button>
                <div style={{ color: "var(--text-dim)", fontSize: 11, marginTop: 6, textAlign: "center" }}>
                  {t(lang, "negSendEmailHint")}
                </div>
              </div>

              <button className="btn-ghost w-full" onClick={copyEmail} style={{ marginTop: 8 }} data-testid="neg-copy-email-btn">
                {t(lang, "negCopyEmail")}
              </button>
            </div>
          )}

          <button className="btn-ghost w-full" onClick={() => { setR(null); setFile(null); if (preview) URL.revokeObjectURL(preview); setPreview(null); setPriorities(""); }} style={{ marginTop: 14 }}>
            {t(lang, "negAnother")}
          </button>
        </div>
      )}
    </>
  );
}

// ---------- Letter Reader (Document Auto-Responder) ----------
// Small 2-step indicator shown during analysis. Makes the ~2-3s wait feel
// instant by telling the user *what* is happening rather than a blank spinner.
function AnalysisProgress({ stage, lang }) {
  // stage: 'reading' | 'drafting' | null
  const steps = [
    { id: "reading", label: t(lang, "stepReadingDoc") || "Reading your document…" },
    { id: "drafting", label: t(lang, "stepDraftingReply") || "Drafting your response…" },
  ];
  return (
    <div data-testid="analysis-progress" style={{
      background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 12,
      padding: 14, marginBottom: 12,
    }}>
      {steps.map((s, idx) => {
        const isActive = stage === s.id;
        const isDone = (stage === "drafting" && s.id === "reading");
        return (
          <div key={s.id} style={{
            display: "flex", alignItems: "center", gap: 10,
            padding: "6px 0", opacity: isActive || isDone ? 1 : 0.45,
          }}>
            <div style={{
              width: 22, height: 22, borderRadius: "50%",
              border: `2px solid ${isDone ? "var(--gold)" : isActive ? "var(--gold)" : "var(--line)"}`,
              background: isDone ? "var(--gold)" : "transparent",
              display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
              color: "#000", fontSize: 12, fontWeight: 800,
            }}>
              {isDone ? "✓" : isActive ? (
                <div style={{
                  width: 10, height: 10, borderRadius: "50%",
                  border: "2px solid var(--gold)", borderTopColor: "transparent",
                  animation: "aa-spin 0.8s linear infinite",
                }} />
              ) : (idx + 1)}
            </div>
            <div style={{ flex: 1, fontSize: 13, color: isActive ? "var(--text)" : isDone ? "var(--text-dim)" : "var(--text-muted)", fontWeight: isActive ? 600 : 500 }}>
              {s.label}
            </div>
          </div>
        );
      })}
      <style>{`@keyframes aa-spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}

function LetterReaderModal({ lang, country, onClose, initialDoc = null }) {
  const [file, setFile] = useState(null);
  const [extraFiles, setExtraFiles] = useState([]); // 📎 additional pages when user picks multiple files
  const [preview, setPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState(null); // 'reading' | 'drafting' | null — drives the 2-step progress bar
  const [result, setResult] = useState(null);
  const [err, setErr] = useState("");
  const [showLadder, setShowLadder] = useState(false);
  const [docIdLoaded, setDocIdLoaded] = useState(null); // 📎 doc_id when re-using a Lex upload
  // "What happens if I do nothing?" simulator state
  const [nothingSim, setNothingSim] = useState(null);
  const [nothingBusy, setNothingBusy] = useState(false);
  const [nothingErr, setNothingErr] = useState("");
  const inputRef = useRef(null);
  const uploadRef = useRef(null);

  const choose = (e) => {
    const list = Array.from(e.target.files || []); e.target.value = "";
    if (!list.length) return;
    if (preview) URL.revokeObjectURL(preview);
    const [first, ...rest] = list;
    setFile(first); setPreview(URL.createObjectURL(first));
    setExtraFiles(rest);
    setResult(null); setErr("");
  };

  const analyze = async () => {
    if (!file && !docIdLoaded) return;
    setBusy(true); setErr(""); setStage("reading");
    try {
      // 📎 Multi-page path: upload every file via /lex/upload first, then call
      // /document/analyze with the resulting comma-separated doc_ids so the
      // server can stitch the text together and analyse as one document.
      if (file && extraFiles.length > 0) {
        const allFiles = [file, ...extraFiles];
        // ⚡ Parallel uploads — OCR each page concurrently for ~Nx speed-up.
        const uploads = await Promise.all(allFiles.map(f => {
          const fd = new FormData();
          fd.append("file", f);
          return api.post("/lex/upload", fd, { headers: { "Content-Type": "multipart/form-data" } })
                    .then(({ data }) => data?.doc_id).catch(() => null);
        }));
        const ids = uploads.filter(Boolean);
        if (!ids.length) throw new Error("Couldn't read any of those files.");
        setStage("drafting");
        const fd = new FormData();
        fd.append("doc_ids", ids.join(","));
        fd.append("language", lang);
        fd.append("country", country);
        const { data } = await api.post("/document/analyze", fd);
        setResult(data);
      } else {
        // Single-file or doc_id path — server handles both OCR + analysis in one
        // call, so we flip to "drafting" immediately after the request lands.
        setTimeout(() => setStage("drafting"), 600);
        const fd = new FormData();
        if (file) fd.append("file", file);
        if (docIdLoaded) fd.append("doc_id", docIdLoaded);
        fd.append("language", lang);
        fd.append("country", country);
        const { data } = await api.post("/document/analyze", fd);
        setResult(data);
      }
    } catch (e) {
      setErr(e?.response?.data?.detail || e?.message || "Analysis failed");
    } finally { setBusy(false); setStage(null); }
  };

  // 🪄 Auto-analyse when the chat smart-routed an already-uploaded doc here.
  useEffect(() => {
    if (initialDoc?.doc_id && !docIdLoaded && !result) {
      setDocIdLoaded(initialDoc.doc_id);
    }
  }, [initialDoc, docIdLoaded, result]);

  useEffect(() => {
    if (docIdLoaded && !file && !result && !busy) {
      analyze();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [docIdLoaded]);

  const copyResponse = () => {
    if (!result?.suggested_response) return;
    navigator.clipboard.writeText(result.suggested_response);
    aaToast("Response copied to clipboard", "success");
  };

  // 🪞 "What happens if I do nothing?" — sober loss-aversion simulator
  const runDoNothing = async () => {
    if (nothingBusy) return;
    setNothingBusy(true); setNothingErr("");
    try {
      const payload = docIdLoaded
        ? { doc_id: docIdLoaded, language: lang, country }
        : { text: (result?.summary || "") + "\n\n" + (result?.suggested_response || ""), language: lang, country };
      const { data } = await api.post("/lex/do-nothing-sim", payload);
      setNothingSim(data.simulation || null);
    } catch (e) {
      setNothingErr(e?.response?.data?.detail || "Couldn't run the simulation");
    } finally { setNothingBusy(false); }
  };

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const SEV_COLOR = { low: "#22c55e", medium: "#f7c948", high: "#fb923c", urgent: "#ef4444" };

  return (
    <div className="modal-bg" data-testid="letter-reader-modal">
      <div className="modal-card" style={{ padding: 20, overflowY: "auto" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>{t(lang, "letterReaderTitle")}</h2>
          <button onClick={onClose} data-testid="letter-reader-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={24} /></button>
        </div>
        <p style={{ color: "var(--text-dim)", fontSize: 13, marginBottom: 14 }}>
          Snap or upload any letter — parking tickets, eviction, debt, employment, council tax. Lex categorises it, extracts deadlines, and drafts your response.
        </p>

        {!result && (
          <>
            {/* 🪄 Show a "loaded from chat" pill when the doc was passed in via smart-route */}
            {initialDoc?.filename && !file && (
              <div data-testid="letter-reader-initial-doc"
                   style={{ background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)",
                            borderRadius: 10, padding: 10, marginBottom: 12,
                            display: "flex", alignItems: "center", gap: 10 }}>
                <FileText size={18} style={{ color: "var(--gold)" }} />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ color: "var(--text)", fontSize: 13, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{initialDoc.filename}</div>
                  <div style={{ color: "var(--text-dim)", fontSize: 11 }}>Loaded from Lex chat — analysing now…</div>
                </div>
              </div>
            )}

            <input ref={inputRef} type="file" accept="image/*" capture="environment"
                   onChange={choose} style={{ display: "none" }} data-testid="letter-camera-input" />
            <input ref={uploadRef} type="file" accept="image/*,application/pdf,.doc,.docx,.txt" multiple
                   onChange={choose} style={{ display: "none" }} data-testid="letter-upload-input" />

            {!docIdLoaded && (
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 12 }}>
                <button className="btn-gold" data-testid="letter-camera-btn" onClick={() => inputRef.current?.click()}
                        style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6, padding: "18px 8px" }}>
                  <Camera size={22} />
                  <span style={{ fontSize: 13 }}>{t(lang, "contractTakePhoto")}</span>
                </button>
                <button className="btn-ghost" data-testid="letter-upload-btn" onClick={() => uploadRef.current?.click()}
                        style={{ display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6, padding: "18px 8px", border: "1px solid var(--gold-deep)" }}>
                  <Upload size={22} />
                  <span style={{ fontSize: 13 }}>{t(lang, "contractUploadFile")}</span>
                </button>
              </div>
            )}

            {file && (
              <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 10, marginBottom: 10, display: "flex", alignItems: "center", gap: 10 }}>
                <FileText size={18} style={{ color: "var(--gold)" }} />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ color: "var(--text)", fontSize: 13, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{file.name}</div>
                  <div style={{ color: "var(--text-dim)", fontSize: 11 }}>{(file.size / 1024).toFixed(1)} KB</div>
                </div>
                <button onClick={() => { if (preview) URL.revokeObjectURL(preview); setFile(null); setPreview(null); setExtraFiles([]); }}
                        style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer" }}>
                  <X size={16} />
                </button>
              </div>
            )}

            {/* 📎 Additional pages — shown as compact pills, removable individually */}
            {extraFiles.length > 0 && (
              <div data-testid="letter-extra-files" style={{ display: "flex", flexWrap: "wrap", gap: 6, marginBottom: 10 }}>
                {extraFiles.map((f, i) => (
                  <div key={i} style={{ display: "inline-flex", alignItems: "center", gap: 6,
                                         background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)",
                                         borderRadius: 999, padding: "4px 8px 4px 10px", fontSize: 11, color: "var(--text)",
                                         maxWidth: "100%" }}>
                    <FileText size={11} style={{ color: "var(--gold)", flexShrink: 0 }} />
                    <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 160 }}>
                      Page {i + 2} · {f.name}
                    </span>
                    <button onClick={() => setExtraFiles(prev => prev.filter((_, j) => j !== i))}
                            style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer", padding: 0 }}>
                      <X size={11} />
                    </button>
                  </div>
                ))}
              </div>
            )}

            {preview && file?.type?.startsWith("image/") && (
              <div style={{ marginBottom: 10, borderRadius: 12, overflow: "hidden", border: "1px solid var(--line)" }}>
                <img src={preview} alt="Letter" style={{ width: "100%", display: "block", maxHeight: 280, objectFit: "contain", background: "#000" }} />
              </div>
            )}
            {file && !busy && (
              <button className="btn-gold w-full" data-testid="letter-analyze-btn" onClick={analyze} style={{ marginBottom: 8 }}>
                Analyse with Lex
              </button>
            )}
            {busy && <AnalysisProgress stage={stage} lang={lang} />}
            {err && <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", color: "#fca5a5", padding: 10, borderRadius: 10, fontSize: 13 }}>{err}</div>}
          </>
        )}

        {result && (
          <div data-testid="letter-result">
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
              <span style={{ background: SEV_COLOR[result.severity] || "#888", color: "#000", padding: "3px 10px", borderRadius: 12, fontSize: 11, fontWeight: 700, textTransform: "uppercase" }}>
                {result.severity}
              </span>
              <span style={{ color: "var(--gold)", fontSize: 13, textTransform: "capitalize" }}>{result.category?.replace(/_/g, " ")}</span>
            </div>

            {/* THREAT METER — visual escalation 1-5 derived from severity */}
            <LetterThreatMeter severity={result.severity} />

            <div style={{ color: "var(--text)", fontSize: 14, lineHeight: 1.6, marginBottom: 14 }}>{result.summary}</div>
            <LegalVerificationNote v={result.legal_verification} testid="letter-legal-verification" />

            {result.deadlines?.length > 0 && (
              <>
                <h4 style={{ color: "var(--gold)", fontSize: 13, margin: "8px 0", letterSpacing: "0.05em", textTransform: "uppercase" }}>Deadlines</h4>
                {result.deadlines.map((d, i) => (
                  <div key={i} style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 10, padding: 10, marginBottom: 6, fontSize: 13 }}>
                    <strong style={{ color: "var(--gold)" }}>{d.date_iso}</strong> — {d.label}
                    {d.estimate && <div data-testid={`doc-deadline-estimate-${i}`} style={{ color: "#facc15", fontSize: 11, marginTop: 4 }}>Estimate — {d.basis}</div>}
                  </div>
                ))}
              </>
            )}

            {result.next_steps?.length > 0 && (
              <>
                <h4 style={{ color: "var(--gold)", fontSize: 13, margin: "14px 0 8px", letterSpacing: "0.05em", textTransform: "uppercase" }}>Next steps</h4>
                <ul style={{ paddingLeft: 18, color: "var(--text-dim)", fontSize: 13, lineHeight: 1.7 }}>
                  {result.next_steps.map((s, i) => <li key={i}>{s}</li>)}
                </ul>
              </>
            )}

            {result.suggested_response && (
              <>
                <h4 style={{ color: "var(--gold)", fontSize: 13, margin: "14px 0 8px", letterSpacing: "0.05em", textTransform: "uppercase" }}>Drafted response</h4>
                <textarea className="input" rows={10} value={result.suggested_response}
                  onChange={(e) => setResult({ ...result, suggested_response: e.target.value })}
                  data-testid="letter-response-textarea"
                  style={{ fontSize: 13, lineHeight: 1.5, fontFamily: "inherit" }} />
                <div style={{ display: "flex", gap: 8, marginTop: 8, flexWrap: "wrap" }}>
                  <button className="btn-gold" data-testid="letter-copy-btn" onClick={copyResponse} style={{ flex: 1, minWidth: 120 }}>Copy response</button>
                  <button className="btn-ghost" data-testid="letter-email-btn"
                          onClick={() => {
                            // 📧 Pre-fill the user's default mail client with the drafted reply.
                            // We deliberately leave To: blank — the recipient address depends on
                            // the actual letter and the user knows it best.
                            const catLabel = (result.category || "your letter").replace(/_/g, " ");
                            const subject = `Response: ${catLabel}`;
                            const body = result.suggested_response || "";
                            const url = `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
                            window.location.href = url;
                          }}
                          style={{ flex: 1, minWidth: 120, border: "1px solid var(--gold-deep)", color: "var(--gold)" }}>
                    ✉ Send by email
                  </button>
                  <button className="btn-ghost" data-testid="letter-ladder-btn" onClick={() => setShowLadder(true)} style={{ flex: 1, minWidth: 120, border: "1px solid var(--gold-deep)", color: "var(--gold)" }}>
                    🪜 Counter letter
                  </button>
                  <button className="btn-ghost" data-testid="letter-new-btn" onClick={() => { setResult(null); setFile(null); if (preview) URL.revokeObjectURL(preview); setPreview(null); }} style={{ flex: 1, minWidth: 120 }}>Analyse another</button>
                </div>

                {/* 👩‍⚖ £49 Solicitor Sanity Check — inline upsell, shown at the exact moment users are most anxious about pressing Send. */}
                <SanityGate soon={
                  <div data-testid="letter-sanity-soon" style={{ marginTop: 12, padding: "10px 14px", border: "1px dashed var(--line)",
                       borderRadius: 12, color: "var(--text-muted)", fontSize: 12.5, opacity: 0.8 }}>
                    Solicitor review of your reply · <b>Coming soon</b>
                  </div>
                }>
                <div data-testid="letter-sanity-upsell" style={{
                  marginTop: 12, padding: "12px 14px",
                  background: "linear-gradient(135deg, rgba(247,201,72,0.10), rgba(247,201,72,0.02))",
                  border: "1.5px solid var(--gold)", borderRadius: 12,
                  display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap",
                }}>
                  <div style={{ fontSize: 24 }}>👩‍⚖</div>
                  <div style={{ flex: 1, minWidth: 180 }}>
                    <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 13.5 }}>
                      Want a real solicitor to check this reply first?
                    </div>
                    <div style={{ color: "var(--text-dim)", fontSize: 12, marginTop: 3, lineHeight: 1.45 }}>
                      An SRA-regulated UK solicitor reviews Lex's draft within 24 hours.
                      You can edit before sending. <b style={{ color: "var(--gold-soft)" }}>£49 · one-off · no subscription</b>
                    </div>
                  </div>
                  <button data-testid="letter-sanity-check-cta"
                          onClick={() => {
                            // Open the existing Solicitor Sanity Check flow with this draft pre-filled
                            window.dispatchEvent(new CustomEvent("open-sanity-check", {
                              detail: { draft: result.suggested_response, category: result.category, doc_id: docIdLoaded }
                            }));
                          }}
                          style={{ background: "var(--gold)", border: "none", color: "#1a1300",
                                   padding: "8px 16px", borderRadius: 8, fontWeight: 800, fontSize: 13, cursor: "pointer",
                                   whiteSpace: "nowrap" }}>
                    Get £49 review →
                  </button>
                </div>
                </SanityGate>

                {/* ⚠ "What happens if I do nothing?" — protective loss-aversion simulator */}
                {!nothingSim && (
                  <button data-testid="letter-do-nothing-btn"
                          onClick={runDoNothing} disabled={nothingBusy}
                          style={{ marginTop: 10, width: "100%", background: "transparent",
                                   border: "1px dashed #ef4444", color: "#fca5a5",
                                   padding: "10px 14px", borderRadius: 10, fontSize: 13, fontWeight: 600,
                                   cursor: nothingBusy ? "default" : "pointer" }}>
                    {nothingBusy ? "Simulating consequences…" : "⚠ What happens if I do nothing?"}
                  </button>
                )}
                {nothingErr && <div style={{ color: "#fca5a5", fontSize: 12, marginTop: 6 }}>{nothingErr}</div>}
                {nothingSim && (
                  <div data-testid="letter-do-nothing-result" style={{
                    marginTop: 10, padding: "12px 14px",
                    background: "rgba(127,29,29,0.12)", border: "1px solid #b91c1c", borderRadius: 12,
                  }}>
                    <div style={{ color: "#fca5a5", fontWeight: 800, fontSize: 14, marginBottom: 8 }}>
                      ⚠ If you ignore this letter
                    </div>
                    <div style={{ color: "var(--text)", fontSize: 13.5, lineHeight: 1.55, marginBottom: 10 }}>
                      {nothingSim.headline}
                    </div>
                    <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                      {(nothingSim.consequences || []).map((c, i) => (
                        <div key={i} style={{ display: "flex", gap: 10, padding: "6px 0", borderTop: i === 0 ? "none" : "1px solid rgba(127,29,29,0.3)" }}>
                          <div style={{ minWidth: 80, fontSize: 11.5, color: "var(--text-dim)", fontWeight: 600 }}>
                            {c.when}
                          </div>
                          <div style={{ flex: 1, fontSize: 12.5, color: "var(--text)", lineHeight: 1.45 }}>
                            {c.what}
                          </div>
                        </div>
                      ))}
                    </div>
                    {(nothingSim.financial_impact_gbp || nothingSim.credit_impact) && (
                      <div style={{ marginTop: 10, padding: 10, background: "rgba(0,0,0,0.25)", borderRadius: 8, fontSize: 12, color: "var(--text-dim)", lineHeight: 1.5 }}>
                        {nothingSim.financial_impact_gbp && <div>💷 <b style={{ color: "var(--text)" }}>{nothingSim.financial_impact_gbp}</b></div>}
                        {nothingSim.credit_impact && nothingSim.credit_impact !== "None" && <div>📉 {nothingSim.credit_impact}</div>}
                        {nothingSim.court_impact && nothingSim.court_impact !== "None" && <div>⚖ {nothingSim.court_impact}</div>}
                      </div>
                    )}
                    {nothingSim.best_action_now && (
                      <div style={{ marginTop: 10, padding: 10, background: "rgba(34,197,94,0.10)", border: "1px solid #22c55e", borderRadius: 8, fontSize: 12.5, color: "#bbf7d0" }}>
                        ✅ <b>Best action now:</b> {nothingSim.best_action_now}
                      </div>
                    )}
                  </div>
                )}
              </>
            )}

            {showLadder && (
              <CounterLadderPanel
                summary={result.summary}
                category={result.category}
                onClose={() => setShowLadder(false)}
                lang={lang}
              />
            )}
          </div>
        )}
      </div>
    </div>
  );
}

// ---------- Letter Threat Meter (visual 1-5 escalation) ----------
function LetterThreatMeter({ severity }) {
  const level = ({ low: 1, medium: 2, high: 4, urgent: 5 })[severity] || 2;
  const color = severity === "urgent" ? "#ef4444" : severity === "high" ? "#fb923c" : severity === "medium" ? "#f7c948" : "#22c55e";
  return (
    <div data-testid="letter-threat-meter" style={{ marginBottom: 14, padding: 10, background: "var(--bg-2)", border: `1px solid ${color}40`, borderRadius: 10 }}>
      <div style={{ fontSize: 10.5, color: "var(--text-muted)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 6 }}>
        Threat level
      </div>
      <div style={{ display: "flex", gap: 4 }}>
        {[1,2,3,4,5].map(n => (
          <div key={n} data-testid={`threat-bar-${n}`} style={{
            flex: 1, height: 8, borderRadius: 4,
            background: n <= level ? color : "var(--bg-card)",
            border: "1px solid var(--line)", transition: "background 0.25s",
          }} />
        ))}
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 4, fontSize: 9.5, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.04em" }}>
        <span>Routine</span><span>Notice</span><span>Action req</span><span>Urgent</span><span>Crisis</span>
      </div>
    </div>
  );
}

// ---------- Counter-Letter Ladder Panel ----------
// 4 escalating drafts (Polite → Firm → Pre-action → Court), generated on-demand
// from the analysed letter's summary. Shown inline below the Letter Reader.
function CounterLadderPanel({ summary, category, onClose, lang }) {
  const [busy, setBusy] = useState(true);
  const [drafts, setDrafts] = useState(null);
  const [active, setActive] = useState("firm");
  const [outcome, setOutcome] = useState("");
  const [err, setErr] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    // Auto-generate the ladder immediately using the letter summary as input
    let cancel = false;
    (async () => {
      try {
        setBusy(true); setErr("");
        const { data } = await api.post("/letters/counter-ladder", {
          received_letter_summary: summary || "",
          desired_outcome: outcome || "Push back on the demands and protect my position.",
          category: category || "other",
          language: lang,
        });
        if (!cancel) setDrafts(data);
      } catch (e) {
        if (!cancel) setErr(e?.response?.data?.detail || "Couldn't generate the ladder");
      } finally { if (!cancel) setBusy(false); }
    })();
    return () => { cancel = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const regenerate = async () => {
    setBusy(true); setErr("");
    try {
      const { data } = await api.post("/letters/counter-ladder", {
        received_letter_summary: summary || "",
        desired_outcome: outcome || "Push back on the demands and protect my position.",
        category: category || "other",
        language: lang,
      });
      setDrafts(data);
    } catch (e) {
      setErr(e?.response?.data?.detail || "Couldn't regenerate");
    } finally { setBusy(false); }
  };

  const ladderKeys = ["polite", "firm", "pre_action", "court"];
  const KEY_COLORS = { polite: "#22c55e", firm: "#f7c948", pre_action: "#fb923c", court: "#ef4444" };
  const current = drafts?.[active];

  const copyBody = () => {
    if (!current?.body) return;
    navigator.clipboard.writeText(current.body);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div data-testid="counter-ladder-panel" style={{ marginTop: 18, padding: 14, background: "rgba(247,201,72,0.04)", border: "1px solid var(--gold-deep)", borderRadius: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
        <h4 style={{ color: "var(--gold)", fontSize: 13, margin: 0, letterSpacing: "0.05em", textTransform: "uppercase" }}>
          🪜 Counter-Letter Ladder
        </h4>
        <button onClick={onClose} data-testid="ladder-close" style={{ background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", fontSize: 18 }}>×</button>
      </div>
      <p style={{ color: "var(--text-dim)", fontSize: 11.5, marginBottom: 10, lineHeight: 1.5 }}>
        Four escalating drafts from polite opener through to a court submission. Start at the bottom of the ladder and only climb if they ignore you.
      </p>

      <input className="input" placeholder="What do you actually want? (e.g. 'Drop the eviction notice')" value={outcome} onChange={(e) => setOutcome(e.target.value)} data-testid="ladder-outcome" style={{ marginBottom: 8, fontSize: 12 }} />
      <button className="btn-ghost" onClick={regenerate} disabled={busy} data-testid="ladder-regenerate" style={{ fontSize: 11.5, padding: "6px 10px", marginBottom: 10, border: "1px solid var(--gold-deep)", color: "var(--gold)" }}>
        {busy ? <span className="spinner" /> : "↻ Regenerate with this outcome"}
      </button>

      <div style={{ display: "flex", gap: 4, marginBottom: 10, flexWrap: "wrap" }}>
        {ladderKeys.map((k) => (
          <button key={k} data-testid={`ladder-tab-${k}`} onClick={() => setActive(k)}
            style={{
              padding: "6px 10px", borderRadius: 8, fontSize: 11, fontWeight: 700, cursor: "pointer",
              background: active === k ? KEY_COLORS[k] : "transparent",
              color: active === k ? "#0a0a0a" : KEY_COLORS[k],
              border: `1px solid ${KEY_COLORS[k]}`,
            }}>
            {drafts?.[k]?.tone_label || k.toUpperCase()}
          </button>
        ))}
      </div>

      {busy && <div style={{ textAlign: "center", padding: 14 }}><span className="spinner" /><div style={{ color: "var(--text-dim)", marginTop: 6, fontSize: 12 }}>Lex is drafting 4 escalation tones…</div></div>}
      {err && <div style={{ background: "#2a0a0a", border: "1px solid #7f1d1d", color: "#fca5a5", padding: 10, borderRadius: 8, fontSize: 12 }}>{err}</div>}

      {current && !busy && (
        <div data-testid={`ladder-draft-${active}`}>
          {current.when_to_use && (
            <div style={{ fontSize: 11.5, color: "var(--text-dim)", marginBottom: 8, padding: 8, background: "var(--bg-2)", borderRadius: 6, borderLeft: `3px solid ${KEY_COLORS[active]}` }}>
              <strong style={{ color: KEY_COLORS[active] }}>When to use:</strong> {current.when_to_use}
            </div>
          )}
          <pre style={{
            background: "#0a0a0a", padding: 12, borderRadius: 8, maxHeight: 320, overflowY: "auto",
            whiteSpace: "pre-wrap", color: "var(--text-dim)", fontSize: 12, lineHeight: 1.55,
            fontFamily: "Outfit, sans-serif", marginBottom: 8,
          }}>{current.body}</pre>
          <button className="btn-gold w-full" onClick={copyBody} data-testid="ladder-copy-btn" style={{ fontSize: 12 }}>
            {copied ? "✓ Copied" : "Copy this draft"}
          </button>
        </div>
      )}
    </div>
  );
}

// ---------- Stats Wall (anonymous social proof) ----------
function StatsWall({ lang }) {
  const [s, setS] = useState(null);
  useEffect(() => {
    api.get("/stats/public").then(r => setS(r.data)).catch(() => {});
  }, []);
  if (!s) return null;
  const fmt = (n) => (n || 0).toLocaleString(document.documentElement.lang || "en-GB");
  const items = [
    { label: t(lang, "statsPeopleHelped"), value: fmt(s.users_helped_total) },
    { label: t(lang, "statsCasesTracked"), value: fmt(s.cases_active) },
    { label: t(lang, "statsLettersDrafted"), value: fmt(s.letters_drafted) },
    { label: t(lang, "statsDocsAnalysed"), value: fmt(s.documents_analysed) },
  ];
  return (
    <div data-testid="stats-wall" style={{ marginTop: 20, padding: "12px 14px", background: "rgba(247,201,72,0.04)", border: "1px solid var(--line)", borderRadius: 14 }}>
      <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, letterSpacing: "0.1em", textTransform: "uppercase", marginBottom: 8, textAlign: "center" }}>
        {t(lang, "statsTitle")}
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
        {items.map((it, i) => (
          <div key={i} style={{ textAlign: "center" }}>
            <div style={{ color: "var(--gold)", fontSize: 20, fontWeight: 700, fontFamily: "Cinzel, serif" }}>{it.value}</div>
            <div style={{ color: "var(--text-muted)", fontSize: 11 }}>{it.label}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ---------- Daily Tip Card (lives at top of dashboard) ----------
function DailyTipCard({ lang, country }) {
  const [tip, setTip] = useState(null);
  useEffect(() => {
    api.get("/tips/daily", { params: { language: lang, country } })
       .then(r => setTip(r.data?.tip))
       .catch(() => {});
  }, [lang, country]);
  if (!tip) return null;
  return (
    <div data-testid="daily-tip-card"
         style={{ background: "linear-gradient(135deg, rgba(247,201,72,0.08) 0%, rgba(247,201,72,0.02) 100%)",
                  border: "1px solid var(--gold-deep)", borderRadius: 14, padding: "10px 14px",
                  marginBottom: 12, display: "flex", alignItems: "flex-start", gap: 10 }}>
      <div style={{ color: "var(--gold)", fontSize: 18, lineHeight: 1 }}>💡</div>
      <div>
        <div style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700, letterSpacing: "0.1em", textTransform: "uppercase", marginBottom: 2 }}>
          {t(lang, "tipOfTheDay")}
        </div>
        <div style={{ color: "var(--text)", fontSize: 13, lineHeight: 1.5 }}>{tip}</div>
      </div>
    </div>
  );
}

// ---------- Root App ----------
function SplashScreen({ onDone }) {
  const videoRef = useRef(null);
  const [fadeOut, setFadeOut] = useState(false);
  const calledRef = useRef(false);

  const finish = useCallback(() => {
    if (calledRef.current) return;
    calledRef.current = true;
    setFadeOut(true);
    setTimeout(() => onDone(), 600);
  }, [onDone]);

  useEffect(() => {
    // New video is 3.15s — cap slightly longer in case of network buffering
    const t = setTimeout(finish, 3600);
    return () => clearTimeout(t);
  }, [finish]);

  return (
    <div data-testid="splash-screen"
      style={{
        position: "fixed", inset: 0, background: "#000",
        display: "flex", alignItems: "center", justifyContent: "center",
        zIndex: 9999, opacity: fadeOut ? 0 : 1,
        transition: "opacity 0.6s ease-out", pointerEvents: fadeOut ? "none" : "auto",
        overflow: "hidden",
      }}
      onClick={finish}
    >
      {/* Static poster image behind the video — shows the logo INSTANTLY while the
          MP4 is still buffering its first frame. Same size + mask as the video so the
          handover is invisible. Removes the perceived "flicker / refreshing" feel. */}
      <img
        src="/assets/splash-midframe.jpg"
        alt=""
        aria-hidden="true"
        draggable={false}
        style={{
          position: "absolute",
          top: "50%", left: "50%",
          transform: "translate(-50%, -50%)",
          width: "min(75vmin, 520px)",
          height: "min(75vmin, 520px)",
          objectFit: "contain",
          filter: "brightness(1.15) saturate(1.2)",
          // Tighter circular mask: fully opaque inside 38%, fully transparent by 65%.
          // Kills the rectangular video boundary completely — only the logo + its
          // immediate halo are visible, the surrounding dark backdrop is gone.
          WebkitMaskImage:
            "radial-gradient(circle at center, #000 38%, rgba(0,0,0,0.6) 52%, rgba(0,0,0,0) 65%)",
          maskImage:
            "radial-gradient(circle at center, #000 38%, rgba(0,0,0,0.6) 52%, rgba(0,0,0,0) 65%)",
          pointerEvents: "none",
        }}
      />
      <video
        ref={videoRef}
        src="/assets/splash-clean.mp4"
        autoPlay muted playsInline
        onEnded={finish}
        onError={finish}
        className="aa-splash-video"
        style={{
          position: "relative",
          width: "min(75vmin, 520px)",
          height: "min(75vmin, 520px)",
          objectFit: "contain",
          background: "transparent",
          display: "block",
          filter: "brightness(1.15) saturate(1.2)",
          WebkitMaskImage:
            "radial-gradient(circle at center, #000 38%, rgba(0,0,0,0.6) 52%, rgba(0,0,0,0) 65%)",
          maskImage:
            "radial-gradient(circle at center, #000 38%, rgba(0,0,0,0.6) 52%, rgba(0,0,0,0) 65%)",
        }}
      />
    </div>
  );
}


// ============================== LEX CHAT LEGAL DISCLAIMER ==============================
function LexDisclaimerBanner({ lang }) {
  const [dismissed, setDismissed] = useState(() => sessionStorage.getItem("aa_lex_disclaimer_seen") === "1");
  if (dismissed) return null;
  return (
    <div data-testid="lex-disclaimer-banner" style={{ padding: 10, background: "rgba(247,201,72,0.08)", border: "1px solid var(--gold-deep)", borderRadius: 10, fontSize: 11, color: "var(--text-dim)", lineHeight: 1.5, display: "flex", gap: 8 }}>
      <ShieldCheck size={14} style={{ color: "var(--gold)", flexShrink: 0, marginTop: 1 }} />
      <div style={{ flex: 1 }}>
        <span style={{ color: "var(--gold)", fontWeight: 600 }}>{t(lang, "lexDisclaimerTitle")}: </span>
        {t(lang, "lexDisclaimerBody")}
      </div>
      <button onClick={() => { sessionStorage.setItem("aa_lex_disclaimer_seen", "1"); setDismissed(true); }}
              data-testid="lex-disclaimer-dismiss"
              style={{ background: "transparent", border: "none", color: "var(--text-dim)", cursor: "pointer", padding: 0 }}>
        <X size={14} />
      </button>
    </div>
  );
}

// ============================== LEGAL DOC MODAL (TOS + PRIVACY) ==============================
const TOS_TEXT = `# Terms of Service

**AI Advocate** ("we", "us", "the App") provides AI-powered general legal information. By using the App, you agree to these terms.

**1. Not legal advice.** AI Advocate is an information service, NOT a regulated legal practice. The AI is not a solicitor, barrister, or qualified lawyer. Nothing in the App creates a solicitor-client relationship. For binding legal advice on your specific case, instruct a regulated solicitor (SRA in England & Wales; LSS in Scotland; LSNI in Northern Ireland; equivalent body in your country).

**2. Eligibility & age.** You must be 18 or older. By signing up, you confirm you are 18+.

**3. Accuracy.** We strive for accuracy but legal information can be wrong, out-of-date, or jurisdiction-specific. You bear the risk of acting on AI output. We are NOT liable for losses arising from reliance on AI responses.

**4. Recording features.** The App provides audio-recording features (Hearing Recorder, Record Legal Interaction). Recording laws vary by country and setting. You — not AI Advocate — are responsible for the legality of any recording you make. Recording in a courtroom is a criminal offence in the UK (Contempt of Court Act 1981 s.9) and most countries.

**5. Vault.** The Lex Vault uses end-to-end encryption with a PIN that only you know. If you lose your PIN, your vault items are PERMANENTLY UNRECOVERABLE. We do not hold a copy.

**6. Subscriptions & auto-renewal.** Paid plans renew automatically at £19.99/mo (Plus), £34.99/mo (Pro), or £319.99/yr (Yearly Pro). All payments are processed by Stripe. Cancel any time 24h before renewal via Settings → Manage Subscription.

**6a. Fair use.** Each plan includes the monthly allowances shown on our pricing page (Free: 2 lifetime Lex questions, shared across chat, letters and document checks). Allowances reset on the 1st of each month (UK time) and do not roll over. Answers that fail, come back blank or are cut off are not counted. To protect the service from automated or abnormal use, we may apply a temporary one-hour pause if an account's AI usage in a single day is far above normal use (and pause until midnight if it continues). We will never switch a paid plan to a lower-quality AI model. If a pause affects you in error, contact support@aiadvocate.co.uk and we will lift it.

**6b. Legal sources.** Lex checks legislation it cites against legislation.gov.uk. Contains public sector information licensed under the Open Government Licence v3.0.

**7. Misuse.** You may not use the App for: harassment, illegal recording, defamation, doxing, or building tools that compete with the App.

**8. Termination.** We may suspend accounts that violate these terms. You may delete your account at any time via Settings → Manage My Data.

**9. Limitation of liability.** To the maximum extent permitted by law, our total liability to you in any 12-month period is capped at the greater of (a) £100 or (b) the subscription fees you paid us in that period.

**10. Governing law.** These terms are governed by the laws of England & Wales. Disputes are subject to the exclusive jurisdiction of the English courts, unless your local consumer-protection law provides otherwise.

**11. Contact.** support@aiadvocate.co.uk

Last updated: 2026-02-18.`;

const PRIVACY_TEXT = `# Privacy Policy

**AI Advocate** is committed to protecting your privacy. This policy explains what data we collect, why, and your rights under UK-GDPR and EU-GDPR.

**Data Controller**: AI Advocate Ltd. · **ICO Registration Number**: ZC158457 (verifiable at ico.org.uk/ESDWebPages/Search) · **Contact**: support@aiadvocate.co.uk

## What we collect
- **Account data**: email, name, password hash (bcrypt), country, language preference.
- **Usage data**: which features you use, error logs, anonymous analytics (if enabled).
- **Lex chat content**: your messages + Lex's responses. **Encrypted at rest** in our database using AES-128 + HMAC.
- **Case files**: titles, summaries, uploaded documents. Summaries encrypted at rest.
- **Vault items**: encrypted on YOUR device with your PIN. We cannot read them.
- **Recording features**: audio files you record are sent to OpenAI Whisper for transcription, then DELETED from our servers. Transcript text is kept in your case files.
- **Payment data**: handled entirely by Stripe (PCI-DSS Level 1). We never see your card number.

## Why we collect it
- To provide the legal-information service you signed up for (lawful basis: contract).
- To improve the product (lawful basis: legitimate interest, anonymised aggregates only).
- To comply with tax/legal record-keeping (lawful basis: legal obligation, retention 6 years).

## Third parties we share with
- **Anthropic** (Claude) — your messages are sent to Claude for processing. Anthropic does NOT train on Universal-Key API traffic.
- **OpenAI** — Whisper for audio transcription; data deleted after processing.
- **Google** — Gemini for vision/extraction of contracts/photos.
- **Stripe** — payment processing.
- **Apple / Google** — if you use their sign-in: name, email, sub identifier.
- We do NOT sell your data to advertisers or data brokers, ever.

## Your rights under GDPR / UK-GDPR
- **Access**: request a copy of all your data (Settings → Export My Data).
- **Erasure**: delete your account and all personal data (Settings → Delete My Account).
- **Rectification**: edit your profile.
- **Portability**: export as JSON.
- **Objection / restriction**: email support@aiadvocate.co.uk.
- **Complaint**: lodge a complaint with the ICO at ico.org.uk — quote our registration number **ZC158457**.

## Security
TLS 1.3 in transit. Bcrypt for passwords. Fernet (AES-128 + HMAC) for sensitive fields at rest. Vault uses client-side AES-GCM-256 with PIN-derived keys (PBKDF2 250k iterations).

## Children
The App is not for users under 18.

## Data retention
Active accounts: indefinitely while you remain a user. Deleted accounts: personal data permanently erased within 30 days (subscription/billing records anonymised after 6 years).

## International transfers
Our servers are in the EU. LLM processing may be in the US under Standard Contractual Clauses.

## Contact
For any privacy question: privacy@aiadvocate.co.uk
Data Protection Officer: dpo@aiadvocate.co.uk

Last updated: 2026-02-18.`;

function LegalDocModal({ kind, lang, onClose }) {
  const text = kind === "tos" ? TOS_TEXT : PRIVACY_TEXT;
  return (
    <div className="modal-bg" data-testid={`legal-${kind}-modal`}>
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 12 }}>
          <h2 className="brand-font gold" style={{ fontSize: 18 }}>{kind === "tos" ? t(lang, "tosTitle") : t(lang, "privacyTitle")}</h2>
          <button onClick={onClose} data-testid={`legal-${kind}-close`} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>
        <div style={{ overflowY: "auto", flex: 1, minHeight: 0, fontSize: 13, lineHeight: 1.6, color: "var(--text)", whiteSpace: "pre-wrap" }}>
          {text}
        </div>
      </div>
    </div>
  );
}

// ============================== MANAGE MY DATA (GDPR) ==============================
function ManageDataModal({ lang, onClose, onAccountDeleted }) {
  const [busy, setBusy] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [confirmText, setConfirmText] = useState("");

  const exportData = async () => {
    setBusy(true);
    try {
      const r = await api.post("/users/me/export-email");
      if (r?.data?.ok) {
        const to = r.data.email || "your inbox";
        const kb = r.data.size_kb ? ` (${r.data.size_kb} KB)` : "";
        aaToast(`Sent to ${to}${kb}. Check your inbox in a few minutes.`, "success");
      } else {
        aaToast("We couldn't send your data right now. Please try again in a few minutes.", "error");
      }
    } catch (e) {
      const status = e?.response?.status;
      const detail = e?.response?.data?.detail;
      const msg = detail || (status ? `server ${status}` : (e?.message || "network error"));
      aaToast(`Export failed: ${msg}. Email support@aiadvocate.co.uk and we'll send it manually.`, "error");
    } finally {
      setBusy(false);
    }
  };

  const deleteAccount = async () => {
    if (confirmText !== "DELETE") return;
    setBusy(true);
    try {
      await api.delete("/users/me");
      localStorage.removeItem("aa_token");
      onAccountDeleted && onAccountDeleted();
    } catch (e) { aaToast("Could not delete account. Email support@aiadvocate.co.uk", "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="manage-data-modal">
      <div className="modal-card" style={{ padding: 20 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h2 className="brand-font gold" style={{ fontSize: 18 }}>{t(lang, "manageDataTitle")}</h2>
          <button onClick={onClose} data-testid="manage-data-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>

        <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 14, marginBottom: 12 }}>
          <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" }}>
            {t(lang, "exportTitle")}
          </div>
          <div style={{ color: "var(--text-dim)", fontSize: 12, lineHeight: 1.5, marginBottom: 10 }}>{t(lang, "exportBody")}</div>
          <button className="btn-gold w-full" onClick={exportData} disabled={busy} data-testid="export-data-btn">
            <Mail size={14} style={{ display: "inline", marginRight: 6 }} /> {busy ? "Sending…" : t(lang, "exportBtn")}
          </button>
        </div>

        <div style={{ background: "rgba(239,68,68,0.06)", border: "1px solid rgba(239,68,68,0.3)", borderRadius: 10, padding: 14 }}>
          <div style={{ color: "#fca5a5", fontSize: 12, fontWeight: 700, marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" }}>
            {t(lang, "deleteTitle")}
          </div>
          <div style={{ color: "var(--text-dim)", fontSize: 12, lineHeight: 1.5, marginBottom: 10 }}>{t(lang, "deleteBody")}</div>
          {!confirmDelete ? (
            <button onClick={() => setConfirmDelete(true)} data-testid="delete-account-init"
                    style={{ width: "100%", padding: 12, background: "transparent", border: "1px solid #ef4444", borderRadius: 10, color: "#fca5a5", cursor: "pointer", fontWeight: 600 }}>
              <Trash2 size={14} style={{ display: "inline", marginRight: 6 }} /> {t(lang, "deleteBtn")}
            </button>
          ) : (
            <>
              <div style={{ color: "#fca5a5", fontSize: 12, marginBottom: 8 }}>{t(lang, "deleteTypeConfirm")}</div>
              <input className="input" value={confirmText} onChange={(e) => setConfirmText(e.target.value.toUpperCase())}
                     placeholder="DELETE" data-testid="delete-confirm-input" style={{ marginBottom: 10 }} />
              <div style={{ display: "flex", gap: 6 }}>
                <button onClick={() => { setConfirmDelete(false); setConfirmText(""); }} className="btn-ghost" style={{ flex: 1 }}>Cancel</button>
                <button onClick={deleteAccount} disabled={busy || confirmText !== "DELETE"} data-testid="delete-account-confirm"
                        style={{ flex: 2, padding: 12, background: confirmText === "DELETE" ? "linear-gradient(135deg,#7f1d1d,#dc2626)" : "rgba(127,29,29,0.3)", color: "#fff", border: "none", borderRadius: 10, fontWeight: 700, cursor: confirmText === "DELETE" ? "pointer" : "not-allowed" }}>
                  {busy ? <span className="spinner" /> : t(lang, "deleteFinalBtn")}
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

// ---------- Demo banner removed — see top of file note re: demo deletion ----------

// ============================================================================
// 👁 FOUNDER — Single Pane of Glass
// ============================================================================
// Solo-founder operations dashboard. Auth-gated to FOUNDER_EMAIL only on the
// backend (samuel.malick@aiadvocate.co.uk). Pulls live money/users/LLM spend,
// business relationships, critical deadlines, and a personal owner diary.
// Loaded when window.location.pathname === '/founder' AND user is signed in.
function FounderPage({ user, onClose }) {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(true);
  const [err, setErr] = useState("");
  const [diaryNote, setDiaryNote] = useState("");
  // 🔎 #1 — User lookup
  const [lookupQ, setLookupQ] = useState("");
  const [lookupRes, setLookupRes] = useState(null);
  const [lookupBusy, setLookupBusy] = useState(false);
  // ⚠️ #2 — At-risk subs
  const [atRisk, setAtRisk] = useState(null);
  // 📰 #3 — Recent activity feed
  const [activity, setActivity] = useState(null);
  // 💷 #4 — VAT tracker
  const [vat, setVat] = useState(null);
  // 🗣 #5 — Top Lex topics
  const [topics, setTopics] = useState(null);
  // 💷 #7 — Cash flow forecast
  const [cashFlow, setCashFlow] = useState(null);
  // 🔧 #8 — Broadcast email composer
  const [showBroadcast, setShowBroadcast] = useState(false);
  const [bcast, setBcast] = useState({ audience: "all", partner_code: "", subject: "", body_html: "" });
  // ☀️ Daily growth brief + 🤖 Content autopilot
  const [brief, setBrief] = useState(null);
  const [drafts, setDrafts] = useState([]);
  const [draftsBusy, setDraftsBusy] = useState(false);
  const [draftFilter, setDraftFilter] = useState("draft"); // draft|approved|rejected|published|all
  const [genKind, setGenKind] = useState("instagram");

  const load = useCallback(async () => {
    setBusy(true); setErr("");
    try {
      const [overview, ar, act, v, tt, cf, br, dr] = await Promise.all([
        api.get("/founder/overview"),
        api.get("/founder/at-risk").catch(() => ({ data: null })),
        api.get("/founder/activity").catch(() => ({ data: null })),
        api.get("/founder/vat-tracker").catch(() => ({ data: null })),
        api.get("/founder/top-topics", { params: { days: 7 } }).catch(() => ({ data: null })),
        api.get("/founder/cash-flow").catch(() => ({ data: null })),
        api.get("/founder/daily-brief").catch(() => ({ data: null })),
        api.get("/founder/content-drafts", { params: { status: "draft", limit: 20 } }).catch(() => ({ data: { drafts: [] } })),
      ]);
      setData(overview.data);
      setAtRisk(ar.data);
      setActivity(act.data);
      setVat(v.data);
      setTopics(tt.data);
      setCashFlow(cf.data);
      setBrief(br.data);
      setDrafts(dr.data?.drafts || []);
    } catch (e) {
      setErr(e?.response?.data?.detail || "Access denied — founder email only.");
    } finally { setBusy(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const reloadDrafts = useCallback(async (status) => {
    try {
      const { data } = await api.get("/founder/content-drafts", { params: { status, limit: 50 } });
      setDrafts(data?.drafts || []);
    } catch {}
  }, []);

  const generateDraftNow = async () => {
    setDraftsBusy(true);
    try {
      await api.post("/founder/content-drafts/generate", { kind: genKind });
      aaToast(`New ${genKind} draft ready`, "success");
      await reloadDrafts(draftFilter);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Could not generate draft", "error");
    } finally { setDraftsBusy(false); }
  };

  const patchDraft = async (id, patch) => {
    try {
      await api.patch(`/founder/content-drafts/${id}`, patch);
      await reloadDrafts(draftFilter);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Could not update draft", "error");
    }
  };

  const deleteDraft = async (id) => {
    const ok = await aaConfirm("Delete this draft permanently?");
    if (!ok) return;
    try {
      await api.delete(`/founder/content-drafts/${id}`);
      await reloadDrafts(draftFilter);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Could not delete draft", "error");
    }
  };

  const copyDraft = async (d) => {
    const text = [d.headline, d.body, (d.hashtags || []).map(h => `#${h}`).join(" ")].filter(Boolean).join("\n\n");
    try {
      await navigator.clipboard.writeText(text);
      aaToast("Copied — paste it in your social app", "success");
    } catch {
      aaToast("Clipboard blocked. Long-press to select the text.", "info");
    }
  };

  const runLookup = async () => {
    if (!lookupQ.trim() || lookupQ.trim().length < 3) return;
    setLookupBusy(true);
    try {
      const { data } = await api.get("/founder/user-lookup", { params: { q: lookupQ.trim() } });
      setLookupRes(data);
    } catch (e) {
      aaToast(e?.response?.data?.detail || "Lookup failed", "error");
    } finally { setLookupBusy(false); }
  };

  const fmtGbp = (n) => `£${Number(n || 0).toFixed(2)}`;
  const daysUntil = (iso) => {
    if (!iso) return null;
    const ms = new Date(iso).getTime() - Date.now();
    return Math.ceil(ms / (1000 * 60 * 60 * 24));
  };

  const addDiary = async () => {
    if (!diaryNote.trim()) return;
    try {
      await api.post("/founder/diary", { note: diaryNote });
      setDiaryNote("");
      load();
    } catch {}
  };
  const markDone = async (id) => {
    try { await api.post(`/founder/deadlines/${id}/done`); load(); } catch {}
  };

  if (busy && !data) return (
    <div style={{ padding: 40, textAlign: "center", color: "var(--text)" }}>
      <span className="spinner" /> Loading founder dashboard…
    </div>
  );
  if (err) return (
    <div style={{ maxWidth: 600, margin: "80px auto", padding: 32, background: "var(--bg-card)", borderRadius: 14, border: "1px solid var(--line)", textAlign: "center" }}>
      <h2 style={{ color: "var(--gold)", marginBottom: 12 }}>Founder access only</h2>
      <p style={{ color: "var(--text-muted)" }}>{err}</p>
      <button className="btn-ghost" onClick={onClose} style={{ marginTop: 18 }}>Back to app</button>
    </div>
  );

  const m = data?.money || {};

  return (
    <div data-testid="founder-page" style={{ background: "var(--bg)", minHeight: "100vh", color: "var(--text)" }}>
      <div style={{ maxWidth: 1100, margin: "0 auto", padding: "32px 24px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
          <div>
            <h1 className="brand-font gold" style={{ fontSize: 32 }}>Founder dashboard</h1>
            <p style={{ color: "var(--text-muted)", fontSize: 13 }}>
              Welcome back, {user.full_name || user.email}. Everything you need to run the business.
            </p>
          </div>
          <button className="btn-ghost" data-testid="founder-back-btn" onClick={onClose}>← App</button>
        </div>

        {/* MONEY TODAY */}
        <Section title="💰 Money today">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(180px,1fr))", gap: 12 }}>
            <Kpi label="MRR" value={fmtGbp(m.mrr_gbp)} accent={m.mrr_gbp > 0 ? "good" : "neutral"} />
            <Kpi label="ARR (projected)" value={fmtGbp(m.arr_gbp)} />
            <Kpi label="Paying users" value={m.paying_users} accent={m.paying_users > 0 ? "good" : "neutral"} />
            <Kpi label="Total users" value={m.total_users} />
            <Kpi label="New users (24h)" value={m.new_24h_users} accent={m.new_24h_users > 0 ? "good" : "neutral"} />
            <Kpi label="LLM cost (24h)" value={fmtGbp(m.llm_24h_cost_gbp)} />
            <Kpi label="LLM calls (24h)" value={m.llm_24h_calls} />
            <Kpi label="Partner $ owed" value={fmtGbp(m.partner_commissions_owed_gbp)} accent={m.partner_commissions_owed_gbp > 0 ? "warn" : "neutral"} />
            <Kpi label="Active partners" value={m.active_partners} />
          </div>
        </Section>

        {/* ☀️ DAILY GROWTH BRIEF — the 24h snapshot */}
        {brief && (
          <Section title="☀️ Today's growth brief (last 24h)">
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(170px,1fr))", gap: 12 }}>
              <Kpi label="New signups" value={brief.new_signups_24h}
                   accent={brief.new_signups_24h > brief.new_signups_prev_24h ? "good" : (brief.new_signups_24h < brief.new_signups_prev_24h ? "warn" : "neutral")} />
              <Kpi label="Δ vs prev 24h" value={brief.new_signups_delta} />
              <Kpi label="New paying" value={brief.new_paying_24h} accent={brief.new_paying_24h > 0 ? "good" : "neutral"} />
              <Kpi label="Ask Lex chats" value={brief.chats_24h} accent={brief.chats_24h >= brief.chats_prev_24h ? "good" : "warn"} />
              <Kpi label="Chats Δ" value={brief.chats_delta} />
              <Kpi label="LLM spend" value={fmtGbp(brief.llm_cost_24h_gbp)} />
            </div>
            {brief.country_breakdown_24h && brief.country_breakdown_24h.length > 0 && (
              <div style={{ marginTop: 12, fontSize: 13, color: "var(--text-muted)" }}>
                🌍 New signups by country: {brief.country_breakdown_24h.map(c => `${c.country} (${c.count})`).join(" · ")}
              </div>
            )}
            <div style={{ marginTop: 10, fontSize: 11, color: "var(--text-muted)" }}>
              Auto-emailed daily at 07:00 UTC (7am GMT / 8am BST) to {`${user.email}`}.
            </div>
          </Section>
        )}

        {/* 🤖 CONTENT AUTOPILOT — draft queue */}
        <Section title="🤖 Content autopilot">
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 10 }}>
            Lex writes 3 fresh social posts (TikTok · Instagram · X) every day at 06:00 UTC.
            Approve → copy → paste in your phone's social app. Takes 60 seconds total.
          </div>

          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12, alignItems: "center" }}>
            <select className="input" data-testid="content-filter" value={draftFilter}
              onChange={(e) => { setDraftFilter(e.target.value); reloadDrafts(e.target.value); }}
              style={{ flex: "0 0 auto", maxWidth: 160, fontSize: 13 }}>
              <option value="draft">Pending ({drafts.filter(d => d.status === "draft").length || "–"})</option>
              <option value="approved">Approved</option>
              <option value="rejected">Rejected</option>
              <option value="published">Published</option>
              <option value="all">All</option>
            </select>
            <select className="input" data-testid="content-kind" value={genKind} onChange={(e) => setGenKind(e.target.value)}
              style={{ flex: "0 0 auto", maxWidth: 140, fontSize: 13 }}>
              <option value="instagram">Instagram</option>
              <option value="tiktok">TikTok</option>
              <option value="x">X thread</option>
            </select>
            <button className="btn-gold" data-testid="content-generate-btn" onClick={generateDraftNow} disabled={draftsBusy}
              style={{ padding: "8px 14px", fontSize: 13 }}>
              {draftsBusy ? "Writing…" : "✨ Generate one now"}
            </button>
          </div>

          {drafts.length === 0 && (
            <div style={{ padding: 16, textAlign: "center", color: "var(--text-muted)", fontSize: 13, border: "1px dashed var(--line)", borderRadius: 8 }}>
              {draftFilter === "draft"
                ? "Queue is empty. Fresh drafts land here at 06:00 UTC daily — or tap ✨ Generate one now."
                : `No ${draftFilter} drafts yet.`}
            </div>
          )}

          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {drafts.map((d) => (
              <div key={d.id} data-testid={`content-draft-${d.id}`} style={{
                padding: 12, background: "var(--bg)", borderRadius: 10,
                border: `1px solid ${d.status === "approved" ? "#16a34a" : d.status === "rejected" ? "#374151" : "var(--gold-deep)"}`,
              }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6, gap: 8, flexWrap: "wrap" }}>
                  <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
                    <span style={{ fontSize: 10, padding: "2px 6px", borderRadius: 4, background: "var(--gold)", color: "#1a1300", fontWeight: 700, textTransform: "uppercase" }}>
                      {d.kind}
                    </span>
                    <span style={{ fontSize: 10, color: "var(--text-muted)" }}>
                      {d.topic.length > 60 ? d.topic.slice(0, 60) + "…" : d.topic}
                    </span>
                    <span style={{ fontSize: 10, padding: "2px 6px", borderRadius: 4,
                      background: d.status === "approved" ? "rgba(34,197,94,0.15)" : d.status === "rejected" ? "rgba(107,114,128,0.15)" : "rgba(247,201,72,0.15)",
                      color: d.status === "approved" ? "#86efac" : d.status === "rejected" ? "var(--text-muted)" : "var(--gold)",
                      fontWeight: 700,
                    }}>
                      {d.status}
                    </span>
                  </div>
                  <span style={{ fontSize: 10, color: "var(--text-muted)" }}>
                    {new Date(d.created_at).toLocaleString("en-GB", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}
                  </span>
                </div>

                {d.headline && (
                  <div style={{ fontSize: 14, fontWeight: 700, color: "var(--gold-soft)", marginBottom: 6, lineHeight: 1.4 }}>
                    {d.headline}
                  </div>
                )}
                <div style={{ fontSize: 13, color: "var(--text)", whiteSpace: "pre-wrap", lineHeight: 1.5, marginBottom: 8 }}>
                  {d.body}
                </div>
                {d.hashtags && d.hashtags.length > 0 && (
                  <div style={{ fontSize: 11, color: "#60a5fa", marginBottom: 10 }}>
                    {d.hashtags.map(h => `#${h}`).join(" ")}
                  </div>
                )}

                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  {d.status !== "approved" && (
                    <button data-testid={`content-approve-${d.id}`} className="btn-gold"
                      onClick={() => patchDraft(d.id, { status: "approved" })}
                      style={{ padding: "6px 10px", fontSize: 12 }}>✓ Approve</button>
                  )}
                  <button data-testid={`content-copy-${d.id}`}
                    onClick={() => copyDraft(d)}
                    style={{ padding: "6px 10px", fontSize: 12, background: "transparent", color: "var(--text)", border: "1px solid var(--line)", borderRadius: 6, cursor: "pointer" }}>
                    📋 Copy
                  </button>
                  {d.status === "approved" && (
                    <button data-testid={`content-publish-${d.id}`}
                      onClick={() => patchDraft(d.id, { status: "published" })}
                      style={{ padding: "6px 10px", fontSize: 12, background: "transparent", color: "#86efac", border: "1px solid #16a34a", borderRadius: 6, cursor: "pointer" }}>
                      Mark as posted
                    </button>
                  )}
                  {d.status !== "rejected" && d.status !== "published" && (
                    <button data-testid={`content-reject-${d.id}`}
                      onClick={() => patchDraft(d.id, { status: "rejected" })}
                      style={{ padding: "6px 10px", fontSize: 12, background: "transparent", color: "var(--text-muted)", border: "1px solid var(--line)", borderRadius: 6, cursor: "pointer" }}>
                      Skip
                    </button>
                  )}
                  <button data-testid={`content-delete-${d.id}`}
                    onClick={() => deleteDraft(d.id)}
                    style={{ padding: "6px 10px", fontSize: 12, background: "transparent", color: "var(--danger)", border: "1px solid var(--line)", borderRadius: 6, cursor: "pointer", marginLeft: "auto" }}>
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        </Section>

        {/* 💷 #7 CASH FLOW FORECAST */}
        {cashFlow && (
          <Section title="💷 Cash flow forecast (next 30 days)">
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(160px,1fr))", gap: 10 }}>
              <Kpi label="Projected income" value={fmtGbp(cashFlow.projected_income_30d_gbp)} accent="good" />
              <Kpi label="Recurring costs" value={fmtGbp(cashFlow.monthly_recurring_costs_gbp)} accent="warn" />
              <Kpi label="Partner payouts" value={fmtGbp(cashFlow.partner_payouts_30d_gbp)} accent="warn" />
              <Kpi label="Deadline costs" value={fmtGbp(cashFlow.deadline_costs_30d_gbp)} accent="warn" />
              <Kpi label="Net 30d" value={fmtGbp(cashFlow.net_30d_gbp)} accent={cashFlow.net_30d_gbp >= 0 ? "good" : "warn"} />
            </div>
            {cashFlow.deadline_items.length > 0 && (
              <div style={{ marginTop: 10, fontSize: 12, color: "var(--text-muted)" }}>
                Deadline outgoings: {cashFlow.deadline_items.map(d => `${d.title} (£${d.amount_gbp})`).join(" · ")}
              </div>
            )}
          </Section>
        )}

        {/* 🗣 #5 TOP LEX TOPICS */}
        {topics && topics.topics.length > 0 && (
          <Section title={`🗣 Top Lex topics (last ${topics.days}d · ${topics.total_chats} chats)`}>
            {topics.topics.slice(0, 10).map(t => (
              <div key={t.category} style={{ padding: "6px 0", borderBottom: "1px solid var(--line)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13 }}>
                  <span style={{ color: "var(--text)", textTransform: "capitalize" }}>{t.category.replace(/_/g, " ")}</span>
                  <span style={{ color: "var(--gold)" }}>{t.count} chats · {t.unique_users} users · {t.pct}%</span>
                </div>
                <div style={{ height: 4, background: "var(--bg)", borderRadius: 2, marginTop: 4, overflow: "hidden" }}>
                  <div style={{ width: `${t.pct}%`, height: "100%", background: "var(--gold)" }} />
                </div>
              </div>
            ))}
          </Section>
        )}

        {/* 🔧 #8 QUICK ACTIONS — broadcast email */}
        <Section title="🔧 Quick actions">
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button className="btn-gold" data-testid="broadcast-toggle" onClick={() => setShowBroadcast(v => !v)} style={{ padding: "8px 14px", fontSize: 13 }}>
              📧 {showBroadcast ? "Close composer" : "Broadcast email"}
            </button>
            <span style={{ fontSize: 11, color: "var(--text-muted)", alignSelf: "center" }}>
              Use lookup above to refund / lock a specific user.
            </span>
          </div>
          {showBroadcast && (
            <div style={{ marginTop: 12, padding: 12, background: "var(--bg)", borderRadius: 8, border: "1px solid var(--gold-deep)" }}>
              <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
                <select className="input" data-testid="broadcast-audience" value={bcast.audience} onChange={(e) => setBcast({ ...bcast, audience: e.target.value })} style={{ flex: 1 }}>
                  <option value="all">All users</option>
                  <option value="paying">Paying users only</option>
                  <option value="free">Free users only</option>
                  <option value="partner">A specific partner's referrals</option>
                </select>
                {bcast.audience === "partner" && (
                  <input className="input" placeholder="Partner code (e.g. LAMBETH-CAB)" value={bcast.partner_code}
                    onChange={(e) => setBcast({ ...bcast, partner_code: e.target.value })} style={{ flex: 1 }} />
                )}
              </div>
              <input className="input" data-testid="broadcast-subject" placeholder="Subject line" value={bcast.subject}
                onChange={(e) => setBcast({ ...bcast, subject: e.target.value })} style={{ marginBottom: 8 }} />
              <textarea className="input" data-testid="broadcast-body" rows={6} placeholder="HTML body (use <b>, <p>, <a href=...>)"
                value={bcast.body_html} onChange={(e) => setBcast({ ...bcast, body_html: e.target.value })} />
              <button className="btn-gold" data-testid="broadcast-send" disabled={!bcast.subject || !bcast.body_html}
                onClick={async () => {
                  const ok = await aaConfirm(`Send to ${bcast.audience} audience? This is rate-limited to 1/hour.`);
                  if (!ok) return;
                  try {
                    const { data: r } = await api.post("/founder/broadcast", bcast);
                    aaToast(`Sent to ${r.sent} users (${r.failed} failed)`, "success");
                    setShowBroadcast(false);
                    setBcast({ audience: "all", partner_code: "", subject: "", body_html: "" });
                  } catch (e) {
                    aaToast(e?.response?.data?.detail || "Broadcast failed", "error");
                  }
                }}
                style={{ marginTop: 8, width: "100%" }}>Send broadcast</button>
            </div>
          )}
        </Section>

        {/* 💷 #4 VAT THRESHOLD TRACKER */}
        {vat && (
          <Section title="💷 VAT threshold tracker">
            <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
              <div>
                <div style={{ fontSize: 13, color: "var(--text-muted)" }}>Rolling 12-month revenue</div>
                <div style={{ fontFamily: "Cinzel, serif", fontSize: 28, color: vat.must_register_now ? "var(--danger)" : vat.warn ? "var(--gold)" : "#86efac", fontWeight: 700 }}>
                  {fmtGbp(vat.rolling_12_month_revenue_gbp)} <span style={{ fontSize: 14, color: "var(--text-muted)", fontWeight: 400 }}>/ {fmtGbp(vat.vat_threshold_gbp)}</span>
                </div>
                <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                  {vat.percent_of_threshold}% of UK VAT threshold · headroom {fmtGbp(vat.headroom_gbp)}
                </div>
              </div>
            </div>
            <div style={{ marginTop: 10, height: 8, background: "var(--bg)", borderRadius: 4, overflow: "hidden" }}>
              <div style={{ width: `${Math.min(100, vat.percent_of_threshold)}%`, height: "100%", background: vat.must_register_now ? "var(--danger)" : vat.warn ? "var(--gold)" : "#22c55e", transition: "width 0.5s" }} />
            </div>
            <div style={{ marginTop: 10, padding: 10, borderRadius: 8, background: vat.must_register_now ? "rgba(220,38,38,0.1)" : vat.warn ? "rgba(247,201,72,0.08)" : "rgba(34,197,94,0.06)", border: `1px solid ${vat.must_register_now ? "var(--danger)" : vat.warn ? "var(--gold-deep)" : "rgba(34,197,94,0.3)"}`, fontSize: 13, color: "var(--text)" }}>
              {vat.advice}
            </div>
          </Section>
        )}

        {/* ⚠️ #2 AT-RISK SUBSCRIPTIONS */}
        {atRisk && (
          <Section title="⚠️ At-risk subscriptions">
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(150px,1fr))", gap: 10, marginBottom: 12 }}>
              <Kpi label="Failed payments" value={atRisk.counts.failed_payments} accent={atRisk.counts.failed_payments > 0 ? "warn" : "neutral"} />
              <Kpi label="Trial ending 3d" value={atRisk.counts.trial_ending_3d} accent={atRisk.counts.trial_ending_3d > 0 ? "warn" : "neutral"} />
              <Kpi label="Cancelling" value={atRisk.counts.cancelling} accent={atRisk.counts.cancelling > 0 ? "warn" : "neutral"} />
              <Kpi label="Renewing 7d" value={atRisk.counts.renewing_7d} />
            </div>
            {atRisk.failed_payments.length > 0 && (
              <div style={{ marginTop: 12 }}>
                <div style={{ fontSize: 12, color: "var(--danger)", fontWeight: 700, marginBottom: 6 }}>🚨 Failed payments — action needed</div>
                {atRisk.failed_payments.slice(0, 5).map(u => (
                  <div key={u.email} style={{ padding: "6px 0", borderBottom: "1px solid var(--line)", display: "flex", justifyContent: "space-between", fontSize: 13 }}>
                    <span style={{ color: "var(--text)" }}>{u.email}</span>
                    <span style={{ color: "var(--text-muted)" }}>{u.tier}</span>
                  </div>
                ))}
              </div>
            )}
            {atRisk.cancelling_at_period_end.length > 0 && (
              <div style={{ marginTop: 12 }}>
                <div style={{ fontSize: 12, color: "var(--gold)", fontWeight: 700, marginBottom: 6 }}>🛑 Cancelling at period end</div>
                {atRisk.cancelling_at_period_end.slice(0, 5).map(u => (
                  <div key={u.email} style={{ padding: "6px 0", borderBottom: "1px solid var(--line)", display: "flex", justifyContent: "space-between", fontSize: 13 }}>
                    <span style={{ color: "var(--text)" }}>{u.email}</span>
                    <span style={{ color: "var(--text-muted)" }}>{u.tier} · renews {(u.subscription_current_period_end || "").slice(0, 10)}</span>
                  </div>
                ))}
              </div>
            )}
            {(atRisk.counts.failed_payments + atRisk.counts.cancelling + atRisk.counts.trial_ending_3d === 0) && (
              <Empty>No churn signals this week. ✨</Empty>
            )}
          </Section>
        )}

        {/* 🔎 #1 USER LOOKUP */}
        <Section title="🔎 User lookup">
          <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
            <input
              className="input"
              data-testid="founder-lookup-input"
              placeholder="Search email (≥ 3 chars)…"
              value={lookupQ}
              onChange={(e) => setLookupQ(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") runLookup(); }}
              style={{ flex: 1 }}
            />
            <button className="btn-gold" data-testid="founder-lookup-btn" onClick={runLookup} disabled={lookupBusy || lookupQ.trim().length < 3}>
              {lookupBusy ? <span className="spinner" /> : "Find"}
            </button>
          </div>
          {lookupRes && (
            lookupRes.count === 0 ? (
              <Empty>No users matching "{lookupQ}"</Empty>
            ) : (
              <div>
                {lookupRes.users.map(u => (
                  <div key={u.id} style={{ padding: 10, background: "var(--bg)", borderRadius: 8, marginBottom: 8, fontSize: 13 }}>
                    <div style={{ color: "var(--gold)", fontWeight: 700 }}>{u.email}</div>
                    <div style={{ color: "var(--text-muted)", fontSize: 12, marginTop: 2 }}>
                      <b>{u.tier || "—"}</b> · {u.subscription_status || "no sub"} · {u.country || "—"}/{u.jurisdiction || "—"} ·
                      {u.partner_code ? <span style={{ color: "var(--gold)" }}> 🤝 {u.partner_code}</span> : ""}
                      &nbsp;· joined {(u.created_at || "").slice(0, 10)}
                    </div>
                    <div style={{ color: "var(--text-dim)", fontSize: 12, marginTop: 2 }}>
                      {u.conversation_count} chats · {u.case_count} case files
                    </div>
                  </div>
                ))}
              </div>
            )
          )}
        </Section>

        {/* 📰 #3 RECENT ACTIVITY FEED */}
        {activity && (
          <Section title="📰 Recent activity (last 24h, excludes test accounts)">
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(280px,1fr))", gap: 16 }}>
              <div>
                <div style={{ fontSize: 12, fontWeight: 700, color: "var(--gold)", marginBottom: 6 }}>✨ Recent signups</div>
                {activity.recent_signups.length === 0
                  ? <Empty>No new signups recently.</Empty>
                  : activity.recent_signups.slice(0, 8).map(s => (
                    <div key={s.email + s.created_at} style={{ padding: "6px 0", borderBottom: "1px solid var(--line)", fontSize: 12 }}>
                      <div style={{ color: "var(--text)" }}>{s.email}</div>
                      <div style={{ color: "var(--text-muted)", fontSize: 11 }}>
                        {s.tier || "free"} · {s.country || "?"} · {(s.created_at || "").slice(0, 16).replace("T", " ")}
                        {s.partner_code ? <span style={{ color: "var(--gold)" }}> · 🤝 {s.partner_code}</span> : ""}
                      </div>
                    </div>
                  ))
                }
              </div>
              <div>
                <div style={{ fontSize: 12, fontWeight: 700, color: "var(--gold)", marginBottom: 6 }}>💰 Active paying</div>
                {activity.recent_paying.length === 0
                  ? <Empty>No paying users yet — keep going.</Empty>
                  : activity.recent_paying.slice(0, 8).map(p => (
                    <div key={p.email + p.tier} style={{ padding: "6px 0", borderBottom: "1px solid var(--line)", fontSize: 12 }}>
                      <div style={{ color: "var(--text)" }}>{p.email}</div>
                      <div style={{ color: "var(--text-muted)", fontSize: 11 }}>
                        {p.tier} · {p.subscription_status}
                      </div>
                    </div>
                  ))
                }
              </div>
            </div>
          </Section>
        )}

        {/* DEADLINES */}
        <Section title="📅 Critical deadlines">
          {(data?.deadlines || []).length === 0 ? (
            <Empty>No upcoming deadlines</Empty>
          ) : (
            <ul style={{ listStyle: "none", padding: 0 }}>
              {data.deadlines.map(d => {
                const days = daysUntil(d.due_date);
                const colour = days != null && days < 14 ? "var(--danger)" : days < 60 ? "var(--gold)" : "var(--text-muted)";
                return (
                  <li key={d.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "10px 0", borderBottom: "1px solid var(--line)" }}>
                    <div>
                      <div style={{ color: "var(--text)", fontWeight: 600 }}>{d.title}</div>
                      <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                        Due {d.due_date}{d.amount_gbp ? ` · ${fmtGbp(d.amount_gbp)}` : ""}
                        {d.action ? ` · ${d.action}` : ""}
                      </div>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      {days != null && <span style={{ color: colour, fontSize: 12, fontWeight: 700 }}>{days}d</span>}
                      <button className="btn-ghost" data-testid={`deadline-done-${d.id}`} onClick={() => markDone(d.id)} style={{ padding: "4px 10px", fontSize: 11 }}>Done</button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Section>

        {/* BUSINESS RELATIONSHIPS */}
        <Section title="🤝 Business relationships">
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr style={{ background: "var(--bg-card)", color: "var(--gold)" }}>
                  <th style={{ padding: "8px 10px", textAlign: "left" }}>Service</th>
                  <th style={{ padding: "8px 10px", textAlign: "left" }}>Category</th>
                  <th style={{ padding: "8px 10px", textAlign: "right" }}>Monthly £</th>
                  <th style={{ padding: "8px 10px", textAlign: "left" }}>Renewal</th>
                  <th style={{ padding: "8px 10px", textAlign: "left" }}>Status</th>
                </tr>
              </thead>
              <tbody>
                {(data?.business_relationships || []).map(r => (
                  <tr key={r.id} style={{ borderBottom: "1px solid var(--line)" }}>
                    <td style={{ padding: "8px 10px" }}>
                      {r.login_url
                        ? <a href={r.login_url} target="_blank" rel="noreferrer" style={{ color: "var(--gold)" }}>{r.name}</a>
                        : r.name}
                    </td>
                    <td style={{ padding: "8px 10px", color: "var(--text-muted)" }}>{r.category}</td>
                    <td style={{ padding: "8px 10px", textAlign: "right", color: "var(--text)" }}>{r.monthly_cost_gbp != null ? fmtGbp(r.monthly_cost_gbp) : "—"}</td>
                    <td style={{ padding: "8px 10px", color: "var(--text-muted)" }}>{r.renewal_date || "—"}</td>
                    <td style={{ padding: "8px 10px" }}>
                      <span style={{ padding: "2px 8px", borderRadius: 999, fontSize: 11,
                                     background: r.status === "active" ? "rgba(34,197,94,0.12)" : "rgba(247,201,72,0.12)",
                                     color: r.status === "active" ? "#86efac" : "var(--gold)" }}>
                        {r.status || "—"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>

        {/* VAULT */}
        <Section title="📁 Vault">
          <ul style={{ listStyle: "none", padding: 0 }}>
            {(data?.vault_docs || []).map(d => (
              <li key={d.url} style={{ padding: "8px 0", borderBottom: "1px solid var(--line)" }}>
                <a href={d.url} target="_blank" rel="noreferrer" style={{ color: "var(--gold)" }}>
                  📄 {d.name}
                </a>
              </li>
            ))}
          </ul>
        </Section>

        {/* DIARY */}
        <Section title="📓 Owner's diary">
          <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
            <input
              className="input"
              data-testid="diary-input"
              placeholder="Log a decision, deal, or note…"
              value={diaryNote}
              onChange={(e) => setDiaryNote(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") addDiary(); }}
              style={{ flex: 1 }}
            />
            <button className="btn-gold" data-testid="diary-add-btn" onClick={addDiary} disabled={!diaryNote.trim()}>Add</button>
          </div>
          {(data?.diary || []).length === 0 ? (
            <Empty>No diary entries yet. Use this as your founder's decision log.</Empty>
          ) : (
            <ul style={{ listStyle: "none", padding: 0 }}>
              {data.diary.map(e => (
                <li key={e.id} style={{ padding: "8px 0", borderBottom: "1px solid var(--line)" }}>
                  <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{(e.ts || "").slice(0, 16).replace("T", " ")}</div>
                  <div style={{ color: "var(--text)" }}>{e.note}</div>
                </li>
              ))}
            </ul>
          )}
        </Section>

        {/* RUNBOOK */}
        <Section title="🆘 Bus-factor runbook">
          <div style={{ background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", padding: 14, borderRadius: 10, fontSize: 13, color: "var(--text-dim)", lineHeight: 1.7 }}>
            <strong style={{ color: "var(--gold)" }}>If something happens to me, anyone reading this needs:</strong>
            <ul style={{ paddingLeft: 20, marginTop: 8 }}>
              <li>Companies House: log in with credentials in 1Password → Company 16612244</li>
              <li>Domain (aiadvocate.co.uk): Cloudflare account — registrar TBC, see Cloudflare dashboard</li>
              <li>Production code: Emergent — log in as samuel.malick@aiadvocate.co.uk</li>
              <li>Stripe: dashboard.stripe.com — pause subscriptions to avoid further billing</li>
              <li>Customer notifications: send via Resend with template "service-paused"</li>
              <li>Accountant contact: [add contact details]</li>
              <li>ICO contact: 0303 123 1113 if a data breach must be reported within 72h</li>
            </ul>
          </div>
        </Section>
      </div>
    </div>
  );
}

// Tiny helper components for FounderPage
function Section({ title, children }) {
  return (
    <div style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 18, marginBottom: 16 }}>
      <h2 style={{ color: "var(--gold)", fontSize: 16, marginBottom: 12 }}>{title}</h2>
      {children}
    </div>
  );
}
function Kpi({ label, value, accent }) {
  const colour = accent === "good" ? "#86efac" : accent === "warn" ? "#fbbf24" : "var(--text)";
  return (
    <div style={{ background: "var(--bg)", border: "1px solid var(--line)", borderRadius: 10, padding: 12 }}>
      <div style={{ fontSize: 11, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: 0.5 }}>{label}</div>
      <div style={{ fontSize: 22, color: colour, fontWeight: 800, marginTop: 4 }}>{value}</div>
    </div>
  );
}
function Empty({ children }) {
  return <div style={{ color: "var(--text-muted)", fontSize: 13, padding: 12, textAlign: "center" }}>{children}</div>;
}


// ─────────────────────────────────────────────────────────────────────────────
// 📧 EmailVerifyScreen — shown after signup until the user clicks the link in
// their inbox. Calls /auth/resend-verification to re-send, polls
// /auth/verify-status to detect verification in another tab, and gives the
// user an escape hatch ("wrong email — sign out and try again").
// ─────────────────────────────────────────────────────────────────────────────
function EmailVerifyScreen({ email, onVerified, onCancel }) {
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState("");
  const [cooldown, setCooldown] = useState(0);

  // Poll every 4 seconds — when the user clicks the link in another tab, we
  // detect it here and auto-progress them into the app.
  useEffect(() => {
    if (!email) return;
    let cancelled = false;
    const tick = async () => {
      try {
        const r = await api.get(`/auth/verify-status?email=${encodeURIComponent(email)}`);
        if (!cancelled && r.data?.verified) onVerified?.();
      } catch { /* swallow — network blip is fine */ }
    };
    const id = setInterval(tick, 4000);
    tick();
    return () => { cancelled = true; clearInterval(id); };
  }, [email, onVerified]);

  // Resend-button cooldown (UX hint — backend enforces real rate-limit)
  useEffect(() => {
    if (cooldown <= 0) return;
    const id = setTimeout(() => setCooldown((s) => s - 1), 1000);
    return () => clearTimeout(id);
  }, [cooldown]);

  const resend = async () => {
    if (busy || cooldown > 0) return;
    setBusy(true); setError(""); setSent(false);
    try {
      await api.post("/auth/resend-verification", { email });
      setSent(true);
      setCooldown(30);
    } catch (e) {
      setError(e?.response?.data?.detail || "Could not resend. Try again in a moment.");
    } finally { setBusy(false); }
  };

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg, #0a0a0a)", color: "var(--text, #e6e6e6)", display: "flex", alignItems: "center", justifyContent: "center", padding: "24px 16px" }}>
      <div style={{ maxWidth: 480, width: "100%", background: "var(--card, #14130c)", border: "1px solid var(--line, #2a2a2a)", borderRadius: 16, padding: "32px 26px", textAlign: "center" }} data-testid="email-verify-screen">
        <div style={{ fontSize: 44, marginBottom: 12 }}>📧</div>
        <h1 style={{ fontSize: 22, color: "var(--gold, #f7c948)", margin: "0 0 10px 0", fontWeight: 700 }}>Check your email</h1>
        <p style={{ fontSize: 14, color: "var(--text-muted, #9a9a9a)", lineHeight: 1.6, margin: "0 0 18px 0" }}>
          We've sent a one-click verification link to:
        </p>
        <p style={{ fontSize: 15, fontWeight: 600, color: "var(--gold, #f7c948)", marginBottom: 24, wordBreak: "break-all" }} data-testid="verify-email-address">
          {email || "your email"}
        </p>
        <p style={{ fontSize: 13, color: "var(--text-muted, #9a9a9a)", lineHeight: 1.6, marginBottom: 22 }}>
          Tap the button in that email to unlock your AI Advocate account.
          This screen will update automatically the moment you do.
        </p>

        {sent && (
          <div style={{ background: "rgba(247,201,72,0.08)", border: "1px solid rgba(247,201,72,0.3)", borderRadius: 8, padding: "10px 12px", marginBottom: 14, fontSize: 13, color: "#f7c948" }} data-testid="verify-resend-success">
            ✓ A fresh verification link has been sent.
          </div>
        )}
        {error && (
          <div style={{ background: "rgba(220,38,38,0.08)", border: "1px solid rgba(220,38,38,0.4)", borderRadius: 8, padding: "10px 12px", marginBottom: 14, fontSize: 13, color: "#fca5a5" }} data-testid="verify-resend-error">
            {error}
          </div>
        )}

        <button
          onClick={resend}
          disabled={busy || cooldown > 0}
          data-testid="verify-resend-btn"
          style={{
            width: "100%", padding: "12px 18px", borderRadius: 8, border: "1px solid var(--gold, #f7c948)",
            background: "transparent", color: "var(--gold, #f7c948)", fontWeight: 600, fontSize: 14,
            cursor: (busy || cooldown > 0) ? "not-allowed" : "pointer", opacity: (busy || cooldown > 0) ? 0.5 : 1, marginBottom: 10,
          }}
        >
          {busy ? "Sending…" : cooldown > 0 ? `Resend (${cooldown}s)` : "Resend verification email"}
        </button>

        <button
          onClick={onCancel}
          data-testid="verify-cancel-btn"
          style={{
            width: "100%", padding: "10px 14px", borderRadius: 8, border: "1px solid var(--line, #2a2a2a)",
            background: "transparent", color: "var(--text-muted, #9a9a9a)", fontSize: 13, cursor: "pointer",
          }}
        >
          Wrong email? Sign out and try again
        </button>

        <p style={{ fontSize: 11, color: "var(--text-muted, #6b6b6b)", marginTop: 22, lineHeight: 1.5 }}>
          Can't find the email? Check your spam folder, or try a different email if this one was typed wrong.
        </p>
      </div>
    </div>
  );
}


function App() {
  // Public magic-link pages — bypass auth/marketing entirely. Captured BEFORE
  // hooks but rendered AFTER all hooks to respect rules-of-hooks.
  const _isWitnessPath = typeof window !== "undefined" && window.location.pathname.startsWith("/witness/");
  const _isEvidencePath = typeof window !== "undefined" && window.location.pathname.startsWith("/evidence/");

  const [lang, setLang] = useState(localStorage.getItem("aa_lang") || "en-GB");
  const [country, setCountry] = useState(localStorage.getItem("aa_country") || "GB");
  const [step, setStep] = useState("loading"); // loading | lang | terms | auth | app
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem("aa_token"));
  // Splash plays once per browser-tab session (not on every screen change)
  const [showSplash, setShowSplash] = useState(() => !sessionStorage.getItem("aa_splash_seen"));

  // 📱 iOS keyboard fix — track visualViewport height and publish it as `--vvh`
  // CSS variable so `.modal-bg` shrinks when the software keyboard opens,
  // preventing the chat input from being hidden behind the keyboard on iPhone.
  // ALSO attaches Capacitor Keyboard plugin listeners on iOS/Android native so
  // we get the exact keyboard height from the OS (WKWebView's visualViewport
  // is unreliable when Capacitor `resize: native` mode isn't fully honoured).
  useEffect(() => {
    const setVvh = () => {
      const vv = window.visualViewport;
      const h = (vv && vv.height) || window.innerHeight;
      document.documentElement.style.setProperty("--vvh", h + "px");
      if (vv) {
        document.documentElement.style.setProperty("--vv-offset-top", (vv.offsetTop || 0) + "px");
      }
    };
    setVvh();
    const vv = window.visualViewport;
    if (vv) {
      vv.addEventListener("resize", setVvh);
      vv.addEventListener("scroll", setVvh);
    }
    window.addEventListener("resize", setVvh);
    window.addEventListener("orientationchange", setVvh);
    const onFocusIn = () => { setTimeout(setVvh, 100); setTimeout(setVvh, 350); };
    document.addEventListener("focusin", onFocusIn);
    document.addEventListener("focusout", onFocusIn);
    // Native Capacitor keyboard listeners — publishes --kb-height on <html>
    let detachKb = () => {};
    (async () => {
      try {
        const mod = await import("@/nativeBridge");
        if (mod.attachKeyboardListeners) detachKb = await mod.attachKeyboardListeners();
      } catch (e) { /* web only — no-op */ }
    })();
    return () => {
      if (vv) {
        vv.removeEventListener("resize", setVvh);
        vv.removeEventListener("scroll", setVvh);
      }
      window.removeEventListener("resize", setVvh);
      window.removeEventListener("orientationchange", setVvh);
      document.removeEventListener("focusin", onFocusIn);
      document.removeEventListener("focusout", onFocusIn);
      try { detachKb(); } catch (e) {}
    };
  }, []);



  // 🌐 Marketing-site routing — these public paths bypass the React app entirely
  // and serve static HTML. We do this in a useEffect (not at render time) so the
  // current path is checked AFTER initial mount but BEFORE any auth bootstrap.
  // - `/`             → marketing landing for unauth, app for authed
  // - `/welcome`      → always marketing landing (so "View landing page" link from
  //                     the app works for logged-in users too)
  // - `/for-firms`    → static B2B landing (founding-firm-pitch.html)
  // - `/sign-in` `/login` → force the auth flow regardless of stored token
  // The "always-static" paths are handled here on mount.
  useEffect(() => {
    const p = (window.location.pathname || "/").replace(/\/+$/, "") || "/";
    if (p.startsWith("/witness/") || p.startsWith("/evidence/")) return; // public magic-link pages
    if (p === "/welcome") { window.location.replace("/welcome.html"); return; }
    if (p === "/for-firms" || p === "/for-law-firms") { window.location.replace("/founding-firm-pitch.html"); return; }
    // 🤝 B2B partner programme landing — councils, CABs, charities, housing assocs
    if (p === "/partners" || p === "/for-organisations" || p === "/for-councils" || p === "/for-charities") {
      window.location.replace("/for-organisations.html"); return;
    }
    // 👁 Founder Single Pane of Glass — handled inside the React app (auth-gated)
    if (p === "/founder") {
      sessionStorage.setItem("aa_skip_marketing", "1");
      sessionStorage.setItem("aa_view", "founder");
    }
    // Signal-clear: if user explicitly navigated to /app or /signin, mark a
    // session flag so they never get bounced back to marketing on subsequent
    // re-renders (e.g. after a login redirect).
    if (p === "/app" || p === "/sign-in" || p === "/signin" || p === "/login" || p === "/signup") {
      sessionStorage.setItem("aa_skip_marketing", "1");
    }
    // Unauthenticated visitors at root → marketing landing. We skip this for any
    // sub-path (so /signup, /login, /engage/x, etc. still work) and for users
    // who already have a token (they get the app dashboard as before).
    // 📲 Skip marketing redirect for installed PWA launches (manifest start_url
    // is `/?source=pwa`) and for standalone-display mode (Android PWA / iOS
    // home-screen icon launches). These users want the app, not the landing.
    const params = new URLSearchParams(window.location.search);
    const isPwaLaunch =
      params.get("source") === "pwa" ||
      (typeof window.matchMedia === "function" &&
        (window.matchMedia("(display-mode: standalone)").matches ||
         window.matchMedia("(display-mode: minimal-ui)").matches)) ||
      window.navigator.standalone === true; // iOS Safari home-screen
    if (isPwaLaunch) {
      sessionStorage.setItem("aa_skip_marketing", "1");
    }
    const hasToken = !!localStorage.getItem("aa_token");
    if (p === "/" && !hasToken && !sessionStorage.getItem("aa_skip_marketing")) {
      window.location.replace("/welcome.html");
      return;
    }
  }, []);

  useEffect(() => { localStorage.setItem("aa_lang", lang); document.documentElement.dir = RTL_LANGS.includes(lang) ? "rtl" : "ltr"; document.documentElement.lang = lang; setAutoTranslateLang(lang); }, [lang]);
  useEffect(() => { localStorage.setItem("aa_country", country); }, [country]);

  // Bootstrap
  useEffect(() => {
    if (token) {
      setAuthHeader(token);
      api.get("/auth/me").then(r => {
        setUser(r.data); setSentryUser(r.data); identifyAnalytics(r.data); setLang(r.data.language || lang); setCountry(r.data.country || country); setStep("app");
      })
        .catch(() => { localStorage.removeItem("aa_token"); setToken(null); setStep(localStorage.getItem("aa_terms") ? "auth" : "lang"); });
    } else {
      setStep(localStorage.getItem("aa_terms") ? "auth" : "lang");
    }
  // eslint-disable-next-line
  }, []);

  // 🌍 Auto-jurisdiction detection — once user is loaded, check if they've travelled.
  // We surface a one-tap banner offering to switch their legal jurisdiction. We never
  // silently switch — legal jurisdiction is too important to change without user consent.
  const [jurisdictionPrompt, setJurisdictionPrompt] = useState(null);
  useEffect(() => {
    if (!user) return;
    if (sessionStorage.getItem("aa_jurisdiction_dismissed_this_session")) return;
    api.get("/profile/auto-jurisdiction").then(r => {
      if (r.data?.suggestion) setJurisdictionPrompt(r.data.suggestion);
    }).catch(() => {});
  }, [user?.id]);
  const acceptJurisdictionSwitch = async () => {
    if (!jurisdictionPrompt) return;
    try {
      await api.post("/profile/jurisdiction/accept", { country: jurisdictionPrompt.detected_country });
      setCountry(jurisdictionPrompt.detected_country);
      setUser((u) => u ? { ...u, country: jurisdictionPrompt.detected_country } : u);
      aaToast(`Jurisdiction switched to ${jurisdictionPrompt.detected_country}`, "success");
    } catch (e) { /* no-op */ }
    setJurisdictionPrompt(null);
  };
  const declineJurisdictionSwitch = async () => {
    try { await api.post("/profile/jurisdiction/decline"); } catch (e) { /* no-op */ }
    sessionStorage.setItem("aa_jurisdiction_dismissed_this_session", "1");
    setJurisdictionPrompt(null);
  };

  // 🇬🇧 Non-UK first-launch warning — AI Advocate is trained on UK law.
  // We check the phone's Intl locale + backend detection (via existing jurisdictionPrompt
  // channel) and show a one-time modal so non-UK users know before they rely on answers.
  // Suppress-once via localStorage; never blocks the app.
  const [nonUkWarning, setNonUkWarning] = useState(null);
  useEffect(() => {
    if (!user || step !== "app") return;
    if (localStorage.getItem("aa_uk_scope_ack") === "1") return;
    // Country hint from the phone: navigator.language BCP-47 tag + Intl timezone
    let detected = null;
    try {
      const nav = (navigator.language || "").toUpperCase();
      const region = nav.split("-")[1] || nav.split("_")[1] || "";
      if (region && region.length === 2) detected = region;
      if (!detected) {
        const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
        if (tz.startsWith("Europe/London")) detected = "GB";
        else if (tz.startsWith("America/")) detected = "US";
        else if (tz.startsWith("Europe/Paris")) detected = "FR";
        else if (tz.startsWith("Europe/Dublin")) detected = "IE";
        else if (tz.startsWith("Australia/")) detected = "AU";
      }
    } catch { /* no-op */ }
    if (detected && detected !== "GB" && detected !== "UK") {
      const countryName = COUNTRIES.find(c => c.code === detected)?.name || detected;
      setNonUkWarning({ code: detected, name: countryName });
    }
  }, [user?.id, step]);
  const acknowledgeUkScope = () => {
    localStorage.setItem("aa_uk_scope_ack", "1");
    setNonUkWarning(null);
  };

  // 📱 Hide the native Capacitor splash once React has rendered + auth resolved. No-op on web.
  useEffect(() => {
    if (step !== "loading") { hideSplash().catch(() => {}); }
  }, [step]);

  // Deep-link: /engage/<token> — store the invite token so EngagementsModal can auto-accept it after login
  useEffect(() => {
    const m = (window.location.pathname || "").match(/^\/engage\/([A-Za-z0-9_-]+)/);
    if (m && m[1]) {
      sessionStorage.setItem("aa_pending_invite", m[1]);
      // Replace the URL so the token is no longer visible in the address bar
      try { window.history.replaceState({}, "", "/"); } catch (e) { /* no-op */ }
    }
  }, []);

  // Unlock audio playback on the very first user gesture (any tap anywhere). This is iOS Safari's
  // requirement to allow programmatic audio.play() later (when the wake word triggers TTS).
  useEffect(() => {
    const unlock = () => {
      unlockAudio();
      window.removeEventListener("touchstart", unlock);
      window.removeEventListener("click", unlock);
    };
    window.addEventListener("touchstart", unlock, { once: true });
    window.addEventListener("click", unlock, { once: true });
    return () => {
      window.removeEventListener("touchstart", unlock);
      window.removeEventListener("click", unlock);
    };
  }, []);

  const onAuth = (data) => {
    localStorage.setItem("aa_token", data.access_token); setToken(data.access_token); setAuthHeader(data.access_token);
    setUser(data.user); setSentryUser(data.user); identifyAnalytics(data.user);
    track("user_signed_in");
    // 📧 If signup returned an unverified user, sit them on the verify screen
    // instead of letting them into the app. They have a valid JWT but every
    // protected endpoint will 403 with email_not_verified until they click
    // the link in their inbox.
    if (data.user && data.user.email_verified === false) {
      setVerifyPendingEmail(data.user.email || "");
      setStep("verify-email");
      return;
    }
    setStep("app");
  };
  const onLogout = () => { localStorage.removeItem("aa_token"); clearAllFormDrafts(); setToken(null); setUser(null); setAuthHeader(null); clearSentryUser(); resetAnalytics(); setVerifyPendingEmail(""); setStep("auth"); };

  // 📧 Email-verification state. Drives the EmailVerifyScreen render below.
  const [verifyPendingEmail, setVerifyPendingEmail] = useState("");

  // 📧 If any API call returns 403 + email_not_verified, drop into the verify screen.
  useEffect(() => {
    const handler = (e) => {
      const email = e?.detail?.email || window.__aaVerifyEmail || (user && user.email) || "";
      if (email) setVerifyPendingEmail(email);
      setStep("verify-email");
    };
    window.addEventListener("aa-verify-required", handler);
    return () => window.removeEventListener("aa-verify-required", handler);
  }, [user]);

  // 📧 /verify-email?token=xxx — when the user clicks the link in their email,
  // we land here. Exchange the token for a JWT, store it, and progress to the
  // app (auto-login — no need to re-enter password).
  useEffect(() => {
    if (typeof window === "undefined") return;
    if (!window.location.pathname.startsWith("/verify-email")) return;
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token");
    if (!token) return;
    let cancelled = false;
    (async () => {
      try {
        const { data } = await api.post("/auth/verify-email", { token });
        if (cancelled) return;
        localStorage.setItem("aa_token", data.access_token);
        setToken(data.access_token);
        setAuthHeader(data.access_token);
        setUser(data.user);
        setSentryUser(data.user);
        identifyAnalytics(data.user);
        setVerifyPendingEmail("");
        // Clean the token out of the URL so it can't be replayed.
        window.history.replaceState({}, "", "/app");
        setStep("app");
      } catch (e) {
        if (cancelled) return;
        // Token invalid / expired — drop the user on the verify screen so they
        // can request a fresh link.
        setVerifyPendingEmail("");
        setStep("verify-email");
        window.history.replaceState({}, "", "/app");
      }
    })();
    return () => { cancelled = true; };
  }, []);

  if (step === "loading") return <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center" }}><span className="spinner" /></div>;

  // Public witness/evidence magic-link pages — render after all hooks have been declared
  if (_isWitnessPath) return <WitnessPublicPage />;
  if (_isEvidencePath) return <EvidencePublicPage />;

  return (
    <div className="App app-shell">
      <AAConfirmHost />
      <CookieConsentBanner />
      <PWAInstallPrompt />
      {showSplash && <SplashScreen onDone={() => { sessionStorage.setItem("aa_splash_seen", "1"); setShowSplash(false); }} />}
      {step === "lang" && <LanguagePicker lang={lang} initial={lang} onConfirm={(l) => { setLang(l); setStep("terms"); }} />}
      {step === "terms" && <TermsScreen lang={lang} onAccept={() => { localStorage.setItem("aa_terms", "1"); setStep("auth"); }} onDecline={() => setStep("lang")} onChangeLang={() => setStep("lang")} />}
      {step === "auth" && <AuthScreen lang={lang} country={country} onAuth={onAuth} />}
      {/* 📧 Email-verification gate — sits between signup and dashboard. */}
      {step === "verify-email" && (
        <EmailVerifyScreen
          email={verifyPendingEmail || (user && user.email) || ""}
          onVerified={async () => {
            // The user has clicked the link in another tab (or device).
            // Pull a fresh /auth/me to confirm + load the now-verified user.
            try {
              const r = await api.get("/auth/me");
              setUser(r.data);
              setSentryUser(r.data);
              identifyAnalytics(r.data);
              setVerifyPendingEmail("");
              setStep("app");
            } catch {
              // /auth/me will 403 if somehow still unverified — stay on screen.
            }
          }}
          onCancel={onLogout}
        />
      )}
      {/* 👁 Founder dashboard — auth-gated to founder email, accessed via /founder */}
      {step === "app" && user && sessionStorage.getItem("aa_view") === "founder" && (
        <FounderPage user={user} onClose={() => { sessionStorage.removeItem("aa_view"); window.location.replace("/app"); }} />
      )}
      {step === "app" && user && !showSplash && sessionStorage.getItem("aa_view") !== "founder" && (
        <>
          {jurisdictionPrompt && (() => {
            const detectedName = COUNTRIES.find(c => c.code === jurisdictionPrompt.detected_country)?.name || jurisdictionPrompt.detected_country;
            const currentName = COUNTRIES.find(c => c.code === jurisdictionPrompt.current_country)?.name || jurisdictionPrompt.current_country;
            const detectedCC = (jurisdictionPrompt.detected_country || "").toLowerCase();
            return (
            <div data-testid="jurisdiction-banner" style={{
              position: "sticky", top: 0, zIndex: 9999,
              background: "linear-gradient(135deg, #1a1300 0%, #2a2010 100%)",
              borderBottom: "2px solid #f7c948",
              color: "#f7c948", padding: "12px 16px",
              display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap",
              fontSize: 13.5, lineHeight: 1.4,
              boxShadow: "0 6px 16px rgba(0,0,0,0.35)",
            }}>
              <span style={{ fontSize: 22, lineHeight: 1 }} aria-hidden>✈️</span>
              {detectedCC && <Flag cc={detectedCC} size={20} alt={detectedName} />}
              <span style={{ flex: "1 1 240px", minWidth: 0 }}>
                <strong style={{ color: "#f7c948" }}>
                  It looks like you're in {detectedName}.
                </strong>
                <br/>
                <span style={{ fontSize: 12, color: "#d4af37" }}>
                  Switch Lex to apply {detectedName} law to your questions?{" "}
                  <span style={{ color: "#a89060" }}>
                    (You can always ask Lex about {currentName} law — just say so in your question.)
                  </span>
                </span>
              </span>
              <button data-testid="jurisdiction-accept"
                      onClick={acceptJurisdictionSwitch}
                      style={{
                        background: "#f7c948", color: "#1a1300",
                        border: "none", padding: "8px 14px", borderRadius: 8,
                        fontWeight: 700, cursor: "pointer", fontSize: 13,
                        whiteSpace: "nowrap",
                      }}>
                Switch to {detectedName}
              </button>
              <button data-testid="jurisdiction-decline"
                      onClick={declineJurisdictionSwitch}
                      style={{
                        background: "transparent", color: "#d4af37",
                        border: "1px solid #d4af37", padding: "8px 14px", borderRadius: 8,
                        cursor: "pointer", fontSize: 13, whiteSpace: "nowrap",
                      }}>
                Keep {currentName}
              </button>
            </div>
            );
          })()}
          <Dashboard user={user} lang={lang} country={country} setLang={setLang} setCountry={setCountry} onLogout={onLogout} refreshUser={(u) => setUser(u)} />
        </>
      )}
      {nonUkWarning && (
        <div data-testid="non-uk-warning-modal" className="modal-bg" style={{ zIndex: 10050 }}>
          <div className="modal-card" data-testid="non-uk-warning-card" style={{ maxWidth: 420, padding: 26, textAlign: "center" }}>
            <div style={{ fontSize: 42, marginBottom: 10 }} aria-hidden>🇬🇧</div>
            <h2 className="brand-font gold" style={{ fontSize: 22, marginBottom: 10 }}>
              A quick heads-up
            </h2>
            <p style={{ color: "var(--text)", fontSize: 14.5, lineHeight: 1.55, marginBottom: 14 }}>
              AI Advocate is designed and trained for <strong style={{ color: "var(--gold)" }}>UK law</strong> (England, Wales, Scotland and Northern Ireland).
            </p>
            <p style={{ color: "var(--text-dim)", fontSize: 13.5, lineHeight: 1.55, marginBottom: 18 }}>
              You appear to be in <strong>{nonUkWarning.name}</strong>. Legal answers may not accurately reflect the law where you live — please double-check anything important with a local solicitor.
            </p>
            <button
              data-testid="non-uk-warning-continue"
              className="btn-gold w-full"
              onClick={acknowledgeUkScope}
              style={{ padding: "11px 14px", fontSize: 14, marginBottom: 8 }}
            >
              I understand — continue
            </button>
            <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 6 }}>
              We're expanding to more countries soon.
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ============================== ENGAGEMENTS MODAL (My Solicitor) ==============================
function EngagementsModal({ lang, country, user, onClose }) {
  const [view, setView] = useState("list");          // "list" | "thread"
  const [engagements, setEngagements] = useState([]);
  const [active, setActive] = useState(null);
  const [busy, setBusy] = useState(false);
  const [inviteInput, setInviteInput] = useState("");
  const [err, setErr] = useState("");

  const load = async () => {
    setBusy(true);
    try {
      const { data } = await api.get("/engagements");
      setEngagements(data.engagements || []);
    } catch (e) { setErr("Failed to load."); }
    finally { setBusy(false); }
  };
  useEffect(() => {
    load();
    // Auto-consume any pending invite from a /engage/<token> deep-link
    const pending = sessionStorage.getItem("aa_pending_invite");
    if (pending) {
      sessionStorage.removeItem("aa_pending_invite");
      setInviteInput(pending);
    }
  }, []);

  const extractToken = (s) => {
    s = (s || "").trim();
    const m = s.match(/\/engage\/([A-Za-z0-9_-]+)/);
    return m ? m[1] : s;
  };

  const acceptInvite = async () => {
    const tok = extractToken(inviteInput);
    if (!tok) return;
    setBusy(true); setErr("");
    try {
      await api.post(`/engagements/accept/${tok}`);
      track("engagement_accepted");
      setInviteInput("");
      await load();
    } catch (e) {
      setErr(e?.response?.data?.detail || t(lang, "engInviteInvalid"));
    } finally { setBusy(false); }
  };

  if (view === "thread" && active) {
    return <EngagementThread lang={lang} engagement={active} onBack={() => { setView("list"); setActive(null); load(); }} onClose={onClose} />;
  }

  return (
    <div className="modal-bg" data-testid="engagements-modal">
      <div className="modal-card" style={{ padding: 22, display: "flex", flexDirection: "column" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 16, flexShrink: 0 }}>
          <h2 className="brand-font gold" style={{ fontSize: 22 }}>{t(lang, "mySolicitor")}</h2>
          <button onClick={onClose} data-testid="engagements-close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>

        <div style={{ flex: 1, overflowY: "auto" }}>
          {/* Invite paste box */}
          <div style={{ background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 14, marginBottom: 16 }}>
            <div style={{ fontSize: 12, color: "var(--gold)", fontWeight: 700, marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" }}>
              {t(lang, "engInviteCode")}
            </div>
            <input data-testid="invite-input" value={inviteInput} onChange={(e) => setInviteInput(e.target.value)}
                   placeholder={t(lang, "engPasteCode")}
                   style={{ width: "100%", padding: "10px 12px", background: "#0a0a0a", border: "1px solid var(--line)", borderRadius: 8, color: "var(--text)", fontSize: 13, marginBottom: 8 }} />
            <button data-testid="invite-accept-btn" className="btn-gold" onClick={acceptInvite} disabled={busy || !inviteInput.trim()}
                    style={{ width: "100%", padding: 10, fontSize: 13 }}>
              {t(lang, "engAcceptBtn")}
            </button>
            {err && <div style={{ color: "#fca5a5", fontSize: 12, marginTop: 8 }} data-testid="invite-err">{err}</div>}
          </div>

          {/* Engagements list */}
          {busy && engagements.length === 0 ? (
            <div style={{ textAlign: "center", color: "var(--text-dim)", fontSize: 13, padding: 30 }}>Loading…</div>
          ) : engagements.length === 0 ? (
            <div data-testid="no-engagements" style={{ textAlign: "center", padding: 30, color: "var(--text-dim)" }}>
              <div style={{ color: "var(--gold)", opacity: 0.5, marginBottom: 12 }}><HandshakeIcon size={48} /></div>
              <div style={{ color: "var(--text)", fontWeight: 600, marginBottom: 8 }}>{t(lang, "noEngagementsTitle")}</div>
              <div style={{ fontSize: 12, lineHeight: 1.5 }}>{t(lang, "noEngagementsSub")}</div>
            </div>
          ) : (
            engagements.map(e => (
              <button key={e.id} data-testid={`engagement-${e.id}`} onClick={() => { setActive(e); setView("thread"); }}
                      style={{ display: "block", width: "100%", textAlign: "left", background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 12, padding: 14, marginBottom: 10, cursor: "pointer", color: "var(--text)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 4 }}>
                  <div style={{ fontWeight: 700, color: "var(--gold)", fontSize: 14 }}>{e.firm_name || t(lang, "engInviteSent")}</div>
                  <span style={{ fontSize: 10, fontWeight: 700, textTransform: "uppercase", padding: "2px 8px", borderRadius: 6,
                    background: e.status === "active" ? "rgba(34,197,94,0.15)" : e.status === "closed" ? "rgba(239,68,68,0.12)" : "rgba(247,201,72,0.15)",
                    color: e.status === "active" ? "#86efac" : e.status === "closed" ? "#fca5a5" : "var(--gold)",
                  }}>{t(lang, e.status === "active" ? "engStatusActive" : e.status === "closed" ? "engStatusClosed" : "engStatusInvited")}</span>
                </div>
                <div style={{ fontSize: 12, color: "var(--text-dim)" }}>{t(lang, "engCase")}: {e.matter}</div>
                {e.case_summary && <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4 }}>{e.case_summary.slice(0, 120)}{e.case_summary.length > 120 ? "…" : ""}</div>}
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

function EngagementThread({ lang, engagement, onBack, onClose }) {
  const [messages, setMessages] = useState([]);
  const [files, setFiles] = useState([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [lexOut, setLexOut] = useState("");
  const [showFileShare, setShowFileShare] = useState(false);
  const messagesEndRef = useRef(null);

  const eid = engagement.id;
  const isClosed = engagement.status === "closed";

  const load = async () => {
    try {
      const [m, f] = await Promise.all([
        api.get(`/engagements/${eid}/messages`),
        api.get(`/engagements/${eid}/files`),
      ]);
      setMessages(m.data.messages || []);
      setFiles(f.data.files || []);
    } catch (e) { /* no-op */ }
  };
  useEffect(() => { load(); const t = setInterval(load, 15000); return () => clearInterval(t); }, []);
  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [messages.length]);

  const send = async () => {
    if (!draft.trim() || isClosed) return;
    setBusy(true);
    try {
      await api.post(`/engagements/${eid}/messages`, { body: draft.trim() });
      setDraft(""); setLexOut(""); await load();
    } catch (e) { aaToast(e?.response?.data?.detail || "Failed to send.", "error"); }
    finally { setBusy(false); }
  };

  const askLex = async (kind) => {
    setBusy(true); setLexOut("");
    try {
      const { data } = await api.post(`/engagements/${eid}/lex-assist`, { kind });
      setLexOut(data.output || "");
      if (kind === "draft_reply") setDraft(data.output || "");
    } catch (e) { aaToast("Lex temporarily unavailable. Try again.", "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="engagement-thread">
      <div className="modal-card" style={{ padding: 18, display: "flex", flexDirection: "column" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 12, flexShrink: 0 }}>
          <button onClick={onBack} data-testid="thread-back" style={{ background: "transparent", border: "none", color: "var(--gold)", cursor: "pointer", display: "flex", alignItems: "center", gap: 6 }}>
            <ArrowLeft size={18} /> Back
          </button>
          <div style={{ flex: 1, textAlign: "center", color: "var(--gold)", fontFamily: "Cinzel, serif", fontSize: 14 }}>{engagement.firm_name}</div>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={20} /></button>
        </div>

        <div style={{ fontSize: 11, color: "var(--text-muted)", textAlign: "center", marginBottom: 12, padding: "0 8px" }}>
          🔒 End-to-end encrypted · {engagement.matter} · <span style={{ color: isClosed ? "#fca5a5" : "#86efac" }}>{t(lang, isClosed ? "engStatusClosed" : "engStatusActive")}</span>
        </div>

        <div style={{ flex: 1, overflowY: "auto", padding: "4px 2px" }}>
          {messages.length === 0 ? (
            <div style={{ textAlign: "center", color: "var(--text-dim)", fontSize: 12, padding: 30 }}>{t(lang, "engThreadEmpty")}</div>
          ) : (
            messages.map(m => (
              <div key={m.id} data-testid={`msg-${m.id}`} style={{ display: "flex", justifyContent: m.sender_kind === "client" ? "flex-end" : "flex-start", marginBottom: 10 }}>
                <div style={{
                  maxWidth: "82%", padding: "8px 12px", borderRadius: 14,
                  background: m.sender_kind === "client" ? "linear-gradient(135deg,#d6a017,#b88a1e)" : "var(--bg-card)",
                  border: m.sender_kind === "client" ? "none" : "1px solid var(--line)",
                  color: m.sender_kind === "client" ? "#1a1300" : "var(--text)",
                  fontSize: 13, lineHeight: 1.5, whiteSpace: "pre-wrap",
                }}>
                  {m.body}
                  <div style={{ fontSize: 9, opacity: 0.7, marginTop: 4 }}>
                    {m.sender_kind === "client" ? t(lang, "engSentByYou") : t(lang, "engSentByFirm")} · {new Date(m.created_at).toLocaleString(lang)}
                  </div>
                </div>
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        {files.length > 0 && (
          <div style={{ marginTop: 8, marginBottom: 6, padding: "8px 10px", background: "rgba(247,201,72,0.05)", border: "1px solid var(--gold-deep)", borderRadius: 10 }}>
            <div style={{ fontSize: 10, color: "var(--gold)", fontWeight: 700, marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" }}>
              📎 Shared files ({files.length})
            </div>
            {files.slice(0, 3).map(f => (
              <div key={f.id} data-testid={`file-${f.id}`} style={{ fontSize: 12, color: "var(--text)", padding: "3px 0", display: "flex", justifyContent: "space-between" }}>
                <span>{f.title} <span style={{ color: "var(--text-muted)", fontSize: 10 }}>({Math.round(f.size_bytes / 1024)} KB)</span></span>
                <button data-testid={`dl-${f.id}`} onClick={async () => {
                  try {
                    const { data } = await api.get(`/engagements/${eid}/files/${f.id}`);
                    const blob = new Blob([Uint8Array.from(atob(data.file_b64), c => c.charCodeAt(0))], { type: data.mime_type });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement("a"); a.href = url; a.download = f.title; document.body.appendChild(a); a.click();
                    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 500);
                  } catch (e) { aaToast("Failed to download.", "error"); }
                }} style={{ background: "transparent", border: "none", color: "var(--gold)", cursor: "pointer", fontSize: 11 }}>
                  <Download size={12} /> Download
                </button>
              </div>
            ))}
            {files.length > 3 && <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 4 }}>+ {files.length - 3} more</div>}
          </div>
        )}

        {lexOut && (
          <div style={{ marginTop: 6, padding: 10, background: "rgba(247,201,72,0.06)", border: "1px solid var(--gold-deep)", borderRadius: 10 }}>
            <div style={{ fontSize: 10, color: "var(--gold)", fontWeight: 700, marginBottom: 6, textTransform: "uppercase" }}>🤖 Lex</div>
            <div style={{ fontSize: 12, lineHeight: 1.5, whiteSpace: "pre-wrap", color: "var(--text)" }}>{lexOut}</div>
            <button onClick={() => setLexOut("")} style={{ background: "transparent", border: "none", color: "var(--text-dim)", fontSize: 11, marginTop: 6, cursor: "pointer" }}>Dismiss</button>
          </div>
        )}

        {!isClosed && (
          <>
            <div style={{ display: "flex", gap: 8, marginTop: 10, flexShrink: 0 }}>
              <button data-testid="lex-draft-btn" onClick={() => askLex("draft_reply")} disabled={busy}
                      style={{ flex: 1, padding: 8, background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 8, fontSize: 11, cursor: "pointer" }}>
                ✨ {t(lang, "engLexDraft")}
              </button>
              <button data-testid="lex-summary-btn" onClick={() => askLex("summarise")} disabled={busy}
                      style={{ flex: 1, padding: 8, background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 8, fontSize: 11, cursor: "pointer" }}>
                📋 {t(lang, "engLexSummary")}
              </button>
              <button data-testid="share-file-btn" onClick={() => setShowFileShare(true)} disabled={busy}
                      style={{ padding: 8, background: "transparent", border: "1px solid var(--gold-deep)", color: "var(--gold)", borderRadius: 8, fontSize: 11, cursor: "pointer" }}>
                📎
              </button>
            </div>
            <div style={{ display: "flex", gap: 8, marginTop: 10, flexShrink: 0, alignItems: "flex-end" }}>
              <textarea data-testid="thread-input" value={draft} onChange={(e) => setDraft(e.target.value)} rows={2}
                        placeholder={t(lang, "engTypeMsg")}
                        style={{ flex: 1, padding: 10, background: "#0a0a0a", border: "1px solid var(--line)", borderRadius: 10, color: "var(--text)", fontSize: 13, resize: "none" }} />
              <button data-testid="thread-send-btn" className="btn-gold" onClick={send} disabled={busy || !draft.trim()} style={{ padding: "10px 14px", fontSize: 13 }}>
                <Send size={14} />
              </button>
            </div>
          </>
        )}
        {isClosed && (
          <div style={{ textAlign: "center", padding: 12, color: "var(--text-dim)", fontSize: 12, borderTop: "1px solid var(--line)", marginTop: 10 }}>
            This engagement is closed. No new messages can be sent.
          </div>
        )}
      </div>

      {showFileShare && <EngagementFileShare lang={lang} eid={eid} onClose={() => setShowFileShare(false)} onUploaded={async () => { setShowFileShare(false); await load(); }} />}
    </div>
  );
}

function EngagementFileShare({ lang, eid, onClose, onUploaded }) {
  const [file, setFile] = useState(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  const upload = async () => {
    if (!file) return;
    if (file.size > 12 * 1024 * 1024) { aaToast("Max 12MB per file.", "error"); return; }
    setBusy(true);
    try {
      const b64 = await new Promise((res, rej) => {
        const r = new FileReader();
        r.onload = () => res(r.result.split(",")[1]);
        r.onerror = rej; r.readAsDataURL(file);
      });
      await api.post(`/engagements/${eid}/files`, { title: file.name, mime_type: file.type || "application/octet-stream", file_b64: b64, note });
      onUploaded();
    } catch (e) { aaToast(e?.response?.data?.detail || "Upload failed.", "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="modal-bg" data-testid="file-share-modal" style={{ zIndex: 10001 }}>
      <div className="modal-card" style={{ padding: 20, maxHeight: 360 }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 14 }}>
          <h3 className="brand-font gold" style={{ fontSize: 17 }}>{t(lang, "engShareFile")}</h3>
          <button onClick={onClose} style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={20} /></button>
        </div>
        <input type="file" data-testid="file-share-input" onChange={(e) => setFile(e.target.files[0])} style={{ marginBottom: 10, color: "var(--text)", fontSize: 13 }} />
        {file && <div style={{ fontSize: 11, color: "var(--text-dim)", marginBottom: 10 }}>{file.name} ({Math.round(file.size / 1024)} KB)</div>}
        <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} placeholder={t(lang, "engFileNote")}
                  style={{ width: "100%", padding: 10, background: "#0a0a0a", border: "1px solid var(--line)", borderRadius: 8, color: "var(--text)", fontSize: 13, marginBottom: 12 }} />
        <button data-testid="file-share-upload" className="btn-gold w-full" onClick={upload} disabled={busy || !file} style={{ padding: 10 }}>
          {busy ? "Uploading…" : t(lang, "engFileUpload")}
        </button>
        <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 8, textAlign: "center" }}>
          🔒 Encrypted at rest. Only you and your solicitor can access.
        </div>
      </div>
    </div>
  );
}

export default App;


export const SignupStatsLine = ({ stats }) => (
  <div data-testid="signup-stats" style={{ display: "flex", flexWrap: "wrap", gap: "4px 12px", fontSize: 11, color: "var(--text-muted)", marginBottom: 8 }}>
    <span data-testid="signup-stats-genuine"><b style={{ color: "var(--gold)" }}>{stats.genuine}</b> genuine users</span>
    <span data-testid="signup-stats-today">{stats.today} today</span>
    <span data-testid="signup-stats-24h">{stats.last_24h} in 24h</span>
    <span data-testid="signup-stats-7d">{stats.last_7d} in 7 days</span>
    <span data-testid="signup-stats-30d">{stats.last_30d} in 30 days</span>
    <span data-testid="signup-stats-test">{stats.test} test accounts</span>
    <span data-testid="signup-stats-internal">{stats.internal} internal</span>
  </div>
);

export const SignupGroupTabs = ({ group, stats, onChange }) => (
  <div data-testid="signup-group-tabs" style={{ display: "flex", gap: 6, marginBottom: 8 }}>
    {[["genuine", "Genuine"], ["test", "Test"], ["internal", "Internal"]].map(([g, label]) => (
      <button key={g} data-testid={`signup-group-${g}`} onClick={() => onChange(g)}
        style={{ flex: 1, padding: "6px 8px", fontSize: 11, fontWeight: 700, borderRadius: 999, cursor: "pointer",
                 border: "1px solid var(--line)", background: group === g ? "var(--gold)" : "transparent",
                 color: group === g ? "#1a1300" : "var(--text-muted)", transition: "background-color 150ms" }}>
        {label}{stats ? ` (${stats[g]})` : ""}
      </button>
    ))}
  </div>
);
