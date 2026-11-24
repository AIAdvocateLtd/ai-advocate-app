import { useEffect, useState } from "react";
import { LegalVerificationNote } from "./LegalVerificationNote";

const OUTLOOK = { stronger: ["Stronger position", "#22c55e"], balanced: ["Finely balanced", "#f7c948"],
                  weaker: ["Weaker position", "#ef4444"], unclear: ["Unclear — more facts needed", "#94a3b8"] };
const H = { color: "var(--gold)", fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.06em", margin: "14px 0 6px" };

const List = ({ title, items, testid }) => (items?.length ? (
  <div data-testid={testid}>
    <div style={H}>{title}</div>
    <ul style={{ paddingLeft: 18, color: "var(--text-dim)", fontSize: 13, lineHeight: 1.6 }}>
      {items.map((x, i) => <li key={i}>{x}</li>)}
    </ul>
  </div>
) : null);

const ReviewBody = ({ r }) => {
  const [label, colour] = OUTLOOK[r.outlook] || OUTLOOK.unclear;
  return (
    <div data-testid="case-review-result">
      <div style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center", marginBottom: 8 }}>
        <span data-testid="case-review-outlook" style={{ border: `1.5px solid ${colour}`, color: colour, borderRadius: 999, padding: "3px 12px", fontSize: 12, fontWeight: 700 }}>{label}</span>
        <span style={{ color: "var(--text-muted)", fontSize: 11 }}>Outlook in words — no reliable percentage can be given{r.cached ? " · saved review" : ""}</span>
      </div>
      <div style={H}>Summary for your solicitor or adviser</div>
      <p data-testid="case-review-summary" style={{ color: "var(--text)", fontSize: 13.5, lineHeight: 1.6 }}>{r.summary_for_professional}</p>
      {r.jurisdiction && <p data-testid="case-review-jurisdiction" style={{ color: "var(--text-dim)", fontSize: 12 }}><strong>Jurisdiction:</strong> {r.jurisdiction}</p>}
      <List title="Legal issues" items={r.legal_issues} testid="case-review-issues" />
      {r.authorities?.length > 0 && (
        <div data-testid="case-review-authorities">
          <div style={H}>Authorities (named in official sources or your documents)</div>
          <ul style={{ paddingLeft: 18, color: "var(--text-dim)", fontSize: 13, lineHeight: 1.6 }}>
            {r.authorities.map((a, i) => <li key={i}><strong>{a.name}</strong> — {a.point}</li>)}
          </ul>
        </div>
      )}
      <LegalVerificationNote v={r.legal_verification} testid="case-review-verification" />
      <List title="Strengths" items={r.strengths} testid="case-review-strengths" />
      <List title="Weaknesses" items={r.weaknesses} testid="case-review-weaknesses" />
      {r.opposing_arguments?.length > 0 && (
        <div data-testid="case-review-opposing">
          <div style={H}>The other side's likely arguments</div>
          {r.opposing_arguments.map((o, i) => (
            <div key={i} style={{ border: "1px solid var(--line)", borderRadius: 8, padding: 8, marginBottom: 6, fontSize: 13 }}>
              <div style={{ color: "var(--text)" }}>{o.argument}</div>
              <div style={{ color: "var(--text-dim)", marginTop: 3 }}>Possible answer: {o.response}</div>
            </div>
          ))}
        </div>
      )}
      <List title="Evidence that helps" items={r.evidence_supporting} testid="case-review-evidence-for" />
      <List title="Evidence that weakens or conflicts" items={[...(r.evidence_weakening || []), ...(r.conflicts || [])]} testid="case-review-evidence-against" />
      <List title="Missing information or documents" items={r.missing_information} testid="case-review-missing" />
      <List title="Procedures and time limits" items={r.procedures} testid="case-review-procedures" />
      {r.deadlines?.length > 0 && (
        <div data-testid="case-review-deadlines">
          <div style={H}>Dates calculated by the app — confirm before relying on them</div>
          <ul style={{ paddingLeft: 18, color: "var(--text-dim)", fontSize: 13, lineHeight: 1.6 }}>
            {r.deadlines.map((d, i) => <li key={i}>{d.title} — {(d.due_at || "").slice(0, 10)}{d.note ? ` (${d.note})` : ""}</li>)}
          </ul>
        </div>
      )}
      <List title="If nothing is done" items={r.risks_of_inaction} testid="case-review-inaction" />
      <List title="Needs professional assessment" items={r.uncertainties} testid="case-review-uncertain" />
      <List title="Questions to ask your adviser" items={r.questions_for_professional} testid="case-review-questions" />
      <p data-testid="case-review-disclaimer" style={{ color: "var(--text-muted)", fontSize: 11, marginTop: 10 }}>{r.disclaimer}</p>
    </div>
  );
};

export const CaseReviewPanel = ({ api, caseId, isPro, onUpgrade, onToast }) => {
  const [r, setR] = useState(null);
  const [busy, setBusy] = useState(false);
  const poll = async () => {
    setBusy(true);
    for (let n = 0; n < 60; n++) {
      await new Promise(res => setTimeout(res, 4000));
      try {
        const { data } = await api.get(`/cases/${caseId}/review`);
        if (data.status === "done") { setR(data); setBusy(false); return; }
        if (data.status === "failed") { onToast?.(data.detail || "Case review failed — try again", "error"); setBusy(false); return; }
      } catch (e) { /* keep waiting */ }
    }
    setBusy(false);
    onToast?.("The review is taking longer than usual — open this case again in a minute.", "error");
  };
  useEffect(() => {
    setR(null);
    if (isPro && caseId) api.get(`/cases/${caseId}/review`).then(x => {
      if (x.data?.status === "done") setR(x.data);
      else if (x.data?.status === "running") poll();
    }).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [api, caseId, isPro]);
  const run = async (refresh = false) => {
    if (!isPro) { onUpgrade?.(); return; }
    setBusy(true);
    try {
      const { data } = await api.post(`/cases/${caseId}/review`, { refresh });
      if (data.status === "running") { poll(); return; }
      setR(data);
    } catch (e) { onToast?.(e?.response?.data?.detail || "Case review failed — try again", "error"); }
    setBusy(false);
  };
  return (
    <div data-testid="case-review-panel" style={{ border: "1px solid var(--gold-deep)", borderRadius: 12, padding: 12, marginBottom: 12 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 8 }}>
        <div>
          <div style={{ color: "var(--gold)", fontWeight: 700, fontSize: 14 }}>One-Tap Case Review <span style={{ fontSize: 9, border: "1px solid var(--gold-deep)", borderRadius: 999, padding: "1px 6px", marginLeft: 4 }}>PRO</span></div>
          <div style={{ color: "var(--text-muted)", fontSize: 11.5, marginTop: 2 }}>
            One checked review of everything in this case: issues, law, both sides, evidence, gaps, deadlines and what to ask an adviser. Uses 1 analysis from your Pro allowance.
          </div>
        </div>
        <button className="btn-gold" data-testid="case-review-run-btn" disabled={busy} onClick={() => run(false)} style={{ whiteSpace: "nowrap", padding: "8px 12px", fontSize: 12 }}>
          {busy ? <span className="spinner" /> : r ? "Open review" : isPro ? "Review my case" : "Unlock with Pro"}
        </button>
      </div>
      {busy && <div data-testid="case-review-busy" style={{ color: "var(--text-muted)", fontSize: 11.5, marginTop: 8 }}>Checking official sources and your case file — this usually takes one to two minutes. You can keep this window open.</div>}
      {r && !busy && <>
        <ReviewBody r={r} />
        <button className="btn-ghost w-full" data-testid="case-review-refresh-btn" onClick={() => run(true)} style={{ marginTop: 8, fontSize: 12 }}>Run a fresh review (uses 1 analysis)</button>
      </>}
    </div>
  );
};
