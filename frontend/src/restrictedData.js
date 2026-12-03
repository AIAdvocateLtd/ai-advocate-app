// Restricted-data guard — device-side copy of backend/restricted_data.py (same rules, same approved wording).
// When the preview flag is on, held text never leaves the device; the server checks again.
const HEALTH = /\b(?:diagnos\w*|cancer|tumou?r|chemo\w*|diabet\w*|epilep\w*|depress(?:ion|ed)|anxiety|ptsd|bipolar|schizophren\w*|autis\w*|adhd|dementia|stroke|hiv|multiple sclerosis|mental health|mental illness|nervous breakdown|sick note|fit note|off sick|sick leave|sickness absence|medication|prescri(?:bed|ption)|surgery|hospitali[sz]ed|in hospital|pregnan\w*|miscarr\w*|ivf|disabilit\w*|disabled|illness|medical condition|long[- ]term condition|chronic (?:illness|pain|condition)|long covid|terminal(?:ly)? ill|therap(?:y|ist)|counsell\w*|self[- ]harm|suicid\w*|addiction|alcoholi\w*|wheelchair|my gp\b|injur(?:y|ies|ed)|misdiagnos\w*)\b/i;
const CRIMINAL = /\b(?:arrest\w*|charged with|convict\w*|criminal record|dbs check|prison|jail\w*|probation|on bail|sentenced|police (?:caution|interview|custody)|(?:accepted|given|received) a caution|pleaded (?:not )?guilty|plead (?:not )?guilty|crown court|spent conviction|fixed penalty|speeding (?:ticket|fine)|points on (?:my )?licence|drink[- ]driv\w*|fraud(?:ulent)? (?:charge|allegation)|harassment charge|restraining order|youth caution)\b/i;
import TERMS from "./restrictedTerms.json";
const _esc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const _alt = (xs) => [...xs].sort((a, b) => b.length - a.length).map(_esc).join("|");
const F_HEALTH = new RegExp(`(?<![\\p{L}\\p{N}_])(?:${_alt(TERMS.health_latin)})|${_alt(TERMS.health_other)}`, "iu");
const F_CRIMINAL = new RegExp(`(?<![\\p{L}\\p{N}_])(?:${_alt(TERMS.criminal_latin)})|${_alt(TERMS.criminal_other)}`, "iu");
const STOP_BY_LANG = Object.values(TERMS.stop_by_lang).map(xs => new Set(xs));
const _ALLSTOP = new Set([...STOP_BY_LANG.flatMap(x => [...x]), ...TERMS.stop]);
const MARKERS = new Set(TERMS.foreign_markers.filter(w => !_ALLSTOP.has(w)));
const EN_MORPH = /(?:ing|tion|tions|sion|ment|ments|ness|ly|ed|ies|ful|less|able|ible|ity|ous|ive|ship|ance|ence|ight|ght)$|th|wh|ck/;
const PERSIAN = "یکپژ", URDU = "ٹڈڑںےہھۓ", ARABIC_ONLY = "يكةى", UNSCREENED = "ڵڕۆێټډړښږځڅڤڭ";
const LATIN_OK = new Set("abcdefghijklmnopqrstuvwxyzáéíóúñüàâæçèêëîïôœùûÿäößìòãõąćęłńśźż");
const script = (c) => {
  const cp = c.codePointAt(0);
  if (cp < 0x250) return "latin";
  if ((cp >= 0x600 && cp <= 0x6ff) || (cp >= 0x750 && cp <= 0x77f) || (cp >= 0xfb50 && cp <= 0xfeff)) return "arabic";
  if (cp >= 0x900 && cp <= 0x97f) return "devanagari";
  if ((cp >= 0x4e00 && cp <= 0x9fff) || (cp >= 0x3400 && cp <= 0x4dbf)) return "cjk";
  return "other";
};
// Same rule as backend restricted_data.coverage(): languages the keyword screen can't check fail safe.
export const coverage = (text) => {
  const t = (text || "").normalize("NFC").toLowerCase();
  const letters = [...t].filter(c => /\p{L}/u.test(c));
  if (letters.filter(c => script(c) === "other").length >= 3 || letters.filter(c => UNSCREENED.includes(c)).length >= 2) return "uncovered";
  if (letters.filter(c => script(c) === "latin" && !LATIN_OK.has(c)).length >= 2) return "uncovered";
  const ar = letters.filter(c => script(c) === "arabic");
  if (ar.length >= 6 && ar.some(c => PERSIAN.includes(c)) && !ar.some(c => URDU.includes(c) || ARABIC_ONLY.includes(c))) return "uncovered";
  const words = ((text || "").normalize("NFC").match(/[A-Za-z\u00c0-\u024f']+/g) || [])
    .filter(w => w !== w.toUpperCase()).map(w => w.replace(/^'+|'+$/g, "").toLowerCase());  // acronyms don't count
  if (new Set(words.filter(w => MARKERS.has(w))).size >= 2) return "uncovered";
  const langs = Object.keys(TERMS.stop_by_lang);
  const known = (w, i) => STOP_BY_LANG[i].has(w) || (langs[i] === "en" && /^[a-z']+$/.test(w) && EN_MORPH.test(w));
  if (words.length >= 6 && Math.max(...STOP_BY_LANG.map((_, i) => words.filter(w => known(w, i)).length)) / words.length < 0.2) return "uncovered";
  return "covered";
};
export const LANG_HOLD = "For your privacy, Lex can't yet check messages in this language for sensitive personal details, so this message has not been sent and nothing was used.\n\nWhile this privacy safeguard is in place, please write to Lex in English or one of the app's languages, without personal health or criminal details. If you're in danger, contact your local emergency services now. Help & Support lists verified helplines.";
export const HOLD_MESSAGE = "For your privacy, Lex cannot currently process certain sensitive personal information, including identifiable health information, criminal allegations, arrests or convictions, and other specially protected personal details.\n\nPlease rephrase your question without including those personal details. Lex can still help explain general legal rights, procedures and available options.";
export const UPLOAD_HOLD = "For your privacy, Lex cannot currently read uploaded documents, recordings or images while its privacy safeguards are being finalised. You can still describe your situation in general terms, without personal health or criminal details, and Lex can explain your rights, procedures and options.";
const AI_JSON = /^\/(?:lex\/(?:chat|taster|practice|outcome-ladder|do-nothing-sim|devil-advocate|live-assist|translate|classify)$|letters\/|legal-letter|contract\/draft|wills\/[^/]+\/generate|outcome\/predict|cases\/[^/]+\/(?:review|auto-name|timeline\/summarise|documents\/text)|cost\/estimate|legal-aid\/|forms\/et1\/|reminders\/|engagements\/[^/]+\/lex-assist|witness\/[^/]+\/auto-draft|conveyancing\/|voice\/tts)/;
const UPLOADS = /^\/(?:voice\/transcribe|contracts?\/analyze|contract\/negotiate|record\/analyze|evidence\/analyze|video\/analyze|document\/analyze|lex\/upload|hearing\/transcribe|cases\/[^/]+\/upload-file|forms\/ocr\/detect|evidence\/[^/]+\/upload)$/;
const SKIP = new Set(["language", "lang", "country", "category", "session_id", "case_id", "doc_ids", "tier", "template_id", "voice", "sha256", "mime", "ref"]);

// Same rules as backend restricted_data.spans(): only a person's own health/criminal details count; generic legal wording,
// named legislation and clearly hypothetical/fictional scenarios are left as written. strict (documents): every term counts.
const PERSONAL = /\b(?:i|i'm|i’m|im|i've|i’ve|i'd|i’d|i'll|me|my|mine|myself|we|we're|our|ours|us|he|he's|she|she's|him|his|her|hers|they|them|their|son|daughter|husband|wife|partner|child|children|kids?|baby|mum|mom|mother|dad|father|brother|sister)\b/i;
const HYPO = /\b(?:hypothetical(?:ly)?|fictional|fictitious|imaginary|made[- ]up|invented|test scenario|example scenario|in theory|theoretically)\b|hipot[eé]tic|hypoth[eé]ti|ipotetic|hipotetycz|fictic|fictíci|fictif|fiktiv|fittizi|fikcyjn|افتراض|فرضی|काल्पनिक|मान लीजिए|假设|假如|虚构/i;
const LEGAL_REF = /^\w*(?:(?:\s+[A-Z][\w’'-]*){0,3}\s+(?:Act|Acts|Regulations?|Order|Code|Bill)\b|(?:\s+[a-z]+){0,2}\s+(?:law|laws|legislation)\b)/;
const PHRASES = /personal injury|(?:doctor[’']?s?|gp|dental|dentist[’']?s?|vet[’']?s?)\s+surgery/gi;  // names of claims/places
const SENT = /[^.!?\n。！？؟]+[.!?\n。！？؟]*/g;
const _g = (re) => new RegExp(re.source, re.flags.includes("g") ? re.flags : re.flags + "g");
const RULES = [[HEALTH, "health", true], [F_HEALTH, "health", false], [CRIMINAL, "criminal", true], [F_CRIMINAL, "criminal", false]];
export const spans = (text, strict = false) => {
  const t = text || "";
  if (!strict && HYPO.test(t)) return [];
  const out = [];
  for (const s of t.matchAll(SENT)) {
    const sent = s[0], base = s.index, personal = strict || PERSONAL.test(sent);
    const legal = strict ? [] : [...sent.matchAll(PHRASES)].map(x => [x.index, x.index + x[0].length]);
    for (const [rx, kind, english] of RULES) {
      for (const m of sent.matchAll(_g(rx))) {
        const end = m.index + m[0].length + (/^[\p{L}\p{N}_]*/u.exec(sent.slice(m.index + m[0].length))[0].length);  // whole word replaced
        if (!strict && ((english && !personal) || LEGAL_REF.test(sent.slice(end)) || legal.some(([a, b]) => a <= m.index && m.index < b))) continue;
        out.push([base + m.index, base + end, kind]);
      }
    }
  }
  return out.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
};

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

// Same as backend restricted_data.generalise(): a person's specific details become general terms; the rest is kept as written.
export const redactText = (t) => {
  let out = "", last = 0;
  for (const [a, b, kind] of spans(t || "")) {
    if (a < last) continue;
    out += t.slice(last, a) + (kind === "health" ? "[health matter]" : "[criminal-law matter]");
    last = b;
  }
  return out + (t || "").slice(last);
};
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
export async function guardOn(apiBase) {
  if (Date.now() - _guard.at > 60000) {
    try { const j = await (await fetch(`${apiBase}/privacy/guard`)).json(); _guard = { at: Date.now(), on: !!j.enabled, media: !!j.device_media }; }
    catch (e) { _guard = { ..._guard, at: Date.now() }; }
  }
  return _guard.on;
}

const holdError = (msg) => Object.assign(new Error(msg), { response: { status: 422, data: { detail: msg } }, restrictedHold: true });

// axios request interceptor: blocks restricted text / uploads on AI pathways before anything is sent.
export const installGuard = (api, apiBase) => api.interceptors.request.use(async (config) => {
  if ((config.method || "").toLowerCase() !== "post" || !(await guardOn(apiBase))) return config;
  const path = (config.url || "").replace(apiBase, "").split("?")[0];
  if (UPLOADS.test(path)) {  // Phase 2: scans, photos and recordings are read on the device; only screened text is sent
    if (!_guard.media || !(config.data instanceof FormData)) throw holdError(UPLOAD_HOLD);
    const { deviceForm } = await import("./localMedia");
    let shown = false;
    try {
      config.data = await deviceForm(config.data, localStorage.getItem("aa_lang") || "en-GB",
                                     (m) => { if (!shown) { shown = true; window.__aaToast?.(m, "info"); } });
    } catch (e) {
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
    const walk = (v) => { if (typeof v === "string") spans(v).forEach(([a, b]) => terms.push(v.slice(a, b)));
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
