// Business Control Centre: admin-only full-screen workspace. Server enforces admin on every endpoint.
import React, { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { X, LayoutDashboard, Users, CreditCard, Mail, Workflow, Cpu, LifeBuoy, Scale, ShieldCheck, BarChart3, SlidersHorizontal } from "lucide-react";
import { Customers, TestAccounts } from "./cc/Customers";
import { Billing, Analytics } from "./cc/Finance";
import { Automation } from "./cc/Automation";
import { AiSpending, Safeguards } from "./cc/Safeguards";
import { Card, Kpi, money, fmtDate, Attention, LawCompact } from "./cc/ui";

const SECTIONS = [
  ["overview", "Overview", LayoutDashboard], ["customers", "Customer Management", Users], ["billing", "Subscriptions and Billing", CreditCard],
  ["marketing", "Marketing and Emails", Mail], ["automation", "Business Automation", Workflow], ["ai", "AI Usage and Spending", Cpu],
  ["support", "Customer Support", LifeBuoy], ["legal", "Legal Compliance", Scale], ["security", "Security and System Health", ShieldCheck],
  ["reports", "Reports and Analytics", BarChart3], ["advanced", "Advanced Settings", SlidersHorizontal],
];

function Overview({ api, toast }) {
  const [period, setPeriod] = useState("30d");
  const [d, setD] = useState(null);
  const load = () => api.get("/admin/control/overview", { params: { period } }).then(r => setD(r.data)).catch(() => setD(false));
  useEffect(() => { setD(null); load(); }, [period]); // eslint-disable-line react-hooks/exhaustive-deps
  if (d === null) return <div style={{ padding: 30, textAlign: "center" }}><span className="spinner" /></div>;
  if (d === false) return <Card>Could not load the overview.</Card>;
  const m = d.metrics, f = d.financials, rev = f.revenue;
  return (
    <div data-testid="cc-overview">
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 14 }}>
        {[["today", "Today"], ["7d", "7 days"], ["30d", "30 days"], ["month", "This month"], ["year", "This year"]].map(([k, l]) => (
          <button key={k} data-testid={`cc-period-${k}`} onClick={() => setPeriod(k)} className={period === k ? "btn-gold" : "btn-ghost"}
                  style={{ padding: "6px 12px", fontSize: 12, borderRadius: 999 }}>{l}</button>
        ))}
      </div>
      <div className="cc-sub" data-testid="cc-group-now">Customers now</div>
      <div className="cc-grid">
        <Kpi id="customers" label="Genuine customers" value={m.customers} tag="Now" />
        <Kpi id="paying" label="Active paid subscribers" value={m.paying} tag="Now" />
        <Kpi id="past-due" label="Overdue subscribers (payment failed)" value={m.past_due} tag="Now · not paying" />
        <Kpi id="complimentary" label="Complimentary access" value={m.complimentary} tag="Now · not paid" />
        <Kpi id="unverified" label="Unverified accounts" value={m.unverified_accounts} tag="Now · needs review" />
        <Kpi id="active-conversion" label="Active paid conversion" value={m.active_conversion_pct == null ? "—" : `${m.active_conversion_pct}%`} tag={`${m.paying} ÷ ${m.customers} now`} />
        <Kpi id="subscribed-rate" label="Subscribed customer rate" value={m.subscribed_rate_pct == null ? "—" : `${m.subscribed_rate_pct}%`} tag={`${m.paying + m.past_due} ÷ ${m.customers} now`} />
        <Kpi id="mrr" label="Monthly recurring revenue" value={money(m.mrr)} tag="Now · active plans" />
      </div>
      <div className="cc-sub" data-testid="cc-group-period">Activity in this period</div>
      <div className="cc-grid">
        <Kpi id="new-registrations" label="New genuine registrations" value={m.new_registrations} tag="In period" />
        <Kpi id="new-subscriptions" label="New subscriptions" value={m.new_subscriptions} tag="In period" />
        <Kpi id="cancellations" label="Cancellations" value={m.cancellations} tag="In period" />
      </div>
      <div className="cc-sub" data-testid="cc-group-money">Money in this period</div>
      <div className="cc-grid">
        <Kpi id="collected" label="Gross revenue collected" value={rev.available ? money(rev.collected) : "—"} tag="Actual · Stripe" />
        <Kpi id="refunds" label="Refunds" value={rev.available ? `− ${money(rev.refunds + (rev.disputes || 0))}` : "—"} tag={rev.disputes ? "Incl. disputes" : "Actual · Stripe"} />
        <Kpi id="fees" label="Stripe processing fees" value={rev.available ? `− ${money(rev.fees)}` : "—"} tag="Actual · Stripe" />
        <Kpi id="net-collected" label="Net collected revenue" value={f.net_collected == null ? "—" : money(f.net_collected)} tag="Actual · Stripe" />
        <Kpi id="ai-cost" label="AI operating costs" value={`− ${money(f.ai_cost_counted)}`} tag={f.ai_cost_source === "recorded expense" ? "In expenses" : "Estimate"} />
        <Kpi id="expenses" label="Other recorded expenses" value={`− ${money(f.expenses.actual + f.expenses.estimated)}`} tag={f.expenses.estimated ? "Incl. estimates" : "Recorded"} />
        <Kpi id="profit" label="Estimated operating contribution" value={f.estimated_profit == null ? "—" : money(f.estimated_profit)} tag="Estimated" />
      </div>
      <div data-testid="cc-profit-status" style={{ fontSize: 11.5, color: "var(--text-dim)", margin: "8px 0 16px", lineHeight: 1.5 }}>
        Net collected = gross − refunds − Stripe fees. Contribution = net collected − AI costs − other recorded expenses ({f.profit_status}); it is not definitive profit until all business expenses are recorded. {rev.note}.
        Conversion uses current totals: active paid = active subscribers ÷ genuine customers; subscribed = active + overdue ÷ genuine customers. Monthly recurring revenue is what active plans are worth per month, not money received.
        Excluded from customer figures: {m.excluded_accounts.test} test, {m.excluded_accounts.demo} demo, {m.excluded_accounts.internal} internal.
      </div>
      <Attention items={d.attention} api={api} onChange={load} toast={toast} />
      <div className="cc-two">
        <LawCompact law={d.law} />
        <Card title="AI operating costs" testid="cc-ai-compact">
          <div className="cc-row"><span>Today (estimate)</span><strong>{money(d.ai.today_gbp)}</strong></div>
          <div className="cc-row"><span>This month (estimate)</span><strong>{money(d.ai.month_gbp)}</strong></div>
          <div className="cc-row"><span>Daily alert / brake</span><span>{money(d.ai.daily_alert_gbp)} / {money(d.ai.brake_limit_gbp)}</span></div>
          <div className="cc-row"><span>Usage protection</span><span style={{ color: d.ai.protections_on ? "#86efac" : "#fca5a5" }}>{d.ai.protections_on ? "On" : "Check"}</span></div>
        </Card>
      </div>
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>Period from {fmtDate(d.start)}. Test, demo, internal and unverified accounts are excluded from customer figures; AI costs include all usage.</div>
    </div>
  );
}

export function ControlCentre({ api, toast, prompt, confirm, slots, onClose }) {
  const [sec, setSec] = useState("overview");
  const S = slots;
  const body = {
    overview: <Overview api={api} toast={toast} />,
    customers: <><Customers api={api} toast={toast} />{S.subscribers}{S.compPro}{S.compFirm}{S.allowances}</>,
    billing: <><Billing api={api} toast={toast} confirm={confirm} />{S.finance}{S.commissions}</>,
    marketing: <>{S.emailPrefs}{S.testimonials}</>,
    automation: <Automation api={api} toast={toast} />,
    ai: <AiSpending api={api} />,
    support: <>{S.suggestions}{S.solicitorBrief}</>,
    legal: <LegalSection api={api} research={S.research} />,
    security: <><SecuritySection api={api} />{S.releases}</>,
    reports: <><Analytics api={api} />{S.founderFinance}</>,
    advanced: <><Safeguards api={api} />{S.fairUse}{S.lawMonitoring}<TestAccounts api={api} toast={toast} />{S.stripeResync}{S.priceAudit}{S.signature}</>,
  }[sec];
  return createPortal(
    <div data-testid="control-centre" className="cc-root">
      <aside className="cc-nav">
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "4px 6px 14px" }}>
          <img src="/assets/logo-notag.png" alt="AI Advocate" style={{ height: 30 }} />
          <button className="cc-close" data-testid="cc-close-btn" onClick={onClose} aria-label="Close"><X size={20} /></button>
        </div>
        <div className="cc-nav-title">Business Control Centre</div>
        <nav className="cc-nav-list">
          {SECTIONS.map(([k, l, Icon]) => (
            <button key={k} data-testid={`cc-nav-${k}`} onClick={() => setSec(k)} className={`cc-nav-btn${sec === k ? " on" : ""}`}>
              <Icon size={16} /><span>{l}</span>
            </button>
          ))}
        </nav>
      </aside>
      <main className="cc-main">
        <h1 className="cc-h1" data-testid="cc-section-title">{SECTIONS.find(s => s[0] === sec)[1]}</h1>
        {body}
      </main>
    </div>,
    document.body
  );
}

function LegalSection({ api, research }) {
  const [law, setLaw] = useState(null);
  useEffect(() => { api.get("/admin/control/overview", { params: { period: "today" } }).then(r => setLaw(r.data.law)).catch(() => setLaw(false)); }, [api]);
  return (
    <>
      {law ? <LawCompact law={law} /> : law === null ? <Card><span className="spinner" /></Card> : <Card>Could not load monitoring.</Card>}
      <Card title="Detailed monitoring controls"><div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>Emergency stop, manual checks and professional review are in Advanced Settings → Law monitoring. Legal interpretations are never approved automatically.</div></Card>
      {research}
    </>
  );
}

function SecuritySection({ api }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/admin/control/automation").then(r => setD(r.data)).catch(() => setD(false)); }, [api]);
  const b = d && d.backups;
  return (
    <Card title="System health and backups" testid="cc-security">
      {!d && <span className="spinner" />}
      {b && (<>
        <div className="cc-row"><span>Database backups</span><span data-testid="cc-backup-status" style={{ color: b.status === "ok" ? "#86efac" : "#fbbf24" }}>{b.status === "ok" ? "Healthy" : b.status === "confirmed_by_provider" ? "Confirmed by Emergent Support" : b.status === "not_verified" ? "Not verified" : b.status}</span></div>
        {(b.facts || []).map(([k, v]) => <div key={k} className="cc-row" data-testid={`cc-backup-fact-${k.toLowerCase().replace(/\W+/g, "-")}`}><span>{k}</span><span style={{ textAlign: "right" }}>{v}</span></div>)}
        {b.last_backup && <div className="cc-row"><span>Last successful backup</span><span>{fmtDate(b.last_backup, true)}</span></div>}
        {b.next_backup && <div className="cc-row"><span>Next scheduled backup</span><span>{fmtDate(b.next_backup, true)}</span></div>}
        {b.note && <div style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 8, lineHeight: 1.5 }}>{b.note} Restores are never automatic and always need your approval.</div>}
        <div className="cc-sub" data-testid="cc-release-testing">Release testing</div>
        {[["Development testing", "Accepted by director"], ["Separate ChatGPT assessment", "Deferred by director (not performed)"],
          ["Independent tester and customer feedback", "Active"]].map(([k, v]) => <div key={k} className="cc-row"><span>{k}</span><span style={{ textAlign: "right" }}>{v}</span></div>)}
        {Object.entries(d.last_runs).map(([k, v]) => <div key={k} className="cc-row"><span>Scheduled job: {k}</span><span>{v ? fmtDate(v, true) : "no run recorded"}</span></div>)}
      </>)}
    </Card>
  );
}
