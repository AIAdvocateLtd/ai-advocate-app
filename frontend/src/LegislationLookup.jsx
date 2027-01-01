// Instant legal lookups: the official record of a provision Lex cited (verified public store; no AI call, no allowance).
import React, { useState } from "react";
import { BookOpen, ChevronDown, ExternalLink } from "lucide-react";
import { ms } from "./moreStrings";

const fmt = (iso) => (iso ? new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "");
const day = (iso) => (iso ? new Date(`${String(iso).slice(0, 10)}T12:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }) : "");
const COMM = { not_yet_in_force: "llNotYet", partially_commenced: "llPartly", in_force: "llInForce", repealed: "llRepealed", partly_repealed: "llPartRepealed" };

const Field = ({ k, children, id }) => (
  <div style={{ display: "flex", gap: 8, fontSize: 11.5, lineHeight: 1.45, padding: "3px 0" }}>
    <span style={{ color: "var(--text-dim)", minWidth: 118, flexShrink: 0 }}>{k}</span>
    <span data-testid={id} style={{ color: "var(--text)" }}>{children}</span>
  </div>
);

function Panel({ lang, d, id }) {
  const t = (k, v) => ms(lang, k, v);
  const c = d.commencement;
  return (
    <div data-testid={`${id}-panel`} style={{ marginTop: 6, padding: "10px 12px", borderRadius: 10, background: "rgba(0,0,0,0.35)", border: "1px solid rgba(247,201,72,0.25)" }}>
      <div data-testid={`${id}-freshness`} style={{ fontSize: 11, color: d.fresh ? "var(--gold)" : "#f0b35a", marginBottom: 6 }}>
        {d.not_found_now ? t("llGone", { d: fmt(d.verified_at) }) : d.fresh ? t("llFresh", { d: fmt(d.verified_at) }) : t("llStale", { d: fmt(d.verified_at) })}
      </div>
      <Field k={t("llStatus")} id={`${id}-status`}>{d.status_words}</Field>
      {d.extent_words && <Field k={t("llExtent")} id={`${id}-extent`}>{d.extent_words}</Field>}
      {d.version_date && <Field k={t("llVersion")} id={`${id}-version`}>{day(d.version_date)}</Field>}
      {c && <Field k={t("llCommence")} id={`${id}-commencement`}>{t(COMM[c.state] || "llUnknown")}{c.date ? ` — ${day(c.date)}` : ""}{c.state !== "partially_commenced" && <span style={{ color: "var(--text-dim)" }}> ({c.provenance})</span>}</Field>}
      <Field k={t("llChanges")} id={`${id}-changes`}>
        {!d.effects_known ? t(d.pending_changes ? "llChangesYes" : "llUnknownEff")
          : d.outstanding_changes.length === 0 ? t("llNone")
            : d.outstanding_changes.map((e, j) => (
              <div key={j}>{e.type}{e.by_provisions ? ` (${e.by_provisions})` : ""}{e.in_force_dates.length ? ` — ${e.in_force_dates.map(day).join(", ")}` : e.prospective ? ` — ${t("llProspective")}` : ""}</div>
            ))}
      </Field>
      {d.text && (
        <div data-testid={`${id}-wording`} style={{ marginTop: 8, maxHeight: 260, overflowY: "auto", whiteSpace: "pre-wrap", fontSize: 12, lineHeight: 1.55, color: "var(--text)", fontFamily: "Georgia, 'Times New Roman', serif", borderLeft: "2px solid var(--gold-deep)", paddingLeft: 10 }}>
          {d.text}
        </div>
      )}
      {d.truncated && <div style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 4 }}>{t("llPartial")}</div>}
      <div style={{ fontSize: 10.5, color: "var(--text-dim)", marginTop: 8 }}>{t("llNote")} {d.licence}</div>
      <a data-testid={`${id}-source`} href={d.url} target="_blank" rel="noopener noreferrer" style={{ display: "inline-flex", alignItems: "center", gap: 4, marginTop: 6, fontSize: 11.5, color: "var(--gold)" }}>
        {t("llSource")} <ExternalLink size={11} />
      </a>
    </div>
  );
}

export const LegislationLookup = ({ api, url, lang, id }) => {
  const [open, setOpen] = useState(false);
  const [st, setSt] = useState({ loading: false, data: null, err: "" });
  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (!next || st.data || st.loading) return;
    setSt({ loading: true, data: null, err: "" });
    try {
      const r = await api.get("/legislation/provision", { params: { url } });
      setSt({ loading: false, data: r.data, err: "" });
    } catch (e) {
      setSt({ loading: false, data: null, err: e?.response?.data?.detail || ms(lang, "llErr") });
    }
  };
  return (
    <div style={{ marginTop: 2 }}>
      <button type="button" data-testid={`${id}-toggle`} onClick={toggle} aria-expanded={open}
        style={{ display: "inline-flex", alignItems: "center", gap: 5, background: "transparent", border: "1px solid rgba(247,201,72,0.35)", color: "var(--gold-soft)", borderRadius: 999, padding: "3px 10px", fontSize: 10.5, cursor: "pointer", transition: "background-color .2s, color .2s" }}
        onMouseEnter={(e) => { e.currentTarget.style.backgroundColor = "rgba(247,201,72,0.10)"; e.currentTarget.style.color = "var(--gold)"; }}
        onMouseLeave={(e) => { e.currentTarget.style.backgroundColor = "transparent"; e.currentTarget.style.color = "var(--gold-soft)"; }}>
        <BookOpen size={11} /> {ms(lang, open ? "llHide" : "llOpen")}
        <ChevronDown size={11} style={{ transform: open ? "rotate(180deg)" : "none", transition: "transform .2s" }} />
      </button>
      {open && st.loading && <div data-testid={`${id}-loading`} style={{ fontSize: 11, color: "var(--text-dim)", marginTop: 6 }}>{ms(lang, "llLoading")}</div>}
      {open && st.err && <div data-testid={`${id}-error`} style={{ fontSize: 11, color: "#f0b35a", marginTop: 6 }}>{st.err}</div>}
      {open && st.data && <Panel lang={lang} d={st.data} id={id} />}
    </div>
  );
};
