// Phase 2 on-device processing: scans, photos and recordings are read ON THE CUSTOMER'S DEVICE. Only the extracted
// text (after the device privacy screen) is sent to Lex; the original image or audio never leaves the device.
// Automated screening reduces risk but cannot guarantee every restricted detail is found.
import { screenKind, redactText, reviewDocument, cancelledMsg, deviceMediaOn, deviceVoiceOn, UPLOAD_HOLD } from "./restrictedData";

export const DEVICE_MAGIC = "[Text extracted on the customer's device]";
export const MEDIA_HOLD = "For your privacy, this file was read on your device but not sent: it appears to be in a language Lex cannot yet check for personal health or criminal-record details. Nothing from it was sent or used. You can describe your situation in your own words instead.";

const OCR_LANG = { en: "eng", es: "spa", fr: "fra", ar: "ara", pl: "pol", de: "deu", hi: "hin", ur: "urd", it: "ita", pt: "por", zh: "chi_sim" };
const ASR_LANG = { en: "english", es: "spanish", fr: "french", ar: "arabic", pl: "polish", de: "german", hi: "hindi", ur: "urdu", it: "italian", pt: "portuguese", zh: "chinese" };
const TRANSFORMERS_URL = "https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2";
const base = (lang) => (lang || "en").split("-")[0].toLowerCase();

export const mediaKind = (f) => {
  const t = (f.type || "").toLowerCase(), n = (f.name || "").toLowerCase();
  if (t.startsWith("audio/") || t.startsWith("video/") || /\.(webm|m4a|mp3|wav|ogg|aac|mp4|mov|mpeg|mpga)$/.test(n)) return "audio";
  if (t.startsWith("image/") || /\.(jpe?g|png|heic|heif|webp|gif|bmp|tiff?)$/.test(n)) return "image";
  if (t === "application/pdf" || n.endsWith(".pdf")) return "pdf";
  if (n.endsWith(".docx")) return "docx";
  if (t.startsWith("text/") || n.endsWith(".txt")) return "txt";
  return null;
};

let _ocr = {};
async function ocrWorker(lang) {
  const key = OCR_LANG[base(lang)] && base(lang) !== "en" ? `eng+${OCR_LANG[base(lang)]}` : "eng";
  if (!_ocr[key]) _ocr[key] = import("tesseract.js").then(T => T.createWorker(key.split("+")));
  return _ocr[key];
}

/** Text from a photo, scan or canvas, recognised on the device. */
export async function ocrImage(src, lang) {
  const w = await ocrWorker(lang);
  const { data } = await w.recognize(src);
  return (data.text || "").trim();
}

let _asr = null;
async function asrPipeline(onStatus) {
  if (!_asr) {
    onStatus && onStatus("Preparing speech recognition on your device (one-off download)…");
    let shown = 0;
    const progress_callback = (e) => {  // model download progress (cached by the browser after the first time)
      if (e.status !== "progress" || !e.total || !onStatus) return;
      const pct = Math.floor((e.loaded / e.total) * 100);
      if (pct >= shown + 25) { shown = pct - (pct % 25); onStatus(`Downloading speech recognition to your device… ${shown}%`); }
    };
    _asr = import(/* webpackIgnore: true */ TRANSFORMERS_URL).then(T =>
      T.pipeline("automatic-speech-recognition", "onnx-community/whisper-base", { dtype: "q8", progress_callback }));
    _asr.catch(() => { _asr = null; });
  }
  return _asr;
}

async function decode16k(blob) {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  const ctx = new Ctx({ sampleRate: 16000 });
  try {
    const buf = await ctx.decodeAudioData(await blob.arrayBuffer());
    if (buf.numberOfChannels === 1) return buf.getChannelData(0);
    const a = buf.getChannelData(0), b = buf.getChannelData(1), out = new Float32Array(a.length);
    for (let i = 0; i < a.length; i++) out[i] = (a[i] + b[i]) / 2;
    return out;
  } finally { ctx.close && ctx.close(); }
}

/** Speech to text on the device (Whisper running in the browser). The audio is never uploaded. */
export const DEVICE_UNSUPPORTED = "This device or browser can't transcribe recordings on the device. Nothing was sent. Please type your question, or try a recent version of Safari, Chrome or Edge.";

const NO_SPEECH = /^[\s.,!?'"-]*(?:you|thank you|thanks for watching|thank you for watching|bye|\[[^\]]*\]|\([^)]*\)|♪+)?[\s.,!?'"-]*$/i;
// Speech varies in loudness; silence and steady tones don't. Looks for enough loud frames and enough variation between them.
export function hasSpeechEnergy(audio, frame = 1600) {
  const rms = [];
  for (let i = 0; i + frame <= audio.length; i += frame) {
    let s = 0;
    for (let j = i; j < i + frame; j++) s += audio[j] * audio[j];
    rms.push(Math.sqrt(s / frame));
  }
  if (!rms.length) return false;
  const loud = rms.filter(x => x > 0.01);
  if (loud.length < 3) return false;
  const mean = loud.reduce((a, b) => a + b, 0) / loud.length;
  const sd = Math.sqrt(loud.reduce((a, b) => a + (b - mean) ** 2, 0) / loud.length);
  return sd / mean > 0.15;
}

export async function transcribeLocal(blob, lang, onStatus) {
  if (typeof WebAssembly === "undefined" || !(window.AudioContext || window.webkitAudioContext))
    throw Object.assign(new Error(DEVICE_UNSUPPORTED), { unsupported: true });
  const asr = await asrPipeline(onStatus);
  onStatus && onStatus("Transcribing on your device…");
  const audio = await decode16k(blob);
  if (!hasSpeechEnergy(audio)) return "";  // silence or a steady tone: nothing to transcribe, nothing sent
  const opts = { chunk_length_s: 30, stride_length_s: 5, task: "transcribe" };
  if (ASR_LANG[base(lang)] && lang !== "auto") opts.language = ASR_LANG[base(lang)];
  const out = await asr(audio, opts);
  const text = (out.text || "").trim();
  return NO_SPEECH.test(text) ? "" : text;  // Whisper's typical output for silence is not speech
}

async function pdfText(buf, lang) {
  const pdfjs = await import("pdfjs-dist/legacy/build/pdf");
  pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.js";
  const doc = await pdfjs.getDocument({ data: buf, isEvalSupported: false }).promise;
  const pages = [];
  for (let i = 1; i <= Math.min(doc.numPages, 60); i++) {
    const page = await doc.getPage(i);
    let t = (await page.getTextContent()).items.map(x => x.str + (x.hasEOL ? "\n" : " ")).join("");
    if (t.trim().length < 30) t = await ocrImage(await renderPage(page), lang);  // scanned page: OCR on the device
    pages.push({ n: i, text: t });
  }
  return pages;
}

export async function renderPage(page) {
  const vp = page.getViewport({ scale: 2 });
  const c = document.createElement("canvas");
  c.width = vp.width; c.height = vp.height;
  await page.render({ canvasContext: c.getContext("2d"), viewport: vp }).promise;
  return c;
}

export async function sha256Hex(blob) {
  const h = await crypto.subtle.digest("SHA-256", await blob.arrayBuffer());
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, "0")).join("");
}

/** -> { text, kind, pages? } extracted locally from any supported file. */
export async function extractLocally(file, lang, onStatus) {
  const kind = mediaKind(file);
  if (kind === "audio") return { kind, text: await transcribeLocal(file, lang, onStatus) };
  onStatus && onStatus("Reading on your device…");
  if (kind === "image") return { kind, text: await ocrImage(file, lang) };
  if (kind === "pdf") { const pages = await pdfText(await file.arrayBuffer(), lang); return { kind, pages, text: pages.map(p => `[Page ${p.n}]\n${p.text}`).join("\n\n") }; }
  if (kind === "docx") { const m = await import("mammoth/mammoth.browser"); return { kind, text: (await m.extractRawText({ arrayBuffer: await file.arrayBuffer() })).value || "" }; }
  if (kind === "txt") return { kind, text: await file.text() };
  throw Object.assign(new Error("This type of file can't be read on your device."), { unsupported: true });
}

/** Rebuilds an upload so every file becomes privacy-screened device text. Specific details are reviewed by the customer and
 * sent as general terms; throws {hold} for unscreened languages and {privacyCancelled} if the customer cancels. */
export async function deviceForm(fd, lang, onStatus) {
  const out = new FormData();
  for (const [k, v] of fd.entries()) {
    if (!(v instanceof Blob)) { out.append(k, v); continue; }
    const name = v.name || (v.type.startsWith("audio/") ? "recording.webm" : "file");
    const audio = mediaKind(v) === "audio" || (v.type || "").startsWith("audio/");
    if (!(audio ? deviceVoiceOn() : deviceMediaOn()))
      throw Object.assign(new Error(UPLOAD_HOLD), { hold: true });  // each source has its own release switch
    const ex = await extractLocally(v, lang, onStatus);
    if (!ex.text.trim()) throw Object.assign(new Error(ex.kind === "audio" ? "No speech was recognised in this recording." : "No readable text was found in this file."), { empty: true });
    if ([ex.text, name].some(x => screenKind(x, true) === "language")) throw Object.assign(new Error(MEDIA_HOLD), { hold: true });
    if (!(await reviewDocument([ex.text, name]))) throw Object.assign(new Error(cancelledMsg()), { privacyCancelled: true });
    const safeName = redactText(name, true);
    const head = `${DEVICE_MAGIC} ${ex.kind} "${safeName}" · SHA-256 of the original: ${await sha256Hex(v)}\n`;
    out.append(k, new File([head + redactText(ex.text, true)], safeName.replace(/\.[^.]+$/, "") + ".txt", { type: "text/plain" }));
  }
  return out;
}
