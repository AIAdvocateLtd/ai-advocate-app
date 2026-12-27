// Settings → Manage data: Clear my data / Deactivate / Permanently delete, each with its consequences and identity check.
import React, { useEffect, useState } from "react";
import { ax } from "./accountStrings";

const OPTS = {
  clear: { title: "clearTitle", summary: "clearSummary", points: "clearPoints", word: "CLEAR", go: "confirmClear", tone: "#d4af37",
           call: (api, body) => api.post("/users/me/clear-data", body) },
  deact: { title: "deactTitle", summary: "deactSummary", points: "deactPoints", word: null, go: "confirmDeact", tone: "#d4af37",
           call: (api, body) => api.post("/users/me/deactivate", body) },
  del: { title: "delTitle", summary: "delSummary", points: "delPoints", word: "DELETE", go: "confirmDel", tone: "#ef4444",
         call: (api, body) => api.delete("/users/me", { data: body }) },
};
const box = (tone) => ({ background: tone === "#ef4444" ? "rgba(239,68,68,0.06)" : "var(--bg-card)", border: `1px solid ${tone === "#ef4444" ? "rgba(239,68,68,0.3)" : "var(--line)"}`, borderRadius: 10, padding: 14, marginBottom: 10 });
const head = (tone) => ({ color: tone === "#ef4444" ? "#fca5a5" : "var(--gold)", fontSize: 12, fontWeight: 700, marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.05em" });
const dim = { color: "var(--text-dim)", fontSize: 12, lineHeight: 1.5 };

function Points({ text, id }) {
  return (
    <ul data-testid={`${id}-consequences`} style={{ ...dim, margin: "0 0 10px", paddingInlineStart: 18 }}>
      {text.split("|").map((p, i) => <li key={i} style={{ marginBottom: 4 }}>{p}</li>)}
    </ul>
  );
}

function Verify({ lang, opts, auth, setAuth, api, toast }) {
  const [sent, setSent] = useState(false);
  const send = async () => {
    try { await api.post("/auth/security/reauth-code"); setSent(true); }
    catch (e) { toast(e?.response?.data?.detail || ax(lang, "failed"), "error"); }
  };
  if (opts.has_password) {
    return <input className="input" type="password" autoComplete="current-password" placeholder={ax(lang, "verifyPassword")}
                  value={auth.password || ""} onChange={(e) => setAuth({ ...auth, password: e.target.value })}
                  data-testid="account-verify-password" style={{ marginBottom: 8 }} />;
  }
  return (
    <div style={{ marginBottom: 8 }}>
      <div style={{ ...dim, marginBottom: 6 }}>{ax(lang, "verifyCodeIntro", { email: opts.email })}</div>
      <button className="btn-ghost" onClick={send} data-testid="account-send-code" style={{ marginBottom: 6 }}>{ax(lang, "sendCode")}</button>
      {sent && <div style={{ ...dim, marginBottom: 6 }} data-testid="account-code-sent">{ax(lang, "codeSent")}</div>}
      <input className="input" inputMode="numeric" maxLength={6} placeholder={ax(lang, "enterCode")} value={auth.email_code || ""}
             onChange={(e) => setAuth({ ...auth, email_code: e.target.value.replace(/\D/g, "") })} data-testid="account-verify-code" />
    </div>
  );
}

function Confirm({ k, lang, opts, api, toast, onBack, onDone }) {
  const o = OPTS[k];
  const [auth, setAuth] = useState({});
  const [word, setWord] = useState("");
  const [busy, setBusy] = useState(false);
  const ready = (opts.has_password ? auth.password : (auth.email_code || "").length === 6) && (!o.word || word === o.word);
  const go = async () => {
    setBusy(true);
    try { const r = await o.call(api, { ...auth, confirm: word }); onDone(k, r.data); }
    catch (e) { toast(e?.response?.data?.detail || ax(lang, "failed"), "error"); }
    finally { setBusy(false); }
  };
  return (
    <div data-testid={`${k}-confirm-step`}>
      <div style={{ ...head(o.tone), marginTop: 4 }}>{ax(lang, "verifyTitle")}</div>
      <Verify lang={lang} opts={opts} auth={auth} setAuth={setAuth} api={api} toast={toast} />
      {o.word && <>
        <div style={{ ...dim, marginBottom: 6 }}>{ax(lang, "typeWord", { word: o.word })}</div>
        <input className="input" value={word} onChange={(e) => setWord(e.target.value.toUpperCase())} placeholder={o.word}
               data-testid={k === "del" ? "delete-confirm-input" : `${k}-confirm-input`} style={{ marginBottom: 10 }} />
      </>}
      <div style={{ display: "flex", gap: 6 }}>
        <button className="btn-ghost" style={{ flex: 1 }} onClick={onBack} data-testid={`${k}-back`}>{ax(lang, "back")}</button>
        <button onClick={go} disabled={busy || !ready} data-testid={k === "del" ? "delete-account-confirm" : `${k}-confirm-btn`}
                style={{ flex: 2, padding: 12, borderRadius: 10, border: "none", fontWeight: 700, cursor: ready ? "pointer" : "not-allowed",
                         color: k === "del" ? "#fff" : "#0b0b0b",
                         background: ready ? (k === "del" ? "linear-gradient(135deg,#7f1d1d,#dc2626)" : "var(--gold)") : "rgba(120,120,120,0.3)" }}>
          {busy ? <span className="spinner" /> : ax(lang, o.go)}
        </button>
      </div>
    </div>
  );
}

export function AccountOptions({ lang, api, toast, onSignedOut, onExport }) {
  const [opts, setOpts] = useState(null);
  const [open, setOpen] = useState(null);
  const [step, setStep] = useState("info");
  useEffect(() => { api.get("/users/me/account-options").then(r => setOpts(r.data)).catch(() => setOpts({ has_password: true })); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!opts) return null;
  const done = (k) => {
    if (k === "clear") { toast(ax(lang, "clearDone"), "success"); setOpen(null); setStep("info"); return; }
    if (k === "deact") toast(ax(lang, "deactDone"), "success");
    localStorage.removeItem("aa_token");
    onSignedOut && onSignedOut();
  };
  return (
    <div data-testid="account-options">
      <div style={{ ...dim, margin: "4px 0 10px" }}>{ax(lang, "chooseIntro")}</div>
      {Object.entries(OPTS).filter(([k]) => k !== "deact").map(([k, o]) => (  // Deactivate removed from Settings (owner decision)
        <div key={k} style={box(o.tone)} data-testid={`${k}-option`}>
          <div style={head(o.tone)}>{ax(lang, o.title)}</div>
          <div style={{ ...dim, marginBottom: 10 }}>{ax(lang, o.summary)}</div>
          {open !== k ? (
            <button onClick={() => { setOpen(k); setStep("info"); }} data-testid={k === "del" ? "delete-account-init" : `${k}-init`}
                    style={{ width: "100%", padding: 10, background: "transparent", border: `1px solid ${o.tone}`, borderRadius: 10, color: k === "del" ? "#fca5a5" : "var(--gold)", cursor: "pointer", fontWeight: 600 }}>
              {ax(lang, k === "clear" ? "clearBtn" : k === "deact" ? "deactBtn" : "delBtn")}
            </button>
          ) : step === "info" ? (
            <>
              <Points id={k} text={ax(lang, k === "deact" && !opts.paid_subscription ? "deactPointsFree" : o.points)} />
              <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                <button className="btn-ghost" style={{ flex: 1 }} onClick={() => setOpen(null)} data-testid={`${k}-cancel`}>{ax(lang, "cancel")}</button>
                {k !== "deact" && onExport && <button className="btn-ghost" style={{ flex: 1 }} onClick={onExport} data-testid={`${k}-export-first`}>{ax(lang, "exportFirst")}</button>}
                <button className="btn-gold" style={{ flex: 1 }} onClick={() => setStep("confirm")} data-testid={`${k}-continue`}>{ax(lang, "continue")}</button>
              </div>
            </>
          ) : (
            <Confirm k={k} lang={lang} opts={opts} api={api} toast={toast} onBack={() => setStep("info")} onDone={done} />
          )}
        </div>
      ))}
    </div>
  );
}
