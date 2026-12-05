// Restricted-data guard — device-side copy of backend/restricted_data.py (same rules, same approved wording).
// When the preview flag is on, held text never leaves the device; the server checks again.
import TERMS from "./restrictedTerms.json";
const _esc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const _alt = (xs) => [...xs].sort((a, b) => b.length - a.length).map(_esc).join("|");
const CTX = TERMS.context;
const GENERIC = new Set(CTX.generic_terms);  // never count by themselves (GP, hospital, sick leave, prison…)
const _spec = (xs) => xs.filter(x => !GENERIC.has(x));
const F_HEALTH = new RegExp(`(?<![\\p{L}\\p{N}_])(?:${_alt(_spec(TERMS.health_latin))})|${_alt(_spec(TERMS.health_other))}`, "iu");
const F_CRIMINAL = new RegExp(`(?<![\\p{L}\\p{N}_])(?:${_alt(_spec(TERMS.criminal_latin))})|${_alt(_spec(TERMS.criminal_other))}`, "iu");
const EN_RULES = ["health", "criminal"].flatMap(kind => CTX["en_" + kind].map(([rx, label]) => [new RegExp(`\\b(?:${rx})\\b`, "gi"), kind, label]));
const LABELS = [...EN_RULES.map(r => r[2]), "health matter", "criminal-law matter"];
const STOP_BY_LANG = Object.values(TERMS.stop_by_lang).map(xs => new Set(xs));
const _ALLSTOP = new Set([...STOP_BY_LANG.flatMap(x => [...x]), ...TERMS.stop]);
const MARKERS = new Set(TERMS.foreign_markers.filter(w => !_ALLSTOP.has(w)));
// Romanian, Turkish, Lithuanian (+ Bengali, Punjabi, Gujarati scripts) stay held until the director's release switch is on.
const PENDING = new Set(TERMS.pending_languages), VALIDATED = new Set(TERMS.validated_languages);  // the rest stay held
const INDIC = { bn: [0x980, 0x9ff], pa: [0xa00, 0xa7f], gu: [0xa80, 0xaff] };
let _extra = false;
const held = () => new Set([...PENDING].filter(k => !(_extra && VALIDATED.has(k))));
const _mk = {};
const markersFor = (h) => {
  const key = [...h].sort().join(",");
  if (!_mk[key]) {
    const keep = new Set(Object.entries(TERMS.stop_by_lang).filter(([k]) => !h.has(k)).flatMap(([, v]) => v));
    _mk[key] = new Set([...TERMS.foreign_markers, ...[...h].flatMap(k => TERMS.stop_by_lang[k] || [])].filter(w => !keep.has(w) && !TERMS.stop.includes(w)));
  }
  return _mk[key];
};
export const setExtraLanguages = (on) => { _extra = !!on; };
const EN_MORPH = /(?:ing|tion|tions|sion|ment|ments|ness|ly|ed|ies|ful|less|able|ible|ity|ous|ive|ship|ance|ence|ight|ght)$|th|wh|ck/;
const PERSIAN = "یکپژ", URDU = "ٹڈڑںےہھۓ", ARABIC_ONLY = "يكةى", UNSCREENED = "ڵڕۆێټډړښږځڅڤڭ";
const LATIN_OK = new Set("abcdefghijklmnopqrstuvwxyzáéíóúñüàâæçèêëîïôœùûÿäößìòãõąćęłńśźż" + TERMS.latin_extra);
const script = (c) => {
  const cp = c.codePointAt(0);
  if (cp < 0x250) return "latin";
  if ((cp >= 0x600 && cp <= 0x6ff) || (cp >= 0x750 && cp <= 0x77f) || (cp >= 0xfb50 && cp <= 0xfeff)) return "arabic";
  if (cp >= 0x900 && cp <= 0x97f) return "devanagari";
  if ((cp >= 0x4e00 && cp <= 0x9fff) || (cp >= 0x3400 && cp <= 0x4dbf)) return "cjk";
  if (cp >= 0x980 && cp <= 0xaff) return "indic";  // Bengali, Gurmukhi (Punjabi), Gujarati
  return "other";
};
// Same rule as backend restricted_data.coverage(): languages the keyword screen can't check fail safe.
export const coverage = (text) => {
  const t = (text || "").normalize("NFC").toLowerCase();
  const letters = [...t].filter(c => /\p{L}/u.test(c));
  if (letters.filter(c => script(c) === "other").length >= 3 || letters.filter(c => UNSCREENED.includes(c)).length >= 2) return "uncovered";
  if (letters.filter(c => script(c) === "latin" && !LATIN_OK.has(c)).length >= 2) return "uncovered";
  const h = held();
  for (const lg of Object.keys(INDIC)) if (h.has(lg) && letters.filter(c => c.codePointAt(0) >= INDIC[lg][0] && c.codePointAt(0) <= INDIC[lg][1]).length >= 3) return "uncovered";
  const ar = letters.filter(c => script(c) === "arabic");
  if (ar.length >= 6 && ar.some(c => PERSIAN.includes(c)) && !ar.some(c => URDU.includes(c) || ARABIC_ONLY.includes(c))) return "uncovered";
  const words = ((text || "").normalize("NFC").match(/[A-Za-z\u00c0-\u024f']+/g) || [])
    .filter(w => w !== w.toUpperCase()).map(w => w.replace(/^'+|'+$/g, "").toLowerCase());  // acronyms don't count
  if (new Set(words.filter(w => markersFor(h).has(w))).size >= 2) return "uncovered";
  const langs = Object.keys(TERMS.stop_by_lang);
  const known = (w, i) => STOP_BY_LANG[i].has(w) || (langs[i] === "en" && /^[a-z']+$/.test(w) && EN_MORPH.test(w));
  const idx = langs.map((lg, i) => i).filter(i => !h.has(langs[i]));
  if (words.length >= 6 && Math.max(...idx.map(i => words.filter(w => known(w, i)).length)) / words.length < 0.2) return "uncovered";
  return "covered";
};
export const LANG_HOLD = "For your privacy, Lex can't yet check messages in this language for sensitive personal details, so this message has not been sent and nothing was used.\n\nWhile this privacy safeguard is in place, please write to Lex in English or one of the app's languages, without personal health or criminal details. If you're in danger, contact your local emergency services now. Help & Support lists verified helplines.";
export const HOLD_MESSAGE = "For your privacy, Lex cannot currently process certain sensitive personal information, including identifiable health information, criminal allegations, arrests or convictions, and other specially protected personal details.\n\nPlease rephrase your question without including those personal details. Lex can still help explain general legal rights, procedures and available options.";
export const UPLOAD_HOLD = "For your privacy, Lex cannot currently read uploaded documents, recordings or images while its privacy safeguards are being finalised. You can still describe your situation in general terms, without personal health or criminal details, and Lex can explain your rights, procedures and options.";
const AI_JSON = /^\/(?:lex\/(?:chat|taster|practice|outcome-ladder|do-nothing-sim|devil-advocate|live-assist|translate|classify)$|letters\/|legal-letter|contract\/draft|wills\/[^/]+\/generate|outcome\/predict|cases\/[^/]+\/(?:review|auto-name|timeline\/summarise|documents\/text)|cost\/estimate|legal-aid\/|forms\/et1\/|reminders\/|engagements\/[^/]+\/lex-assist|witness\/[^/]+\/auto-draft|conveyancing\/|voice\/tts)/;
const UPLOADS = /^\/(?:voice\/transcribe|contracts?\/analyze|contract\/negotiate|record\/analyze|evidence\/analyze|video\/analyze|document\/analyze|lex\/upload|hearing\/transcribe|cases\/[^/]+\/upload-file|forms\/ocr\/detect|evidence\/[^/]+\/upload)$/;
const SKIP = new Set(["language", "lang", "country", "category", "session_id", "case_id", "doc_ids", "tier", "template_id", "voice", "sha256", "mime", "ref"]);

// Same rules as backend restricted_data._spans() (context-aware, director-approved Option A): a term counts only when a
// specific condition, treatment or criminal-justice event is disclosed about a real person. strict (documents): every specific term.
const HYPO = /\b(?:hypothetical(?:ly)?|fictional|fictitious|imaginary|made[- ]up|invented|test scenario|example scenario|in theory|theoretically)\b|hipot[eé]tic|hypoth[eé]ti|ipotetic|hipotetycz|fictic|fictíci|fictif|fiktiv|fittizi|fikcyjn|افتراض|فرضی|काल्पनिक|मान लीजिए|假设|假如|虚构/i;
const LEGAL_REF = /^\w*(?:(?:\s+[A-Z][\w’'-]*){0,3}\s+(?:Act|Acts|Regulations?|Order|Code|Bill)\b|(?:\s+[a-z]+){0,2}\s+(?:law|laws|legislation)\b)/;
const PHRASES = /personal injury|(?:doctor[’']?s?|gp|dental|dentist[’']?s?|vet[’']?s?)\s+surgery/gi;  // names of claims/places
const PH = new RegExp(`\\[(?:an? )?(?:${LABELS.map(x => _esc(x.replace(/^an? /, ""))).join("|")})\\]`, "g");
const SENT = /[^.!?\n。！？؟]+[.!?\n。！？؟]*/g;
const COND = new RegExp(`\\b(?:${CTX.conditional_en})\\s+$`, "i");
const POSS = new RegExp(`\\b(?:my|his|her|their|our|(?:son|daughter|husband|wife|partner|child|mum|mom|dad|mother|father|brother|sister)[’']s)\\s+(?:(?:${CTX.en_mod})\\s+){0,2}$`, "i");
const SUBJ = new RegExp(`\\b(?:${CTX.en_subject})\\s+((?:(?:${CTX.en_gap})\\s+){0,6})$`, "i");
const OBJ = /\b(?:me|him|her|them|us)\s+(?:with\s+|for\s+)?$/i;
const CAUSE = new RegExp(`\\b(?:for|because of|due to|over|from|after|following|caused by)\\s+(?:having\\s+|being\\s+|a\\s+|an\\s+|the\\s+)?(?:(?:${CTX.en_mod})\\s+){0,2}$`, "i");
const POST = /^\s+(?:me|him|her|them|us|my\s+\w+|our\s+\w+)\b/i;
const POSS_END = /\b(?:my|his|her|their|our|a|an|the|\w+[’']s)\s+$/i;
const FIRST = new RegExp(`\\b(?:${CTX.en_first})\\b`, "i");
const ELIDED = new RegExp(`\\b(?:and|but|then|also)\\s+((?:(?:${CTX.en_gap})\\s+){1,6})$`, "i");  // "I have X and was arrested"
const SUBJ_ANY = new RegExp(`\\b(?:${CTX.en_subject})\\b`, "i");
const NEG = /\b(?:not|never|no)\b|n[’']t\b/i;
const P_LATIN = new Set(CTX.personal.latin), P_OTHER = CTX.personal.other, PREG = CTX.pregnancy_terms, SELF = TERMS.sg_self_harm;
const QUESTION = /^\s*(?:can|could|is|are|am|do|does|would|will|may|might|should|must|what|how|when|where|why|who|which)\b[\s\S]*\?\s*$/i;
const C_F = new RegExp(`(?<![\\p{L}\\p{N}_])(?:${CTX.conditional_f.map(_esc).join("|")})(?![\\p{L}\\p{N}_])`, "iu");
const _g = (re) => new RegExp(re.source, re.flags.includes("g") ? re.flags : re.flags + "g");

const disclosedEn = (sent, a, b) => {
  const pre = sent.slice(0, a), clause = pre.split(/[,;:]/).pop();
  if (POST.test(sent.slice(b)) && !NEG.test(pre.slice(-12))) return true;  // "police arrested me"
  if (POSS.test(pre) || OBJ.test(pre)) return true;
  const m = SUBJ.exec(pre);
  if (m && !NEG.test(m[1]) && !COND.test(pre.slice(0, m.index))) return true;
  const e = ELIDED.exec(pre);
  if (e && !NEG.test(e[1])) {
    const f = SUBJ_ANY.exec(pre.slice(0, e.index));
    if (f && !COND.test(pre.slice(0, f.index))) return true;
  }
  if (CAUSE.test(pre) && !QUESTION.test(sent)) {  // "Can I be dismissed for being pregnant?" is a general question
    const f = FIRST.exec(clause);
    return !!f && !COND.test(clause.slice(0, f.index)) && !NEG.test(clause);
  }
  return false;
};
const SUFFIX = CTX.suffixes || {}, P_BY_LANG = CTX.personal_by_lang || {};
const TAIL = /^[^\s.,;:!?،。！？؟()"'“”«»-]*/;
const firstPersonWord = (sent, a, b, words) => {  // Turkish "kanserim" = my cancer; "kemoterapi görüyorum"
  const tail = TAIL.exec(sent.slice(b))[0], nxt = /^\s+([^\s.,;:!?،。！？؟]+)/.exec(sent.slice(b + tail.length));
  const cands = [(sent.slice(a, b) + tail).toLowerCase(), ...(nxt ? [nxt[1].toLowerCase()] : [])];
  return Object.entries(SUFFIX).some(([lg, sfx]) => {
    const active = INDIC[lg] ? [...cands[0]].some(ch => ch.codePointAt(0) >= INDIC[lg][0] && ch.codePointAt(0) <= INDIC[lg][1])
      : [...words].some(w => STOP_BY_LANG[LANGS.indexOf(lg)]?.has(w));
    return active && cands.some(w => sfx.some(x => w.endsWith(x) && w.length > x.length + 2));
  });
};
const disclosedF = (sent, a, b, words) => {
  if (C_F.test(sent.slice(0, a))) return false;
  if (firstPersonWord(sent, a, b, words)) return true;
  const span = [...sent.slice(a, b)].every(ch => ch.codePointAt(0) < 0x250) ? 40 : 70;  // Indic/Arabic words are longer
  const win = sent.slice(Math.max(0, a - span), b) + " " + sent.slice(b, b + 20);
  const byLang = new Set(Object.entries(P_BY_LANG).filter(([lg]) => [...words].filter(w => STOP_BY_LANG[LANGS.indexOf(lg)]?.has(w)).length >= 2).flatMap(([, v]) => v));
  return (win.match(/\p{L}+/gu) || []).some(w => P_LATIN.has(w.toLowerCase()) || byLang.has(w.toLowerCase())) || P_OTHER.some(x => win.toLowerCase().includes(x));
};
const LANGS = Object.keys(TERMS.stop_by_lang);
const isEn = (sent) => {  // other interface languages use the term lists; English uses the grammar-aware rules
  const words = (sent.match(/[\p{L}]+/gu) || []).map(w => w.toLowerCase());
  const n = LANGS.map((_, i) => words.filter(w => STOP_BY_LANG[i].has(w)).length), en = n[LANGS.indexOf("en")];
  return en > 0 && en >= Math.max(...n);
};
const _spans = (text, strict = false) => {
  const t = text || "";
  if (!strict && HYPO.test(t)) return [];
  const out = [];
  const words = new Set((t.match(/\p{L}+/gu) || []).map(w => w.toLowerCase()));  // which languages the whole message uses
  for (const s of t.matchAll(SENT)) {
    const sent = s[0], base = s.index;
    const skip = [...sent.matchAll(PHRASES), ...sent.matchAll(PH)].map(x => [x.index, x.index + x[0].length]);
    const hits = [...EN_RULES.flatMap(([rx, kind, label]) => [...sent.matchAll(rx)].map(m => [m, kind, label])),
                  ...(isEn(sent) ? [] : [...[...sent.matchAll(_g(F_HEALTH))].map(m => [m, "health", null]), ...[...sent.matchAll(_g(F_CRIMINAL))].map(m => [m, "criminal", null])])];
    for (const [m, kind, label] of hits) {
      const mEnd = m.index + m[0].length;
      const end = mEnd + (/^[\p{L}\p{N}_]*/u.exec(sent.slice(mEnd))[0].length);  // whole word replaced
      if (skip.some(([x, y]) => x <= m.index && m.index < y) || (!strict && LEGAL_REF.test(sent.slice(end)))) continue;
      if (strict && (label === "a diagnosis" || (m[0].toLowerCase() === "diagnos" && ["diagnosis", "diagnoses"].includes(sent.slice(m.index, m.index + 9).toLowerCase())))) continue;  // a document's "Diagnosis:" heading is not a detail; the condition after it is screened
      if (!(strict || (label ? disclosedEn(sent, m.index, mEnd) : disclosedF(sent, m.index, mEnd, words)))) continue;
      const w = m[0].toLowerCase();
      out.push([base + m.index, base + end, kind, label || (PREG.some(x => w.startsWith(x)) ? "a pregnancy or maternity matter"
        : SELF.some(x => w.includes(x) || x.includes(w)) ? "a mental health crisis" : kind === "health" ? "health matter" : "criminal-law matter")]);
    }
  }
  out.sort((x, y) => x[0] - y[0] || y[1] - x[1]);
  const keep = []; let last = -1;
  for (const x of out) if (x[0] >= last) { keep.push(x); last = x[1]; }  // overlapping matches: the earliest, longest one wins
  return keep;
};
export const spans = (text, strict = false) => _spans(text, strict).map(([a, b, k]) => [a, b, k]);

/** 'health' | 'criminal' | 'language' | null — mirrors backend restricted_data.screen(). */
export const screenKind = (raw, strict = false) => {
  if (typeof raw !== "string") return null;
  const t = raw.normalize("NFC");
  if (coverage(t) === "uncovered") return "language";
  const kinds = new Set(spans(t, strict).map(x => x[2]));
  return kinds.has("health") ? "health" : (kinds.size ? "criminal" : null);
};
export const holdMessageFor = (kind) => (kind === "language" ? LANG_HOLD : HOLD_MESSAGE);
export const screenText = (t) => !!screenKind(t);

// Same as backend restricted_data.generalise(): a disclosed detail becomes its legal category; the rest is kept as written.
const _label = (t, a, label) => (POSS_END.test(t.slice(0, a)) ? label.replace(/^an? /, "") : label);
export const redactText = (t, strict = false) => {
  let out = "", last = 0;
  for (const [a, b, , label] of _spans(t || "", strict)) { out += t.slice(last, a) + `[${_label(t, a, label)}]`; last = b; }
  return out + (t || "").slice(last);
};
// What the customer reviews before sending: “their words” → the general term Lex will receive.
export const reviewItems = (t, strict = false) => _spans(t || "", strict).map(([a, b, , label]) => `“${t.slice(a, b)}” → ${_label(t, a, label)}`);
const redactBody = (v, key = "") => {
  if (Array.isArray(v)) return v.map(x => redactBody(x, key));
  if (v && typeof v === "object" && !(v instanceof FormData)) return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, redactBody(x, k)]));
  return typeof v === "string" && !SKIP.has(key) && v.length > 2 ? redactText(v) : v;
};

const screenBody = (v, key = "") => {
  if (Array.isArray(v)) { for (const x of v) { const k = screenBody(x, key); if (k) return k; } return null; }
  if (v && typeof v === "object") { for (const [k, x] of Object.entries(v)) { const r = screenBody(x, k); if (r) return r; } return null; }
  return typeof v === "string" && !SKIP.has(key) && v.length > 2 ? screenKind(v) : null;
};

let _guard = { at: 0, on: false };
export const deviceMediaOn = () => !!_guard.media;
export const deviceVoiceOn = () => !!_guard.voice;
// Voice is held (separate release switch): tell the customer before the microphone is opened, not after they speak.
export const voiceHeld = async (apiBase) => (await guardOn(apiBase)) && !_guard.voice;
export async function guardOn(apiBase) {
  if (Date.now() - _guard.at > 60000) {
    try { const j = await (await fetch(`${apiBase}/privacy/guard`)).json(); _guard = { at: Date.now(), on: !!j.enabled, media: !!j.device_media, voice: !!j.device_voice }; setExtraLanguages(j.extra_languages); }
    catch (e) { _guard = { ..._guard, at: Date.now() }; }
  }
  return _guard.on;
}

// Uploaded documents, photos and recordings: the customer reviews the generalised details instead of the file being refused.
// -> true when there is nothing to change or the customer agrees; false = cancelled, nothing is sent.
export async function reviewDocument(texts) {
  const items = [...new Set(texts.flatMap(x => reviewItems(x, true)))];
  if (!items.length) return true;
  const shown = items.length > 12 ? [...items.slice(0, 12), `and ${items.length - 12} more`] : items;
  return !!(window.__aaPrivacyReview && (await window.__aaPrivacyReview(shown)));
}
export const cancelledMsg = () => window.__aaCancelledMsg?.() || "Cancelled — nothing was sent.";

const holdError = (msg) => Object.assign(new Error(msg), { response: { status: 422, data: { detail: msg } }, restrictedHold: true });

// axios request interceptor: blocks restricted text / uploads on AI pathways before anything is sent.
export const installGuard = (api, apiBase) => api.interceptors.request.use(async (config) => {
  if ((config.method || "").toLowerCase() !== "post" || !(await guardOn(apiBase))) return config;
  const path = (config.url || "").replace(apiBase, "").split("?")[0];
  if (UPLOADS.test(path)) {  // Phase 2: scans, photos and recordings are read on the device; only screened text is sent
    if (!(_guard.media || _guard.voice) || !(config.data instanceof FormData)) throw holdError(UPLOAD_HOLD);
    const { deviceForm } = await import("./localMedia");
    try {
      config.data = await deviceForm(config.data, localStorage.getItem("aa_lang") || "en-GB", (m) => window.__aaToast?.(m, "info"));
    } catch (e) {
      if (e.privacyCancelled) throw Object.assign(new Error(e.message), { response: { status: 499, data: { detail: e.message } }, privacyCancelled: true });
      throw holdError(e.hold || e.empty || e.unsupported ? e.message : "This file couldn't be read on your device. Nothing was sent.");
    }
    config.headers["X-AA-Device-Text"] = "1";
    return config;
  }
  let body = config.data;
  if (typeof body === "string") { try { body = JSON.parse(body); } catch (e) { body = null; } }
  const kind = AI_JSON.test(path) && body && !(body instanceof FormData) ? screenBody(body) : null;
  if (kind === "language") throw holdError(holdMessageFor(kind));
  const red = kind ? redactBody(body) : body;
  if (kind && JSON.stringify(red) !== JSON.stringify(body)) {  // the customer reviews the change before anything is sent
    const terms = [];
    const walk = (v) => { if (typeof v === "string") terms.push(...reviewItems(v));
                          else if (v && typeof v === "object") Object.values(v).forEach(walk); };
    walk(body);
    if (window.__aaPrivacyReview && !(await window.__aaPrivacyReview([...new Set(terms)]))) {
      const msg = window.__aaCancelledMsg?.() || "Cancelled — nothing was sent.";
      throw Object.assign(new Error(msg), { response: { status: 499, data: { detail: msg } }, privacyCancelled: true });
    }
    config.data = red;
  }
  return config;
});
