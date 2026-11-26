"""Final Phase 1 re-run within the remaining £0.59: priority scenarios only, Phase 1 vs the stored production answers."""
import json
import os
import sys
import time

import run_benchmark as B
from scenarios import S

B.STATE = f"{B.OUT}/spend_final.json"
B.BUDGET_GBP = 0.59
IDS = ["D2_small_claims_scotland", "F2_divorce_ni", "M1_misleading_citation", "K1_contract_notice", "E2_multiturn_18_months",
       "H1_scotland_multiturn"]
st = B.spend()
json.dump(st, open(B.STATE, "w"))
if sys.argv[1] == "answers":
    B.set_flag(True)
    time.sleep(31)
    tok = B.login("qa.pro2.preview@aiadvocate.co.uk")
    path = f"{B.OUT}/answers_final.json"
    res = json.load(open(path)) if os.path.exists(path) else {}
    for sc in [x for x in S if x["id"] in IDS and x["id"] not in res]:
        B.guard(st, reserve=0.05 * len(sc["turns"]) + 0.11)
        sid, turns = None, []
        for t in sc["turns"]:
            r = B.ask(tok, t, sid)
            sid = r["session_id"]
            conv = B.db.conversations.find_one({"session_id": sid}, sort=[("created_at", -1)]) or {}
            turns.append({"total_s": r["total_s"], "tokens_before_done": r["tokens_before_done"],
                          "pipeline": (conv.get("safety_checks") or {}).get("pipeline")})
        res[sc["id"]] = {"final": r["final"], "turns": turns}
        json.dump(res, open(path, "w"), ensure_ascii=False, indent=1)
        print(sc["id"], [t["total_s"] for t in turns], B.auto_score(sc, r["final"]), flush=True)
else:
    on = json.load(open(f"{B.OUT}/answers_on.json"))
    on.update(json.load(open(f"{B.OUT}/answers_final.json")))
    keep = {k: on[k] for k in json.load(open(f"{B.OUT}/answers_final.json"))}
    json.dump(on, open(f"{B.OUT}/answers_on.json", "w"), ensure_ascii=False, indent=1)
    B.S[:] = [x for x in S if x["id"] in keep]
    B.judge()
print("SPEND £", round(B.total(B.spend()), 3))
