import React from "react";
import { hx } from "./strings";
import { LADY_JUSTICE_URL, LADY_JUSTICE_SRCSET, LADY_JUSTICE_SIZES } from "./config";
import "./hybrid.css";

export const HybridWelcome = ({ lang, langLabel, langFlag, onStart, onSignIn, onLanguage }) => (
  <div className="hx-welcome hx-root" data-testid="hybrid-welcome">
    <img className="hx-lady" alt="Lady Justice" src="/assets/lady-justice-1024.webp" srcSet={LADY_JUSTICE_SRCSET} sizes={LADY_JUSTICE_SIZES}
      decoding="async" fetchpriority="high" data-testid="hybrid-lady-justice" onError={(e) => { e.currentTarget.srcset = ""; e.currentTarget.src = LADY_JUSTICE_URL; }} />
    <img className="hx-swish" src="/assets/gold-swish.svg" alt="" aria-hidden="true" />
    <div className="hx-welcome-inner">
      <img src="/assets/logo-lockup.png" alt="AI Advocate" className="hx-logo hx-welcome-logo" data-testid="hybrid-welcome-logo" />
      <h1 className="hx-headline hx-serif" data-testid="hybrid-welcome-headline">{hx(lang, "headline")}</h1>
      <p className="hx-wsub">{hx(lang, "welcomeSub")}</p>
      <button className="hx-gbtn" onClick={onStart} data-testid="hybrid-get-started-btn">{hx(lang, "getStarted")}</button>
      <button className="hx-link" onClick={onSignIn} data-testid="hybrid-sign-in-btn">{hx(lang, "haveAccount")} <u>{hx(lang, "signIn")}</u></button>
      <div className="hx-wfoot">
        <button onClick={onLanguage} data-testid="hybrid-welcome-lang-btn" aria-label={hx(lang, "language")} style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>{langFlag} {langLabel} ▾</button>
        <a href="tel:999" style={{ color: "#fca5a5", textDecoration: "none", fontSize: 12 }} data-testid="hybrid-welcome-999">⚠ {hx(lang, "emergencyCall")}</a>
      </div>
    </div>
  </div>
);
