import React, { useEffect, useState } from "react";
import axios from "axios";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const h = () => ({ headers: { Authorization: `Bearer ${localStorage.getItem("aa_token")}` } });
const muted = { fontSize: 11.5, color: "var(--text-muted)" };
const refs = (r) => (r && r.length ? <span style={muted}> · {r.join(", ")}</span> : null);

function Block({ title, testid, children }) {
  return (
    <div data-testid={testid} style={{ marginTop: 10 }}>
      <div style={{ fontSize: 12, fontWeight: 700, color: "var(--gold)", textTransform: "uppercase", letterSpacing: ".04em", marginBottom: 4 }}>{title}</div>
      {children}
    </div>
  );
}

// Evidence organisation from the case documents: contradictions, chronology and page references (built automatically).
export function CaseIntelPanel({ caseId }) {
  const [d, setD] = useState(null);
  useEffect(() => { axios.get(`${API}/cases/${caseId}/intelligence`, h()).then(r => setD(r.data)).catch(() => setD({ available: false })); }, [caseId]);
  if (!d || !d.available || !d.memory) return null;
  const m = d.memory;
  return (
    <details data-testid="case-intel-panel" open className="card" style={{ padding: 14, marginBottom: 12 }}>
      <summary style={{ cursor: "pointer", fontWeight: 700, fontSize: 14 }}>Case analysis from your documents</summary>
      {!d.current && <div style={{ ...muted, marginTop: 6 }}>Updating for your latest documents…</div>}
      {(m.contradictions || []).length > 0 && <Block title="Possible contradictions" testid="case-intel-contradictions">
        {m.contradictions.map((c, i) => <div key={i} style={{ fontSize: 13, marginBottom: 6 }}><strong>{c.issue}</strong>
          {(c.versions || []).map((v, j) => <div key={j} style={{ fontSize: 12.5 }}>• {v.says}<span style={muted}> · {v.ref}</span></div>)}</div>)}
      </Block>}
      {(m.chronology || []).length > 0 && <Block title="Chronology" testid="case-intel-chronology">
        {m.chronology.map((c, i) => <div key={i} style={{ fontSize: 12.5, marginBottom: 3 }}><strong>{c.date || "Undated"}</strong> — {c.event}
          {c.basis && c.basis !== "documented" && <span style={muted}> ({c.basis})</span>}{refs(c.refs)}</div>)}
      </Block>}
      {(m.possibly_missing || []).length > 0 && <Block title="Documents that may be missing" testid="case-intel-missing">
        {m.possibly_missing.map((x, i) => <div key={i} style={{ fontSize: 12.5 }}>• {x.item}<span style={muted}> — {x.why_relevant}</span></div>)}
      </Block>}
      {(m.open_questions || []).length > 0 && <Block title="Questions to clarify" testid="case-intel-questions">
        {m.open_questions.map((q, i) => <div key={i} style={{ fontSize: 12.5 }}>• {q}</div>)}
      </Block>}
      <div style={{ ...muted, marginTop: 8 }}>Built automatically from your documents. Check every point against the original documents.</div>
    </details>
  );
}
