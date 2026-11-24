const splitTitle = (t = "") => {
  const i = t.indexOf(" (");
  return i > 0 ? [t.slice(0, i), t.slice(i + 2).replace(/\)$/, "")] : [t, ""];
};

export const LegalVerificationNote = ({ v, testid }) => {
  if (!v) return null;
  const ok = v.status === "official_sources_checked";
  return (
    <div data-testid={testid} style={{ border: `1px solid ${ok ? "var(--gold-deep)" : "#facc15"}`, borderRadius: 10, padding: 10, margin: "10px 0", fontSize: 12, color: "var(--text-dim)", lineHeight: 1.5 }}>
      <div data-testid={`${testid}-status`} style={{ color: ok ? "var(--gold)" : "#facc15", fontWeight: 700, marginBottom: 4 }}>
        {ok ? "Official sources checked" : v.status === "not_checked" ? "Legal references not checked" : "Official-source check unavailable"}
      </div>
      <div>{v.note}</div>
      {v.sources?.length > 0 && (
        <ul style={{ paddingLeft: 16, marginTop: 6 }}>
          {v.sources.map((s, i) => {
            const [title, meta] = splitTitle(s.title || s.url);
            return (
              <li key={i} style={{ marginBottom: 4 }}>
                <a href={s.url} target="_blank" rel="noopener noreferrer" data-testid={`${testid}-source-${i}`} style={{ color: "var(--gold)" }}>{title}</a>
                {meta && <div style={{ color: "var(--text-muted)", fontSize: 11 }}>{meta}</div>}
              </li>
            );
          })}
        </ul>
      )}
      {v.notes?.length > 0 && (
        <ul data-testid={`${testid}-notes`} style={{ paddingLeft: 16, marginTop: 6, color: "var(--text-muted)", fontSize: 11 }}>
          {v.notes.map((n, i) => <li key={i}>{n}</li>)}
        </ul>
      )}
    </div>
  );
};
