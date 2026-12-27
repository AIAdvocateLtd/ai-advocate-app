// Phase C1 (preview): Personal / Business switch and business profiles. Renders nothing unless Business mode is available.
import React, { useEffect, useState } from "react";
import { Briefcase, User, X, Calculator } from "lucide-react";
import { ms } from "./moreStrings";
import { LatePayment } from "./LatePayment";

const EMPTY = { name: "", legal_form: "ltd", nation: "england", sector: "", employees: "1-9", vat_registered: false, company_number: "" };
const pill = (on) => ({ display: "inline-flex", alignItems: "center", gap: 6, padding: "7px 14px", borderRadius: 999, fontSize: 12, fontWeight: 700, cursor: "pointer",
  border: `1px solid ${on ? "var(--gold)" : "var(--line)"}`, background: on ? "rgba(212,175,55,0.16)" : "transparent", color: on ? "var(--gold)" : "var(--text-dim)" });

function ProfileForm({ lang, opts, init, onSave, onCancel }) {
  const [f, setF] = useState(init || EMPTY);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });
  const sel = (k, list, prefix) => (
    <select className="input" value={f[k]} onChange={set(k)} data-testid={`biz-${k}`} style={{ marginBottom: 8 }}>
      {list.map((v) => <option key={v} value={v}>{prefix ? ms(lang, `${prefix}_${v}`) : v}</option>)}
    </select>
  );
  return (
    <div data-testid="biz-profile-form">
      <input className="input" placeholder={ms(lang, "bizName")} value={f.name} onChange={set("name")} data-testid="biz-name" style={{ marginBottom: 8 }} />
      <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{ms(lang, "bizForm")}</div>{sel("legal_form", opts.legal_forms, "form")}
      <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{ms(lang, "bizNation")}</div>{sel("nation", opts.nations, "nation")}
      <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{ms(lang, "bizEmployees")}</div>{sel("employees", opts.employees)}
      <div style={{ fontSize: 11, color: "var(--text-dim)" }}>{ms(lang, "bizSector")}</div>
      <input className="input" placeholder={ms(lang, "bizSector")} value={f.sector || ""} onChange={set("sector")} data-testid="biz-sector" style={{ marginBottom: 8 }} />
      <input className="input" placeholder={ms(lang, "bizCompanyNo")} value={f.company_number || ""} onChange={set("company_number")} data-testid="biz-company-number" style={{ marginBottom: 8 }} />
      <label style={{ display: "flex", gap: 8, fontSize: 12, color: "var(--text)", marginBottom: 10 }}>
        <input type="checkbox" checked={!!f.vat_registered} onChange={set("vat_registered")} data-testid="biz-vat" />{ms(lang, "bizVat")}
      </label>
      <div style={{ display: "flex", gap: 6 }}>
        <button className="btn-ghost" style={{ flex: 1 }} onClick={onCancel} data-testid="biz-form-cancel">✕</button>
        <button className="btn-gold" style={{ flex: 2 }} disabled={!f.name.trim()} onClick={() => onSave(f)} data-testid="biz-form-save">{ms(lang, "bizSave")}</button>
      </div>
    </div>
  );
}

export function BusinessSwitch({ lang, api, toast, confirm }) {
  const [st, setSt] = useState(null);
  const [open, setOpen] = useState(false);
  const [edit, setEdit] = useState(null);
  const [latePay, setLatePay] = useState(false);
  const load = () => api.get("/business/status").then((r) => setSt(r.data)).catch(() => setSt({ available: false }));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  if (!st || !st.available) return null;
  const err = (e) => toast(e?.response?.data?.detail || "Something went wrong.", "error");
  const setMode = async (mode, profile_id) => {
    try { await api.post("/business/mode", { mode, profile_id }); window.location.reload(); } catch (e) { err(e); }
  };
  const save = async (f) => {
    try {
      const body = { ...f, company_number: f.company_number || null, sector: f.sector || null };
      if (edit && edit.id) await api.put(`/business/profiles/${edit.id}`, body); else await api.post("/business/profiles", body);
      setEdit(null); load();
    } catch (e) { err(e); }
  };
  const remove = async (p) => {
    if (confirm && !(await confirm({ title: `${ms(lang, "bizRemove")} "${p.name}"?`, danger: true }))) return;
    try { await api.delete(`/business/profiles/${p.id}`); load(); } catch (e) { err(e); } };
  const active = st.profiles.find((p) => p.id === st.profile_id);
  return (
    <div data-testid="business-switch" style={{ display: "flex", justifyContent: "center", gap: 8, margin: "6px 0 4px", flexWrap: "wrap" }}>
      <button style={pill(st.mode === "personal")} onClick={() => st.mode !== "personal" && setMode("personal")} data-testid="mode-personal-btn">
        <User size={14} /> {ms(lang, "bizPersonal")}
      </button>
      <button style={pill(st.mode === "business")} onClick={() => setOpen(true)} data-testid="mode-business-btn">
        <Briefcase size={14} /> {active ? active.name : ms(lang, "bizBusiness")}
      </button>
      {st.mode === "business" && (
        <button style={pill(false)} onClick={() => setLatePay(true)} data-testid="late-pay-open-btn">
          <Calculator size={14} /> {ms(lang, "lpTitle")}
        </button>
      )}
      {latePay && <LatePayment lang={lang} api={api} toast={toast} onClose={() => setLatePay(false)} />}
      {open && (
        <div className="modal-bg" data-testid="business-modal" onClick={(e) => e.target === e.currentTarget && setOpen(false)}>
          <div className="modal-card" style={{ padding: 20, maxHeight: "90vh", overflowY: "auto" }}>
            <div style={{ display: "flex", alignItems: "center" }}>
              <h3 className="brand-font gold" style={{ margin: "0 0 6px", flex: 1 }}>{ms(lang, "bizSwitchTitle")}</h3>
              <button className="btn-ghost" aria-label="Close" onClick={() => setOpen(false)} data-testid="business-modal-close" style={{ padding: 6 }}><X size={16} /></button>
            </div>
            <div style={{ color: "var(--text-dim)", fontSize: 12, marginBottom: 6 }}>{ms(lang, "bizSwitchIntro")}</div>
            <div style={{ color: "var(--gold)", fontSize: 11, marginBottom: 12 }} data-testid="biz-preview-note">{ms(lang, "bizPreview")}</div>
            {edit ? <ProfileForm lang={lang} opts={st.options} init={edit.id ? edit : null} onSave={save} onCancel={() => setEdit(null)} /> : <>
              {st.profiles.map((p) => (
                <div key={p.id} data-testid={`biz-profile-${p.id}`} style={{ border: "1px solid var(--line)", borderRadius: 10, padding: 12, marginBottom: 8, display: "flex", alignItems: "center", gap: 8 }}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div style={{ fontWeight: 700, color: "var(--text)", fontSize: 13 }}>{p.name}</div>
                    <div style={{ color: "var(--text-dim)", fontSize: 11 }}>{ms(lang, `form_${p.legal_form}`)} · {ms(lang, `nation_${p.nation}`)}</div>
                  </div>
                  {p.id === st.profile_id
                    ? <span style={{ color: "var(--gold)", fontSize: 11, fontWeight: 700 }}>{ms(lang, "bizActive")}</span>
                    : <button className="btn-gold" style={{ padding: "6px 12px" }} onClick={() => setMode("business", p.id)} data-testid={`biz-use-${p.id}`}>{ms(lang, "bizUse")}</button>}
                  <button className="btn-ghost" style={{ padding: "6px 10px" }} onClick={() => setEdit(p)} data-testid={`biz-edit-${p.id}`}>{ms(lang, "bizEdit")}</button>
                  <button className="btn-ghost" style={{ padding: "6px 10px" }} onClick={() => remove(p)} data-testid={`biz-remove-${p.id}`}>{ms(lang, "bizRemove")}</button>
                </div>
              ))}
              {st.profiles.length < 5 && <button className="btn-ghost" style={{ width: "100%" }} onClick={() => setEdit({})} data-testid="biz-add-btn">+ {ms(lang, "bizAdd")}</button>}
            </>}
          </div>
        </div>
      )}
    </div>
  );
}
