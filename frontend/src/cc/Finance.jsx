import React, { useEffect, useState } from "react";
import { Card, money, fmtDate } from "./ui";

const FREQ = [["one_off", "One-off"], ["monthly", "Monthly"], ["quarterly", "Quarterly"], ["annually", "Annually"]];
const blank = { category: "hosting", description: "", amount_gbp: "", frequency: "monthly", start_date: new Date().toISOString().slice(0, 10), end_date: "", kind: "actual" };

function ExpenseForm({ cats, initial, onSave, onCancel }) {
  const [f, setF] = useState(initial);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const ok = f.description.trim() && Number(f.amount_gbp) >= 0 && f.amount_gbp !== "";
  return (
    <div className="cc-form" data-testid="cc-expense-form">
      <select className="input" data-testid="cc-expense-category" value={f.category} onChange={set("category")}>
        {Object.entries(cats).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
      <input className="input" data-testid="cc-expense-description" placeholder="Description (e.g. Emergent monthly plan)" value={f.description} onChange={set("description")} />
      <input className="input" data-testid="cc-expense-amount" type="number" min="0" step="0.01" placeholder="Amount in £" value={f.amount_gbp} onChange={set("amount_gbp")} />
      <select className="input" data-testid="cc-expense-frequency" value={f.frequency} onChange={set("frequency")}>{FREQ.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
      <label className="cc-lbl">Start / date<input className="input" data-testid="cc-expense-start" type="date" value={f.start_date} onChange={set("start_date")} /></label>
      {f.frequency !== "one_off" && <label className="cc-lbl">Ends (optional)<input className="input" data-testid="cc-expense-end" type="date" value={f.end_date || ""} onChange={set("end_date")} /></label>}
      <select className="input" data-testid="cc-expense-kind" value={f.kind} onChange={set("kind")}><option value="actual">Actual (from an invoice)</option><option value="estimated">Estimated</option></select>
      <div style={{ display: "flex", gap: 8 }}>
        <button className="btn-gold" data-testid="cc-expense-save" disabled={!ok} onClick={() => onSave({ ...f, amount_gbp: Number(f.amount_gbp), end_date: f.end_date || null })} style={{ padding: "8px 14px" }}>Save</button>
        <button className="btn-ghost" data-testid="cc-expense-cancel" onClick={onCancel} style={{ padding: "8px 14px" }}>Cancel</button>
      </div>
    </div>
  );
}

function Expenses({ api, toast, confirm, onChange }) {
  const [d, setD] = useState(null);
  const [edit, setEdit] = useState(null);
  const load = () => api.get("/admin/control/expenses").then(r => setD(r.data)).catch(() => setD(false));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const save = async (x) => {
    try {
      if (edit === "new") await api.post("/admin/control/expenses", x); else await api.put(`/admin/control/expenses/${edit.id}`, x);
      toast("Expense saved"); setEdit(null); load(); onChange && onChange();
    } catch (e) { toast(e?.response?.data?.detail?.[0]?.msg || "Could not save", "error"); }
  };
  const del = async (x) => {
    if (confirm && !(await confirm(`Remove "${x.description}"?`))) return;
    try { await api.delete(`/admin/control/expenses/${x.id}`); load(); onChange && onChange(); } catch { toast("Could not remove", "error"); }
  };
  const exportCsv = async () => {
    const r = await api.get("/admin/control/expenses.csv", { responseType: "blob" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(r.data); a.download = "aiadvocate-expenses.csv"; a.click();
  };
  return (
    <Card title="Business expenses" testid="cc-expenses" right={<div style={{ display: "flex", gap: 6 }}>
      <button className="btn-ghost" data-testid="cc-expense-export" onClick={exportCsv} style={{ padding: "5px 10px", fontSize: 12 }}>Export CSV</button>
      <button className="btn-gold" data-testid="cc-expense-add" onClick={() => setEdit("new")} style={{ padding: "5px 10px", fontSize: 12 }}>Add expense</button></div>}>
      {edit && d && <ExpenseForm cats={d.categories} initial={edit === "new" ? blank : { ...blank, ...edit, end_date: edit.end_date || "" }} onSave={save} onCancel={() => setEdit(null)} />}
      {d === null && <span className="spinner" />}
      {d && d.items.length === 0 && !edit && <div style={{ fontSize: 13, color: "var(--text-dim)" }}>No expenses recorded yet. Add hosting, Emergent, domains and software so profit can be estimated.</div>}
      {d && d.items.map(x => (
        <div key={x.id} className="cc-row" data-testid={`cc-expense-row-${x.id}`}>
          <div style={{ minWidth: 0 }}>
            <div>{x.description}</div>
            <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{d.categories[x.category]} · {FREQ.find(f => f[0] === x.frequency)[1]} from {fmtDate(x.start_date)}{x.end_date ? ` to ${fmtDate(x.end_date)}` : ""} · {x.kind}</div>
          </div>
          <div style={{ display: "flex", gap: 6, alignItems: "center", flexShrink: 0 }}>
            <strong>{money(x.amount_gbp)}</strong>
            <button className="btn-ghost" data-testid={`cc-expense-edit-${x.id}`} onClick={() => setEdit(x)} style={{ padding: "3px 8px", fontSize: 11 }}>Edit</button>
            <button className="btn-ghost" data-testid={`cc-expense-delete-${x.id}`} onClick={() => del(x)} style={{ padding: "3px 8px", fontSize: 11 }}>Remove</button>
          </div>
        </div>
      ))}
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>All amounts in GBP. Recurring expenses carry forward until you set an end date. If you record AI costs here, the automatic AI estimate is not added on top.</div>
    </Card>
  );
}

function Months({ api }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/admin/control/financials").then(r => setD(r.data)).catch(() => setD(false)); }, [api]);
  return (
    <Card title={`Monthly financial performance${d ? ` — ${d.year}` : ""}`} testid="cc-months">
      {d === null && <span className="spinner" />}
      {d && (
        <div style={{ overflowX: "auto" }}>
          <table className="cc-table"><thead><tr><th>Month</th><th>Collected</th><th>Refunds</th><th>Fees</th><th>Expenses</th><th>AI (est.)</th><th>Profit (est.)</th></tr></thead>
            <tbody>{d.months.map(m => <tr key={m.month}><td>{m.month}</td><td>{money(m.collected)}</td><td>{money(m.refunds)}</td><td>{money(m.fees)}</td><td>{money(m.expenses)}</td><td>{money(m.ai_cost)}</td><td>{money(m.profit)}</td></tr>)}</tbody>
          </table>
          <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 6 }}>{d.note}</div>
        </div>
      )}
    </Card>
  );
}

export function Billing({ api, toast, confirm }) {
  const [v, setV] = useState(0);
  return <><Expenses api={api} toast={toast} confirm={confirm} onChange={() => setV(v + 1)} /><Months key={v} api={api} /></>;
}

export function Analytics({ api }) {
  return <Months api={api} />;
}
