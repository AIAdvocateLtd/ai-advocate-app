// Phase C2 (preview, Business mode): unpaid invoice -> statutory interest + fixed compensation, then a demand drafted by Lex.
import React, { useState } from "react";
import { X, Calculator } from "lucide-react";
import { ms } from "./moreStrings";

const gbp = (n) => `£${Number(n).toLocaleString("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const ukDate = (iso) => new Date(`${iso}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

const Row = ({ k, v, id, strong }) => (
  <div style={{ display: "flex", justifyContent: "space-between", gap: 10, padding: "5px 0", borderBottom: "1px solid var(--line)", fontSize: 13 }}>
    <span style={{ color: "var(--text-dim)" }}>{k}</span>
    <span data-testid={id} style={{ color: strong ? "var(--gold)" : "var(--text)", fontWeight: strong ? 800 : 600 }}>{v}</span>
  </div>
);

function Result({ lang, r, onDraft }) {
  if (!r.overdue) return <p data-testid="late-pay-not-overdue" style={{ color: "var(--text)", fontSize: 13 }}>{r.notes[0]}</p>;
  return (
    <div data-testid="late-pay-result" style={{ marginTop: 12 }}>
      <Row k={ms(lang, "lpRate")} v={`${r.statutory_rate}% (${r.base_rate}% + 8%)`} id="late-pay-rate" />
      <Row k={ms(lang, "lpDays")} v={`${r.days} (${ms(lang, "lpFrom")} ${ukDate(r.interest_from)})`} id="late-pay-days" />
      <Row k={ms(lang, "lpDaily")} v={gbp(r.daily_interest)} id="late-pay-daily" />
      <Row k={ms(lang, "lpInterest")} v={gbp(r.interest)} id="late-pay-interest" />
      <Row k={ms(lang, "lpComp")} v={gbp(r.compensation)} id="late-pay-compensation" />
      <Row k={ms(lang, "lpTotal")} v={gbp(r.total)} id="late-pay-total" strong />
      <ul style={{ fontSize: 11.5, color: "var(--text-dim)", paddingLeft: 18, margin: "10px 0" }}>{r.notes.map((n) => <li key={n}>{n}</li>)}</ul>
      <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{ms(lang, "lpSources")}: {r.sources.map((s, i) => (
        <a key={s.url} href={s.url} target="_blank" rel="noreferrer" style={{ color: "var(--gold)" }}>{i ? " · " : ""}{s.title}</a>))}</div>
      <button className="btn-gold" style={{ width: "100%", marginTop: 12 }} onClick={onDraft} data-testid="late-pay-draft-btn">{ms(lang, "lpDraft")}</button>
    </div>
  );
}

export function LatePayment({ lang, api, toast, onClose }) {
  const [f, setF] = useState({ amount: "", due_date: "", contract_rate: false });
  const [r, setR] = useState(null);
  const [busy, setBusy] = useState(false);
  const calc = async () => {
    setBusy(true);
    try { setR((await api.post("/business/late-payment", { ...f, amount: Number(f.amount) })).data); }
    catch (e) { toast(e?.response?.data?.detail || "Something went wrong.", "error"); }
    finally { setBusy(false); }
  };
  const draft = () => {
    const seed = `Please draft a firm but professional late-payment demand from my business. Unpaid invoice: ${gbp(r.amount)}, due ${ukDate(r.due)}. ` +
      `The app calculated statutory interest under the Late Payment of Commercial Debts (Interest) Act 1998 at ${r.statutory_rate}% a year: ${gbp(r.interest)} to ${ukDate(r.as_of)} ` +
      `(${gbp(r.daily_interest)} a day after that), plus fixed compensation of ${gbp(r.compensation)}. Total now ${gbp(r.total)}. Give 14 days to pay.`;
    onClose();
    window.dispatchEvent(new CustomEvent("aa:open-lex-with-seed", { detail: { seed, title: "Lex", prefillOnly: true } }));
  };
  return (
    <div className="modal-bg" data-testid="late-pay-modal" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal-card" style={{ padding: 20, maxHeight: "90vh", overflowY: "auto" }}>
        <div style={{ display: "flex", alignItems: "center" }}>
          <h3 className="brand-font gold" style={{ margin: "0 0 6px", flex: 1 }}>{ms(lang, "lpTitle")}</h3>
          <button className="btn-ghost" aria-label="Close" onClick={onClose} data-testid="late-pay-close" style={{ padding: 6 }}><X size={16} /></button>
        </div>
        <div style={{ color: "var(--text-dim)", fontSize: 12, marginBottom: 10 }}>{ms(lang, "lpIntro")}</div>
        <input className="input" type="number" min="0" step="0.01" placeholder={ms(lang, "lpAmount")} value={f.amount}
               onChange={(e) => setF({ ...f, amount: e.target.value })} data-testid="late-pay-amount" style={{ marginBottom: 8 }} />
        <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{ms(lang, "lpDue")}</div>
        <input className="input" type="date" value={f.due_date} onChange={(e) => setF({ ...f, due_date: e.target.value })} data-testid="late-pay-due" style={{ marginBottom: 8 }} />
        <label style={{ display: "flex", gap: 8, fontSize: 12, color: "var(--text)", marginBottom: 10 }}>
          <input type="checkbox" checked={f.contract_rate} onChange={(e) => setF({ ...f, contract_rate: e.target.checked })} data-testid="late-pay-contract-rate" />{ms(lang, "lpContract")}
        </label>
        <button className="btn-gold" style={{ width: "100%" }} disabled={busy || !(Number(f.amount) > 0) || !f.due_date} onClick={calc} data-testid="late-pay-calc-btn">
          <Calculator size={14} style={{ verticalAlign: "-2px" }} /> {ms(lang, "lpCalc")}
        </button>
        {r && <Result lang={lang} r={r} onDraft={draft} />}
      </div>
    </div>
  );
}
