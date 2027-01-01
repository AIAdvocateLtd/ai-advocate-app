import React from "react";

export const money = (v) => (typeof v === "number" ? `${v < 0 ? "-" : ""}£${Math.abs(v).toLocaleString("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}` : "—");
export const fmtDate = (iso, time) => (iso ? new Date(iso).toLocaleString("en-GB", time ? { dateStyle: "medium", timeStyle: "short" } : { dateStyle: "medium" }) : "—");

export function Card({ title, testid, right, children }) {
  return (
    <section className="cc-card" data-testid={testid}>
      {title && <div className="cc-card-head"><span>{title}</span>{right}</div>}
      {children}
    </section>
  );
}

export function Kpi({ id, label, value, tag }) {
  return (
    <div className="cc-kpi" data-testid={`cc-kpi-${id}`}>
      <div className="cc-kpi-v">{value}</div>
      <div className="cc-kpi-l">{label}</div>
      {tag && <div className="cc-kpi-t">{tag}</div>}
    </div>
  );
}

const SEV = { urgent: "#fca5a5", warning: "#fbbf24", info: "var(--text-dim)" };

export function Attention({ items, api, onChange, toast }) {
  const ack = async (id) => {
    try { await api.post(`/admin/control/alerts/${id}/ack`); onChange(); } catch { toast("Could not dismiss", "error"); }
  };
  return (
    <Card title={`Needs your attention (${items.filter(i => i.severity !== "info").length})`} testid="cc-attention">
      {items.length === 0 && <div data-testid="cc-attention-empty" style={{ fontSize: 13, color: "#86efac" }}>Nothing needs your attention.</div>}
      {items.map((a, i) => (
        <div key={a.alert_id || i} className="cc-row" data-testid={`cc-attention-item-${i}`} style={{ alignItems: "flex-start" }}>
          <div style={{ minWidth: 0 }}>
            <div style={{ fontWeight: 600, color: SEV[a.severity] }}>{a.title}</div>
            <div style={{ fontSize: 11.5, color: "var(--text-dim)" }}>{a.area}{a.detail ? ` · ${a.detail}` : ""}</div>
          </div>
          {a.alert_id && <button className="btn-ghost" data-testid={`cc-ack-${a.alert_id}`} onClick={() => ack(a.alert_id)} style={{ padding: "4px 10px", fontSize: 11.5, flexShrink: 0 }}>Dismiss</button>}
        </div>
      ))}
    </Card>
  );
}

export function LawCompact({ law }) {
  return (
    <Card title="Automatic law monitoring" testid="cc-law-compact">
      <div className="cc-row"><span>Monitoring</span><span data-testid="cc-law-enabled" style={{ color: law.enabled ? "#86efac" : "#fca5a5" }}>{law.enabled ? "On" : law.emergency_stop ? "Emergency stop" : "Off"}</span></div>
      <div className="cc-row"><span>Last successful check</span><span data-testid="cc-law-last">{fmtDate(law.last_successful_check, true)}</span></div>
      <div className="cc-row"><span>Provisions monitored</span><span>{law.provisions}</span></div>
      <div className="cc-row"><span>Failed checks (last run)</span><span style={{ color: law.last_failures ? "#fca5a5" : undefined }}>{law.last_failures}</span></div>
      <div className="cc-row"><span>Changes awaiting professional review</span><span>{law.awaiting_review}{law.overdue_reviews ? ` (${law.overdue_reviews} overdue)` : ""}</span></div>
      <div className="cc-row"><span>Outstanding amendments</span><span>{law.outstanding_amendments}</span></div>
      <div className="cc-row"><span>System errors</span><span>{law.system_error ? "Yes" : "None"}</span></div>
      {law.source_incident && (
        <div className="cc-row" data-testid="cc-law-source"><span>Official source (legislation.gov.uk)</span>
          <span style={{ textAlign: "right", color: law.source_incident.open ? "#fbbf24" : "#86efac" }}>
            {law.source_incident.open
              ? `Unavailable since ${fmtDate(law.source_incident.opened_at, true)}${law.source_incident.reason ? ` — ${law.source_incident.reason}` : ""}. ${law.source_incident.provisions} provision(s) on last verified record; next automatic re-check ${fmtDate(law.source_incident.next_at, true)}`
              : `Available — last outage resolved ${fmtDate(law.source_incident.closed_at, true)}`}
          </span></div>
      )}
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 6 }}>{law.scope_note}</div>
    </Card>
  );
}
