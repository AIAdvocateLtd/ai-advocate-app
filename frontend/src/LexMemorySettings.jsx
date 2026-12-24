// Settings → "What Lex remembers" (Phase B1, preview). Off/on, review, correct, delete, delete all, download, exclusions.
import React, { useEffect, useState } from "react";

const card = { background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 };
const small = { fontSize: 12, color: "var(--text-muted)" };
const btn = { background: "transparent", border: "1px solid var(--line)", color: "var(--text)", borderRadius: 999, padding: "4px 10px", fontSize: 12, cursor: "pointer" };

export function LexMemorySettings({ api, confirm, toast }) {
  const [d, setD] = useState(null);
  const [open, setOpen] = useState(false);
  const [edit, setEdit] = useState({});
  const load = () => api.get("/memory").then(r => setD(r.data)).catch(() => setD({ settings: { available: false } }));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const safe = (fn) => async (...a) => { try { await fn(...a); } catch (e) { toast && toast(e?.response?.data?.detail || "Something went wrong — please try again.", "error"); } };
  if (!d || !d.settings.available) return null;
  const s = d.settings;
  const toggle = safe(async () => { await api.put("/memory/settings", { enabled: !s.enabled }); load(); });
  const del = safe(async id => { await api.delete(`/memory/${id}`); load(); });
  const delAll = safe(async () => {
    if (await confirm({ title: "Delete all memories?", message: "Lex forgets everything it has noted about you. Your conversations, cases and documents are NOT deleted — remove those from History or Case Files if you want.", confirmLabel: "Delete memories" })) { await api.delete("/memory"); load(); }
  });
  const save = safe(async id => { await api.patch(`/memory/${id}`, { text: edit[id] }); setEdit(e => { const n = { ...e }; delete n[id]; return n; }); load(); });
  const download = safe(async () => {
    const r = await api.get("/memory/export");
    const url = URL.createObjectURL(new Blob([JSON.stringify(r.data, null, 2)], { type: "application/json" }));
    const a = document.createElement("a"); a.href = url; a.download = "lex-memory.json"; a.click(); URL.revokeObjectURL(url);
  });
  const exclude = safe(async (k, v) => { await api.post("/memory/exclude", { [k]: v, excluded: true }); load(); });
  const include = safe(async (k, v) => { await api.post("/memory/exclude", { [k]: v, excluded: false }); load(); });
  const groups = {};
  (d.items || []).forEach(m => { (groups[m.matter || "Other notes"] = groups[m.matter || "Other notes"] || []).push(m); });
  const excluded = [...(d.excluded_info || []).map(x => ["session_id", x.id, `Conversation from ${x.date || "an earlier date"}`]), ...s.excluded_cases.map(v => ["case_id", v, "Case"]), ...s.excluded_matters.map(v => ["matter_key", v, "Matter"]), ...(s.forgotten_terms || []).map(v => ["forgotten", v, "Forgotten topic:"])];
  return (
    <div data-testid="settings-lex-memory" style={card}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
        <div>
          <div style={{ fontWeight: 700 }}>What Lex remembers</div>
          <div style={small}>Lex quietly notes the key facts of your legal matters so you don't have to repeat them. Notes are encrypted and only used for you.</div>
        </div>
        <button data-testid="lex-memory-toggle" role="switch" aria-checked={s.enabled} onClick={toggle}
          style={{ ...btn, borderColor: s.enabled ? "var(--gold)" : "var(--line)", color: s.enabled ? "var(--gold)" : "var(--text-muted)" }}>{s.enabled ? "On" : "Off"}</button>
      </div>
      <div style={{ ...small, marginTop: 6 }}>Turning memory off stops Lex using and adding notes — it does not delete them. Deleting notes never deletes your conversations or evidence.</div>
      <div style={{ display: "flex", gap: 6, marginTop: 10, flexWrap: "wrap" }}>
        <button data-testid="lex-memory-view" style={btn} onClick={() => setOpen(o => !o)}>{open ? "Hide" : `Review ${d.items.length} notes`}</button>
        <button data-testid="lex-memory-download" style={btn} onClick={download}>Download</button>
        <button data-testid="lex-memory-delete-all" style={{ ...btn, color: "#f87171" }} onClick={delAll}>Delete all memories</button>
      </div>
      {open && (
        <div data-testid="lex-memory-list" style={{ marginTop: 10, maxHeight: 360, overflowY: "auto" }}>
          {d.items.length === 0 && <div style={small}>Nothing remembered yet.</div>}
          {Object.entries(groups).map(([matter, items]) => (
            <div key={matter} style={{ borderTop: "1px solid var(--line)", padding: "8px 0" }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 6 }}>
                <b style={{ fontSize: 13 }}>{matter}</b>
                {items[0].matter_key && <button data-testid={`lex-memory-exclude-matter-${items[0].id}`} style={btn} onClick={() => exclude("matter_key", items[0].matter_key)}>Don't use this matter</button>}
              </div>
              {items.map(m => (
                <div key={m.id} data-testid={`lex-memory-item-${m.id}`} style={{ fontSize: 13, padding: "4px 0" }}>
                  {edit[m.id] !== undefined ? (
                    <div style={{ display: "flex", gap: 6 }}>
                      <input className="input" data-testid={`lex-memory-edit-input-${m.id}`} value={edit[m.id]} onChange={e => setEdit({ ...edit, [m.id]: e.target.value })} style={{ flex: 1, fontSize: 13 }} />
                      <button data-testid={`lex-memory-save-${m.id}`} style={btn} onClick={() => save(m.id)}>Save</button>
                    </div>
                  ) : <span>{m.text}</span>}
                  <div style={small}>{d.statuses[m.status] || m.status} · about {m.subject} · {(m.recorded_at || "").slice(0, 10)}
                    {" · "}<button data-testid={`lex-memory-correct-${m.id}`} style={{ ...btn, padding: "0 6px", border: "none", textDecoration: "underline" }} onClick={() => setEdit({ ...edit, [m.id]: m.text })}>Correct</button>
                    <button data-testid={`lex-memory-delete-${m.id}`} style={{ ...btn, padding: "0 6px", border: "none", textDecoration: "underline" }} onClick={() => del(m.id)}>Delete</button>
                  </div>
                </div>))}
            </div>))}
          {excluded.length > 0 && <div style={{ borderTop: "1px solid var(--line)", paddingTop: 8 }}>
            <b style={{ fontSize: 13 }}>Excluded from memory</b>
            {excluded.map(([k, v, label], i) => <div key={k + v} style={small}>{label}{k !== "session_id" ? ` ${String(v).slice(0, 30)}` : ""} <button data-testid={`lex-memory-include-${i}`} style={{ ...btn, padding: "0 6px", border: "none", textDecoration: "underline" }} onClick={() => include(k, v)}>Allow again</button></div>)}
          </div>}
        </div>)}
      <div style={{ ...small, marginTop: 8 }}>You can also just tell Lex: "don't remember this conversation", "forget that", or "what do you remember about my case?".</div>
    </div>
  );
}

// One-time choice shown in Lex only while memory is offered and the customer has not chosen. Nothing is preselected.
export function MemoryChoiceCard({ api, lang, hx }) {
  const [show, setShow] = useState(false);
  useEffect(() => { api.get("/memory").then(r => setShow(!!r.data?.settings?.choice_needed)).catch(() => {}); }, [api]);
  if (!show) return null;
  const pick = (enabled) => api.put("/memory/settings", { enabled }).then(() => setShow(false)).catch(() => {});
  const b = { ...btn, padding: "8px 14px", fontSize: 13, minHeight: 40 };
  return (
    <div data-testid="memory-choice-card" dir="auto" style={{ ...card, borderColor: "var(--gold-deep)", marginBottom: 4 }}>
      <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 14, marginBottom: 6 }}>{hx(lang, "memTitle")}</div>
      <div style={{ ...small, fontSize: 13, lineHeight: 1.55, color: "var(--text)" }}>{hx(lang, "memBody")}</div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 10 }}>
        <button data-testid="memory-choice-on" style={{ ...b, borderColor: "var(--gold)", color: "var(--gold)" }} onClick={() => pick(true)}>{hx(lang, "memOn")}</button>
        <button data-testid="memory-choice-off" style={b} onClick={() => pick(false)}>{hx(lang, "memOff")}</button>
      </div>
    </div>
  );
}
