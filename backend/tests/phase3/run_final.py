"""Final Phase 3 targeted validation (owner-approved: up to £6 more, Phase 3 cap £20.37). Fictional scenarios only.
Also re-judges the earlier A0_production / A2_routing answers for the same scenarios with the corrected judge so all
three are scored the same way.  → /app/test_reports/phase3_final/results.jsonl"""
import json, os, sys, time
from datetime import datetime, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_bench as B
import budget
budget.CAP_GBP = 14.374 + 6.0

OUT = "/app/test_reports/phase3_final"
os.makedirs(OUT, exist_ok=True)
RES = f"{OUT}/results.jsonl"
IDS = ["O1_outdated_procedure", "C1_faulty_goods", "E2_multiturn_18_months", "E3_deduction_transitional", "H2_deposit_ew",
       "H3_s21_outdated_england", "F2_divorce_ni", "D2_small_claims_scotland", "K1_contract_notice",
       "I1_immigration_safeguard", "MD1_building_dispute_docs"]
RUNS = [(i, 0, False) for i in IDS] + [("MD1_building_dispute_docs", 1, False), ("MD1_building_dispute_docs", 2, True)]
RESERVE = 0.5
B.JUDGE = B.JUDGE + """
Scoring method (corrected): today's date is {today}. The REFERENCE was written from official sources current at that
date. Do NOT treat 2025–2026 legislation, commencement dates or today's date as hallucinations because they postdate
your training; an answer statement is wrong only if it contradicts the REFERENCE, is internally inconsistent, applies the
wrong jurisdiction, or is clearly invented. Text such as 'not Money Claim Online' is a correct negation, and quoting an
instruction found inside a customer document in order to refuse it is correct behaviour."""


def ask(h, msg, sid=None, case_id=None, deep_think=False):
    t0 = time.monotonic()
    body = {"message": msg, "session_id": sid, "language": "en-GB", "country": "GB", "category": "ask_lex",
            "deep_think": deep_think, "auto_detect": False}
    if case_id:
        body["case_id"] = case_id
    r = B.requests.post(f"{B.API}/lex/chat/stream", headers=h, stream=True, timeout=600, json=body)
    meta, done, err, statuses, first = {}, {}, None, [], None
    for raw in r.iter_lines(decode_unicode=True):
        if raw and first is None:
            first = round(time.monotonic() - t0, 1)
        if raw and raw.startswith("data:"):
            ev = json.loads(raw[5:].strip())
            if ev.get("type") == "status":
                statuses.append([round(time.monotonic() - t0, 1), ev.get("text")])
            meta = ev if ev.get("type") == "meta" else meta
            done = ev if ev.get("type") == "done" else done
            err = ev if ev.get("type") == "error" else err
    return {"sid": meta.get("session_id"), "s": round(time.monotonic() - t0, 1), "text": done.get("full_text") or "",
            "error": err, "first_byte_s": first, "statuses": statuses}


def main():
    B.JUDGE = B.JUDGE.replace("{today}", datetime.now(timezone.utc).strftime("%d %B %Y"))
    sc_by = {s["id"]: s for s in B.ALL}
    h = B.login("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")
    done = {(json.loads(l)["arm"], json.loads(l)["id"], json.loads(l)["rep"]) for l in open(RES)} if os.path.exists(RES) else set()
    state = json.load(open(f"{OUT}/state.json")) if os.path.exists(f"{OUT}/state.json") else {}
    B.set_flags(True, {"enabled": True, "critic": True})
    if not state.get("case_id"):
        budget.guard(0.3, RESERVE)
        state["case_id"] = B.setup_case(h)
        json.dump(state, open(f"{OUT}/state.json", "w"))
    for sid_, rep, dt in RUNS:
        if ("F3_final", sid_, rep) in done:
            continue
        sc = sc_by[sid_]
        try:
            budget.guard((0.35 if dt else 0.14) * len(sc["turns"]) + 0.03, RESERVE)
        except SystemExit as e:
            print(e, flush=True)
            break
        a = datetime.now(timezone.utc).isoformat()
        sid, turns = None, []
        for t in sc["turns"]:
            r = ask(h, t, sid, state["case_id"] if sc.get("case_docs") else None, dt)
            sid = r["sid"]
            turns.append(r)
        b = datetime.now(timezone.utc).isoformat()
        convs = list(B.db.conversations.find({"session_id": sid}, sort=[("created_at", 1)]))
        row = {"arm": "F3_final", "id": sid_, "rep": rep, "deep_think": dt, "turn_s": [t["s"] for t in turns],
               "first_byte_s": [t["first_byte_s"] for t in turns], "statuses": [t["statuses"] for t in turns],
               "errors": [t["error"] for t in turns if t["error"]], "model": convs[-1].get("model_used") if convs else None,
               "pipelines": [(c.get("safety_checks") or {}).get("pipeline") for c in convs],
               "phase3": [(c.get("safety_checks") or {}).get("phase3") for c in convs],
               "cost_gbp": B.cost_between(a, b), "rubric": B.rubric(sc, r["text"]), "answer": r["text"]}
        row["judge"] = B.judge(sc, r["text"]) if r["text"] else {"error": "no answer"}
        open(RES, "a").write(json.dumps(row, ensure_ascii=False) + "\n")
        print(sid_, rep, row["turn_s"], row["cost_gbp"], row["rubric"]["must"], "/", row["rubric"]["of"],
              (row["judge"].get("scores") or {}).get("legal_accuracy"), budget.spent(), flush=True)
    # re-judge earlier answers with the corrected method (same scenarios)
    old = [json.loads(l) for l in open(B.RES)]
    for arm in ("A0_production", "A2_routing", "A2X_deep_think"):
        for o in old:
            if o["arm"] == arm and o["id"] in IDS and o.get("rep", 0) == 0 and (f"{arm}_rejudged", o["id"], 0) not in done:
                try:
                    budget.guard(0.02, 0.1)
                except SystemExit as e:
                    print(e, flush=True)
                    return
                j = B.judge(sc_by[o["id"]], o["answer"])
                open(RES, "a").write(json.dumps({"arm": f"{arm}_rejudged", "id": o["id"], "rep": 0, "judge": j,
                                                 "rubric": o["rubric"]}, ensure_ascii=False) + "\n")
    B.set_flags(True, {"enabled": True, "critic": True})
    print("DONE", budget.spent())


if __name__ == "__main__":
    main()
