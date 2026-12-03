import React, { useEffect, useState } from "react";
import { Card, fmtDate } from "./ui";

const CLASSES = [["customer", "Genuine customer"], ["test", "Test account"], ["demo", "Demo account"], ["internal", "Internal staff / admin"], ["unverified", "Unverified — needs review"]];

function AccountList({ api, toast, cls, testid, title }) {
  const [d, setD] = useState(null);
  const [q, setQ] = useState("");
  const [sel, setSel] = useState([]);
  const [to, setTo] = useState("customer");
  const load = (query = q) => api.get("/admin/control/accounts", { params: { account_class: cls, q: query } }).then(r => { setD(r.data); setSel([]); }).catch(() => setD(false));
  useEffect(() => { load(""); }, [cls]); // eslint-disable-line react-hooks/exhaustive-deps
  const apply = async () => {
    try {
      const { data } = await api.post("/admin/control/accounts/classify", { user_ids: sel, account_class: to });
      toast(`${data.updated} account(s) updated`); load();
    } catch (e) { toast(e?.response?.data?.detail || "Could not update", "error"); }
  };
  return (
    <Card title={`${title}${d ? ` (${d.total})` : ""}`} testid={testid}>
      <input className="input" data-testid={`${testid}-search`} placeholder="Search email or name" value={q}
             onChange={(e) => { setQ(e.target.value); load(e.target.value); }} style={{ fontSize: 13, marginBottom: 8 }} />
      {d === null && <span className="spinner" />}
      {d && d.items.length === 0 && <div style={{ fontSize: 13, color: "var(--text-dim)" }}>No accounts.</div>}
      <div style={{ maxHeight: 340, overflowY: "auto" }}>
        {d && d.items.map(u => (
          <label key={u.id} className="cc-row" style={{ cursor: "pointer", gap: 10 }}>
            <input type="checkbox" data-testid={`${testid}-select-${u.id}`} checked={sel.includes(u.id)}
                   onChange={(e) => setSel(e.target.checked ? [...sel, u.id] : sel.filter(x => x !== u.id))} style={{ accentColor: "var(--gold)" }} />
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{u.email}</div>
              <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{u.account_class_reason || "—"} · {u.tier || "free"} · joined {fmtDate(u.created_at)}</div>
            </div>
          </label>
        ))}
      </div>
      {d && d.items.length > 0 && (
        <div style={{ display: "flex", gap: 8, marginTop: 10, flexWrap: "wrap", alignItems: "center" }}>
          <button className="btn-ghost" data-testid={`${testid}-select-all`} onClick={() => setSel(sel.length ? [] : d.items.map(u => u.id))} style={{ padding: "6px 10px", fontSize: 12 }}>
            {sel.length ? "Clear" : "Select page"}</button>
          <select className="input" data-testid={`${testid}-target`} value={to} onChange={(e) => setTo(e.target.value)} style={{ width: "auto", fontSize: 12.5 }}>
            {CLASSES.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
            <option value="auto">Reset to automatic</option>
          </select>
          <button className="btn-gold" data-testid={`${testid}-apply`} disabled={!sel.length} onClick={apply} style={{ padding: "6px 12px", fontSize: 12.5 }}>Classify {sel.length || ""}</button>
        </div>
      )}
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>Classification only changes reporting and marketing. Access, subscriptions, files and unsubscribe choices are never changed.</div>
    </Card>
  );
}

export function Customers({ api, toast }) {
  const [run, setRun] = useState(null);
  const preview = (apply) => api.post("/admin/control/classify/run", null, { params: { apply } }).then(r => { setRun(r.data); if (apply) toast("Classification refreshed"); }).catch(() => toast("Could not run", "error"));
  useEffect(() => { preview(false); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      <Card title="Account classification" testid="cc-classification"
            right={<button className="btn-ghost" data-testid="cc-classify-refresh" onClick={() => preview(true)} style={{ padding: "5px 10px", fontSize: 12 }}>Re-check evidence</button>}>
        {!run && <span className="spinner" />}
        {run && <div className="cc-grid">{CLASSES.map(([k, l]) => (
          <div key={k} className="cc-kpi" data-testid={`cc-class-count-${k}`}><div className="cc-kpi-v">{run.stored[k]}</div><div className="cc-kpi-l">{l}</div>
            {run.counts[k] !== run.stored[k] && <div className="cc-kpi-t">Re-check would make it {run.counts[k]}</div>}</div>))}</div>}
        <div style={{ fontSize: 11.5, color: "var(--text-dim)", marginTop: 8, lineHeight: 1.5 }}>
          Accounts are classified only from reliable evidence (real Stripe billing, verified registration, test domains and automated-test patterns, staff addresses). Anything else is Unverified. Your manual choices are never overwritten.
        </div>
      </Card>
      <AccountList api={api} toast={toast} cls="unverified" testid="cc-unverified" title="Unverified accounts" />
    </>
  );
}

export function CustomerSearch({ api, toast }) {
  const [all, setAll] = useState(false);
  return (
    <>
      <label style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 12.5, color: "var(--text-muted)", margin: "0 0 8px" }}>
        <input type="checkbox" data-testid="cc-show-test-accounts" checked={all} onChange={(e) => setAll(e.target.checked)} style={{ accentColor: "var(--gold)" }} />
        Show developer, internal and test accounts</label>
      {all ? <TestAccounts api={api} toast={toast} /> : <AccountList api={api} toast={toast} cls="customer" testid="cc-customer-search" title="Genuine customers" />}
    </>
  );
}

export function TestAccounts({ api, toast }) {
  const [cls, setCls] = useState("test");
  return (
    <>
      <div style={{ display: "flex", gap: 6, margin: "4px 0 8px", flexWrap: "wrap" }}>
        {CLASSES.filter(c => c[0] !== "unverified").map(([k, l]) => (
          <button key={k} data-testid={`cc-accounts-tab-${k}`} onClick={() => setCls(k)} className={cls === k ? "btn-gold" : "btn-ghost"} style={{ padding: "5px 10px", fontSize: 12, borderRadius: 999 }}>{l}</button>
        ))}
      </div>
      <AccountList api={api} toast={toast} cls={cls} testid="cc-accounts" title="Accounts by classification" />
    </>
  );
}
