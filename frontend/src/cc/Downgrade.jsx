import React, { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { money, fmtDate } from "./ui";

const PLAN = { plus: "Plus", pro: "Pro", yearly: "Pro Yearly" };
const box = { position: "fixed", inset: 0, zIndex: 10100, background: "rgba(0,0,0,.72)", display: "flex", alignItems: "center", justifyContent: "center", padding: 14 };
const card = { background: "#0b0b0b", border: "1px solid var(--gold-deep, #b8860b)", borderRadius: 14, padding: 18, width: "100%", maxWidth: 520, maxHeight: "90dvh", overflowY: "auto", fontSize: 13.5, lineHeight: 1.5 };

function Choice({ id, checked, onChange, title, desc, type = "radio" }) {
  return (
    <label data-testid={id} style={{ display: "flex", gap: 10, padding: "9px 0", borderTop: "1px solid var(--line)", cursor: "pointer" }}>
      <input type={type} checked={checked} onChange={onChange} style={{ accentColor: "var(--gold)", marginTop: 3 }} />
      <span><strong>{title}</strong>{desc && <span style={{ display: "block", fontSize: 12, color: "var(--text-dim)" }}>{desc}</span>}</span>
    </label>
  );
}

// Free-plan downgrade: shows every consequence before anything changes in Stripe.
export function DowngradeDialog({ api, toast, s, onClose }) {
  const [p, setP] = useState(null);
  const [mode, setMode] = useState("period_end");
  const [inv, setInv] = useState(null);
  const [refund, setRefund] = useState("none");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    api.get(`/admin/subscribers/${s.id}/downgrade-preview`).then(r => setP(r.data))
      .catch(e => { toast(e?.response?.data?.detail || "Could not load subscription", "error"); onClose(false); });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const co = p && p.cooling_off;
  const needsInv = p && mode === "immediate" && p.open_invoices.length > 0;
  const ready = p && (!needsInv || inv);
  const go = async () => {
    setBusy(true);
    try {
      await api.post(`/admin/subscribers/${s.id}/downgrade-free`, { mode, request_id: p.request_id, invoice_action: inv || "keep",
        discretionary_refund: mode === "immediate" && refund === "goodwill", statutory_refund: mode === "immediate" && refund === "statutory" });
      toast(mode === "immediate" ? "Moved to Free — the customer has been emailed" : "Free from the end of the paid period — the customer has been emailed");
      onClose(true);
    } catch (e) { toast(e?.response?.data?.detail || "Downgrade failed", "error"); setBusy(false); }
  };
  const end = co && co.period_end ? fmtDate(co.period_end) : "the end of the paid period";
  return createPortal(
    <div style={box} data-testid="downgrade-dialog">
      <div style={card}>
        <div style={{ fontWeight: 700, color: "var(--gold)", fontSize: 16, marginBottom: 4 }}>Change {s.email} to Free</div>
        {!p && <span className="spinner" />}
        {p && <>
          <div style={{ color: "var(--text-dim)", fontSize: 12.5, marginBottom: 8 }}>Current plan: {PLAN[p.plan] || p.plan} · {p.status}{p.cancel_at_period_end ? " · already set to cancel" : ""}</div>
          <Choice id="downgrade-mode-period-end" checked={mode === "period_end"} onChange={() => setMode("period_end")} title={`At the end of the paid period (${end})`}
                  desc="They keep their paid features until then. No further charges. No refund." />
          <Choice id="downgrade-mode-immediate" checked={mode === "immediate"} onChange={() => setMode("immediate")} title="Immediately"
                  desc="Paid features stop now. No new invoice or charge is created." />
          {needsInv && <div data-testid="downgrade-invoices" style={{ marginTop: 6 }}>
            <div style={{ color: "#fbbf24", fontWeight: 600, marginTop: 6 }}>Unpaid invoice{p.open_invoices.length > 1 ? "s" : ""}: {p.open_invoices.map(i => money(i.amount_gbp)).join(", ")}</div>
            <Choice id="downgrade-invoice-void" checked={inv === "void"} onChange={() => setInv("void")} title="Cancel the unpaid invoice" desc="Nothing more is owed." />
            <Choice id="downgrade-invoice-keep" checked={inv === "keep"} onChange={() => setInv("keep")} title="Keep it due" desc="Stripe can still collect it." />
          </div>}
          {mode === "immediate" && <div style={{ marginTop: 6 }}>
            <Choice id="downgrade-refund-none" checked={refund === "none"} onChange={() => setRefund("none")} title="No refund" />
            {co && co.in_window && <Choice id="downgrade-refund-statutory" checked={refund === "statutory"} onChange={() => setRefund("statutory")}
              title={`14-day cancellation refund: ${money(co.statutory_refund_gbp)}`}
              desc={`Use this if the customer asked to cancel within 14 days (until ${fmtDate(co.window_ends)}). ${co.express_request ? `Less ${money(co.deduction_gbp)} for days used after they asked to start straight away.` : "Full refund: no record that they asked to start straight away."}${co.refer ? ` Check first: ${co.refer}` : ""}`} />}
            {co && co.unused_refund_gbp > 0 && <Choice id="downgrade-refund-goodwill" checked={refund === "goodwill"} onChange={() => setRefund("goodwill")}
              title={`Goodwill refund of unused time: ${money(co.unused_refund_gbp)}`} desc="Optional and at your discretion." />}
          </div>}
          {p.complimentary_until && <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 8 }}>Their complimentary Pro access (until {fmtDate(p.complimentary_until)}) continues. Hardship units are not affected.</div>}
          <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 8 }}>Their cases, letters and files are kept, the Free monthly allowance applies, and they are emailed a confirmation. This is recorded in the audit history.</div>
          <div style={{ display: "flex", gap: 8, marginTop: 14 }}>
            <button className="btn-ghost" data-testid="downgrade-cancel" onClick={() => onClose(false)} disabled={busy} style={{ flex: 1, padding: "10px" }}>Back</button>
            <button className="btn-gold" data-testid="downgrade-confirm" onClick={go} disabled={!ready || busy} style={{ flex: 1, padding: "10px" }}>{busy ? "Working…" : "Confirm downgrade"}</button>
          </div>
        </>}
      </div>
    </div>, document.body);
}

const ACT = { downgrade_free: "Changed to Free", cancel_period_end: "Cancel at period end", undo_cancel: "Undo cancel", cancel_refund: "Cancelled and refunded",
  change_plan: "Plan changed", pause: "Billing paused", resume: "Billing resumed", resync: "Re-synced", statutory_refund: "14-day refund issued", statutory_refund_declined: "14-day refund declined" };

export function SubscriberHistory({ api, userId }) {
  const [items, setItems] = useState(null);
  useEffect(() => { api.get("/admin/subscription-audit", { params: { user_id: userId } }).then(r => setItems(r.data.items)).catch(() => setItems([])); }, [api, userId]);
  return (
    <div data-testid={`sub-history-list-${userId}`} style={{ marginTop: 8, fontSize: 12 }}>
      {items === null && <span className="spinner" />}
      {items && items.length === 0 && <div style={{ color: "var(--text-dim)" }}>No recorded changes yet.</div>}
      {items && items.map(a => (
        <div key={a.id} className="cc-row"><span>{ACT[a.action] || a.action}{a.detail?.plan ? ` → ${PLAN[a.detail.plan] || a.detail.plan}` : ""}{a.detail?.mode ? ` (${a.detail.mode === "immediate" ? "immediately" : "end of period"})` : ""}{a.detail?.refund_gbp ? ` · refund ${money(a.detail.refund_gbp)}` : ""}{a.status === "failed" ? " · failed" : ""}</span>
          <span style={{ color: "var(--text-dim)", flexShrink: 0 }}>{fmtDate(a.at, true)} · {a.actor}</span></div>
      ))}
    </div>
  );
}
