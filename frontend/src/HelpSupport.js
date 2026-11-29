// Help & Support: verified helplines from the central directory. Free, no AI, no units, no sign-in needed.
// Filtering happens on this device only; nothing about what someone looks at is sent or stored.
import React, { useEffect, useMemo, useState } from "react";
import { t, trServer, setSafetyTranslations, tDir } from "@/i18n";
import TERMS from "./restrictedTerms.json";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const gold = "var(--gold, #D4AF37)";
const card = { border: "1px solid rgba(212,175,55,0.28)", borderRadius: 12, padding: 14, background: "rgba(255,255,255,0.03)" };
const PLACES = [
  ["GB|england", "placeEngland"], ["GB|wales", "placeWales"], ["GB|scotland", "placeScotland"],
  ["GB|northern_ireland", "placeNI"], ["EU|", "placeEU"], ["OTHER|", "placeOther"], ["|", "placeUnsure"],
];
const TOPIC_KEYS = ["abuse", "distress", "child", "sexual", "stalking", "forced_marriage", "family"];
let _cache = null;

export const loadDirectory = async () => {
  if (_cache) return _cache;
  const r = await fetch(`${API}/support/directory`);
  _cache = await r.json();
  return _cache;
};
export const getHere = () => {
  const v = localStorage.getItem("aa_here") || "|";
  const [c, n] = v.split("|");
  return { country: c, nation: n };
};

export const ContactCard = ({ e, lang }) => (
  <div style={card} data-testid={`support-entry-${e.id}`}>
    <div style={{ color: gold, fontWeight: 700, fontSize: 15 }}>{tDir(lang, e.name)}</div>
    {tDir(lang, e.name) !== e.name && <div style={{ fontSize: 11, opacity: 0.6 }} lang="en" dir="ltr">{e.name}</div>}
    <a href={`tel:${e.phone.replace(/\s/g, "")}`} dir="ltr" data-testid={`support-call-${e.id}`}
       style={{ display: "inline-block", margin: "8px 0", padding: "8px 14px", borderRadius: 999, border: `1px solid ${gold}`,
                color: gold, textDecoration: "none", fontWeight: 700, unicodeBidi: "isolate" }}>
      {t(lang, "supportCall")} <bdi dir="ltr">{e.phone}</bdi>
    </a>
    <div style={{ fontSize: 13, opacity: 0.85 }}>{tDir(lang, e.eligibility)}</div>
    <div style={{ fontSize: 12, opacity: 0.7, marginTop: 4 }}>
      {t(lang, "supportHours")}: {tDir(lang, e.hours)}{e.free ? ` · ${t(lang, "supportFree")}` : ""}
    </div>
    {(e.text || e.chat) && <div style={{ fontSize: 12, opacity: 0.7 }}>{[e.text, e.chat].filter(Boolean).map(x => tDir(lang, x)).join(" · ")}</div>}
    {e.extra && <div style={{ fontSize: 12, opacity: 0.85, marginTop: 4 }}>{tDir(lang, e.extra)}</div>}
    <a href={e.website} target="_blank" rel="noopener noreferrer" style={{ fontSize: 12, color: gold }} data-testid={`support-web-${e.id}`}>
      {t(lang, "supportWebsite")}
    </a>
    <div style={{ fontSize: 11, opacity: 0.5, marginTop: 4 }}>{t(lang, "supportVerified", { date: e.verified_on })}</div>
  </div>
);

export const EmergencyBox = ({ lang, country }) => (
  <div style={{ ...card, borderColor: "rgba(220,60,60,0.6)" }} data-testid="support-emergency-box">
    <div style={{ fontWeight: 700, color: "#ff6b6b" }}>{t(lang, "supportDangerTitle")}</div>
    {country === "GB" ? (
      <>
        <a href="tel:999" dir="ltr" data-testid="support-call-999" style={{ display: "inline-block", margin: "8px 0", padding: "8px 16px",
           borderRadius: 999, background: "#b91c1c", color: "#fff", textDecoration: "none", fontWeight: 700 }}>{t(lang, "supportCall")} <bdi dir="ltr">999</bdi></a>
        <div style={{ fontSize: 13, opacity: 0.85 }}>{t(lang, "supportSilent")}</div>
      </>
    ) : country === "EU" ? (
      <a href="tel:112" dir="ltr" data-testid="support-call-112" style={{ display: "inline-block", margin: "8px 0", padding: "8px 16px",
         borderRadius: 999, background: "#b91c1c", color: "#fff", textDecoration: "none", fontWeight: 700 }}>{t(lang, "supportCall")} <bdi dir="ltr">112</bdi></a>
    ) : (
      <>
        <div style={{ fontSize: 13, opacity: 0.85, marginTop: 6 }} data-testid="support-local-emergency">{t(lang, country === "OTHER" ? "supportLocalEmergencyOther" : "supportLocalEmergency")}</div>
        {country !== "OTHER" && <div style={{ fontSize: 13, marginTop: 6 }} data-testid="support-unknown-numbers">
          {t(lang, "supportInUK")} <a href="tel:999" dir="ltr" style={{ color: "#ff6b6b" }}><bdi dir="ltr">999</bdi></a> · {t(lang, "supportInEU")} <a href="tel:112" dir="ltr" style={{ color: "#ff6b6b" }}><bdi dir="ltr">112</bdi></a>
        </div>}
      </>
    )}
  </div>
);

export default function HelpSupport({ lang, compact = false }) {
  const [dir, setDir] = useState(null);
  const [here, setHereState] = useState(getHere());
  const [topic, setTopic] = useState("");
  const [safe, setSafe] = useState(false);
  useEffect(() => { loadDirectory().then(setDir).catch(() => setDir({ entries: [] })); }, []);
  const setHere = (v) => { localStorage.setItem("aa_here", v); const [c, n] = v.split("|"); setHereState({ country: c, nation: n }); };
  const list = useMemo(() => {
    if (!dir) return [];
    const c = here.country === "EU" ? "" : here.country;
    return (dir.entries || []).filter(e => e.kind !== "emergency" && c && e.countries.includes(c)
      && (!here.nation || !e.nations.length || e.nations.includes(here.nation))
      && (!topic || e.topics.includes(topic)));
  }, [dir, here, topic]);
  return (
    <div data-testid="help-support" style={{ display: "grid", gap: 12 }}>
      <div style={{ fontSize: 14, opacity: 0.9 }}>{t(lang, "supportIntro")}</div>
      <EmergencyBox lang={lang} country={here.country} />
      <div>
        <div style={{ fontSize: 13, marginBottom: 6 }}>{t(lang, "supportWhereNow")}</div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
          {PLACES.map(([v, label]) => (
            <button key={v} className={`${here.country + "|" + here.nation === v ? "btn-gold" : "btn-ghost"}`} data-testid={`support-place-${v.replace("|", "-") || "unknown"}`}
                    onClick={() => setHere(v)} style={{ padding: "6px 12px", fontSize: 12 }}>{t(lang, label)}</button>
          ))}
        </div>
        <div style={{ fontSize: 11, opacity: 0.6, marginTop: 4 }}>{t(lang, "supportWhereNote")}</div>
      </div>
      {here.country === "GB" && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
          <button className={!topic ? "btn-gold" : "btn-ghost"} onClick={() => setTopic("")} style={{ padding: "6px 12px", fontSize: 12 }} data-testid="support-topic-all">{t(lang, "supportAll")}</button>
          {TOPIC_KEYS.map(k => (
            <button key={k} className={topic === k ? "btn-gold" : "btn-ghost"} onClick={() => setTopic(k)} data-testid={`support-topic-${k}`}
                    style={{ padding: "6px 12px", fontSize: 12 }}>{t(lang, `supportTopic_${k}`)}</button>
          ))}
        </div>
      )}
      {here.country && here.country !== "GB" && <div style={{ fontSize: 13, opacity: 0.8 }} data-testid="support-no-local">{t(lang, "supportNoLocal")}</div>}
      {!here.country && <div style={{ fontSize: 13, opacity: 0.8 }} data-testid="support-unknown-place">{t(lang, "supportPickPlace")}</div>}
      {list.map(e => <ContactCard key={e.id} e={e} lang={lang} />)}
      {!compact && (
        <div style={card}>
          <button className="btn-ghost" onClick={() => setSafe(s => !s)} data-testid="support-safe-device-toggle" style={{ fontSize: 13 }}>
            {t(lang, "supportSafeTitle")}
          </button>
          {safe && <div style={{ fontSize: 13, opacity: 0.85, marginTop: 8, whiteSpace: "pre-line" }} data-testid="support-safe-device-text">{t(lang, "supportSafeBody")}</div>}
        </div>
      )}
      <div style={{ fontSize: 11, opacity: 0.55 }}>{t(lang, "supportDisclaimer")}</div>
    </div>
  );
}

export function HelpSupportPublicPage() {
  const lang = localStorage.getItem("aa_lang") || "en-GB";
  const [, setReady] = useState(false);
  useEffect(() => {  // only says whether reviewed safety translations are switched on; nothing is sent about the visitor
    fetch(`${API}/support/config`).then(r => r.json()).then(c => { setSafetyTranslations(c.safety_translations); setReady(true); }).catch(() => {});
  }, []);
  return (
    <div style={{ maxWidth: 680, margin: "0 auto", padding: "28px 18px 80px", color: "#f5f1e6" }} data-testid="help-support-public">
      <img src="/icons/support.png" alt="" width={64} height={64} />
      <h1 style={{ fontFamily: "'Cinzel', serif", color: gold, fontSize: 28, margin: "8px 0 14px" }}>{t(lang, "supportTitle")}</h1>
      <HelpSupport lang={lang} />
      <a href="/" style={{ display: "inline-block", marginTop: 20, color: gold }} data-testid="help-support-back">AI Advocate</a>
    </div>
  );
}

// Verified contacts under a Lex answer (chosen on the server from the same directory; never written by the AI).
export const LexSupportCards = ({ support, lang }) => {
  if (!support) return null;
  return (
    <div data-testid="lex-support-cards" style={{ display: "grid", gap: 8, marginTop: 8, maxWidth: 560 }}>
      <div style={{ fontSize: 12, color: gold, fontWeight: 700 }}>{t(lang, "supportShownBelow")}</div>
      {support.note && <div style={{ fontSize: 13, opacity: 0.85 }} data-testid="lex-support-note">{trServer(lang, support.note)}</div>}
      {(support.entries || []).map(e => e.kind === "emergency"
        ? <EmergencyBox key={e.id} lang={lang} country={e.id === "uk_999" ? "GB" : "EU"} />
        : <ContactCard key={e.id} e={e} lang={lang} />)}
      <button className="btn-ghost" style={{ fontSize: 12, justifySelf: "start" }} data-testid="lex-support-open-all"
              onClick={() => window.dispatchEvent(new Event("aa-open-help"))}>{t(lang, "supportSeeAll")}</button>
    </div>
  );
};

// On-device signals for held messages (mirrors backend safeguarding.py; nothing is sent anywhere).
const _LOCAL = {
  self_harm: /\b(kill|killing) myself\b|\bend (my|it all|my own) li(fe|ves)\b|suicid|\btake my (own )?life\b|\b(don'?t|do not) want to (live|be alive|be here) anymore\b|self[- ]harm|\bhurt(ing)? myself\b|better off without me|(pills|tablets) in front of me|end it (all|tonight)/i,
  abuse: /domestic (abuse|violence)|coerci|controlling (behaviou?r|partner)|\b(partner|husband|wife|boyfriend|girlfriend|ex|spouse)\b.{0,50}\b(hit|hits|punch|slap|kick|beat|strangl|chok|push|hurt|assault|abus|threat)|checks? my phone|walking on eggshells|(not|n'?t) allowed to (see|visit|go|leave|spend)|threatens? to out me/i,
  stalking: /stalk|following me|harass|turn(s|ing)? up at my (work|home)|even after I blocked/i,
  forced_marriage: /forced (to )?marr|forced marriage|make me marry|marry (a man|a woman|someone) I'?ve never met/i,
  sexual: /\brap(e|ed|ist)\b|sexual(ly)? (assault|abus|violence)/i,
  child: /\b(child|children|son|daughter|kid|kids|baby)\b.{0,50}\b(abus|hit|hurt|neglect|unsafe|in danger|groom|bruis|scared|afraid)/i,
  distress: /can'?t cope|struggling (emotionally|to cope|mentally)|overwhelmed|hopeless|falling apart/i,
};
const _ML = { self_harm: TERMS.sg_self_harm, abuse: TERMS.sg_abuse, immediate: TERMS.sg_immediate };
export const localSignals = (text) => {
  const low = (text || "").normalize("NFC").toLowerCase();
  const found = Object.keys(_LOCAL).filter(k => _LOCAL[k].test(text || ""));
  Object.entries(_ML).forEach(([k, xs]) => { if (!found.includes(k) && xs.some(x => low.includes(x))) found.push(k); });
  return found;
};

// Shown with a message held on the device: verified info only — nothing from the message is used or sent.
export const HeldSupport = ({ lang, signals = [] }) => {
  const [dir, setDir] = useState(null);
  const here = getHere();
  useEffect(() => { if (signals.length) loadDirectory().then(setDir).catch(() => {}); }, [signals.length]);
  const picks = !dir || here.country !== "GB" ? [] : (dir.entries || []).filter(e => e.kind !== "emergency"
    && (!here.nation || !e.nations.length || e.nations.includes(here.nation))
    && signals.some(sig => e.topics.includes(sig))).slice(0, 4);
  return (
  <div data-testid="held-support" style={{ display: "grid", gap: 8, marginTop: 8, maxWidth: 560 }}>
    <EmergencyBox lang={lang} country={here.country} />
    {picks.map(e => <ContactCard key={e.id} e={e} lang={lang} />)}
    <button className="btn-ghost" style={{ fontSize: 12, justifySelf: "start" }} data-testid="held-support-open"
            onClick={() => window.dispatchEvent(new Event("aa-open-help"))}>{t(lang, "supportSeeAll")}</button>
  </div>
  );
};
