import React, { useEffect, useState } from "react";
import { Card, money } from "./ui";

// Why each staged Lex 2.0 safeguard is currently off (read-only — nothing here changes a setting).
const STAGED = [
  ["allowances_v2_enabled", "Lex 2.0 allowances", "The new per-plan allowance table is prepared but not switched on. Today's allowances and the server spend guard apply instead."],
  ["passes_v2_enabled", "Lex 2.0 pass allowances", "Proposed new pass allowances. Not switched on: needs your commercial approval. Only passes bought afterwards would be affected."],
  ["cost_cap_enabled", "Monthly cost backstop", "A per-subscriber monthly AI-cost ceiling. Staged for the Lex 2.0 rollout; the daily site spending brake protects you now."],
  ["emergency_allowance_enabled", "Emergency allowance", "Extra urgent-help capacity once someone hits an allowance. Staged together with the Lex 2.0 allowances."],
  ["emergency_rights_limits_enabled", "Emergency Rights limits and reuse", "Daily limit for Emergency Rights requests. Staged; the existing abuse guards and burst limits already apply."],
  ["credits_enabled", "Extra Lex Credits", "Paid top-up credits. Built, but the credit packs are not yet created in Stripe, so it stays off."],
  ["usage_warnings_v2_enabled", "Lex 2.0 usage warnings", "New 'you are near your limit' messages that match the Lex 2.0 allowances. Off until those allowances go live."],
];
const ACTIVE = [["spend_guard_enabled", "Per-user spend guard"], ["site_brake_enabled", "Site-wide daily spending brake"], ["abuse_guards_enabled", "Abuse guards"],
  ["login_limits_enabled", "Login limits"], ["free_lifetime_enabled", "Free plan lifetime allowance"], ["pass_limits_enabled", "Pass limits"]];

function useFairUse(api) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/admin/fair-use").then(r => setD(r.data)).catch(() => setD(false)); }, [api]);
  return d;
}

export function AiSpending({ api }) {
  const [o, setO] = useState(null);
  const fu = useFairUse(api);
  useEffect(() => { api.get("/admin/control/overview", { params: { period: "month" } }).then(r => setO(r.data.ai)).catch(() => setO(false)); }, [api]);
  return (
    <Card title="AI operating costs" testid="cc-ai-spending">
      {!o && <span className="spinner" />}
      {o && (<>
        <div className="cc-row"><span>Estimated today</span><strong data-testid="cc-ai-today">{money(o.today_gbp)}</strong></div>
        <div className="cc-row"><span>Estimated this month</span><strong data-testid="cc-ai-month">{money(o.month_gbp)}</strong></div>
        <div className="cc-row"><span>Actual provider costs</span><span style={{ fontSize: 12, color: "var(--text-muted)", textAlign: "right" }}>{o.actual_provider_costs}</span></div>
        <div className="cc-row"><span>Daily alert threshold</span><span>{money(o.daily_alert_gbp)}</span></div>
        <div className="cc-row"><span>Spending brake at</span><span>{money(o.brake_limit_gbp)} {o.brake_paused ? "· ACTIVE" : ""}</span></div>
        <div className="cc-row"><span>Usage protection</span><span data-testid="cc-ai-protection" style={{ color: o.protections_on ? "#86efac" : "#fca5a5" }}>{o.protections_on ? "On (enforced on the server)" : "Check Advanced Settings"}</span></div>
        <div className="cc-row"><span>Open spending alerts</span><span>{o.open_spend_alerts}</span></div>
      </>)}
      {fu && fu.flags && <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 6 }}>{fu.flags.length} usage flag(s) in the last 7 days. Detailed controls are in Advanced Settings.</div>}
    </Card>
  );
}

// When Phase 4 is on it provides these safeguards (Free plan; paid plans keep today's terms unless apply_paid).
const P4 = (p) => ({
  allowances_v2_enabled: [true, `On for Free: ${p.units.free} usage units a month, renewing on the 1st${p.apply_paid ? "; paid plans use units too" : ". Paid plans keep their current allowances"}.`],
  cost_cap_enabled: [true, `On for Free: £${Number(p.free_cost_cap_gbp).toFixed(2)} estimated AI cost a month per account, plus the daily site spending brake.`],
  emergency_allowance_enabled: [true, "On: verified emergency guidance and official helplines stay free and unlimited, even when an allowance is used up."],
  emergency_rights_limits_enabled: [true, `On: ${p.emergency[0]} new AI emergency answers a day and ${p.emergency[1]} a month, then verified guidance. Failed answers are not counted.`],
  usage_warnings_v2_enabled: [true, "On for Free: customers see units left and the renewal date. Paid plans keep their current usage messages."],
});

export function Safeguards({ api }) {
  const fu = useFairUse(api);
  const s = fu && fu.settings;
  const p4 = fu && fu.phase4 && fu.phase4.enabled ? P4(fu.phase4) : {};
  const status = (k) => p4[k] ? ["On", "#86efac"] : s[k] ? ["On", "#86efac"]
    : k === "passes_v2_enabled" ? ["Off · needs your approval", "var(--text-dim)"]
    : k === "credits_enabled" ? ["Off · needs Stripe packs", "var(--text-dim)"] : ["Off · staged", "var(--text-dim)"];
  return (
    <Card title="Safeguard status explained" testid="cc-safeguards">
      {!fu && <span className="spinner" />}
      {s && (<>
        <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 6 }}>Active protections (all enforced by the server, whether or not this page is open):</div>
        {ACTIVE.map(([k, l]) => (k === "free_lifetime_enabled" && fu.phase4?.enabled)
          ? <div key={k} className="cc-row" data-testid={`cc-active-${k}`}><span>{l}</span><span style={{ color: "var(--text-dim)" }}>Replaced by monthly units</span></div>
          : <div key={k} className="cc-row" data-testid={`cc-active-${k}`}><span>{l}</span><span style={{ color: s[k] ? "#86efac" : "#fca5a5" }}>{s[k] ? "On" : "Off"}</span></div>)}
        <div style={{ fontSize: 12, color: "var(--text-muted)", margin: "12px 0 6px" }}>Lex 2.0 safeguards{fu.phase4?.enabled ? " (Phase 4/5 is on and provides those marked On)" : " staged for the rollout (nothing changes until you approve)"}:</div>
        {STAGED.map(([k, l, why]) => (
          <div key={k} className="cc-row" data-testid={`cc-staged-${k}`} style={{ alignItems: "flex-start" }}>
            <div style={{ minWidth: 0 }}><div>{l}</div><div style={{ fontSize: 11, color: "var(--text-dim)", lineHeight: 1.45 }}>{p4[k] ? p4[k][1] : why}</div></div>
            <span data-testid={`cc-staged-status-${k}`} style={{ flexShrink: 0, color: status(k)[1] }}>{status(k)[0]}</span>
          </div>
        ))}
      </>)}
    </Card>
  );
}
