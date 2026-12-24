import React, { useEffect, useState } from "react";
import { Card, money } from "./ui";

const when = (s) => (s ? new Date(s).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }) : "never");

// Deletion-record sync: environment, last success, counts, status. Never IDs.
export function DeletionSyncStatus({ api }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/admin/deletion-ledger/status").then(r => setD(r.data)).catch(() => setD(false)); }, [api]);
  if (d === false) return <Card title="Deletion records" testid="cc-ledger-status"><span style={{ fontSize: 12 }}>Status unavailable.</span></Card>;
  return (
    <Card title="Deletion records (account erasure protection)" testid="cc-ledger-status">
      {!d ? <span className="spinner" /> : (<>
        <div className="cc-row"><span>Environment</span><strong data-testid="cc-ledger-env">{d.environment}</strong></div>
        <div className="cc-row"><span>Last successful sync</span><span data-testid="cc-ledger-last">{when(d.last_success_at)}</span></div>
        <div className="cc-row"><span>Records</span><span data-testid="cc-ledger-count">{d.record_count}{d.quarantined_count ? ` · ${d.quarantined_count} other environment — ignored` : ""}</span></div>
        <div className="cc-row"><span>Status</span><span data-testid="cc-ledger-sync-status" style={{ color: d.status === "ok" && !d.warning ? "#86efac" : "#fca5a5" }}>
          {d.status === "ok" ? "Synchronised" : d.status === "never_run" ? "Not yet run" : "Error"}{d.error_type ? ` (${d.error_type})` : ""}</span></div>
        {d.warning && <div data-testid="cc-ledger-warning" style={{ fontSize: 12, color: "#fca5a5", marginTop: 6 }}>No successful synchronisation in the last 13 hours.</div>}
      </>)}
    </Card>
  );
}

// AI spend in non-overlapping categories that add up to the recorded total.
export function AiSpendByCategory({ api }) {
  const [days, setDays] = useState(30);
  const [d, setD] = useState(null);
  useEffect(() => { setD(null); api.get("/admin/llm-spend/categories", { params: { days } }).then(r => setD(r.data)).catch(() => setD(false)); }, [api, days]);
  return (
    <Card title="AI spending by category" testid="cc-ai-categories">
      <div style={{ display: "flex", gap: 6, marginBottom: 8 }}>
        {[[30, "30 days"], [0, "All time"]].map(([v, l]) => (
          <button key={v} data-testid={`cc-ai-cat-period-${v}`} className={days === v ? "btn-gold" : "btn-ghost"} style={{ padding: "4px 10px", fontSize: 12 }} onClick={() => setDays(v)}>{l}</button>))}
      </div>
      {d === null && <span className="spinner" />}
      {d === false && <span style={{ fontSize: 12 }}>Unavailable.</span>}
      {d && (<>
        {d.categories.map((c, i) => (
          <div key={c.category} className="cc-row" data-testid={`cc-ai-cat-${i}`}><span>{c.category.replace("customer:", "Customers — ")}</span><span>{money(c.gbp)} · {c.calls} calls</span></div>))}
        <div className="cc-row" style={{ borderTop: "1px solid var(--border)", marginTop: 4, paddingTop: 4 }}><strong>Total</strong><strong data-testid="cc-ai-cat-total">{money(d.total_gbp)}</strong></div>
        <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 6 }}>{d.basis}</div>
      </>)}
    </Card>
  );
}
