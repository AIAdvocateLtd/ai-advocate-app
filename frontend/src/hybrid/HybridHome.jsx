import React, { useRef, useState } from "react";
import { Menu, Paperclip, Mic, ArrowUp, X, HelpCircle, AlertTriangle, Globe } from "lucide-react";
import { hx, greetingKey } from "./strings";
import "./hybrid.css";

const FILE_ACCEPT = ".pdf,.docx,.doc,.txt,.md,.rtf,.csv,.xlsx,.odt,.pages,image/*";

export const HybridComposer = ({ lang, onSend, onMic }) => {
  const [text, setText] = useState("");
  const [files, setFiles] = useState([]);
  const fileRef = useRef(null);
  const canSend = text.trim() || files.length;
  const submit = () => { if (!canSend) return; onSend(text.trim(), files); setText(""); setFiles([]); };
  return (
    <div className="hx-composer" data-testid="hybrid-composer">
      {files.length > 0 && (
        <div className="hx-files" data-testid="hybrid-composer-files">
          {files.map((f, i) => (
            <span className="hx-file" key={i}><span>{f.name}</span>
              <button aria-label={hx(lang, "remove")} data-testid={`hybrid-file-remove-${i}`} onClick={() => setFiles(fs => fs.filter((_, j) => j !== i))}><X size={13} /></button>
            </span>
          ))}
        </div>
      )}
      <div className="hx-row">
        <textarea className="hx-input" rows={1} value={text} placeholder={hx(lang, "placeholder")} aria-label={hx(lang, "placeholder")}
          data-testid="hybrid-composer-input" onChange={e => setText(e.target.value)}
          onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(); } }} />
        <input ref={fileRef} type="file" multiple accept={FILE_ACCEPT} style={{ display: "none" }} data-testid="hybrid-file-input"
          onChange={e => { const fl = Array.from(e.target.files || []); setFiles(fs => [...fs, ...fl].slice(0, 10)); e.target.value = ""; }} />
        <button className="hx-cbtn" aria-label={hx(lang, "attach")} data-testid="hybrid-attach-btn" onClick={() => fileRef.current?.click()}><Paperclip size={20} /></button>
        <button className="hx-cbtn" aria-label={hx(lang, "mic")} data-testid="hybrid-mic-btn" onClick={onMic}><Mic size={20} /></button>
        <button className="hx-send" aria-label={hx(lang, "send")} data-testid="hybrid-send-btn" disabled={!canSend} onClick={submit}><ArrowUp size={20} /></button>
      </div>
    </div>
  );
};

export const HybridHeader = ({ lang, onMenu, onEmergency, onHelp, onLanguage, langFlag }) => (
  <header className="hx-header" data-testid="hybrid-header">
    <button className="hx-iconbtn hx-mob-only" aria-label={hx(lang, "menu")} onClick={onMenu} data-testid="hybrid-menu-btn"><Menu size={20} /></button>
    <span className="hx-desk-only" style={{ marginInlineStart: 6 }}><img src="/assets/logo-lockup.png" alt="AI Advocate" className="hx-logo" /></span>
    <span style={{ flex: 1 }} />
    <span className="hx-mob-only" style={{ position: "absolute", left: "50%", transform: "translateX(-50%)" }}><img src="/assets/logo-lockup.png" alt="AI Advocate" className="hx-logo" data-testid="hybrid-logo" /></span>
    <button className="hx-pill" onClick={onMenu} data-testid="hybrid-tools-pill"><Menu size={15} /> {hx(lang, "tools")}</button>
    <button className="hx-pill" onClick={onHelp} data-testid="hybrid-help-pill"><HelpCircle size={15} /> {hx(lang, "help")}</button>
    <button className="hx-iconbtn" aria-label={hx(lang, "language")} title={hx(lang, "language")} onClick={onLanguage} data-testid="hybrid-lang-btn">{langFlag || <Globe size={19} />}</button>
    <button className="hx-pill hx-sos-pill" onClick={onEmergency} data-testid="hybrid-emergency-pill"><AlertTriangle size={15} /> {hx(lang, "emergency")}</button>
    <button className="hx-iconbtn hx-sos hx-mob-only" aria-label={hx(lang, "emergency")} onClick={onEmergency} data-testid="hybrid-emergency-btn"><AlertTriangle size={19} /></button>
  </header>
);

export const HybridHome = ({ lang, user, onMenu, onEmergency, onHelp, onLanguage, langFlag, onSend, onMic, children }) => {
  const raw = (user.full_name || user.email.split("@")[0] || "").trim().split(/[\s._-]+/)[0];
  const first = raw.charAt(0).toUpperCase() + raw.slice(1);
  return (
    <div className="hx-home hx-root" data-testid="hybrid-home">
      <div className="hx-bg" />
      <img className="hx-swish" src="/assets/gold-swish.svg" alt="" aria-hidden="true" />
      <HybridHeader lang={lang} onMenu={onMenu} onEmergency={onEmergency} onHelp={onHelp} onLanguage={onLanguage} langFlag={langFlag} />
      {children}
      <main className="hx-center">
        <div className="hx-halo" data-testid="hybrid-lex-avatar"><img src="/assets/lex-real-320.webp" srcSet="/assets/lex-real-320.webp 320w, /assets/lex-real-640.webp 640w" sizes="170px" alt="Lex, AI legal assistant" /></div>
        <div className="hx-lexname">LEX</div>
        <div className="hx-lexsub">AI AVATAR</div>
        <h1 className="hx-greet hx-serif" data-testid="hybrid-greeting">{hx(lang, greetingKey(), { name: `\u2068${first}\u2069` })}</h1>
        <p className="hx-ask" data-testid="hybrid-assist-text">{hx(lang, "assist")}</p>
      </main>
      <div className="hx-dock">
        <HybridComposer lang={lang} onSend={onSend} onMic={onMic} />
        <button className="hx-helplink hx-mob-only" onClick={onHelp} data-testid="hybrid-help-link">{hx(lang, "help")} ?</button>
      </div>
    </div>
  );
};
