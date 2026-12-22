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
  const link = g => linkIds(ids(g), g.accounts.map(a => a.email));
  const linkIds = async (uids, emails) => {
    const reason = await prompt({ title: "Evidence for linking", message: `Accounts: ${emails.join(", ")}. Record the evidence that they belong to the same person (similar names or emails alone are not enough).`, placeholder: "e.g. same sign-up device and network, opened 10 minutes apart", confirmLabel: "Next" });
    if (!reason) return;
    if (await confirm({ title: "Link the usage allowance only?", message: "Consequences: these accounts will share ONE monthly free allowance from now on. Nothing else is merged — conversations, documents, evidence, case memory, logins and accounts stay completely separate. Each account sees a notice with an appeal route. You can unlink at any time to restore separate allowances. This decision is recorded in the audit log.", confirmLabel: "Link allowance" }))
      await run(() => api.post("/admin/phase4/link", { user_ids: uids, reason, confirmed: true }), "Allowance linked — recorded in the audit log");
  };
  const unlink = async g => {
    const reason = await prompt({ title: "Unlink and restore separate allowances", message: "Optional note for the audit log.", placeholder: "e.g. customer appeal upheld", confirmLabel: "Unlink" });
    if (reason === null || reason === undefined) return;
    await run(() => api.post("/admin/phase4/unlink", { user_ids: ids(g), reason }), "Accounts unlinked — own allowances restored");
  };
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
      <div style={muted}>Grouped by shared sign-up device or network (accounts opened within 3 days). Development, test and internal accounts are listed in Advanced System Settings instead.</div>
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
      <ManualLink api={api} linkIds={linkIds} unlink={unlink} />
    </div>
  );
}

// Manual search: compare chosen accounts with permitted sign-up metadata, then link allowance only after confirmation.
function ManualLink({ api, linkIds, unlink }) {
  const [q, setQ] = useState("");
  const [res, setRes] = useState([]);
  const [sel, setSel] = useState({});
  const [cmp, setCmp] = useState(null);
  const [audit, setAudit] = useState([]);
  const loadAudit = () => api.get("/admin/phase4/link-audit").then(r => setAudit(r.data.items || [])).catch(() => {});
  useEffect(() => { loadAudit(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const search = () => api.get("/admin/phase4/accounts/search", { params: { q } }).then(r => setRes(r.data.accounts || [])).catch(() => setRes([]));
  const chosen = Object.values(sel);
  const compare = () => api.post("/admin/phase4/compare", { user_ids: chosen.map(a => a.id) }).then(r => setCmp(r.data)).catch(() => {});
  const toggle = a => setSel(s => { const n = { ...s }; if (n[a.id]) delete n[a.id]; else n[a.id] = a; setCmp(null); return n; });
  return (
    <div data-testid="manual-link" style={{ borderTop: "1px solid var(--line)", marginTop: 10, paddingTop: 10 }}>
      <div style={{ fontWeight: 700, fontSize: 13, marginBottom: 4 }}>Manual account search &amp; allowance linking</div>
      <div style={{ display: "flex", gap: 6 }}>
        <input data-testid="manual-link-search" value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => e.key === "Enter" && search()} placeholder="Email or name (min 3 characters)"
          style={{ flex: 1, background: "var(--bg)", border: "1px solid var(--line)", borderRadius: 8, padding: "6px 8px", color: "var(--text)", fontSize: 12 }} />
        <button data-testid="manual-link-search-btn" style={btn("var(--gold)", "#0a0a0a")} onClick={search}>Search</button>
      </div>
      {res.map(a => (
        <label key={a.id} data-testid={`manual-link-result-${a.id}`} style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 12, padding: "4px 0" }}>
          <input type="checkbox" checked={!!sel[a.id]} onChange={() => toggle(a)} data-testid={`manual-link-pick-${a.id}`} />
          <span>{a.email}</span>
          <span style={muted}>{a.tier} · {(a.created_at || "").slice(0, 10)} · {a.verified ? "verified" : "unverified"}{a.internal ? " · test/internal" : ""}{a.linked_group ? " · already linked" : ""}</span>
        </label>))}
      {chosen.length > 0 && <div data-testid="manual-link-selected" style={{ display: "flex", flexWrap: "wrap", gap: 4, marginTop: 6 }}>
        {chosen.map(a => <span key={a.id} style={{ ...muted, border: "1px solid var(--gold-deep)", borderRadius: 999, padding: "2px 8px" }}>{a.email} <button aria-label="Remove" data-testid={`manual-link-unpick-${a.id}`} onClick={() => toggle(a)} style={{ background: "none", border: "none", color: "var(--text-muted)", cursor: "pointer" }}>×</button></span>)}
      </div>}
      {chosen.length >= 2 && <button data-testid="manual-link-compare" style={{ ...btn("transparent", "var(--gold)"), marginTop: 6 }} onClick={compare}>Compare {chosen.length} accounts</button>}
      {cmp && (
        <div data-testid="manual-link-signals" style={{ ...muted, marginTop: 6 }}>
          Signals: {cmp.signals.length ? cmp.signals.join(", ") : "none"} · {cmp.strong_signals.length ? "device/network evidence present" : "no device or network evidence — linking is not recommended"}. {cmp.note}
          <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
            <button data-testid="manual-link-link" style={btn("var(--gold)", "#0a0a0a")} onClick={async () => { await linkIds(chosen.map(a => a.id), chosen.map(a => a.email)); loadAudit(); compare(); }}>Link allowance…</button>
            {cmp.accounts.some(a => a.linked_group) && <button data-testid="manual-link-unlink" style={btn("transparent", "var(--text-muted)")} onClick={async () => { await unlink({ accounts: cmp.accounts }); loadAudit(); compare(); }}>Unlink &amp; restore</button>}
          </div>
        </div>)}
      <div style={{ fontWeight: 700, fontSize: 12, marginTop: 10 }}>Linking audit log</div>
      <div data-testid="manual-link-audit" style={{ maxHeight: 160, overflowY: "auto" }}>
        {audit.length === 0 && <div style={muted}>No linking decisions yet.</div>}
        {audit.map((a, i) => <div key={i} style={muted}>{(a.at || "").slice(0, 16).replace("T", " ")} · {a.action} · {(a.emails || []).join(", ")} · {a.by}{a.reason ? ` · “${a.reason}”` : ""}</div>)}
      </div>
    </div>
  );
}

// Advanced System Settings: duplicate-review history for development, test and internal accounts (read-only).
export function InternalDuplicates({ api }) {
  const [rows, setRows] = useState(null);
  useEffect(() => { api.get("/admin/phase4/duplicates", { params: { internal: true } }).then(r => setRows(r.data.candidates || [])).catch(() => setRows([])); }, [api]);
  if (!rows) return <span className="spinner" />;
  return (
    <div data-testid="cc-internal-duplicates" style={{ maxHeight: 260, overflowY: "auto" }}>
      {rows.length === 0 && <div style={muted}>None.</div>}
      {rows.map((g, i) => <div key={i} style={{ ...muted, borderTop: "1px solid var(--line)", padding: "4px 0" }}>{g.accounts.map(a => a.email).join(", ")} — {g.signals.join(", ")}</div>)}
    </div>
  );
}
