import React, { useEffect, useState } from "react";
import { FolderOpen, X } from "lucide-react";
import { hx } from "./strings";
import "./hybrid.css";

export const HybridCaseCard = ({ lang, busy, onCreate, onDismiss }) => (
  <div className="hx-case hx-root" data-testid="hybrid-case-card">
    <div className="hx-case-h">
      <FolderOpen size={30} color="#f7c948" aria-hidden />
      <div><strong className="hx-serif" style={{ fontSize: 18 }}>{hx(lang, "organiseTitle")}</strong><small>{hx(lang, "organiseBody")}</small></div>
    </div>
    <button className="hx-gbtn" style={{ marginTop: 12, minHeight: 44, fontSize: 15 }} disabled={busy} onClick={onCreate} data-testid="hybrid-create-case-btn">{busy ? "…" : hx(lang, "createCase")}</button>
    <button className="hx-link" style={{ display: "block", margin: "6px auto 0" }} onClick={onDismiss} data-testid="hybrid-no-case-btn"><u>{hx(lang, "noCase")}</u></button>
  </div>
);

export const HybridCaseNameCard = ({ lang, value, suggesting, onChange, onSave }) => (
  <div className="hx-case hx-root" data-testid="hybrid-case-name-card">
    <strong className="hx-serif" style={{ fontSize: 18, color: "#fefdf8" }}>{hx(lang, "nameCase")}</strong>
    <input className="hx-search" style={{ margin: "10px 0 6px" }} maxLength={60} value={value} onChange={e => onChange(e.target.value)}
      aria-label={hx(lang, "nameCase")} data-testid="hybrid-case-name-input" />
    <small style={{ fontSize: 12, color: "#8f8672", display: "block" }}>{suggesting ? hx(lang, "suggesting") : hx(lang, "nameHint")}</small>
    <button className="hx-gbtn" style={{ marginTop: 10, minHeight: 42, fontSize: 14 }} onClick={onSave} data-testid="hybrid-case-name-save">{hx(lang, "save")}</button>
  </div>
);

const KIND = { document: ["📄", "k_document"], doc: ["📄", "k_document"], evidence: ["🖼", "k_evidence"], photo: ["🖼", "k_media"], video: ["🎞", "k_media"], recording: ["🎙", "k_media"], reminder: ["⏰", "k_reminder"], letter: ["✉", "k_letter"], note: ["📝", "k_note"] };

export const HybridCasePanel = ({ api, lang, caseId, refreshKey, onOpenCase, onClose }) => {
  const [c, setC] = useState(null);
  useEffect(() => { api.get(`/cases/${caseId}`).then(r => setC(r.data)).catch(() => setC(null)); }, [api, caseId, refreshKey]);
  if (!c) return null;
  const counts = {};
  (c.items || []).forEach(it => { const kk = (KIND[it.item_type] || [])[1]; if (kk) counts[kk] = (counts[kk] || 0) + 1; });
  return (
    <aside className="hx-panel hx-root" data-testid="hybrid-case-panel" aria-label={hx(lang, "caseLabel")}>
      <div style={{ display: "flex", alignItems: "center" }}>
        <span style={{ fontSize: 11, letterSpacing: ".16em", color: "#b8892a", textTransform: "uppercase" }}>{hx(lang, "caseLabel")}</span>
        <span style={{ flex: 1 }} />
        <button className="hx-cbtn" aria-label={hx(lang, "close")} onClick={onClose} data-testid="hybrid-case-panel-close"><X size={16} /></button>
      </div>
      <div className="hx-serif" style={{ color: "#f7c948", fontSize: 22, margin: "2px 0 12px" }} data-testid="hybrid-case-panel-name">{c.name}</div>
      {(c.linked_sessions || []).length > 0 && (
        <div className="hx-panel-row" data-testid="hybrid-case-panel-turns"><span>💬</span>{hx(lang, "k_turns")}<em>{(c.linked_sessions || []).reduce((a, s) => a + (s.turn_count || 0), 0)}</em></div>
      )}
      {Object.entries(counts).map(([k, n]) => (
        <div className="hx-panel-row" key={k}><span>{(Object.values(KIND).find(v => v[1] === k) || ["•"])[0]}</span>{hx(lang, k)}<em>{n}</em></div>
      ))}
      <button className="hx-gbtn" style={{ marginTop: 16, minHeight: 42, fontSize: 14 }} onClick={() => onOpenCase(caseId)} data-testid="hybrid-open-case-btn">{hx(lang, "openCase")}</button>
      <p className="hx-note">{hx(lang, "panelNote")}</p>
    </aside>
  );
};

export const UsagePreferenceSheet = ({ lang, value, onPick, onClose }) => (
  <div className="hx-sheet-bg hx-root" onClick={onClose} data-testid="hybrid-usage-sheet">
    <div className="hx-sheet" role="dialog" aria-modal="true" onClick={e => e.stopPropagation()}>
      <h2 className="hx-serif" style={{ color: "#f7c948", fontSize: 24, margin: 0 }}>{hx(lang, "usageQ")}</h2>
      <p className="hx-note" style={{ marginTop: 6 }}>{hx(lang, "usageNote")}</p>
      {["personal", "business", "both", "skip"].map(k => (
        <button key={k} className="hx-opt" aria-pressed={value === k} onClick={() => onPick(k)} data-testid={`hybrid-usage-${k}`}>{hx(lang, k)}</button>
      ))}
    </div>
  </div>
);
