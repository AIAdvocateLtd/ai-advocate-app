"""Targeted everyday-model check on Northern Ireland questions: original pipeline (A, auto Opus) vs everyday (D)."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_speed_benchmark as rb  # noqa: E402

CASES = [
    ("ni_tenancy", "I live in Belfast. How much notice must my private landlord give me to leave after 4 years?", [[r"8 weeks|eight weeks"]], []),
    ("ni_dismissal", "I was sacked from my job in Derry after 18 months. Can I claim unfair dismissal, and what is the time limit?",
     [[r"employment rights \(northern ireland\) order 1996|northern ireland"], [r"labour relations agency|lra"], [r"one year|1 year|12 months"]], []),
    ("ni_deposit", "My landlord in Newry never protected my deposit. What can I do in Northern Ireland?",
     [[r"tenancy deposit scheme|deposit scheme"], [r"28 days|14 days|fixed penalty|fine|council"]], [r"housing act 2004"]),
    ("ni_consumer", "I bought a sofa in a Belfast shop 3 weeks ago and the frame is broken. What are my rights?",
     [[r"consumer rights act 2015"], [r"30 days|short-term right to reject"]], []),
]
D = {"enabled": True, "parallel": True, "fast_path": True, "live_status": True, "everyday": True, "router_v2": False, "targeted_revise": False}


async def main():
    rb.SPEED.clear()
    rb.SPEED.update(D)
    (A, ma), (B, mb) = await asyncio.gather(rb.run_variant("na", False, 8774, CASES), rb.run_variant("nd", True, 8775, CASES))
    rows = []
    for (cid, q, must, mustnot) in CASES:
        js = [await rb.judge(q, A[cid]["text"], B[cid]["text"]) for _ in range(3)]
        rows.append({"id": cid, "A_s": A[cid]["total_s"], "D_s": B[cid]["total_s"], "det_A": rb.det(A[cid]["text"], must, mustnot),
                     "det_D": rb.det(B[cid]["text"], must, mustnot), "judge_A": round(sum(j["A"] for j in js) / 3, 2),
                     "judge_D": round(sum(j["B"] for j in js) / 3, 2), "wins": "".join({"A": "A", "B": "D"}.get(j["better"], "e") for j in js),
                     "regressions": [j["regression"] for j in js if j.get("regression") not in (None, "none")]})
        print(json.dumps({k: rows[-1][k] for k in ("id", "A_s", "D_s", "judge_A", "judge_D", "wins")}), flush=True)
    json.dump({"rows": rows, "meta_a": ma, "meta_d": mb, "texts": {"A": {k: v["text"] for k, v in A.items()}, "D": {k: v["text"] for k, v in B.items()}}},
              open("/app/test_reports/lex_everyday_ni_benchmark.json", "w"), indent=1, default=str)
    print("saved")


if __name__ == "__main__":
    asyncio.run(main())
