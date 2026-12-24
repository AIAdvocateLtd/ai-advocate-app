// Business Control Centre — read-only feature status. Approved features switch on automatically when deployed
// (server.py AUTO_ACTIVATE_FLAGS); only an audited emergency switch-off remains. Restricted items show their reason.
import React, { useEffect, useState } from "react";

const card = { background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginTop: 14 };
const btn = (bg, col) => ({ background: bg, color: col, border: "1px solid var(--gold-deep)", borderRadius: 8, padding: "5px 10px", fontSize: 12, fontWeight: 700, cursor: "pointer" });
const muted = { fontSize: 12, color: "var(--text-muted)" };
const wait = (ms) => new Promise(r => setTimeout(r, ms));

const ELIGIBLE = [
  { flag: "lex_phase1", label: "Phase 1 — core reliability" },
  { flag: "lex_phase3", label: "Phase 3 — Lex 2.0 intelligence (with answer verification)", extra: { critic: true } },
  { flag: "phase4", label: "Phases 4/5 — units, automatic reasoning (no Deep Think), hardship, duplicates" },
  { flag: "family_law", label: "Family Law & Divorce + public Help & Support" },
  { flag: "safeguarding", label: "Intelligent safeguarding" },
  { flag: "safety_translations", label: "Translated safety wording (AI-assisted validation; not professionally certified)" },
  { flag: "phase2_text_docs", label: "Phase 2 documents: digital PDF / Word read and privacy-checked on the customer's device" },
  { flag: "multilingual_lex", label: "Wider multilingual Lex (11 screened languages; others stay on hold)" },
  { flag: "phase2_device_media", label: "Phase 2 scans and photographed documents — read on the customer's device, only screened text sent" },
  { flag: "lex_strategic", label: "Phase B — strategic legal reasoning (lawful alternatives, exceptions, appeals)", ownerOn: true },
];
const RESTRICTED = [
  { flag: "restricted_data_guard", label: "Privacy screening", why: "Always on — protects sensitive data until Clause 4.6 and the privacy review are complete." },
  { flag: "case_intel_phase2", label: "Sending original photos or audio to AI (visual photo analysis, cloud transcription)", why: "Images and audio can't be checked before they reach the AI, and Emergent's current DPA prohibits special-category and criminal-offence data. Needs the Clause 4.6 answer or a separately contracted provider (your approval)." },
  { flag: null, tid: "paid", label: "New paid unit limits", why: "Needs your separate commercial approval." },
  { flag: "phase2_device_voice", label: "Voice input, recordings and audio transcription on the device", why: "Verified only in browser engines on a computer; held until tested on real iPhone and Android phones (microphone and the on-device speech model's memory use)." },
  { flag: "privacy_extra_languages", tid: "held-languages", label: "Romanian, Turkish, Lithuanian, Bengali, Punjabi and Gujarati conversations", why: "AI-assisted validation on a small test set is not enough privacy validation; held until native-speaker review of the screening." },
];

export function AdminReleaseFlagsCard({ api, toast, confirm }) {
  const [flags, setFlags] = useState(null);
  const [busy, setBusy] = useState("");
  const load = () => api.get("/admin/release-flags").then(r => { setFlags(r.data); return r.data; }).catch(() => null);
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const on = (f) => !!flags?.[f]?.enabled;
  const switchOne = async (item, enabled) => {
    await api.post("/admin/release-flags", { flag: item.flag, enabled, ...(enabled ? item.extra : {}) });
    setBusy(`${item.label}: ${enabled ? "switching on" : "switching off"} — checking in 35 seconds…`);
    await wait(35000);
    const now = await load();
    if (!!now?.[item.flag]?.enabled !== enabled) throw new Error(`${item.label} didn't take effect`);
  };
  const turnOff = async (item) => {
    if (!(await confirm({ title: `Emergency switch-off: ${item.label}?`, message: "Customers go back to the previous behaviour within about 30 seconds.", confirmLabel: "Switch off" }))) return;
    try { await switchOne(item, false); toast(`${item.label} switched off`); } catch (e) { toast(e?.response?.data?.detail || e.message, "error"); }
    setBusy("");
  };
  if (!flags) return null;
  return (
    <div data-testid="admin-release-flags-card" style={card}>
      <div style={{ fontWeight: 700, color: "var(--gold)", marginBottom: 4 }}>Feature status</div>
      <div style={{ ...muted, marginBottom: 10 }}>Approved features switch on automatically when they are deployed after testing. Emergency switch-off is for faults only and is audited.</div>
      {ELIGIBLE.map(i => (
        <div key={i.flag} data-testid={`release-row-${i.flag}`} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderTop: "1px solid var(--line)", padding: "6px 0", fontSize: 13 }}>
          <span>{i.label}</span>
          <span style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <span data-testid={`release-status-${i.flag}`} style={{ color: on(i.flag) ? "var(--gold)" : "var(--text-muted)", fontWeight: 700 }}>{on(i.flag) ? "On" : "Off"}</span>
            {!on(i.flag) && i.ownerOn && <button data-testid={`release-on-${i.flag}`} disabled={!!busy} style={btn("transparent", "var(--gold)")}
              onClick={async () => { try { await switchOne(i, true); toast(`${i.label} switched on`); } catch (e) { toast(e?.response?.data?.detail || e.message, "error"); } setBusy(""); }}>Switch on</button>}
            {on(i.flag) && <button data-testid={`release-off-${i.flag}`} disabled={!!busy} style={btn("transparent", "var(--text-muted)")} onClick={() => turnOff(i)}>Emergency off</button>}
          </span>
        </div>
      ))}
      {<button data-testid="release-download-safety-review" style={{ ...btn("transparent", "var(--gold)"), marginTop: 8, marginLeft: 8 }}
            onClick={async () => { try { const r = await api.get("/admin/safety-translation-review.xlsx", { responseType: "blob" });
              const u = URL.createObjectURL(r.data); const el = document.createElement("a"); el.href = u; el.download = "AI-Advocate-safety-translation-review.xlsx"; el.click(); URL.revokeObjectURL(u);
            } catch { toast("Download failed", "error"); } }}>Download review spreadsheet</button>}
      {busy && <div data-testid="release-progress" style={{ ...muted, marginTop: 8 }}>{busy}</div>}
      <div style={{ fontWeight: 700, fontSize: 13, margin: "14px 0 4px" }}>Phase 2 status</div>
      {[["Digital document intelligence (PDF, Word, multiple documents, timelines, contradictions, page references)", on("phase2_text_docs") ? "On" : "Off"],
        ["Scanned documents and photographed documents (text read on the device)", on("phase2_device_media") ? "On" : "Off"],
        ["Voice input, recordings and audio transcription (on the device)", on("phase2_device_voice") ? "On" : "Restricted"],
        ["Visual photo analysis (what a photo shows, e.g. damp or a scene)", "Restricted"],
        ["Local encrypted Legal Vault", "On"]].map(([k, v]) => (
        <div key={k} data-testid={`phase2-status-${k.split(" ")[0].toLowerCase()}`} style={{ display: "flex", justifyContent: "space-between", gap: 10, borderTop: "1px solid var(--line)", padding: "6px 0", fontSize: 12.5 }}>
          <span>{k}</span><b style={{ color: v === "On" ? "var(--gold)" : "var(--text-muted)", flexShrink: 0 }}>{v}</b></div>))}
      <div style={{ ...muted, marginBottom: 8 }}>Automatic privacy screening lowers the risk but cannot guarantee every sensitive detail is found.</div>
      <div style={{ fontWeight: 700, fontSize: 13, margin: "14px 0 4px" }}>Restricted — a contractual, safety or commercial requirement applies</div>
      {RESTRICTED.map(i => (
        <div key={i.label} data-testid={`release-restricted-${i.flag || i.tid}`} style={{ borderTop: "1px solid var(--line)", padding: "6px 0", fontSize: 12 }}>
          <div>{i.label}: <b>{i.flag === "restricted_data_guard" ? (flags.restricted_data_guard?.enabled === false ? "Off" : "On") : (i.flag === "case_intel_phase2" ? (flags.case_intel_phase2?.ai_enabled ? "On" : "Off") : i.tid === "held-languages" || (i.flag === "phase2_device_voice" && !on(i.flag)) ? "Restricted" : i.flag && on(i.flag) ? "On" : "Off")}</b></div>
          <div style={muted}>{i.why}</div>
        </div>
      ))}
    </div>
  );
}
