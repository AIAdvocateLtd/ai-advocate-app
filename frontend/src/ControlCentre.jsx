// Business Control Centre: admin-only full-screen workspace. Server enforces admin on every endpoint.
import React, { useEffect, useState } from "react";
import { DeletionSyncStatus, AiSpendByCategory } from "./cc/RecordsAndSpend";
import { createPortal } from "react-dom";
import { X, LayoutDashboard, Users, CreditCard, TrendingUp, LifeBuoy, SlidersHorizontal } from "lucide-react";
import { Customers, CustomerSearch, TestAccounts } from "./cc/Customers";
import { Billing } from "./cc/Finance";
import { Automation } from "./cc/Automation";
import { AiSpending, Safeguards } from "./cc/Safeguards";
import { InternalDuplicates } from "./AdminAllowances";
import { Support, Growth, ComplianceRecords, DevelopmentFeedback, CancellationInsights, WebhookCheck, CustomerSpend, UsagePreferences, LegalDrafts } from "./cc/Support";
import { Card, Kpi, money, fmtDate, Attention, LawCompact } from "./cc/ui";

const SECTIONS = [
  ["overview", "Business Overview", LayoutDashboard], ["customers", "Customer Management", Users], ["finance", "Finance & Billing", CreditCard],
  ["marketing", "Marketing & Growth", TrendingUp], ["support", "Customer Support", LifeBuoy],
];
const ADVANCED = ["advanced", "Advanced System Settings", SlidersHorizontal];

const sec = (v) => (v == null ? "—" : `${v} s`);
const pc = (v) => (v == null ? "—" : `${Math.round(v * 100)}%`);

function LexPerf({ p }) {
  const rows = [
    ["Typical answer time", `${sec(p.total_s.median)} (95%: ${sec(p.total_s.p95)})`], ["Time before text appears", sec(p.first_visible_s.median)],
    ["Slow answers (over 40 s)", pc(p.slow_share)], ["Writing / review / edit", `${sec(p.draft_s)} / ${sec(p.review_s)} / ${sec(p.edit_s)}`],
    ["Legal research", sec(p.research_s)], ["Reviewed · rewritten · targeted fixes", `${pc(p.reviewed_share)} · ${pc(p.rewrite_share)} · ${pc(p.patched_share)}`],
    ["Deep model (Opus) share", pc(p.deep_model_share)], ["Deeper reasoning on the everyday model", pc(p.everyday_share)],
    ["Requests completed / interrupted / failed",
      `${p.requests.completed || 0} / ${p.requests.interrupted || 0} / ${p.requests.failed || 0}`],
    ["Lex AI cost per answer (writing, review, edit — estimate)", p.cost_per_answer_gbp == null ? "—" : `${(p.cost_per_answer_gbp * 100).toFixed(1)}p`],
  ];
  return (
    <Card title={`Lex speed & cost · ${p.answers} answers (${p.measured} timed end to end)`}>
      <div data-testid="cc-lex-performance">
        {rows.map(([k, v], j) => <div className="cc-row" key={k} data-testid={`cc-lex-perf-row-${j}`}><span>{k}</span><span>{v}</span></div>)}
        <div className="cc-note" style={{ fontSize: 11, opacity: 0.7, marginTop: 6 }}>Customer answers only (test, demo and internal accounts excluded). Aggregates only — no conversation content.</div>
      </div>
    </Card>
  );
}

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
        <Kpi id="expenses" label="Operating expenses (recorded)" value={`− ${money(f.expenses.actual + f.expenses.estimated)}`} tag={f.expenses.estimated ? "Incl. estimates" : "Recorded"} />
        <Kpi id="profit" label="Estimated operating contribution" value={f.estimated_profit == null ? "—" : money(f.estimated_profit)} tag="Estimated" />
      </div>
      <div data-testid="cc-profit-status" style={{ fontSize: 11.5, color: "var(--text-dim)", margin: "8px 0 16px", lineHeight: 1.5 }}>
        Net collected = gross − refunds − Stripe fees. Contribution = net collected − AI costs − other recorded expenses ({f.profit_status}); it is not definitive profit until all business expenses are recorded. {rev.note}.
        Conversion uses current totals: active paid = active subscribers ÷ genuine customers; subscribed = active + overdue ÷ genuine customers. Monthly recurring revenue is what active plans are worth per month, not money received.
        Excluded from customer figures: {m.excluded_accounts.test} test, {m.excluded_accounts.demo} demo, {m.excluded_accounts.internal} internal.
      </div>
      <Attention items={d.attention} api={api} onChange={load} toast={toast} />
      {d.lex_performance && <LexPerf p={d.lex_performance} />}
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 4 }}>Routine automatic work (law monitoring, renewals, reminders, payment retries, backups, security checks) only appears here if it fails or needs you.</div>
      <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 8 }}>Period from {fmtDate(d.start)}. Test, demo, internal and unverified accounts are excluded from customer figures; AI costs include all usage.</div>
    </div>
  );
}

function Section({ title, testid, children, open }) {
  return (
    <details className="cc-card" data-testid={testid} open={open} style={{ padding: 0 }}>
      <summary className="cc-card-head" style={{ cursor: "pointer", padding: "14px 16px", margin: 0 }}><span>{title}</span></summary>
      <div style={{ padding: "0 16px 14px" }}>{children}</div>
    </details>
  );
}

function AdvancedSettings({ api, toast, S }) {
  return (
    <div data-testid="cc-advanced">
      <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginBottom: 12 }}>Configuration, history and audit records for everything that runs automatically. Nothing here needs routine attention.</div>
      <Section title="Feature status" testid="cc-adv-releases">{S.releases}</Section>
      <Section title="System health, backups and recovery" testid="cc-adv-health"><DeletionSyncStatus api={api} /><SecuritySection api={api} /></Section>
      <Section title="Automation configuration, reports and audit trail" testid="cc-adv-automation"><Automation api={api} toast={toast} /></Section>
      <Section title="Financial safeguards and allowances" testid="cc-adv-safeguards"><Safeguards api={api} /><CustomerSpend api={api} />{S.fairUse}</Section>
      <Section title="Legal compliance and automatic law monitoring" testid="cc-adv-legal"><LegalSection api={api} research={S.research} />{S.lawMonitoring}{S.solicitorBrief}</Section>
      <Section title="Subscription compliance records (notices and consents)" testid="cc-adv-compliance"><ComplianceRecords api={api} /></Section>
      <Section title="Stripe tools (re-sync, price audit)" testid="cc-adv-stripe">{S.stripeResync}{S.priceAudit}</Section>
      <Section title="Developer, internal and test accounts" testid="cc-adv-accounts"><TestAccounts api={api} toast={toast} /></Section>
      <Section title="Development and test feedback (history)" testid="cc-adv-dev-feedback"><DevelopmentFeedback api={api} /></Section>
      <Section title="Development and test accounts — duplicate review (history)" testid="cc-adv-internal-dups"><InternalDuplicates api={api} /></Section>
      <Section title="Founder records, firms and commissions" testid="cc-adv-founder">{S.founderFinance}{S.signature}{S.compFirm}{S.commissions}</Section>
    </div>
  );
}

export function ControlCentre({ api, toast, prompt, confirm, slots, onClose }) {
  const [sec, setSec] = useState("overview");
  const S = slots;
  const body = {
    overview: <Overview api={api} toast={toast} />,
    customers: <><CustomerSearch api={api} toast={toast} />{S.subscribers}{S.compPro}{S.allowances}<Customers api={api} toast={toast} /></>,
    finance: <>{S.finance}<Billing api={api} toast={toast} confirm={confirm} /><WebhookCheck api={api} /><AiSpending api={api} /><AiSpendByCategory api={api} /></>,
    marketing: <><Growth api={api} /><UsagePreferences api={api} /><CancellationInsights api={api} />{S.emailPrefs}{S.testimonials}</>,
    support: <><Support api={api} toast={toast} confirm={confirm} suggestions={S.suggestions} /><LegalDrafts api={api} /></>,
    advanced: <AdvancedSettings api={api} toast={toast} S={S} />,
  }[sec];
  const title = [...SECTIONS, ADVANCED].find(s => s[0] === sec)[1];
  const AdvIcon = ADVANCED[2];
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
          <button data-testid="cc-nav-advanced" onClick={() => setSec("advanced")} className={`cc-nav-btn cc-nav-adv${sec === "advanced" ? " on" : ""}`}>
            <AdvIcon size={14} /><span>{ADVANCED[1]}</span>
          </button>
        </nav>
      </aside>
      <main className="cc-main">
        <h1 className="cc-h1" data-testid="cc-section-title">{title}</h1>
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
        {Object.entries(d.last_runs).map(([k, v]) => <div key={k} className="cc-row"><span>Scheduled job: {k}</span><span>{v ? fmtDate(v, true) : "no run recorded"}</span></div>)}
      </>)}
    </Card>
  );
}
