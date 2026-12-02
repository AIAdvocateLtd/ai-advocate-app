// Restricted-data guard — device-side copy of backend/restricted_data.py (same rules, same approved wording).
// When the preview flag is on, held text never leaves the device; the server checks again.
const HEALTH = /\b(?:diagnos\w*|cancer|tumou?r|chemo\w*|diabet\w*|epilep\w*|depress(?:ion|ed)|anxiety|ptsd|bipolar|schizophren\w*|autis\w*|adhd|dementia|stroke|hiv|multiple sclerosis|mental health|mental illness|nervous breakdown|sick note|fit note|off sick|sick leave|sickness absence|medication|prescri(?:bed|ption)|surgery|hospitali[sz]ed|in hospital|pregnan\w*|miscarr\w*|maternity|ivf|disabilit\w*|disabled|illness|medical condition|long[- ]term condition|chronic (?:illness|pain|condition)|long covid|terminal(?:ly)? ill|therap(?:y|ist)|counsell\w*|self[- ]harm|suicid\w*|addiction|alcoholi\w*|wheelchair|my gp\b|injur(?:y|ies|ed)|medical negligence|misdiagnos\w*)\b/i;
const CRIMINAL = /\b(?:arrest\w*|charged with|convict\w*|criminal record|dbs check|prison|jail\w*|probation|on bail|sentenced|police (?:caution|interview|station|custody|investigation)|(?:accepted|given|received) a caution|pleaded (?:not )?guilty|plead (?:not )?guilty|crown court|spent conviction|fixed penalty|speeding (?:ticket|fine)|points on (?:my )?licence|drink[- ]driv\w*|assault\w*|theft|stole|shoplift\w*|burglary|fraud(?:ulent)? (?:charge|allegation)|harassment charge|restraining order|youth caution)\b/i;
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

/** 'health' | 'criminal' | 'language' | null — mirrors backend restricted_data.screen(). */
export const screenKind = (raw) => {
  if (typeof raw !== "string") return null;
  const t = raw.normalize("NFC");
  if (coverage(t) === "uncovered") return "language";
  if (HEALTH.test(t) || F_HEALTH.test(t)) return "health";
  return CRIMINAL.test(t) || F_CRIMINAL.test(t) ? "criminal" : null;
};
export const holdMessageFor = (kind) => (kind === "language" ? LANG_HOLD : HOLD_MESSAGE);
export const screenText = (t) => !!screenKind(t);

// Same as backend restricted_data.generalise(): specifics become general terms so the rest can still be answered.
const _g = (re) => new RegExp(re.source, re.flags.includes("g") ? re.flags : re.flags + "g");
export const redactText = (t) => (t || "").replace(_g(HEALTH), "[health matter]").replace(_g(F_HEALTH), "[health matter]")
  .replace(_g(CRIMINAL), "[criminal-law matter]").replace(_g(F_CRIMINAL), "[criminal-law matter]");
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
export async function guardOn(apiBase) {
  if (Date.now() - _guard.at > 60000) {
    try { const r = await fetch(`${apiBase}/privacy/guard`); _guard = { at: Date.now(), on: !!(await r.json()).enabled }; }
    catch (e) { _guard = { at: Date.now(), on: _guard.on }; }
  }
  return _guard.on;
}

const holdError = (msg) => Object.assign(new Error(msg), { response: { status: 422, data: { detail: msg } }, restrictedHold: true });

// axios request interceptor: blocks restricted text / uploads on AI pathways before anything is sent.
export const installGuard = (api, apiBase) => api.interceptors.request.use(async (config) => {
  if ((config.method || "").toLowerCase() !== "post" || !(await guardOn(apiBase))) return config;
  const path = (config.url || "").replace(apiBase, "").split("?")[0];
  if (UPLOADS.test(path)) throw holdError(UPLOAD_HOLD);
  let body = config.data;
  if (typeof body === "string") { try { body = JSON.parse(body); } catch (e) { body = null; } }
  const kind = AI_JSON.test(path) && body && !(body instanceof FormData) ? screenBody(body) : null;
  if (kind === "language") throw holdError(holdMessageFor(kind));
  if (kind) {  // generalised on the device, then sent; nothing is blocked
    config.data = redactBody(body);
    window.__aaToast?.("For your privacy, specific health or criminal-record details were replaced with general terms before Lex read them.", "info");
  }
  return config;
});
