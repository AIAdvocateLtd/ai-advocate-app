import React, { useEffect, useState } from "react";
import { Card, fmtDate } from "./ui";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const STATUS = { automatic: ["Automatic", "#86efac"], partial: ["Partly automatic", "#fbbf24"], infrastructure: ["Infrastructure", "var(--text-muted)"] };

function Reports({ api, toast }) {
  const [d, setD] = useState(null);
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [pending, setPending] = useState(false);
  const [sending, setSending] = useState(false);
  const load = () => api.get("/admin/control/reports").then(r => setD(r.data)).catch(() => setD(false));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!d) return <Card title="Business reports">{d === null ? <span className="spinner" /> : "Could not load."}</Card>;
  const s = d.settings;
  const save = async (patch) => {
    try { const r = await api.put("/admin/control/reports/settings", { daily_enabled: s.daily_enabled, daily_hour: s.daily_hour, weekly_enabled: s.weekly_enabled, weekly_day: s.weekly_day, weekly_hour: s.weekly_hour, ...patch }); setD(r.data); toast("Report schedule saved"); }
    catch { toast("Could not save", "error"); }
  };
  const err = (e) => toast(e?.response?.data?.detail || "Something went wrong", "error");
  const hours = Array.from({ length: 24 }, (_, h) => <option key={h} value={h}>{String(h).padStart(2, "0")}:00</option>);
  return (
    <Card title="Business reports" testid="cc-reports">
      <div className="cc-row"><span>Recipient</span><strong data-testid="cc-report-recipient">{s.recipient}{s.recipient_verified ? " ✓" : ""}</strong></div>
      <div className="cc-row">
        <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" data-testid="cc-report-daily-toggle" checked={s.daily_enabled} onChange={(e) => save({ daily_enabled: e.target.checked })} style={{ accentColor: "var(--gold)" }} />Daily report at</label>
        <select className="input" data-testid="cc-report-daily-hour" value={s.daily_hour} onChange={(e) => save({ daily_hour: Number(e.target.value) })} style={{ width: "auto" }}>{hours}</select>
      </div>
      <div className="cc-row" style={{ flexWrap: "wrap" }}>
        <label style={{ display: "flex", gap: 8, alignItems: "center" }}><input type="checkbox" data-testid="cc-report-weekly-toggle" checked={s.weekly_enabled} onChange={(e) => save({ weekly_enabled: e.target.checked })} style={{ accentColor: "var(--gold)" }} />Weekly summary on</label>
        <div style={{ display: "flex", gap: 6 }}>
          <select className="input" data-testid="cc-report-weekly-day" value={s.weekly_day} onChange={(e) => save({ weekly_day: Number(e.target.value) })} style={{ width: "auto" }}>{DAYS.map((x, i) => <option key={x} value={i}>{x}</option>)}</select>
          <select className="input" data-testid="cc-report-weekly-hour" value={s.weekly_hour} onChange={(e) => save({ weekly_hour: Number(e.target.value) })} style={{ width: "auto" }}>{hours}</select>
        </div>
      </div>
      <div style={{ fontSize: 11, color: "var(--text-dim)", margin: "4px 0 10px" }}>UK time (Europe/London). Urgent security, spending, system and legal alerts are emailed immediately.</div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
        <button className="btn-ghost" data-testid="cc-report-test-daily" disabled={sending} onClick={() => { setSending(true); api.post("/admin/control/reports/test", null, { params: { kind: "daily" } }).finally(() => setSending(false)).then(r => { toast(r.data.ok ? "Test report sent" : `Not sent: ${r.data.reason || "failed"}`); load(); }).catch(err); }} style={{ padding: "6px 12px", fontSize: 12 }}>{sending ? "Sending…" : "Send test daily report"}</button>
        <button className="btn-ghost" data-testid="cc-alert-test" onClick={() => api.post("/admin/control/alerts/test").then(r => toast(`Test alert sent to ${r.data.sent_to}`)).catch(err)} style={{ padding: "6px 12px", fontSize: 12 }}>Send test urgent alert</button>
        <button className="btn-ghost" data-testid="cc-report-test-weekly" disabled={sending} onClick={() => { setSending(true); api.post("/admin/control/reports/test", null, { params: { kind: "weekly" } }).finally(() => setSending(false)).then(r => { toast(r.data.ok ? "Test report sent" : "Not sent"); load(); }).catch(err); }} style={{ padding: "6px 12px", fontSize: 12 }}>{sending ? "Sending…" : "Send test weekly report"}</button>
      </div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
        <input className="input" data-testid="cc-report-new-recipient" placeholder="New recipient (must be an admin address)" value={email} onChange={(e) => setEmail(e.target.value)} style={{ flex: 1, minWidth: 200, fontSize: 13 }} />
        <button className="btn-gold" data-testid="cc-report-send-code" disabled={!email.trim()} onClick={() => api.post("/admin/control/reports/recipient", { email: email.trim() }).then(() => { setPending(true); toast("Confirmation code sent"); }).catch(err)} style={{ padding: "6px 12px", fontSize: 12 }}>Send code</button>
      </div>
      {pending && <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
        <input className="input" data-testid="cc-report-code" placeholder="6-digit code" value={code} onChange={(e) => setCode(e.target.value)} style={{ width: 140, fontSize: 13 }} />
        <button className="btn-gold" data-testid="cc-report-verify" onClick={() => api.post("/admin/control/reports/recipient/verify", { code }).then(() => { setPending(false); setEmail(""); setCode(""); toast("Recipient updated"); load(); }).catch(err)} style={{ padding: "6px 12px", fontSize: 12 }}>Confirm</button>
      </div>}
      <div className="cc-card-head" style={{ marginTop: 14 }}><span>Previous reports</span></div>
      {d.history.length === 0 && <div style={{ fontSize: 12.5, color: "var(--text-dim)" }}>No reports sent yet.</div>}
      {d.history.map(h => (
        <details key={h.id} className="cc-row" data-testid={`cc-report-history-${h.id}`} style={{ display: "block" }}>
          <summary style={{ cursor: "pointer" }}>{fmtDate(h.at, true)} · {h.kind}{h.test ? " (test)" : ""} · <span style={{ color: h.status === "sent" ? "#86efac" : "#fca5a5" }}>{h.status}</span></summary>
          <table className="cc-table" style={{ marginTop: 6 }}><tbody>{(h.rows || []).map(([k, v]) => <tr key={k}><td>{k}</td><td style={{ textAlign: "right" }}>{v}</td></tr>)}</tbody></table>
        </details>
      ))}
    </Card>
  );
}

function AuditTrail({ api }) {
  const [q, setQ] = useState("");
  const [items, setItems] = useState(null);
  const load = (query) => api.get("/admin/control/audit", { params: { q: query } }).then(r => setItems(r.data.items)).catch(() => setItems([]));
  useEffect(() => { load(""); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <Card title="Automation audit trail" testid="cc-audit">
      <input className="input" data-testid="cc-audit-search" placeholder="Search actions, jobs, people" value={q} onChange={(e) => { setQ(e.target.value); load(e.target.value); }} style={{ fontSize: 13, marginBottom: 6 }} />
      <div style={{ maxHeight: 300, overflowY: "auto" }}>
        {items && items.length === 0 && <div style={{ fontSize: 12.5, color: "var(--text-dim)" }}>No entries.</div>}
        {items && items.map(a => (
          <div key={a.id} className="cc-row" style={{ fontSize: 12 }}>
            <span style={{ minWidth: 0 }}>{a.job}: {a.action}{a.detail ? ` — ${a.detail}` : ""}</span>
            <span style={{ flexShrink: 0, color: a.status === "failed" ? "#fca5a5" : "var(--text-dim)" }}>{fmtDate(a.at, true)}</span>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function Automation({ api, toast }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/admin/control/automation").then(r => setD(r.data)).catch(() => setD(false)); }, [api]);
  return (
    <>
      <Card title="Automated workflows" testid="cc-workflows">
        {!d && <span className="spinner" />}
        {d && d.workflows.map(w => (
          <div key={w.name} className="cc-row" style={{ alignItems: "flex-start" }}>
            <div style={{ minWidth: 0 }}><div>{w.name}</div><div style={{ fontSize: 11, color: "var(--text-dim)" }}>{w.how}</div></div>
            <span style={{ color: STATUS[w.status][1], flexShrink: 0, fontSize: 12 }}>{STATUS[w.status][0]}</span>
          </div>
        ))}
      </Card>
      <Reports api={api} toast={toast} />
      <AuditTrail api={api} />
    </>
  );
}
