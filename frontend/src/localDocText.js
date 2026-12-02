// Phase 2 text-only path: read a PDF / Word / text file ON THE DEVICE. Only the extracted text can leave the device,
// and only after the device privacy screen passes. Scanned pages and embedded images are never sent.
import { screenKind } from "./restrictedData";

export const DOC_HOLD = "For your privacy, this document was not read: it appears to include identifiable health information, criminal allegations, arrests or convictions, or text in a language Lex cannot yet check. Nothing from it was sent or used. You can remove those details and try again, or describe your situation in general terms and Lex can explain your rights and options.";

const SECTION_CHARS = 3000, PAGE_CAP = 200, MIN_PAGE_CHARS = 30;

export const kindOf = (f) => {
  const n = (f.name || "").toLowerCase();
  if (f.type === "application/pdf" || n.endsWith(".pdf")) return "pdf";
  if (n.endsWith(".docx") || f.type === "application/vnd.openxmlformats-officedocument.wordprocessingml.document") return "docx";
  if (f.type === "text/plain" || n.endsWith(".txt")) return "txt";
  return null;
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

async function readPdf(buf) {
  const pdfjs = await import("pdfjs-dist/legacy/build/pdf");
  pdfjs.GlobalWorkerOptions.workerSrc = "/pdf.worker.min.js";
  const doc = await pdfjs.getDocument({ data: buf, isEvalSupported: false }).promise;
  const pages = [], unreadable = [];
  for (let i = 1; i <= Math.min(doc.numPages, PAGE_CAP); i++) {
    const c = await (await doc.getPage(i)).getTextContent();
    const t = c.items.map(x => x.str + (x.hasEOL ? "\n" : " ")).join("");
    if (t.trim().length >= MIN_PAGE_CHARS) pages.push({ n: i, text: t }); else unreadable.push(i);
  }
  return { ref: "page", total: doc.numPages, pages, unreadable };
}

async function sha256(buf) {
  const h = await crypto.subtle.digest("SHA-256", buf);
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, "0")).join("");
}

/** -> { ok, body } ready to POST, or { ok: false, hold|error } (nothing has been sent). */
export async function readLocally(file) {
  const kind = kindOf(file);
  if (!kind) return { ok: false, error: "Only digital PDF, Word (.docx) and text files can be read at the moment. Photos, scans and recordings stay paused." };
  const buf = await file.arrayBuffer();
  let ex;
  try {
    if (kind === "pdf") ex = await readPdf(buf.slice(0));
    else if (kind === "docx") {
      const mammoth = await import("mammoth/mammoth.browser");
      const secs = sections((await mammoth.extractRawText({ arrayBuffer: buf })).value || "");
      ex = { ref: "section", total: secs.length, pages: secs, unreadable: [] };
    } else {
      const secs = sections(new TextDecoder().decode(buf));
      ex = { ref: "section", total: secs.length, pages: secs, unreadable: [] };
    }
  } catch (e) {
    return { ok: false, error: e?.name === "PasswordException" ? "This PDF is password-protected." : "This file couldn't be read on your device." };
  }
  if (!ex.pages.length) return { ok: false, error: "No readable text was found — it may be a scan or photo. Scanned pages stay paused for privacy." };
  if (screenKind(ex.pages.map(p => p.text).join("\n"), true) || screenKind(file.name, true)) return { ok: false, hold: DOC_HOLD };
  return { ok: true, body: { filename: file.name, mime: file.type || kind, size_bytes: file.size, sha256: await sha256(buf), ...ex } };
}
