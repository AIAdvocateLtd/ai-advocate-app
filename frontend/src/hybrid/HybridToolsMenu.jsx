import React, { useMemo, useState } from "react";
import { X, AlertTriangle } from "lucide-react";
import { hx } from "./strings";
import "./hybrid.css";

const GROUPS = [
  ["g_matters", ["cases", "files", "vault", "reminders", "recycle"]],
  ["g_prepare", ["ask_lex", "letter_reader", "contracts", "snap", "record", "courtroom", "outcome"]],
  ["g_write", ["letter", "et1", "will"]],
  ["g_areas", ["employment", "property", "immigration", "family", "medical", "conveyancing"]],
  ["g_advisers", ["lawyers", "legal_aid", "cost", "engagements"]],
];

const Tool = ({ tile, locked, onClick, idPrefix = "hybrid-tool-" }) => (
  <button className="hx-tool" onClick={onClick} data-testid={`${idPrefix}${tile.id}`} aria-label={tile.label + (locked ? ` (${tile.req})` : "")}>
    {tile.Icon ? <tile.Icon size={44} /> : tile.icon}
    <span className="hx-tool-label">{tile.label}</span>
    {tile.sub && <span className="hx-tool-sub">{tile.sub}</span>}
    {locked && <span className={`hx-lock ${tile.req === "pro" ? "pro" : ""}`}>🔒 {tile.req}</span>}
  </button>
);

export const HybridToolsMenu = ({ lang, tiles, hasTier, onTile, onEmergency, onClose, account, topup }) => {
  const [q, setQ] = useState("");
  const byId = useMemo(() => Object.fromEntries(tiles.map(t => [t.id, t])), [tiles]);
  const grouped = new Set(GROUPS.flatMap(([, ids]) => ids));
  const extra = tiles.filter(t => !grouped.has(t.id));
  const accountTiles = account.map(a => ({ ...a, Icon: null }));
  const match = (t) => !q.trim() || `${t.label} ${t.sub || ""} ${t.id}`.toLowerCase().includes(q.trim().toLowerCase());
  const sections = [
    ...GROUPS.map(([k, ids]) => [k, ids.map(id => byId[id]).filter(Boolean)]),
    ...(extra.length ? [["g_prepare_more", extra]] : []),
  ].map(([k, list]) => [k, list.filter(match)]).filter(([, list]) => list.length);
  const acct = accountTiles.filter(match);
  const [recent] = useState(() => { try { return JSON.parse(localStorage.getItem("aa_recent_tools") || "[]"); } catch (e) { return []; } });
  const recentTiles = recent.map(id => byId[id]).filter(Boolean).slice(0, 3);
  const pick = (t) => {
    try { localStorage.setItem("aa_recent_tools", JSON.stringify([t.id, ...recent.filter(x => x !== t.id)].slice(0, 3))); } catch (e) { /* storage unavailable */ }
    onClose(); onTile(t);
  };
  return (
    <div className="hx-menu hx-root" role="dialog" aria-modal="true" aria-label={hx(lang, "tools")} data-testid="hybrid-tools-menu">
      <div className="hx-menu-inner">
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <img src="/assets/logo-lockup.png" alt="AI Advocate" className="hx-logo" style={{ height: 38 }} />
          <span style={{ flex: 1 }} />
          <button className="hx-iconbtn" aria-label={hx(lang, "close")} onClick={onClose} data-testid="hybrid-tools-close"><X size={20} /></button>
        </div>
        <input className="hx-search" value={q} onChange={e => setQ(e.target.value)} placeholder={hx(lang, "search")} aria-label={hx(lang, "search")} data-testid="hybrid-tools-search" autoFocus />
        <button className="hx-emerg" onClick={() => { onClose(); onEmergency(); }} data-testid="hybrid-tools-emergency"><AlertTriangle size={20} /> {hx(lang, "emergency")} <small>999</small></button>
        {!q.trim() && recentTiles.length > 0 && (
          <section data-testid="hybrid-recent-tools">
            <div className="hx-grp">{hx(lang, "recent")}</div>
            <div className="hx-grid">{recentTiles.map(t => <Tool key={`r-${t.id}`} tile={t} idPrefix="hybrid-recent-" locked={!hasTier(t.req)} onClick={() => pick(t)} />)}</div>
          </section>
        )}
        {sections.map(([k, list]) => (
          <section key={k}>
            <div className="hx-grp">{k === "g_prepare_more" ? hx(lang, "g_prepare") : hx(lang, k)}</div>
            <div className="hx-grid">{list.map(t => <Tool key={t.id} tile={t} locked={!hasTier(t.req)} onClick={() => pick(t)} />)}</div>
          </section>
        ))}
        {acct.length > 0 && (
          <section>
            <div className="hx-grp">{hx(lang, "g_account")}</div>
            {topup && <div className="hx-pillrow" data-testid="hybrid-topup-pill">{topup}</div>}
            <div className="hx-grid">{acct.map(a => (
              <button key={a.id} className="hx-tool" onClick={() => { onClose(); a.onClick(); }} data-testid={`hybrid-account-${a.id}`}>
                <span style={{ color: "#f7c948" }}>{a.icon}</span><span className="hx-tool-label">{a.label}</span>
              </button>))}</div>
          </section>
        )}
        {!sections.length && !acct.length && <p className="hx-note" data-testid="hybrid-tools-empty">{hx(lang, "noResults")}</p>}
        <p className="hx-note">{hx(lang, "answerActions")}</p>
      </div>
    </div>
  );
};

const gold = (f) => <img src={`/icons/${f}`} alt="" width={40} height={40} draggable={false} style={{ objectFit: "contain", filter: "drop-shadow(0 2px 8px rgba(0,0,0,0.5))" }} />;
export const accountIcons = { settings: gold("settings_gold.png"), plan: gold("plan_gold.png"), language: gold("language_gold.png"), usage: gold("usage_gold.png"),
  suggest: gold("suggest_gold.png"), logout: gold("logout_gold.png"), timeline: gold("files.png"), help: gold("support.png") };
