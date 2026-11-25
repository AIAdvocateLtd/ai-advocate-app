// Admin: marketing consent, unsubscribes and suppression list.
import React, { useEffect, useState } from "react";

const fmt = (iso) => iso ? new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "—";
const box = { background: "var(--bg-elev, #111)", border: "1px solid var(--line)", borderRadius: 10, padding: "8px 10px", minWidth: 96 };

function Stat({ id, label, value }) {
  return (
    <div style={box} data-testid={`email-stat-${id}`}>
      <div style={{ fontSize: 18, fontWeight: 700, color: "var(--gold)" }}>{value}</div>
      <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{label}</div>
    </div>
  );
}

function Row({ x }) {
  const [label, color] = x.marketing ? ["Subscribed", "#86efac"] : x.suppressed ? ["Unsubscribed", "#fca5a5"] : ["No consent", "var(--text-dim)"];
  return (
    <div data-testid={`email-pref-row-${x.user_id}`} style={{ display: "flex", justifyContent: "space-between", gap: 8, padding: "8px 0", borderTop: "1px solid var(--line)", fontSize: 12.5 }}>
      <div style={{ minWidth: 0, overflow: "hidden", textOverflow: "ellipsis" }}>{x.email}</div>
      <div style={{ textAlign: "right", whiteSpace: "nowrap" }}>
        <span style={{ color, fontWeight: 600 }}>{label}</span>
        <div style={{ fontSize: 11, color: "var(--text-dim)" }}>
          {x.suppressed ? `Unsubscribed ${fmt(x.unsubscribed_at)}` : x.marketing ? `Consent ${fmt(x.consented_at)}` : ""}
        </div>
      </div>
    </div>
  );
}

export function AdminEmailPreferencesCard({ api, toast }) {
  const [data, setData] = useState(null);
  const [q, setQ] = useState("");
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const load = (query = q) => api.get("/admin/email-preferences", { params: { q: query } }).then(r => setData(r.data)).catch(() => setData({ stats: null, items: [] }));
  useEffect(() => { load(""); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const unsub = async () => {
    setBusy(true);
    try {
      const { data: r } = await api.post("/admin/email-preferences/unsubscribe", { email: email.trim() });
      toast(r.already ? "Already unsubscribed" : "Unsubscribed from marketing emails");
      setEmail(""); load();
    } catch (e) { toast(e?.response?.data?.detail?.[0]?.msg || e?.response?.data?.detail || "Could not unsubscribe", "error"); }
    finally { setBusy(false); }
  };
  const exportCsv = async () => {
    try {
      const r = await api.get("/admin/email-preferences.csv", { responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      const a = document.createElement("a"); a.href = url; a.download = "aiadvocate-email-preferences.csv"; a.click();
      URL.revokeObjectURL(url);
    } catch { toast("Export failed", "error"); }
  };
  const s = data?.stats;

  return (
    <div data-testid="admin-email-preferences-card" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginTop: 14 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", gap: 8 }}>
        <div style={{ fontWeight: 700, color: "var(--gold)" }}>Marketing email preferences</div>
        <button className="btn-ghost" data-testid="admin-email-export-btn" onClick={exportCsv} style={{ padding: "5px 10px", fontSize: 12 }}>Export CSV</button>
      </div>
      <div style={{ fontSize: 12, color: "var(--text-muted)", margin: "4px 0 10px" }}>
        Marketing only. Unsubscribed contacts can't be re-added by campaigns or exports — only the person can opt back in from their own account.
      </div>
      {!data && <div style={{ textAlign: "center", padding: 14 }}><span className="spinner" /></div>}
      {s && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 12 }}>
          <Stat id="subscribed" label="Subscribed" value={s.subscribed} />
          <Stat id="unsubscribed" label="Unsubscribed accounts" value={s.unsubscribed_accounts} />
          <Stat id="no-consent" label="No consent" value={s.no_consent} />
          <Stat id="suppression" label="Suppression list" value={s.suppression_list} />
          <Stat id="consents-30d" label="Opt-ins (30 days)" value={s.consents_30d} />
          <Stat id="unsubscribes-30d" label="Unsubscribes (30 days)" value={s.unsubscribes_30d} />
        </div>
      )}
      <div style={{ display: "flex", gap: 8, marginBottom: 10 }}>
        <input className="input" data-testid="admin-email-unsub-input" placeholder="Unsubscribe an email address on request" value={email}
               onChange={(e) => setEmail(e.target.value)} style={{ flex: 1, fontSize: 13 }} />
        <button className="btn-gold" data-testid="admin-email-unsub-btn" disabled={busy || !email.trim()} onClick={unsub} style={{ padding: "8px 12px", fontSize: 12.5 }}>Unsubscribe</button>
      </div>
      <input className="input" data-testid="admin-email-search-input" placeholder="Search by email or name" value={q}
             onChange={(e) => { setQ(e.target.value); load(e.target.value); }} style={{ fontSize: 13, marginBottom: 6 }} />
      {data && data.items.length === 0 && <div data-testid="admin-email-empty" style={{ fontSize: 13, color: "var(--text-dim)", padding: "8px 0" }}>No matching accounts.</div>}
      <div style={{ maxHeight: 320, overflowY: "auto" }}>
        {data && data.items.map(x => <Row key={x.user_id} x={x} />)}
      </div>
      {data && data.total > data.items.length && <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 6 }}>Showing {data.items.length} of {data.total}. Search to narrow down, or export CSV.</div>}
    </div>
  );
}
