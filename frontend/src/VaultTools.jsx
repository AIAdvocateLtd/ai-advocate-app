// Legal Vault bulk tools: multi-file upload with per-file progress and retry, selection, bulk category/delete,
// and password-protected (default) or readable ZIP downloads built one file at a time on the device.
import React, { useRef, useState } from "react";
import { ms } from "./moreStrings";
import { saveBlob } from "./saveFile";

const MAX = 12 * 1024 * 1024;
const card = { background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 12, marginBottom: 10 };
const dim = { color: "var(--text-dim)", fontSize: 11, lineHeight: 1.4 };
const rid = () => (window.crypto?.randomUUID ? window.crypto.randomUUID() : `${Date.now()}-${Math.random()}`);

function UploadQueue({ lang, categories, uploadOne, onDone, toast }) {
  const [q, setQ] = useState([]);
  const [cat, setCat] = useState("evidence");
  const [busy, setBusy] = useState(false);
  const inp = useRef(null);
  const pick = (e) => {
    const files = Array.from(e.target.files || []); e.target.value = "";
    const big = files.filter(f => f.size > MAX);
    if (big.length) toast(ms(lang, "vaultTooBig", { n: big.length }), "info");
    setQ(cur => [...cur, ...files.filter(f => f.size <= MAX).map(f => ({ key: rid(), client_id: rid(), file: f,
      title: f.name.replace(/\.[^.]+$/, ""), category: cat, notes: "", status: "ready", progress: 0 }))]);
  };
  const set = (key, patch) => setQ(cur => cur.map(x => x.key === key ? { ...x, ...patch } : x));
  const run = async () => {
    setBusy(true);
    for (const it of q.filter(x => x.status !== "done")) {  // one at a time keeps phone memory low
      set(it.key, { status: "uploading", progress: 0 });
      try {
        await uploadOne(it.file, it, (p) => set(it.key, { progress: p }));
        set(it.key, { status: "done", progress: 100 });
      } catch (e) { set(it.key, { status: "failed", error: e?.response?.data?.detail || ms(lang, "vaultUploadFailed") }); }
    }
    setBusy(false);
    onDone();
  };
  const pending = q.filter(x => x.status !== "done").length;
  return (
    <div style={card} data-testid="vault-upload-queue">
      <input ref={inp} type="file" multiple onChange={pick} style={{ display: "none" }} data-testid="vault-multi-input" />
      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", marginBottom: q.length ? 8 : 0 }}>
        <button className="btn-gold" onClick={() => inp.current?.click()} data-testid="vault-multi-pick" style={{ padding: "8px 12px" }}>{ms(lang, "vaultAddFiles")}</button>
        <select className="input" value={cat} onChange={(e) => { setCat(e.target.value); setQ(cur => cur.map(x => x.status === "done" ? x : { ...x, category: e.target.value })); }}
                data-testid="vault-shared-category" style={{ width: "auto", flex: 1, minWidth: 120 }}>
          {categories.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}
        </select>
      </div>
      {q.map(it => (
        <div key={it.key} data-testid={`vault-q-${it.key}`} style={{ borderTop: "1px solid var(--line)", padding: "8px 0" }}>
          <div style={{ display: "flex", gap: 6 }}>
            <input className="input" value={it.title} disabled={it.status === "done"} onChange={(e) => set(it.key, { title: e.target.value })} style={{ flex: 2 }} data-testid="vault-q-title" />
            <select className="input" value={it.category} disabled={it.status === "done"} onChange={(e) => set(it.key, { category: e.target.value })} style={{ flex: 1, width: "auto" }} data-testid="vault-q-category">
              {categories.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}
            </select>
          </div>
          {it.status !== "done" && <input className="input" placeholder={ms(lang, "vaultNotesOptional")} value={it.notes} onChange={(e) => set(it.key, { notes: e.target.value })} style={{ marginTop: 6 }} data-testid="vault-q-notes" />}
          <div style={{ height: 4, background: "rgba(255,255,255,0.08)", borderRadius: 3, marginTop: 6, overflow: "hidden" }}>
            <div style={{ width: `${it.progress}%`, height: "100%", background: it.status === "failed" ? "#ef4444" : "var(--gold)", transition: "width 0.2s" }} />
          </div>
          <div style={{ ...dim, marginTop: 3 }} data-testid="vault-q-status">
            {it.file.name} · {(it.file.size / 1048576).toFixed(1)} MB · {ms(lang, `vaultSt_${it.status}`)}{it.error ? ` — ${it.error}` : ""}
            {it.status !== "uploading" && it.status !== "done" && <button className="btn-ghost" onClick={() => setQ(c => c.filter(x => x.key !== it.key))} style={{ marginInlineStart: 6, padding: "1px 8px", fontSize: 10 }}>✕</button>}
          </div>
        </div>
      ))}
      {pending > 0 && <button className="btn-gold" disabled={busy} onClick={run} data-testid="vault-upload-all" style={{ width: "100%", marginTop: 6 }}>
        {busy ? "…" : q.some(x => x.status === "failed") ? ms(lang, "vaultRetryFailed") : ms(lang, "vaultUploadN", { n: pending })}
      </button>}
    </div>
  );
}

export function VaultTools({ lang, items, usage, selected, setSelected, categories, decryptItem, uploadOne, refresh, api, confirm, toast }) {
  const [protect, setProtect] = useState(true);
  const [pw, setPw] = useState("");
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(null);  // ids in the last downloaded archive
  const [opened, setOpened] = useState(false);
  const [bulkCat, setBulkCat] = useState("");
  const u = usage || { items: items.length, item_cap: 0, bytes: 0, max_file_bytes: MAX };
  const pct = u.item_cap ? Math.min(100, Math.round((u.items / u.item_cap) * 100)) : 0;
  const sel = items.filter(i => selected.has(i.id));
  const download = async (list) => {
    if (protect && pw.length < 10) { toast(ms(lang, "archivePassword"), "info"); return; }
    setBusy(true);
    try {
      const { ZipWriter, BlobWriter, BlobReader } = await import("@zip.js/zip.js");
      const zw = new ZipWriter(new BlobWriter("application/zip"), protect ? { password: pw, encryptionStrength: 3 } : {});
      const used = new Set();
      for (const it of list) {
        const { blob, name } = await decryptItem(it);
        let n = name; let k = 2;
        while (used.has(n)) n = `${k++}-${name}`;
        used.add(n);
        await zw.add(n, new BlobReader(blob));
      }
      const out = await zw.close();
      if (!(await saveBlob(out, `AI-Advocate-Vault-${new Date().toISOString().slice(0, 10)}.zip`))) return;
      toast(ms(lang, "vaultDownloadedAll"), "success");
      setSaved(list.map(i => i.id)); setOpened(false);
    } catch (e) { toast("Could not prepare the download. Please unlock the Vault again and retry.", "error"); }
    finally { setBusy(false); }
  };
  const bulk = async (path, body, msg) => {
    try { await api.post(path, body); setSelected(new Set()); setBulkCat(""); await refresh(); toast(msg, "success"); }
    catch (e) { toast(e?.response?.data?.detail || "Something went wrong.", "error"); }
  };
  const del = async (ids, afterDownload) => {
    if (!(await confirm({ title: ms(lang, "vaultDeleteN", { n: ids.length }), danger: true,
                          message: afterDownload ? ms(lang, "vaultRemoveConfirm") : "This cannot be undone." }))) return;
    await bulk("/vault/items/bulk-delete", { ids }, ms(lang, "vaultDeleted"));
    setSaved(null);
  };
  return (
    <div data-testid="vault-tools">
      <div style={card}>
        <div data-testid="vault-usage" style={{ ...dim, marginBottom: 6 }}>
          {ms(lang, "vaultUsage", { items: u.items, cap: u.item_cap, mb: (u.bytes / 1048576).toFixed(1), max: Math.round(u.max_file_bytes / 1048576) })}
        </div>
        <div style={{ height: 6, background: "rgba(255,255,255,0.08)", borderRadius: 4, overflow: "hidden" }}>
          <div style={{ width: `${pct}%`, height: "100%", background: pct > 90 ? "#ef4444" : "var(--gold)" }} />
        </div>
      </div>
      <UploadQueue lang={lang} categories={categories} uploadOne={uploadOne} onDone={refresh} toast={toast} />
      {items.length > 0 && (
        <div style={card} data-testid="vault-bulk-bar">
          <label style={{ display: "flex", gap: 6, alignItems: "center", fontSize: 12, color: "var(--text)", marginBottom: 8 }}>
            <input type="checkbox" checked={sel.length === items.length} onChange={(e) => setSelected(e.target.checked ? new Set(items.map(i => i.id)) : new Set())} data-testid="vault-select-all" />
            {ms(lang, "vaultSelectAll")} · {ms(lang, "vaultSelectedN", { n: sel.length })}
          </label>
          <label style={{ display: "flex", gap: 6, alignItems: "center", fontSize: 12, color: "var(--text)", marginBottom: 6 }}>
            <input type="checkbox" checked={protect} onChange={(e) => setProtect(e.target.checked)} data-testid="vault-protect-toggle" />
            {ms(lang, "archiveEncrypt")}
          </label>
          {protect && <input className="input" type="password" autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)} placeholder="••••••••••" aria-label={ms(lang, "archivePassword")} data-testid="vault-zip-password" style={{ marginBottom: 4 }} />}
          {protect && <div style={{ ...dim, marginBottom: 8 }}>{ms(lang, "archivePassword")}. {ms(lang, "archivePasswordNote")}</div>}
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 6 }}>
            <button className="btn-ghost" disabled={busy || !sel.length} onClick={() => download(sel)} data-testid="vault-download-selected">{ms(lang, "vaultDownloadSelected")}</button>
            <button className="btn-ghost" disabled={busy} onClick={() => download(items)} data-testid="vault-download-all">{busy ? "…" : ms(lang, "vaultDownloadAllShort")}</button>
          </div>
          {sel.length > 0 && <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            <select className="input" value={bulkCat} onChange={(e) => setBulkCat(e.target.value)} style={{ width: "auto", flex: 1 }} data-testid="vault-bulk-category">
              <option value="">{ms(lang, "vaultChangeCategory")}</option>
              {categories.map(c => <option key={c.id} value={c.id}>{c.label}</option>)}
            </select>
            <button className="btn-ghost" disabled={!bulkCat} onClick={() => bulk("/vault/items/bulk-category", { ids: sel.map(i => i.id), category: bulkCat }, ms(lang, "vaultUpdated"))} data-testid="vault-bulk-category-apply">✓</button>
            <button className="btn-ghost" onClick={() => del(sel.map(i => i.id))} data-testid="vault-bulk-delete" style={{ color: "#fca5a5", borderColor: "rgba(239,68,68,0.4)" }}>{ms(lang, "vaultDeleteSelected")}</button>
          </div>}
          {saved && saved.length > 0 && (
            <div data-testid="vault-remove-after-box" style={{ marginTop: 10, paddingTop: 8, borderTop: "1px solid var(--line)" }}>
              <label style={{ display: "flex", gap: 6, alignItems: "flex-start", fontSize: 11, color: "var(--text)", marginBottom: 6 }}>
                <input type="checkbox" checked={opened} onChange={(e) => setOpened(e.target.checked)} data-testid="vault-confirm-opened" />
                {ms(lang, "vaultConfirmOpened")}
              </label>
              <button className="btn-ghost" disabled={!opened} onClick={() => del(saved, true)} data-testid="vault-remove-downloaded" style={{ width: "100%" }}>{ms(lang, "vaultRemoveDownloaded", { n: saved.length })}</button>
            </div>
          )}
        </div>
      )}
      <div style={{ ...dim, marginBottom: 10 }}>{ms(lang, "vaultOwnStorage")}</div>
    </div>
  );
}
