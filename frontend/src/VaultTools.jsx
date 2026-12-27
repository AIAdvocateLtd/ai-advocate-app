// Legal Vault: storage used / remaining, "Download all (readable)" as one ZIP, optional remove-after-download.
import React, { useState } from "react";
import { ms } from "./moreStrings";
import { saveBlob } from "./saveFile";

export function VaultTools({ lang, items, usage, decryptItem, onRemove, confirm, toast }) {
  const [remove, setRemove] = useState(false);
  const [busy, setBusy] = useState(false);
  const u = usage || { items: items.length, item_cap: 0, bytes: 0, max_file_bytes: 12 * 1024 * 1024 };
  const pct = u.item_cap ? Math.min(100, Math.round((u.items / u.item_cap) * 100)) : 0;
  const all = async () => {
    setBusy(true);
    try {
      const JSZip = (await import("jszip")).default;
      const zip = new JSZip();
      const used = new Set();
      for (const it of items) {
        const { blob, name } = await decryptItem(it);
        let n = name; let i = 2;
        while (used.has(n)) n = `${i++}-${name}`;
        used.add(n);
        zip.file(n, blob);
      }
      const out = await zip.generateAsync({ type: "blob" });
      if (!(await saveBlob(out, `AI-Advocate-Vault-${new Date().toISOString().slice(0, 10)}.zip`))) return;
      toast(ms(lang, "vaultDownloadedAll"), "success");
      if (remove && await confirm({ title: ms(lang, "vaultDownloadAll"), message: ms(lang, "vaultRemoveConfirm"), danger: true })) {
        for (const it of items) await onRemove(it);
      }
    } catch (e) { toast("Could not prepare the download. Please unlock the Vault again and retry.", "error"); }
    finally { setBusy(false); }
  };
  return (
    <div data-testid="vault-tools" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 12, marginBottom: 10 }}>
      <div data-testid="vault-usage" style={{ color: "var(--text-dim)", fontSize: 11, marginBottom: 6 }}>
        {ms(lang, "vaultUsage", { items: u.items, cap: u.item_cap, mb: (u.bytes / 1048576).toFixed(1), max: Math.round(u.max_file_bytes / 1048576) })}
      </div>
      <div style={{ height: 6, background: "rgba(255,255,255,0.08)", borderRadius: 4, overflow: "hidden", marginBottom: 10 }}>
        <div style={{ width: `${pct}%`, height: "100%", background: pct > 90 ? "#ef4444" : "var(--gold)" }} />
      </div>
      {items.length > 0 && <>
        <label style={{ display: "flex", gap: 8, alignItems: "flex-start", fontSize: 11, color: "var(--text)", marginBottom: 8, cursor: "pointer" }}>
          <input type="checkbox" checked={remove} onChange={(e) => setRemove(e.target.checked)} data-testid="vault-remove-after" />
          {ms(lang, "vaultRemoveAfter")}
        </label>
        <button className="btn-ghost" onClick={all} disabled={busy} data-testid="vault-download-all" style={{ width: "100%", marginBottom: 6 }}>
          {busy ? "…" : ms(lang, "vaultDownloadAll")}
        </button>
      </>}
      <div style={{ color: "var(--text-dim)", fontSize: 11, lineHeight: 1.4 }}>{ms(lang, "vaultOwnStorage")}</div>
    </div>
  );
}
