// Settings → Email preferences (marketing only; essential emails are never affected).
import React, { useEffect, useState } from "react";
import { Mail } from "lucide-react";

const ROWS = [
  ["newsletters", "Newsletters"],
  ["offers", "Promotional offers"],
  ["announcements", "Product and feature announcements"],
  ["tips", "Optional tips and reminders"],
];

function Toggle({ id, label, on, disabled, onChange }) {
  return (
    <label style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 10, padding: "7px 0",
      opacity: disabled ? 0.45 : 1, cursor: disabled ? "not-allowed" : "pointer", fontSize: 13 }}>
      <span>{label}</span>
      <span style={{ position: "relative", display: "inline-block", width: 48, height: 26, flexShrink: 0 }}>
        <input type="checkbox" data-testid={`email-pref-${id}`} checked={on} disabled={disabled}
               onChange={(e) => onChange(e.target.checked)}
               style={{ position: "absolute", inset: 0, opacity: 0, margin: 0, width: "100%", height: "100%", cursor: "inherit", zIndex: 1 }} />
        <span style={{ position: "absolute", inset: 0, background: on ? "var(--gold)" : "var(--line)", borderRadius: 13, transition: "background-color 0.2s" }}>
          <span style={{ position: "absolute", height: 20, width: 20, left: on ? 25 : 3, top: 3, background: "#000", borderRadius: "50%", transition: "left 0.2s" }} />
        </span>
      </span>
    </label>
  );
}

export function EmailPreferences({ api, toast }) {
  const [p, setP] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get("/me/email-preferences").then(r => setP(r.data)).catch(() => setP(false)); }, [api]);

  const save = async (next) => {
    setBusy(true);
    try {
      const { data } = await api.put("/me/email-preferences", next);
      setP(data);
      toast(data.marketing ? "Email preferences saved" : "You're unsubscribed from marketing emails");
    } catch (e) { toast(e?.response?.data?.detail || "Could not save preferences", "error"); }
    finally { setBusy(false); }
  };
  const set = (k, v) => {
    const base = { marketing: p.marketing, newsletters: p.newsletters, offers: p.offers, announcements: p.announcements, tips: p.tips };
    const next = k === "marketing" && v && !ROWS.some(([c]) => p[c])
      ? { ...base, marketing: true, newsletters: true, offers: true, announcements: true, tips: true }
      : { ...base, [k]: v };
    save(next);
  };

  return (
    <div data-testid="settings-email-preferences" style={{ background: "var(--bg-card)", border: "1px solid var(--line)", borderRadius: 14, padding: 16, marginBottom: 12 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
        <Mail size={18} style={{ color: "var(--gold)" }} />
        <span style={{ fontWeight: 600 }}>Email preferences</span>
      </div>
      {p === null && <div style={{ textAlign: "center", padding: 10 }}><span className="spinner" /></div>}
      {p === false && <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>Couldn't load your preferences.</div>}
      {p && (<>
        <Toggle id="marketing" label={<strong>Marketing emails</strong>} on={p.marketing} disabled={busy} onChange={(v) => set("marketing", v)} />
        <div style={{ borderTop: "1px solid var(--line)", margin: "4px 0" }} />
        {ROWS.map(([k, label]) => (
          <Toggle key={k} id={k} label={label} on={p[k]} disabled={busy || !p.marketing} onChange={(v) => set(k, v)} />
        ))}
        {p.unsubscribed_at && !p.marketing && (
          <div data-testid="email-pref-unsubscribed-note" style={{ fontSize: 11.5, color: "var(--text-muted)", marginTop: 6 }}>
            Unsubscribed on {new Date(p.unsubscribed_at).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}.
          </div>
        )}
        <div style={{ fontSize: 11.5, color: "var(--text-muted)", lineHeight: 1.5, marginTop: 8 }}>
          Essential account, security, billing and the deadline reminders you set are always sent and aren't affected by these settings.
        </div>
      </>)}
    </div>
  );
}
