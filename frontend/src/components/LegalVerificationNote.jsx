export const LegalVerificationNote = ({ v, testid }) => {
  if (!v) return null;
  const ok = v.status === "official_sources_checked";
  return (
    <div data-testid={testid} style={{ border: `1px solid ${ok ? "var(--gold-deep)" : "#facc15"}`, borderRadius: 10, padding: 10, margin: "10px 0", fontSize: 12, color: "var(--text-dim)", lineHeight: 1.5 }}>
      <div data-testid={`${testid}-status`} style={{ color: ok ? "var(--gold)" : "#facc15", fontWeight: 700, marginBottom: 4 }}>
        {ok ? "Official sources checked" : "Official-source check unavailable"}
      </div>
      <div>{v.note}</div>
      {v.sources?.length > 0 && (
        <ul style={{ paddingLeft: 16, marginTop: 6 }}>
          {v.sources.map((s, i) => (
            <li key={i}>
              <a href={s.url} target="_blank" rel="noopener noreferrer" data-testid={`${testid}-source-${i}`} style={{ color: "var(--gold)" }}>{s.title || s.url}</a>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};
