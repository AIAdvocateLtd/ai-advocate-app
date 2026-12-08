import React, { useEffect, useState } from "react";
import { X } from "lucide-react";

const PAYING = ["active", "trialing", "past_due", "unpaid", "incomplete"];
const fmt = (iso) => (iso ? new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }) : "");

// Shown to every customer with a live Stripe subscription, including overdue ones.
export const canCancel = (u) => !!(u && u.stripe_subscription_id && PAYING.includes(u.subscription_status) && !u.cancel_at_period_end);

export const CancelSubscriptionButton = ({ user, testid, style }) => {
  if (!user?.stripe_subscription_id) return null;
  if (user.cancel_at_period_end)
    return <div data-testid={`${testid}-scheduled`} style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 8 }}>
      Cancelled: your plan ends on {fmt(user.current_period_end)}. You won't be charged again.</div>;
  if (!canCancel(user)) return null;
  return <button className="btn-ghost" data-testid={testid} style={style}
    onClick={() => window.dispatchEvent(new CustomEvent("aa:open-cancel-subscription"))}>Cancel subscription</button>;
};

export function CancelSubscriptionModal({ api, user, toast, onClose, onDone }) {
  const [info, setInfo] = useState(null);
  const [reason, setReason] = useState(null);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(null);
  useEffect(() => {
    api.get("/subscription/cancel-info").then(r => setInfo(r.data))
      .catch(e => setInfo({ error: e?.response?.data?.detail || "We couldn't load your subscription. Please try again." }));
  }, [api]);
  const submit = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/subscription/cancel", { reason, comment: comment.trim() || null });
      setDone(data);
      onDone && onDone();
    } catch (e) { toast(e?.response?.data?.detail || "Cancellation didn't go through. Please try again.", "error"); }
    setBusy(false);
  };
  const ended = done?.mode === "ended_now" || info?.overdue;
  return (
    <div className="modal-bg" data-testid="cancel-sub-modal" style={{ zIndex: 10050 }}>
      <div className="modal-card" style={{ padding: 20, maxHeight: "92vh", overflowY: "auto" }}>
        <div className="flex items-center justify-between" style={{ marginBottom: 12 }}>
          <h2 className="brand-font gold" style={{ fontSize: 20 }}>Cancel subscription</h2>
          <button onClick={onClose} data-testid="cancel-sub-close" aria-label="Close" style={{ background: "transparent", border: "none", color: "var(--text)", cursor: "pointer" }}><X size={22} /></button>
        </div>
        {!info && <span className="spinner" />}
        {info?.error && <p data-testid="cancel-sub-error" style={{ fontSize: 14 }}>{info.error}</p>}
        {done && <CancelDone done={done} ended={ended} onClose={onClose} />}
        {info && !info.error && !done && (info.already_cancelling
          ? <p data-testid="cancel-sub-already" style={{ fontSize: 14 }}>Your subscription is already cancelled{info.final_access ? `; access ends on ${fmt(info.final_access)}` : ""}.</p>
          : <>
            <p data-testid="cancel-sub-summary" style={{ fontSize: 14, lineHeight: 1.55, marginBottom: 12 }}>
              {info.overdue
                ? <>Your last payment{info.overdue_gbp ? ` of £${Number(info.overdue_gbp).toFixed(2)}` : ""} didn't go through. Cancelling ends your subscription today, and no further payment attempts will be made.</>
                : <>You'll keep your paid features until <strong>{fmt(info.final_access)}</strong>, then move to the Free plan. You won't be charged again.</>}
              {" "}Your cases, letters and files are kept. Your 14-day cancellation rights are not affected.
            </p>
            <CancelReasons reasons={info.reasons} reason={reason} setReason={setReason} comment={comment} setComment={setComment} />
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 14 }}>
              <button className="btn-gold" data-testid="cancel-sub-confirm" disabled={busy} onClick={submit} style={{ flex: "1 1 180px", padding: "10px 14px" }}>
                {busy ? "Cancelling…" : "Cancel subscription"}</button>
              <button className="btn-ghost" data-testid="cancel-sub-keep" disabled={busy} onClick={onClose} style={{ flex: "1 1 140px", padding: "10px 14px" }}>Keep my subscription</button>
            </div>
          </>)}
      </div>
    </div>
  );
}

function CancelReasons({ reasons, reason, setReason, comment, setComment }) {
  return (
    <div data-testid="cancel-sub-reasons">
      <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 6 }}>Would you tell us why? <span style={{ fontWeight: 400, color: "var(--text-dim)" }}>(optional, you can skip this)</span></div>
      <div style={{ display: "grid", gap: 6 }}>
        {(reasons || []).map(r => (
          <label key={r.id} data-testid={`cancel-reason-${r.id}`} style={{ display: "flex", gap: 8, alignItems: "center", fontSize: 13, cursor: "pointer" }}>
            <input type="radio" name="cancel-reason" checked={reason === r.id} onChange={() => setReason(r.id)} />{r.label}
          </label>))}
      </div>
      <textarea data-testid="cancel-sub-comment" value={comment} onChange={e => setComment(e.target.value)} maxLength={1000} rows={3}
        placeholder="Anything else you'd like to tell us? (optional)"
        style={{ width: "100%", marginTop: 10, padding: 10, borderRadius: 10, background: "var(--bg-card)", color: "var(--text)", border: "1px solid var(--line)", fontSize: 13 }} />
    </div>
  );
}

function CancelDone({ done, ended, onClose }) {
  return (
    <div data-testid="cancel-sub-done" style={{ fontSize: 14, lineHeight: 1.55 }}>
      <p style={{ marginBottom: 10 }}>{ended
        ? "Your subscription has been cancelled and has ended today. Your account is now on the Free plan, and no further payment attempts will be made."
        : `Your subscription has been cancelled. You keep your paid features until ${fmt(done.final_access)}, and you won't be charged again.`}</p>
      <p style={{ marginBottom: 14, color: "var(--text-dim)" }}>We've emailed you a confirmation.</p>
      <button className="btn-gold" data-testid="cancel-sub-done-close" onClick={onClose} style={{ width: "100%", padding: "10px 14px" }}>Done</button>
    </div>
  );
}

// Opens from the Cancel buttons and from email links (?open=cancel-subscription).
export function useCancelSubscription(user) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const h = () => setOpen(true);
    window.addEventListener("aa:open-cancel-subscription", h);
    return () => window.removeEventListener("aa:open-cancel-subscription", h);
  }, []);
  useEffect(() => {
    if (!user) return;
    const q = new URLSearchParams(window.location.search);
    if (q.get("open") === "cancel-subscription" && user.stripe_subscription_id) setOpen(true);
    if (q.get("open")) { q.delete("open"); window.history.replaceState({}, "", window.location.pathname + (q.toString() ? `?${q}` : "")); }
  }, [user?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  return [open, setOpen];
}
