// After a reminder is saved in AI Advocate: optional hand-off to the customer's own calendar.
// We never claim an event was created — the calendar app confirms that, not us.
import React, { useState } from "react";
import { CalendarPlus } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const isApple = () => /iPhone|iPad|iPod|Macintosh/.test(navigator.userAgent);
const stamp = (d) => d.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");

function links(r) {
  const s = new Date(r.due_at); const e = new Date(s.getTime() + 30 * 60000);
  const title = r.deadline_label ? "Legal deadline (AI Advocate)" : "Reminder (AI Advocate)";
  const details = "Open AI Advocate for the details.";
  return {
    google: `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent(title)}&dates=${stamp(s)}/${stamp(e)}&details=${encodeURIComponent(details)}`,
    outlook: `https://outlook.live.com/calendar/0/deeplink/compose?subject=${encodeURIComponent(title)}&startdt=${s.toISOString()}&enddt=${e.toISOString()}&body=${encodeURIComponent(details)}&path=%2Fcalendar%2Faction%2Fcompose`,
  };
}

const btn = { display: "block", width: "100%", textAlign: "start", padding: "8px 10px", marginBottom: 6, background: "transparent",
  border: "1px solid var(--line)", borderRadius: 10, color: "var(--text)", fontSize: 12, cursor: "pointer" };

export function CalendarHandoff({ reminder, api, onDownloadIcs, label, testid }) {
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const apple = async () => {
    try {
      const { data } = await api.post(`/reminders/${reminder.id}/calendar-link`);
      window.location.href = `${API.replace(/\/api$/, "")}${data.path}`;  // Safari opens its "Add to Calendar" sheet
      setNote("Your calendar should ask you to add the event. If nothing appears, use “Download calendar file”.");
    } catch (e) { setNote("Could not open the calendar. Use “Download calendar file” instead."); }
  };
  const l = links(reminder);
  return (
    <span style={{ display: open ? "block" : "inline-block", position: "relative", width: open ? "100%" : undefined }}>
      <button data-testid={testid} onClick={() => setOpen(o => !o)}
        style={{ marginInlineStart: 6, background: "transparent", color: "var(--gold)", border: "1px solid var(--gold)", borderRadius: 12, padding: "4px 12px", fontSize: 11, fontWeight: 600, cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 4 }}>
        <CalendarPlus size={12} /> {label}
      </button>
      {open && (
        <div data-testid={`${testid}-menu`} style={{ marginTop: 8, padding: 10, background: "var(--bg-card)", border: "1px solid var(--gold-deep)", borderRadius: 12, minWidth: 240, maxWidth: 320 }}>
          <div style={{ color: "var(--text-muted)", fontSize: 11, lineHeight: 1.4, marginBottom: 8 }}>
            Your reminder is saved in AI Advocate (Settings → Reminders). Adding it to your own calendar is optional — the event title stays private: “{reminder.deadline_label ? "Legal deadline" : "Reminder"} (AI Advocate)”.
          </div>
          {isApple() && <button style={btn} onClick={apple} data-testid={`${testid}-apple`}>Apple Calendar (this device)</button>}
          <a style={btn} href={l.google} target="_blank" rel="noopener noreferrer" data-testid={`${testid}-google`}>Google Calendar (opens a pre-filled event to save)</a>
          <a style={btn} href={l.outlook} target="_blank" rel="noopener noreferrer" data-testid={`${testid}-outlook`}>Outlook.com (opens a pre-filled event to save)</a>
          <button style={btn} onClick={onDownloadIcs} data-testid={`${testid}-ics`}>Download calendar file (.ics)</button>
          <div style={{ color: "var(--text-muted)", fontSize: 10.5, lineHeight: 1.4 }}>
            With a downloaded file: open it from Files or Downloads and choose “Add to Calendar”. The event is only created once your calendar app confirms it.
          </div>
          {note && <div data-testid={`${testid}-note`} style={{ color: "var(--gold)", fontSize: 11, marginTop: 6 }}>{note}</div>}
        </div>
      )}
    </span>
  );
}
