// Family Law & Divorce: dedicated section. Short optional questions, then Lex answers in Family mode
// (same Lex 2.0 pipeline: routing, checks, privacy screen, units and confirmation).
import React, { useState } from "react";
import { t } from "@/i18n";
import HelpSupport from "@/HelpSupport";

const gold = "var(--gold, #D4AF37)";
const TOPICS = ["divorce", "children", "maintenance", "finances", "home", "abuse", "agreements", "mediation", "court", "forms"];
const ICONS = { divorce: "family", children: "family", maintenance: "cost", finances: "cost", home: "property", abuse: "emergency", agreements: "contract", mediation: "lawyer", court: "court", forms: "letter" };
const NATIONS = [["england", "England"], ["wales", "Wales"], ["scotland", "Scotland"], ["northern_ireland", "Northern Ireland"], ["other", "other"]];
const STAGES = ["stageThinking", "stageStarted", "stageCourt"];

const Chip = ({ on, onClick, children, testid }) => (
  <button className={on ? "btn-gold" : "btn-ghost"} onClick={onClick} data-testid={testid}
          style={{ padding: "7px 13px", fontSize: 13 }}>{children}</button>
);

export default function FamilyLaw({ lang, onClose, onAsk }) {
  const [topic, setTopic] = useState(null);
  const [nation, setNation] = useState("");
  const [stage, setStage] = useState("");
  const [detail, setDetail] = useState("");

  const ask = () => {
    const parts = [t(lang, `famQ_${topic}`)];
    if (nation) parts.push(`${t(lang, "famWhere")}: ${nation === "other" ? t(lang, "famOther") : NATIONS.find(n => n[0] === nation)[1]}.`);
    if (stage) parts.push(`${t(lang, "famStage")}: ${t(lang, `fam_${stage}`)}.`);
    if (detail.trim()) parts.push(detail.trim());
    onAsk(parts.join("\n"), `${t(lang, "familyLaw")} — ${t(lang, `famT_${topic}`)}`);
  };

  return (
    <div className="modal-bg" data-testid="family-law-modal" onClick={onClose}>
      <div className="modal-card" onClick={e => e.stopPropagation()} style={{ maxWidth: 680, width: "100%", overflowY: "auto", overscrollBehavior: "contain", WebkitOverflowScrolling: "touch", boxSizing: "border-box", padding: "16px 16px calc(16px + env(safe-area-inset-bottom, 0px))" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 10 }}>
          <img src="/icons/family.png" alt="" width={44} height={44} />
          <h2 style={{ fontFamily: "'Cinzel', serif", color: gold, margin: 0, fontSize: 20, flex: 1 }}>{t(lang, "familyLaw")}</h2>
          <button className="btn-ghost" onClick={topic ? () => setTopic(null) : onClose} data-testid="family-back-btn" style={{ flexShrink: 0 }}>
            {topic ? t(lang, "famBack") : "✕"}
          </button>
        </div>
        {!topic && (
          <>
            <div style={{ fontSize: 14, opacity: 0.85, marginBottom: 12 }}>{t(lang, "famIntro")}</div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))", gap: 10 }}>
              {TOPICS.map(k => (
                <button key={k} className="btn-ghost" onClick={() => setTopic(k)} data-testid={`family-topic-${k}`}
                        style={{ textAlign: "left", padding: 12, borderRadius: 12, border: "1px solid rgba(212,175,55,0.3)", display: "flex", gap: 10, alignItems: "center" }}>
                  <img src={`/icons/${ICONS[k]}.png`} alt="" width={36} height={36} loading="eager" decoding="async" style={{ flexShrink: 0 }} data-testid={`family-topic-icon-${k}`} />
                  <div>
                    <div style={{ color: gold, fontWeight: 700 }}>{t(lang, `famT_${k}`)}</div>
                    <div style={{ fontSize: 12, opacity: 0.75, marginTop: 4 }}>{t(lang, `famS_${k}`)}</div>
                  </div>
                </button>
              ))}
              <button className="btn-ghost" onClick={() => setTopic("support")} data-testid="family-topic-support"
                      style={{ textAlign: "left", padding: 12, borderRadius: 12, border: "1px solid rgba(212,175,55,0.55)", display: "flex", gap: 10, alignItems: "center" }}>
                <img src="/icons/support.png" alt="" width={36} height={36} />
                <div>
                  <div style={{ color: gold, fontWeight: 700 }}>{t(lang, "supportTitle")}</div>
                  <div style={{ fontSize: 12, opacity: 0.75, marginTop: 4 }}>{t(lang, "supportIntro")}</div>
                </div>
              </button>
            </div>
          </>
        )}
        {topic === "support" && <HelpSupport lang={lang} />}
        {topic && topic !== "support" && (
          <div style={{ display: "grid", gap: 14 }} data-testid="family-questions">
            <div style={{ color: gold, fontWeight: 700 }}>{t(lang, `famT_${topic}`)}</div>
            {topic === "abuse" && (
              <div style={{ fontSize: 13, padding: 10, borderRadius: 10, border: "1px solid rgba(220,60,60,0.5)" }} data-testid="family-abuse-safety">
                {t(lang, "famAbuseSafety")}{" "}
                <button className="btn-ghost" style={{ fontSize: 12, padding: "4px 10px" }} onClick={() => setTopic("support")} data-testid="family-open-support">{t(lang, "supportTitle")}</button>
              </div>
            )}
            <div>
              <div style={{ fontSize: 13, marginBottom: 6 }}>{t(lang, "famWhereQ")} <span style={{ opacity: 0.6 }}>({t(lang, "famOptional")})</span></div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {NATIONS.map(([v, label]) => <Chip key={v} on={nation === v} onClick={() => setNation(nation === v ? "" : v)} testid={`family-nation-${v}`}>{v === "other" ? t(lang, "famOther") : label}</Chip>)}
              </div>
            </div>
            <div>
              <div style={{ fontSize: 13, marginBottom: 6 }}>{t(lang, "famStageQ")} <span style={{ opacity: 0.6 }}>({t(lang, "famOptional")})</span></div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                {STAGES.map(s => <Chip key={s} on={stage === s} onClick={() => setStage(stage === s ? "" : s)} testid={`family-stage-${s}`}>{t(lang, `fam_${s}`)}</Chip>)}
              </div>
            </div>
            <div>
              <div style={{ fontSize: 13, marginBottom: 6 }}>{t(lang, "famDetailQ")} <span style={{ opacity: 0.6 }}>({t(lang, "famOptional")})</span></div>
              <textarea value={detail} onChange={e => setDetail(e.target.value)} rows={3} data-testid="family-detail-input" maxLength={1200}
                        placeholder={t(lang, "famDetailPh")} style={{ width: "100%", borderRadius: 10, padding: 10, background: "rgba(255,255,255,0.04)", color: "inherit", border: "1px solid rgba(212,175,55,0.3)" }} />
              <div style={{ fontSize: 11, opacity: 0.6, marginTop: 4 }}>{t(lang, "famPrivacyNote")}</div>
            </div>
            <button className="btn-gold" onClick={ask} data-testid="family-ask-btn">{t(lang, "famAsk")}</button>
            <div style={{ fontSize: 11, opacity: 0.55 }}>{t(lang, "famDisclaimer")}</div>
          </div>
        )}
      </div>
    </div>
  );
}
