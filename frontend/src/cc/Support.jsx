import React, { useEffect, useState } from "react";
import { Card, Kpi, money, fmtDate } from "./ui";

const STATUS = { pending: "Refund to pay", processing: "Processing", refunded: "Refunded", refunded_manually: "Refunded",
                 declined: "No refund due (declined)", no_refund_due: "No refund due" };

function RefundCases({ api, toast, confirm }) {
  const [items, setItems] = useState(null);
  const [declining, setDeclining] = useState(null);
  const [note, setNote] = useState("");
  const load = () => api.get("/admin/statutory-cases").then(r => setItems(r.data.items)).catch(() => setItems([]));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const post = async (c, decision, n = "") => {
    try { await api.post(`/admin/statutory-cases/${c.id}`, { decision, note: n }); toast(decision === "refund" ? "Recorded as refunded" : "Recorded: no refund due"); setDeclining(null); setNote(""); load(); }
    catch (e) { toast(e?.response?.data?.detail || "Could not complete", "error"); }
  };
  const markRefunded = async (c) => {
    const msg = `Confirm you have refunded ${money(c.facts.statutory_refund_gbp)} to ${c.email} using the existing Refund control or Stripe Dashboard?`
      + (c.stripe_refunded_gbp ? ` Stripe already shows ${money(c.stripe_refunded_gbp)} refunded on this payment.` : "");
    if (await confirm({ title: "Cancellation refund", message: msg, confirmLabel: "Mark refunded" })) post(c, "refund");
  };
  const pending = (items || []).filter(c => c.status === "pending");
  return (
    <Card title={`Cancellation refunds${items ? ` (${pending.length} to decide)` : ""}`} testid="cc-refund-cases">
      {items === null && <span className="spinner" />}
      {items && items.length === 0 && <div style={{ fontSize: 13, color: "var(--text-dim)" }}>No 14-day cancellations so far.</div>}
      {(items || []).slice(0, 20).map(c => {
        const late = typeof c.days_remaining === "number" && c.days_remaining < 0;
        return (
          <div key={c.id} className="cc-row" data-testid={`cc-refund-case-${c.id}`} style={{ alignItems: "flex-start", flexWrap: "wrap" }}>
            <div style={{ minWidth: 0, flex: "1 1 320px" }}>
              <div>{c.email} · <strong>{money(c.facts.statutory_refund_gbp)}</strong> · <span data-testid={`cc-refund-status-${c.id}`}>{STATUS[c.status] || c.status}</span></div>
              <div style={{ fontSize: 11.5, color: "var(--text-dim)", lineHeight: 1.5 }}>
                Cancelled {fmtDate(c.cancelled_at || c.at)}{c.channel ? ` (${c.channel.replace("_", "-")})` : ""}
                {c.refund_due_by && <> · refund due by <strong>{fmtDate(c.refund_due_by)}</strong>{c.status === "pending" &&
                  <span data-testid={`cc-refund-days-${c.id}`} style={{ color: late ? "#fca5a5" : c.days_remaining <= 3 ? "var(--gold)" : "inherit" }}>
                    {late ? ` · ${Math.abs(Math.floor(c.days_remaining))} days overdue` : ` · ${Math.ceil(c.days_remaining)} days left`}</span>}</>}
              </div>
              {c.facts.calculation && <div data-testid={`cc-refund-calc-${c.id}`} style={{ fontSize: 11.5, color: "var(--text-dim)" }}>{c.facts.calculation}</div>}
              {c.status === "pending" && c.reason && <div style={{ fontSize: 11.5, color: "var(--text-dim)" }}>{c.reason}</div>}
              {c.stripe_refunded_gbp > 0 && <div data-testid={`cc-refund-stripe-${c.id}`} style={{ fontSize: 11.5, color: "#86efac" }}>Stripe shows {money(c.stripe_refunded_gbp)} already refunded on this payment.</div>}
              {declining === c.id && <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                <input className="input" data-testid={`cc-refund-decline-note-${c.id}`} value={note} onChange={e => setNote(e.target.value)} placeholder="Why no statutory refund is due" style={{ flex: 1, fontSize: 12 }} />
                <button className="btn-ghost" data-testid={`cc-refund-decline-save-${c.id}`} onClick={() => post(c, "decline", note)} style={{ padding: "4px 10px", fontSize: 12 }}>Save</button>
              </div>}
            </div>
            {c.status === "pending" && <div style={{ display: "flex", gap: 6, flexShrink: 0 }}>
              <button className="btn-gold" data-testid={`cc-refund-approve-${c.id}`} onClick={() => markRefunded(c)} style={{ padding: "4px 10px", fontSize: 12 }}>Mark refunded</button>
              <button className="btn-ghost" data-testid={`cc-refund-decline-${c.id}`} onClick={() => setDeclining(declining === c.id ? null : c.id)} style={{ padding: "4px 10px", fontSize: 12 }}>No refund due</button>
            </div>}
          </div>);
      })}
      <RecordCancellation api={api} toast={toast} confirm={confirm} onDone={load} />
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>A 14-day cancellation ends the subscription immediately. The refund must be paid within 14 days of the cancellation. Pay it with the existing Refund control or Stripe Dashboard, then mark it here. Automatic refunds are off.</div>
    </Card>
  );
}

function RecordCancellation({ api, toast, confirm, onDone }) {
  const [f, setF] = useState({ email: "", received_at: new Date().toISOString().slice(0, 10), channel: "email" });
  const go = async () => {
    if (!(await confirm({ title: "Record a 14-day cancellation", message: `End ${f.email}'s subscription now under the 14-day right, effective ${f.received_at}? The customer is emailed a confirmation.`, confirmLabel: "Record cancellation", danger: true }))) return;
    try { const { data } = await api.post("/admin/statutory-cases/record-cancellation", f); toast(`Recorded · refund ${money(data.refund_gbp)} due by ${fmtDate(data.refund_due_by)}`); setF({ ...f, email: "" }); onDone(); }
    catch (e) { toast(e?.response?.data?.detail || "Could not record", "error"); }
  };
  return (
    <details style={{ marginTop: 10 }} data-testid="cc-record-cancellation">
      <summary style={{ cursor: "pointer", fontSize: 12.5, color: "var(--gold)" }}>Record a 14-day cancellation received by email, phone or letter</summary>
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 8 }}>
        <input className="input" data-testid="cc-record-cancel-email" placeholder="Customer email" value={f.email} onChange={e => setF({ ...f, email: e.target.value })} style={{ flex: "2 1 200px", fontSize: 12 }} />
        <input className="input" type="date" data-testid="cc-record-cancel-date" value={f.received_at} onChange={e => setF({ ...f, received_at: e.target.value })} style={{ flex: "1 1 130px", fontSize: 12 }} />
        <select className="input" data-testid="cc-record-cancel-channel" value={f.channel} onChange={e => setF({ ...f, channel: e.target.value })} style={{ flex: "1 1 100px", fontSize: 12 }}>
          {["email", "phone", "letter", "other"].map(x => <option key={x} value={x}>{x}</option>)}
        </select>
        <button className="btn-gold" data-testid="cc-record-cancel-submit" disabled={!f.email.includes("@")} onClick={go} style={{ padding: "4px 12px", fontSize: 12 }}>Record</button>
      </div>
    </details>
  );
}

function LexReports({ api, toast }) {
  const [d, setD] = useState(null);
  const load = () => api.get("/admin/control/support").then(r => setD(r.data)).catch(() => setD(false));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const resolve = (id) => api.post(`/admin/control/support/reports/${id}/resolve`).then(() => { toast("Marked resolved"); load(); }).catch(() => toast("Could not update", "error"));
  if (!d) return <Card title="Reported Lex answers">{d === null ? <span className="spinner" /> : "Could not load."}</Card>;
  return (
    <>
      <div className="cc-grid">
        <Kpi id="open-lex-reports" label="Unresolved Lex answer reports" value={d.open_lex_reports} />
        <Kpi id="open-suggestions" label="Open customer suggestions" value={d.open_suggestions} />
        <Kpi id="refund-decisions" label="Refund decisions waiting" value={d.pending_refund_decisions} />
      </div>
      <Card title="Reported Lex answers (thumbs down)" testid="cc-lex-reports">
        {d.lex_reports.length === 0 && <div style={{ fontSize: 13, color: "var(--text-dim)" }}>No reports.</div>}
        <div style={{ maxHeight: 360, overflowY: "auto" }}>
          {d.lex_reports.map(x => (
            <div key={x.id} className="cc-row" data-testid={`cc-lex-report-${x.id}`} style={{ alignItems: "flex-start" }}>
              <div style={{ minWidth: 0 }}>
                <div style={{ fontSize: 13 }}>{x.comment || <span style={{ color: "var(--text-dim)" }}>No comment given</span>}</div>
                <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{x.reporter === "account_deleted"
                  ? <span data-testid={`cc-lex-report-deleted-${x.id}`} style={{ color: "var(--gold)" }}>Account no longer exists — test or customer unconfirmed (proposed: kept visible)</span>
                  : (x.email || "unknown")} · {x.surface} · {fmtDate(x.created_at, true)}</div>
              </div>
              {x.resolved_at ? <span style={{ fontSize: 11.5, color: "#86efac", flexShrink: 0 }}>Resolved</span>
                : <button className="btn-ghost" data-testid={`cc-lex-report-resolve-${x.id}`} onClick={() => resolve(x.id)} style={{ padding: "4px 10px", fontSize: 12, flexShrink: 0 }}>Resolve</button>}
            </div>
          ))}
        </div>
        <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>Support requests and complaints arrive by email at support@aiadvocate.co.uk; there is no separate in-app ticket system.</div>
      </Card>
    </>
  );
}

// Advanced System Settings: historical feedback from confirmed test, developer and internal accounts (read-only).
export function DevelopmentFeedback({ api }) {
  const [rows, setRows] = useState(null);
  useEffect(() => { api.get("/admin/control/support", { params: { scope: "development" } }).then(r => setRows(r.data.lex_reports)).catch(() => setRows(false)); }, [api]);
  if (!rows) return rows === null ? <span className="spinner" /> : <div style={{ fontSize: 13 }}>Could not load.</div>;
  return (
    <div data-testid="cc-dev-feedback" style={{ maxHeight: 300, overflowY: "auto" }}>
      {rows.length === 0 && <div style={{ fontSize: 13, color: "var(--text-dim)" }}>None.</div>}
      {rows.map(x => (
        <div key={x.id} className="cc-row" data-testid={`cc-dev-feedback-${x.id}`}>
          <div style={{ minWidth: 0 }}>
            <div style={{ fontSize: 13 }}>{x.comment || <span style={{ color: "var(--text-dim)" }}>No comment given</span>}</div>
            <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{x.email} · {x.surface} · {fmtDate(x.created_at, true)}</div>
          </div>
        </div>))}
    </div>
  );
}

export function Support({ api, toast, confirm, suggestions }) {
  return <><LexReports api={api} toast={toast} /><RefundCases api={api} toast={toast} confirm={confirm} />{suggestions}</>;
}

export function Growth({ api }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/admin/control/overview", { params: { period: "30d" } }).then(r => setD(r.data.metrics)).catch(() => setD(false)); }, [api]);
  return (
    <Card title="Acquisition, conversion and retention (last 30 days)" testid="cc-growth">
      {d === null && <span className="spinner" />}
      {d && <div className="cc-grid">
        <Kpi id="g-registrations" label="New genuine registrations" value={d.new_registrations} tag="Actual" />
        <Kpi id="g-subscriptions" label="New subscriptions" value={d.new_subscriptions} tag="Actual · Stripe" />
        <Kpi id="g-cancellations" label="Cancellations" value={d.cancellations} tag="Actual" />
        <Kpi id="g-conversion" label="Active paid conversion" value={d.active_conversion_pct == null ? "—" : `${d.active_conversion_pct}%`} tag="Now" />
      </div>}
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>Trustpilot review invitations are sent automatically (a week after a customer's first Lex chat and before renewals); review scores are kept on Trustpilot, not in this app.</div>
    </Card>
  );
}

const KIND = { reminder_year_early: "Yearly renewal reminder (early)", reminder_year_final: "Yearly renewal reminder (final)", reminder_6m: "Six-monthly renewal reminder",
  renewal_cooling_off: "Renewal 14-day cancellation notice", end_of_contract: "Cancellation acknowledgement", contract_confirmation: "Contract terms confirmation", payment_failed: "Failed payment notice" };

export function CancellationInsights({ api }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/admin/control/cancellation-feedback").then(r => setD(r.data)).catch(() => setD(false)); }, [api]);
  return (
    <Card title="Why customers cancel (last 90 days)" testid="cc-cancel-insights">
      {d === null && <span className="spinner" />}
      {d === false && <div style={{ color: "var(--text-dim)", fontSize: 12.5 }}>Cancellation feedback is unavailable right now.</div>}
      {d && d.total_90d === 0 && <div data-testid="cc-cancel-empty" style={{ color: "var(--text-dim)", fontSize: 12.5 }}>No customer cancellations in the last 90 days.</div>}
      {d && d.total_90d > 0 && <div data-testid="cc-cancel-reasons" style={{ fontSize: 12.5 }}>
        {d.by_reason.map(r => (
          <div key={r.id} className="cc-row" data-testid={`cc-cancel-reason-${r.id}`}>
            <span>{r.label}</span><span style={{ flexShrink: 0 }}>{r.count} · {r.pct}%</span></div>))}
      </div>}
      {d && d.months.length > 0 && <div data-testid="cc-cancel-trend" style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 10 }}>
        Cancellations by month: {d.months.map(m => `${m.month} (${m.total})`).join(" · ")}</div>}
      {d && d.comments.length > 0 && <div data-testid="cc-cancel-comments" style={{ marginTop: 10, fontSize: 12.5 }}>
        <div style={{ fontWeight: 600, marginBottom: 4 }}>Recent comments</div>
        {d.comments.map((c, i) => <div key={i} className="cc-row" style={{ alignItems: "flex-start" }}>
          <span>“{c.comment}” <span style={{ color: "var(--text-dim)" }}>· {c.reason}</span></span>
          <span style={{ color: "var(--text-dim)", flexShrink: 0 }}>{fmtDate(c.at)}{c.plan ? ` · ${c.plan}` : ""}</span></div>)}
      </div>}
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>Reasons are optional for customers. Test, demo and internal accounts are excluded. No offers are made automatically.</div>
    </Card>
  );
}

export function UsagePreferences({ api }) {
  const [d, setD] = useState(null);
  const load = () => api.get("/admin/control/usage-preferences").then(r => setD(r.data)).catch(() => setD(false));
  useEffect(() => { load(); const id = setInterval(load, 60000); return () => clearInterval(id); }, [api]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <Card title="Customer usage preferences" testid="cc-usage-prefs" right={<button className="btn-ghost" style={{ padding: "4px 10px", fontSize: 12 }} onClick={load} data-testid="cc-usage-prefs-refresh">Refresh</button>}>
      {d === null && <span className="spinner" />}
      {d === false && <div style={{ color: "var(--text-dim)", fontSize: 12.5 }}>Usage preferences are unavailable right now.</div>}
      {d && <>
        <div className="cc-grid">
          <Kpi id="up-total" label="Genuine customer accounts" value={d.total_customers} />
          <Kpi id="up-personal" label="Personal" value={d.counts.personal} tag={`${d.pct.personal}%`} />
          <Kpi id="up-business" label="Business" value={d.counts.business} tag={`${d.pct.business}%`} />
          <Kpi id="up-both" label="Both" value={d.counts.both} tag={`${d.pct.both}%`} />
          <Kpi id="up-skip" label="Skip for now" value={d.counts.skip} />
          <Kpi id="up-unanswered" label="Not yet answered" value={d.not_answered} />
          <Kpi id="up-bizboth" label="Business + Both" value={d.business_or_both} tag={`${d.business_or_both_pct}% of respondents`} />
        </div>
        <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }} data-testid="cc-usage-prefs-note">
          Percentages use {d.respondents} respondents: {d.denominator}. Test, demo and internal accounts are excluded. These are stated preferences, not confirmed demand for a Business plan. Updates on refresh and every minute.</div>
      </>}
    </Card>
  );
}

const bold = (s) => s.split(/\*\*(.+?)\*\*/g).map((p, i) => i % 2 ? <strong key={i}>{p}</strong> : p);
const cells = (l) => l.trim().replace(/^\||\|$/g, "").split("|").map(c => c.trim());
function MdText({ text }) {
  const out = [];
  const lines = text.split("\n");
  for (let i = 0; i < lines.length; i++) {
    if (!/^\s*\|/.test(lines[i])) { out.push(<MdLine key={i} l={lines[i]} />); continue; }
    const rows = [];
    while (i < lines.length && /^\s*\|/.test(lines[i])) { if (!/^\s*\|[\s|:-]+\|\s*$/.test(lines[i])) rows.push(cells(lines[i])); i++; }
    i--;
    out.push(<table key={`t${i}`} style={{ borderCollapse: "collapse", width: "100%", margin: "6px 0", fontSize: 12 }}><tbody>
      {rows.map((r, ri) => <tr key={ri}>{r.map((c, ci) => <td key={ci} style={{ border: "1px solid var(--line)", padding: "4px 6px", verticalAlign: "top", fontWeight: ri === 0 ? 700 : 400 }}>{bold(c)}</td>)}</tr>)}
    </tbody></table>);
  }
  return out;
}
function MdLine({ l }) {
  return [l].map((l, i) => {
    const h = l.match(/^(#{1,3})\s+(.*)/);
    if (h) return <div key={i} style={{ fontWeight: 700, color: "var(--gold)", fontSize: h[1].length === 1 ? 16 : 14, margin: "10px 0 4px" }}>{bold(h[2])}</div>;
    if (/^---+$/.test(l.trim())) return <hr key={i} style={{ border: 0, borderTop: "1px solid var(--line)", margin: "8px 0" }} />;
    return <div key={i}>{bold(l.replace(/^> ?/, "")) || "\u00a0"}</div>;
  });
}

export function LegalDrafts({ api }) {
  const [files, setFiles] = useState(null);
  const [doc, setDoc] = useState(null);
  useEffect(() => { api.get("/admin/control/legal-drafts").then(r => setFiles(r.data.files)).catch(() => setFiles(false)); }, [api]);
  const open = (n) => { setDoc({ name: n, text: null }); api.get("/admin/control/legal-drafts", { params: { name: n } }).then(r => setDoc(r.data)).catch(() => setDoc({ name: n, text: "Could not load this document." })); };
  return (
    <Card title="Terms & Privacy v2.0 — drafts for your approval (not published)" testid="cc-legal-drafts">
      {files === null && <span className="spinner" />}
      {files === false && <div style={{ color: "var(--text-dim)", fontSize: 12.5 }}>Drafts are unavailable right now.</div>}
      {files && <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>{files.map(n => (
        <button key={n} className="btn-ghost" style={{ padding: "5px 10px", fontSize: 12 }} onClick={() => open(n)} data-testid={`cc-legal-draft-${n.replace(/\W+/g, "-").toLowerCase()}`}>{n.replace(/\.md$/, "").replace(/_/g, " ")}</button>))}</div>}
      {doc && <div data-testid="cc-legal-draft-view" style={{ marginTop: 10, maxHeight: 480, overflowY: "auto", whiteSpace: "pre-wrap", fontSize: 12.5, lineHeight: 1.6, background: "rgba(0,0,0,.25)", border: "1px solid var(--line)", borderRadius: 10, padding: 12 }}>
        {doc.text === null ? <span className="spinner" /> : <MdText text={doc.text} />}</div>}
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>Visible to administrators only. Customers still see the current Terms. Nothing is sent or published from here.</div>
    </Card>
  );
}

export function WebhookCheck({ api }) {
  const [d, setD] = useState(null);
  const run = () => { setD(null); api.get("/admin/billing/webhook-check").then(r => setD(r.data)).catch(e => setD({ error: e?.response?.data?.detail || "Check failed" })); };
  useEffect(run, [api]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <Card title="Stripe payment notifications" testid="cc-webhook-check">
      {d === null && <span className="spinner" />}
      {d?.error && <div data-testid="cc-webhook-error" style={{ fontSize: 12.5, color: "#fca5a5" }}>{d.error}</div>}
      {d && !d.error && <div style={{ fontSize: 12.5 }}>
        <div data-testid="cc-webhook-status" style={{ marginBottom: 6 }}>{d.missing.length === 0
          ? "All required payment events reach AI Advocate."
          : `Not received from Stripe: ${d.missing.join(", ")}. Add them to the AI Advocate webhook in Stripe → Developers → Webhooks.`}</div>
        {d.endpoints.map((e, i) => <div key={i} className="cc-row"><span style={{ wordBreak: "break-all" }}>{e.url}</span>
          <span style={{ color: "var(--text-dim)", flexShrink: 0 }}>{e.status}{e.livemode ? " · live" : " · test"}</span></div>)}
      </div>}
    </Card>
  );
}

export function ComplianceRecords({ api }) {
  const [items, setItems] = useState(null);
  useEffect(() => { api.get("/admin/compliance-notices").then(r => setItems(r.data.items)).catch(() => setItems([])); }, [api]);
  return (
    <div data-testid="cc-compliance-records" style={{ fontSize: 12.5 }}>
      <div style={{ color: "var(--text-dim)", marginBottom: 6 }}>Every subscription notice sent automatically (sent daily at 9am UK). New-regime notices apply to subscriptions started on or after 1 January 2027.</div>
      {items === null && <span className="spinner" />}
      {items && items.length === 0 && <div style={{ color: "var(--text-dim)" }}>No notices sent yet.</div>}
      {(items || []).slice(0, 100).map(n => (
        <div key={n._id} className="cc-row"><span>{KIND[n.kind] || n.kind} · {n.email}</span>
          <span style={{ color: n.sent ? "var(--text-dim)" : "#fca5a5", flexShrink: 0 }}>{fmtDate(n.at, true)}{n.sent ? "" : " · not delivered"}</span></div>
      ))}
    </div>
  );
}


const gbp = (v) => (v === null || v === undefined ? "—" : `£${Number(v).toFixed(2)}`);

export function CustomerSpend({ api }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(null);
  useEffect(() => { api.get("/admin/control/customer-spend").then(r => setD(r.data)).catch(() => setD(false)); }, [api]);
  return (
    <Card title="Customer AI spending (estimated, last 30 days)" testid="cc-customer-spend">
      {d === null && <span className="spinner" />}
      {d === false && <div style={{ fontSize: 12.5, color: "var(--text-dim)" }}>Spending data is unavailable right now.</div>}
      {d && <>
        <div data-testid="cc-spend-totals" style={{ fontSize: 12.5, marginBottom: 8 }}>
          Genuine customers {gbp(d.customer_total_30d_gbp)} · testing &amp; internal {gbp(d.testing_internal_30d_gbp)} · background tasks {gbp(d.background_30d_gbp)}</div>
        {d.customers.length === 0 && <div style={{ fontSize: 12.5, color: "var(--text-dim)" }}>No customer AI spending in the last 30 days.</div>}
        {d.customers.map(m => (
          <div key={m.user_id} data-testid={`cc-spend-row-${m.user_id}`} style={{ borderTop: "1px solid var(--line)", padding: "6px 0", fontSize: 12.5 }}>
            <div className="cc-row" style={{ cursor: "pointer", flexWrap: "wrap", gap: 4 }} onClick={() => setOpen(open === m.user_id ? null : m.user_id)}>
              <span style={{ wordBreak: "break-all" }}>{m.email} <span style={{ color: "var(--text-dim)" }}>({m.tier}{m.first_week ? " · first week" : ""})</span></span>
              <span>today {gbp(m.today_gbp)} · 7d {gbp(m.d7_gbp)} · 30d {gbp(m.d30_gbp)}</span>
            </div>
            {open === m.user_id && <div data-testid={`cc-spend-detail-${m.user_id}`} style={{ color: "var(--text-dim)", marginTop: 4, lineHeight: 1.6 }}>
              <div>This billing month {gbp(m.period_gbp)} · requests {m.successful_30d}/{m.requests_30d} answered · average {gbp(m.avg_per_request_gbp)} per answered request</div>
              <div>Monthly revenue after VAT and card fees {gbp(m.monthly_revenue_net_gbp)} · estimated 30-day contribution {gbp(m.est_contribution_30d_gbp)}</div>
              <div>By model: {m.by_model.map(x => `${x.model} ${gbp(x.cost_gbp)}`).join(" · ")}</div>
              <div>By feature: {m.by_feature.map(x => `${x.feature || "other"} ${gbp(x.cost_gbp)}`).join(" · ")}</div>
            </div>}
          </div>))}
        <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>{d.note} Monitoring only — no customer is restricted by these figures.</div>
      </>}
    </Card>
  );
}