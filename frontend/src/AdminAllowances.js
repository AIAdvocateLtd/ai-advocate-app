// Business Control Centre — shared free allowances (Phase 4/5, preview): duplicate review, link/unlink, hardship units,
// usage & estimated spend. Uses the existing admin card styles. Never shows conversations, cases or documents.
import React, { useEffect, useState } from "react";

const card = { background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginTop: 14 };
const btn = (bg, col) => ({ background: bg, color: col, border: "1px solid var(--gold-deep)", borderRadius: 8, padding: "5px 10px", fontSize: 12, fontWeight: 700, cursor: "pointer" });
const muted = { fontSize: 12, color: "var(--text-muted)" };
const gbp = n => `£${Number(n || 0).toFixed(2)}`;
const PRICES = { plus: 19.99, pro: 34.99, yearly: 319.99 / 12 };

export function AdminAllowancesCard({ api, toast, prompt, confirm }) {
  const [rep, setRep] = useState(null);
  const [dups, setDups] = useState([]);
  const load = () => {
    api.get("/admin/phase4/report").then(r => setRep(r.data)).catch(() => {});
    api.get("/admin/phase4/duplicates").then(r => setDups(r.data?.candidates || [])).catch(() => {});
  };
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const run = async (fn, ok) => { try { await fn(); toast(ok); load(); } catch (e) { toast(e?.response?.data?.detail || "Couldn't save", "error"); } };
  const ids = g => g.accounts.map(a => a.id);
  const link = async g => {
    if (await confirm({ title: "Link these accounts?", message: "They will share one monthly free allowance. Their conversations, cases and documents stay separate. Each account sees a notice with an appeal route.", confirmLabel: "Link" }))
      run(() => api.post("/admin/phase4/link", { user_ids: ids(g) }), "Accounts linked");
  };
  const unlink = g => run(() => api.post("/admin/phase4/unlink", { user_ids: ids(g) }), "Accounts unlinked — own allowances restored");
  const hardship = async () => {
    const email = await prompt({ title: "Hardship units", message: "Customer email. Units apply to this month only (1–300, monthly total max 300). No documents are collected.", placeholder: "name@example.com", confirmLabel: "Next" });
    if (!email) return;
    const units = parseInt(await prompt({ title: "How many units?", message: "1–300", defaultValue: "30", confirmLabel: "Grant" }), 10);
    if (units > 0) run(() => api.post("/admin/phase4/hardship-units", { email, units }), `${units} hardship units granted`);
  };
  const revoke = async () => {
    const email = await prompt({ title: "Revoke hardship units", message: "Removes this month's unused hardship units.", placeholder: "name@example.com", confirmLabel: "Revoke" });
    if (email) run(() => api.post("/admin/phase4/hardship-units/revoke", { emails: [email] }), "Hardship units revoked");
  };
  if (!rep) return null;
  const plan = rep.estimated_ai_cost_by_plan || {};
  return (
    <div data-testid="admin-allowances-card" style={card}>
      <div style={{ fontWeight: 700, color: "var(--gold)", marginBottom: 4 }}>Shared allowances &amp; abuse review</div>
      <div style={{ ...muted, marginBottom: 8 }}>{rep.note}</div>
      <div data-testid="allowances-usage" style={{ ...muted, marginBottom: 6 }}>
        {rep.month}: {rep.allowances_active} allowances, {rep.units_used_total} units used · hardship {rep.hardship_units_granted} units ({rep.hardship_accounts} accounts) ·
        duplicate requests blocked {rep.duplicate_requests_blocked} · safeguard events {Object.entries(rep.events || {}).map(([k, v]) => `${k} ${v}`).join(", ") || "none"}
      </div>
      <div data-testid="allowances-spend" style={{ ...muted, marginBottom: 6 }}>
        Estimated AI by plan: {Object.entries(plan).map(([k, v]) => `${k} ${gbp(v.estimated_gbp)}`).join(" · ") || "none"} ·
        by access: {Object.entries(rep.estimated_ai_cost_by_access || {}).map(([k, v]) => `${k} ${gbp(v)}`).join(" · ") || "none"}
      </div>
      <div style={{ ...muted, marginBottom: 8 }}>
        Contribution guide (price ex-VAT not applied): Plus {gbp(PRICES.plus)}/mo · Pro {gbp(PRICES.pro)}/mo · Yearly £319.99/yr ({gbp(PRICES.yearly)}/mo equivalent).
      </div>
      <div style={{ display: "flex", gap: 6, marginBottom: 10 }}>
        <button data-testid="allowances-hardship-btn" style={btn("var(--gold)", "#0a0a0a")} onClick={hardship}>Grant hardship units</button>
        <button data-testid="allowances-revoke-btn" style={btn("transparent", "var(--text-muted)")} onClick={revoke}>Revoke hardship units</button>
      </div>
      <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 4 }}>Suspected duplicate free accounts ({dups.length}) — review only, nothing is automatic</div>
      {dups.slice(0, 50).map((g, i) => (
        <div key={i} data-testid={`dup-group-${i}`} style={{ borderTop: "1px solid var(--line)", padding: "6px 0", fontSize: 12 }}>
          <div>{g.accounts.map(a => a.email).join(", ")}</div>
          <div style={muted}>Signals: {g.signals.join(", ")} · {g.strength === "review" ? "worth reviewing" : "weak — likely household"}</div>
          <div style={{ display: "flex", gap: 6, marginTop: 4 }}>
            {g.accounts.some(a => !a.linked_group) && <button data-testid={`dup-link-${i}`} style={btn("var(--gold)", "#0a0a0a")} onClick={() => link(g)}>Link allowance</button>}
            {g.accounts.some(a => a.linked_group) && <button data-testid={`dup-unlink-${i}`} style={btn("transparent", "var(--text-muted)")} onClick={() => unlink(g)}>Unlink &amp; restore</button>}
          </div>
        </div>
      ))}
    </div>
  );
}
