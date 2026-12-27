// Settings → Manage data: customer-owned legal archive (one ZIP, optional AES-256 password).
import React, { useState } from "react";
import { ms } from "./moreStrings";
import { saveBlob } from "./saveFile";

export function LegalArchive({ lang, api, toast }) {
  const [enc, setEnc] = useState(true);
  const [pw, setPw] = useState("");
  const [busy, setBusy] = useState(false);
  const ok = !enc || pw.length >= 10;
  const go = async () => {
    setBusy(true);
    try {
      const r = await api.post("/users/me/archive", enc ? { password: pw } : {}, { responseType: "blob", timeout: 300000 });
      const name = `AI-Advocate-legal-archive-${new Date().toISOString().slice(0, 10)}.zip`;
      if (await saveBlob(new Blob([r.data], { type: "application/zip" }), name)) toast(ms(lang, "archiveDone"), "success");
      setPw("");
    } catch (e) {
      let msg = "";
      try { msg = JSON.parse(await e.response.data.text()).detail; } catch (_) { /* not JSON */ }
      toast(msg || "Could not prepare the archive. Please try again.", "error");
    } finally { setBusy(false); }
  };
  return (
    <div data-testid="legal-archive" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 10, padding: 14, marginBottom: 14 }}>
      <div style={{ color: "var(--gold)", fontSize: 12, fontWeight: 700, marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" }}>{ms(lang, "archiveTitle")}</div>
      <div style={{ color: "var(--text-dim)", fontSize: 12, lineHeight: 1.5, marginBottom: 10 }}>{ms(lang, "archiveIntro")}</div>
      <label style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 12, color: "var(--text)", marginBottom: 8, cursor: "pointer" }}>
        <input type="checkbox" checked={enc} onChange={(e) => setEnc(e.target.checked)} data-testid="archive-encrypt-toggle" />
        {ms(lang, "archiveEncrypt")}
      </label>
      {enc && <>
        <div style={{ color: "var(--text-dim)", fontSize: 11, marginBottom: 4 }}>{ms(lang, "archivePassword")}</div>
        <input className="input" type="password" autoComplete="new-password" value={pw} onChange={(e) => setPw(e.target.value)}
               placeholder="••••••••••" aria-label={ms(lang, "archivePassword")} data-testid="archive-password" style={{ marginBottom: 6 }} />
        <div style={{ color: "var(--text-dim)", fontSize: 11, marginBottom: 10 }}>{ms(lang, "archivePasswordNote")}</div>
      </>}
      <button className="btn-gold" onClick={go} disabled={busy || !ok} data-testid="archive-download-btn" style={{ width: "100%" }}>
        {busy ? ms(lang, "archiveBusy") : ms(lang, "archiveBtn")}
      </button>
    </div>
  );
}
