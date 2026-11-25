// Public marketing unsubscribe page — /unsubscribe?t=TOKEN. Nothing changes until the person confirms.
import React, { useEffect, useState } from "react";
import axios from "axios";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const GOLD = "#f7c948";
const page = { minHeight: "100vh", background: "#000", color: "#f5f1e6", display: "flex", alignItems: "center",
  justifyContent: "center", padding: "32px 18px", fontFamily: "'Inter', -apple-system, sans-serif" };
const card = { width: "100%", maxWidth: 460, background: "#0b0b0b", border: "1px solid #3a2f12", borderRadius: 18,
  padding: "34px 26px", textAlign: "center", boxShadow: "0 20px 60px rgba(247,201,72,0.06)" };
const btn = { width: "100%", padding: "13px 18px", borderRadius: 12, border: "none", background: GOLD, color: "#0a0a0a",
  fontWeight: 700, fontSize: 15, cursor: "pointer" };

export default function Unsubscribe() {
  const token = new URLSearchParams(window.location.search).get("t") || "";
  const [state, setState] = useState("loading"); // loading | confirm | done | invalid | error
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!token) { setState("invalid"); return; }
    axios.get(`${API}/email/unsubscribe/status`, { params: { t: token } })
      .then(r => setState(r.data.unsubscribed ? "done" : "confirm"))
      .catch(e => setState(e?.response?.status === 404 ? "invalid" : "error"));
  }, [token]);

  const confirm = async () => {
    setBusy(true);
    try { await axios.post(`${API}/email/unsubscribe`, { token }); setState("done"); }
    catch (e) { setState(e?.response?.status === 404 ? "invalid" : "error"); }
    finally { setBusy(false); }
  };

  return (
    <div style={page} data-testid="unsubscribe-page">
      <div style={card}>
        <img src="/assets/logo-notag.png" alt="AI Advocate" style={{ width: 150, height: "auto", margin: "0 auto 22px", display: "block" }} />
        {state === "loading" && <div data-testid="unsubscribe-loading" style={{ color: "#a8a08a" }}>Checking your link…</div>}
        {state === "confirm" && (<>
          <h1 style={{ color: GOLD, fontSize: 22, margin: "0 0 10px", fontWeight: 700 }}>Unsubscribe from marketing emails?</h1>
          <p style={{ color: "#c9c2ad", fontSize: 14, lineHeight: 1.6, margin: "0 0 22px" }}>
            You'll stop receiving AI Advocate newsletters, offers, announcements and tips. Essential account, security and billing emails will still be sent.
          </p>
          <button style={{ ...btn, opacity: busy ? 0.6 : 1 }} disabled={busy} onClick={confirm} data-testid="unsubscribe-confirm-btn">
            {busy ? "Unsubscribing…" : "Confirm unsubscribe"}
          </button>
        </>)}
        {state === "done" && (<>
          <div style={{ width: 54, height: 54, borderRadius: "50%", border: `2px solid ${GOLD}`, color: GOLD, fontSize: 26,
            display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 16px" }}>✓</div>
          <p data-testid="unsubscribe-success-message" style={{ fontSize: 16, lineHeight: 1.6, margin: "0 0 18px", color: "#f5f1e6" }}>
            You have successfully unsubscribed from AI Advocate marketing emails. Your account and subscription remain unaffected.
          </p>
          <p style={{ fontSize: 12.5, color: "#a8a08a", margin: 0 }}>
            Changed your mind? Sign in and open Settings → Email preferences.
          </p>
        </>)}
        {state === "invalid" && <p data-testid="unsubscribe-invalid" style={{ color: "#c9c2ad", fontSize: 14, lineHeight: 1.6 }}>
          This unsubscribe link isn't valid. You can manage your emails in Settings → Email preferences, or email support@aiadvocate.co.uk.</p>}
        {state === "error" && <p data-testid="unsubscribe-error" style={{ color: "#fca5a5", fontSize: 14 }}>
          Something went wrong. Please try again, or email support@aiadvocate.co.uk.</p>}
        <a href="https://aiadvocate.co.uk" data-testid="unsubscribe-home-link" style={{ display: "inline-block", marginTop: 24, color: GOLD, fontSize: 13 }}>aiadvocate.co.uk</a>
      </div>
    </div>
  );
}
