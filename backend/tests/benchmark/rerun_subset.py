"""Re-run selected scenarios on Phase 1 after the citation-handling fix, then re-judge them blind against production."""
import json
import sys
import time

import run_benchmark as B
from scenarios import S

ids = sys.argv[1].split(",")
st = B.spend()
B.set_flag(True)
time.sleep(31)
tok = B.login("qa.pro2.preview@aiadvocate.co.uk")
on = json.load(open(f"{B.OUT}/answers_on.json"))
v2 = {}
for sc in [x for x in S if x["id"] in ids]:
    B.guard(st, reserve=0.4)
    sid, turns = None, []
    for t in sc["turns"]:
        r = B.ask(tok, t, sid)
        sid = r["session_id"]
        conv = B.db.conversations.find_one({"session_id": sid}, sort=[("created_at", -1)]) or {}
        turns.append({"total_s": r["total_s"], "tokens_before_done": r["tokens_before_done"],
                      "pipeline": (conv.get("safety_checks") or {}).get("pipeline")})
    v2[sc["id"]] = {"final": r["final"], "turns": turns}
    print(sc["id"], [t["total_s"] for t in turns], B.auto_score(sc, r["final"]), flush=True)
json.dump(v2, open(f"{B.OUT}/answers_on_v2.json", "w"), ensure_ascii=False, indent=1)
