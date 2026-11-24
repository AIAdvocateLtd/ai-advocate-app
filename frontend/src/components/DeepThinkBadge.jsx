import { Brain } from "lucide-react";

export const DeepThinkBadge = ({ auto, usage, testid }) => (
  <div data-testid={testid}
       title="Lex spent extra time weighing the facts, exceptions and the other side's arguments for this answer. It aims for a more thorough analysis but cannot guarantee a better outcome."
       style={{ alignSelf: "flex-start", display: "inline-flex", alignItems: "center", gap: 6, marginTop: 6, padding: "3px 10px",
                border: "1px solid var(--gold-deep)", borderRadius: 999, color: "var(--gold-soft)", fontSize: 10.5, letterSpacing: "0.02em" }}>
    <Brain size={11} />
    <span>Deep Think {auto ? "switched on automatically for this complex question" : "used for this answer"}</span>
    {usage && usage.limit != null && <span style={{ color: "var(--text-muted)" }}>· {usage.used}/{usage.limit} this month</span>}
  </div>
);
