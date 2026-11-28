"""Second targeted pass (same £20.37 cap): rewrite-cause capture, C reasoning-budget check, Deep Think (X) run."""
import json, os, sys
from datetime import datetime, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_final as F
B, budget = F.B, F.budget

C6 = {"provider": "anthropic", "model": "claude-sonnet-5-5", "out": 7000, "think": 6000}
PLAN = [  # (arm, flag, scenario, rep, deep_think, deep-think counter for the preview test account)
    ("F3_c6k", {"enabled": True, "critic": True, "levels": {"C": C6}}, "MD1_building_dispute_docs", 0, False, 30),
    ("F3_c6k", {"enabled": True, "critic": True, "levels": {"C": C6}}, "F2_divorce_ni", 0, False, 30),
    ("F3_c6k", {"enabled": True, "critic": True, "levels": {"C": C6}}, "D2_small_claims_scotland", 0, False, 30),
    ("F3_final", {"enabled": True, "critic": True}, "O1_outdated_procedure", 1, False, 30),
    ("F3_final", {"enabled": True, "critic": True}, "C1_faulty_goods", 1, False, 30),
    ("F3_final", {"enabled": True, "critic": True}, "H2_deposit_ew", 1, False, 30),
    ("F3_final", {"enabled": True, "critic": True}, "MD1_building_dispute_docs", 2, True, 26),
]


def main():
    F.B.JUDGE = F.B.JUDGE.replace("{today}", datetime.now(timezone.utc).strftime("%d %B %Y"))
    sc_by = {s["id"]: s for s in B.ALL}
    h = B.login("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")
    uid = B.db.users.find_one({"email": "qa.pro.preview@aiadvocate.co.uk"}, {"id": 1})["id"]
    state = json.load(open(f"{F.OUT}/state.json"))
    done = {(json.loads(l)["arm"], json.loads(l)["id"], json.loads(l)["rep"]) for l in open(F.RES)}
    flag_now = None
    for arm, flag, sid_, rep, dt, dt_count in PLAN:
        if (arm, sid_, rep) in done:
            continue
        sc = sc_by[sid_]
        try:
            budget.guard((0.35 if dt else 0.14) * len(sc["turns"]) + 0.03, F.RESERVE)
        except SystemExit as e:
            print(e, flush=True)
            break
        if flag != flag_now:
            B.set_flags(True, flag)
            flag_now = flag
        B.db.usage.update_one({"user_id": uid, "feature": "deep_think", "bucket": "2026-11"}, {"$set": {"count": dt_count}})
        a = datetime.now(timezone.utc).isoformat()
        sid, turns = None, []
        for t in sc["turns"]:
            r = F.ask(h, t, sid, state["case_id"] if sc.get("case_docs") else None, dt)
            sid = r["sid"]
            turns.append(r)
        b = datetime.now(timezone.utc).isoformat()
        convs = list(B.db.conversations.find({"session_id": sid}, sort=[("created_at", 1)])) if sid else []
        row = {"arm": arm, "id": sid_, "rep": rep, "deep_think": dt, "turn_s": [t["s"] for t in turns],
               "first_byte_s": [t["first_byte_s"] for t in turns], "statuses": [t["statuses"] for t in turns],
               "errors": [t["error"] for t in turns if t["error"]], "model": convs[-1].get("model_used") if convs else None,
               "pipelines": [(c.get("safety_checks") or {}).get("pipeline") for c in convs],
               "phase3": [(c.get("safety_checks") or {}).get("phase3") for c in convs],
               "cost_gbp": B.cost_between(a, b), "rubric": B.rubric(sc, r["text"]), "answer": r["text"]}
        row["judge"] = B.judge(sc, r["text"]) if r["text"] else {"error": "no answer"}
        open(F.RES, "a").write(json.dumps(row, ensure_ascii=False) + "\n")
        print(arm, sid_, rep, row["turn_s"], row["cost_gbp"], row["rubric"]["must"], "/", row["rubric"]["of"],
              (row["judge"].get("scores") or {}).get("legal_accuracy"), budget.spent(), flush=True)
    B.set_flags(True, {"enabled": True, "critic": True})
    print("DONE", budget.spent())


if __name__ == "__main__":
    main()
