// Phase 2 text-only path: read a PDF / Word / text file, scan, photo or recording ON THE DEVICE. Only the extracted
// text can leave the device, and only after the device privacy screen passes. Images and audio are never sent.
import { screenKind, deviceMediaOn, deviceVoiceOn, redactText, reviewDocument } from "./restrictedData";
import { mediaKind, ocrImage, renderPage, transcribeLocal } from "./localMedia";

export const DOC_HOLD = "For your privacy, this document was read on your device but not sent: it appears to be in a language Lex cannot yet check for personal health or criminal-record details. Nothing from it was sent or used. You can describe your situation in your own words instead.";

const SECTION_CHARS = 3000, PAGE_CAP = 200, MIN_PAGE_CHARS = 30;

export const kindOf = (f) => {
  const n = (f.name || "").toLowerCase();
  if (f.type === "application/pdf" || n.endsWith(".pdf")) return "pdf";
  if (n.endsWith(".docx") || f.type === "application/vnd.openxmlformats-officedocument.wordprocessingml.document") return "docx";
  if (f.type === "text/plain" || n.endsWith(".txt")) return "txt";
  const m = mediaKind(f);
  return (m === "image" && deviceMediaOn()) || (m === "audio" && deviceVoiceOn()) ? m : null;
};

const sections = (text) => {
  const out = []; let cur = "";
  for (const p of text.split("\n")) {
    if (cur.length + p.length > SECTION_CHARS && cur) { out.push(cur); cur = ""; }
    cur += p + "\n";
  }
  if (cur.trim()) out.push(cur);
  return out.slice(0, PAGE_CAP).map((t, i) => ({ n: i + 1, text: t })).filter(p => p.text.trim());
};

async function readPdf(buf, lang) {
  const pdfjs = await import("pdfjs-dist/legacy/build/pdf");
  pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.js";
  const doc = await pdfjs.getDocument({ data: buf, isEvalSupported: false }).promise;
  const pages = [], unreadable = [];
  for (let i = 1; i <= Math.min(doc.numPages, PAGE_CAP); i++) {
    const page = await doc.getPage(i);
    let t = (await page.getTextContent()).items.map(x => x.str + (x.hasEOL ? "\n" : " ")).join("");
    if (t.trim().length < MIN_PAGE_CHARS && i <= 60 && deviceMediaOn()) {
      try { t = await ocrImage(await renderPage(page), lang); } catch (e) { /* stays unreadable */ }
    }
    if (t.trim().length >= MIN_PAGE_CHARS) pages.push({ n: i, text: t }); else unreadable.push(i);
  }
  return { ref: "page", total: doc.numPages, pages, unreadable };
}

async function sha256(buf) {
  const h = await crypto.subtle.digest("SHA-256", buf);
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, "0")).join("");
}

/** -> { ok, body } ready to POST, or { ok: false, hold|error } (nothing has been sent). */
export async function readLocally(file, lang = "en-GB", onStatus) {
  const kind = kindOf(file);
  if (!kind) return { ok: false, error: "This type of file can't be read on your device. Try a PDF, Word document, photo or audio recording." };
  const buf = await file.arrayBuffer();
  let ex;
  try {
    if (kind !== "txt" && onStatus) onStatus(kind === "audio" ? "Preparing to transcribe on your device…" : "Reading on your device…");
    if (kind === "pdf") ex = await readPdf(buf.slice(0), lang);
    else if (kind === "image" || kind === "audio") {
      const text = kind === "image" ? await ocrImage(file, lang) : await transcribeLocal(file, lang, onStatus);
      const secs = sections(text);
      ex = { ref: "section", total: secs.length, pages: secs, unreadable: [] };
    }
    else if (kind === "docx") {
      const mammoth = await import("mammoth/mammoth.browser");
      const secs = sections((await mammoth.extractRawText({ arrayBuffer: buf })).value || "");
      ex = { ref: "section", total: secs.length, pages: secs, unreadable: [] };
    } else {
      const secs = sections(new TextDecoder().decode(buf));
      ex = { ref: "section", total: secs.length, pages: secs, unreadable: [] };
    }
  } catch (e) {
    return { ok: false, error: e?.name === "PasswordException" ? "This PDF is password-protected." : e?.unsupported ? e.message
      : "This file couldn't be read on your device. Nothing was sent; please try again (a stable connection helps the first time)." };
  }
  if (!ex.pages.length) return { ok: false, error: kind === "audio" ? "No speech was recognised in this recording." : "No readable text was found in this file." };
  if ([ex.pages.map(p => p.text).join("\n"), file.name].some(x => screenKind(x, true) === "language")) return { ok: false, hold: DOC_HOLD };
  // Specific health or criminal-record details are shown to the customer as general terms before anything is sent;
  // the original file never leaves the device and its SHA-256 fingerprint is kept as evidence.
  const texts = [...ex.pages.map(p => p.text), file.name];
  if (!(await reviewDocument(texts))) return { ok: false, cancelled: true };
  const changed = texts.some(x => redactText(x, true) !== x);
  return { ok: true, body: { filename: redactText(file.name, true), mime: file.type || kind, size_bytes: file.size, sha256: await sha256(buf),
                             ...ex, pages: ex.pages.map(p => ({ ...p, text: redactText(p.text, true) })), privacy_generalised: changed } };
}
