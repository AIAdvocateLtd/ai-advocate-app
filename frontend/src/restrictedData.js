// Restricted-data guard — device-side copy of backend/restricted_data.py (same rules, same approved wording).
// When the preview flag is on, held text never leaves the device; the server checks again.
const HEALTH = /\b(?:diagnos\w*|cancer|tumou?r|chemo\w*|diabet\w*|epilep\w*|depress(?:ion|ed)|anxiety|ptsd|bipolar|schizophren\w*|autis\w*|adhd|dementia|stroke|hiv|multiple sclerosis|mental health|mental illness|breakdown|sick note|fit note|off sick|sick leave|sickness absence|medication|prescri(?:bed|ption)|surgery|hospitali[sz]ed|in hospital|pregnan\w*|miscarr\w*|maternity|ivf|disabilit\w*|disabled|illness|medical condition|health condition|long[- ]term condition|chronic|long covid|terminal(?:ly)? ill|therap(?:y|ist)|counsell\w*|self[- ]harm|suicid\w*|addiction|alcoholi\w*|wheelchair|my gp\b|injur(?:y|ies|ed)|medical negligence|misdiagnos\w*)\b/i;
const CRIMINAL = /\b(?:arrest\w*|charged with|convict\w*|criminal record|dbs check|prison|jail\w*|offence|offender|probation|on bail|sentenced|police (?:caution|interview|station|custody|investigation)|(?:accepted|given|received) a caution|pleaded (?:not )?guilty|plead (?:not )?guilty|crown court|spent conviction|fixed penalty|speeding (?:ticket|fine)|points on (?:my )?licence|drink[- ]driv\w*|assault\w*|theft|stole|shoplift\w*|burglary|fraud(?:ulent)? (?:charge|allegation)|harassment charge|restraining order|youth caution)\b/i;
export const HOLD_MESSAGE = "For your privacy, Lex cannot currently process certain sensitive personal information, including identifiable health information, criminal allegations, arrests or convictions, and other specially protected personal details.\n\nPlease rephrase your question without including those personal details. Lex can still help explain general legal rights, procedures and available options.";
export const UPLOAD_HOLD = "For your privacy, Lex cannot currently read uploaded documents, recordings or images while its privacy safeguards are being finalised. You can still describe your situation in general terms, without personal health or criminal details, and Lex can explain your rights, procedures and options.";
const AI_JSON = /^\/(?:lex\/(?:chat|taster|practice|outcome-ladder|do-nothing-sim|devil-advocate|live-assist|translate|classify)$|letters\/|legal-letter|contract\/draft|wills\/[^/]+\/generate|outcome\/predict|cases\/[^/]+\/(?:review|auto-name|timeline\/summarise)|cost\/estimate|legal-aid\/|forms\/et1\/|reminders\/|engagements\/[^/]+\/lex-assist|witness\/[^/]+\/auto-draft|conveyancing\/|voice\/tts)/;
const UPLOADS = /^\/(?:voice\/transcribe|contracts?\/analyze|contract\/negotiate|record\/analyze|evidence\/analyze|video\/analyze|document\/analyze|lex\/upload|hearing\/transcribe|cases\/[^/]+\/upload-file|forms\/ocr\/detect|evidence\/[^/]+\/upload)$/;
const SKIP = new Set(["language", "lang", "country", "category", "session_id", "case_id", "doc_ids", "tier", "template_id", "voice"]);

export const screenText = (t) => (typeof t === "string" && (HEALTH.test(t) || CRIMINAL.test(t)));

const screenBody = (v, key = "") => {
  if (Array.isArray(v)) return v.some(x => screenBody(x, key));
  if (v && typeof v === "object") return Object.entries(v).some(([k, x]) => screenBody(x, k));
  return typeof v === "string" && !SKIP.has(key) && v.length > 2 && screenText(v);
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
  if (AI_JSON.test(path) && body && !(body instanceof FormData) && screenBody(body)) throw holdError(HOLD_MESSAGE);
  return config;
});
