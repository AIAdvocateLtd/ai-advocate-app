import json, statistics as st, sys
from collections import defaultdict
R = [json.loads(l) for l in open("/app/test_reports/phase3_bench/results.jsonl")]
HARD = {"E2_multiturn_18_months", "E3_deduction_transitional", "H1_scotland_multiturn", "H4_wales_trap",
        "K1_contract_notice", "U1_uncertainty_nuisance", "D2_small_claims_scotland", "MD1_building_dispute_docs"}
CRIT = ["legal_accuracy", "citation_validity", "jurisdiction_accuracy", "reasoning_depth", "evidence_and_contradictions",
        "opposing_arguments", "practical_usefulness", "calibrated_confidence"]


def summ(rows):
    sc = [r["judge"].get("scores") or {} for r in rows if "scores" in r["judge"]]
    m = lambda k: round(st.mean([s.get(k, 0) for s in sc]), 2) if sc else None
    turns = [t for r in rows for t in r["turn_s"]]
    return {"n": len(rows), "rubric": f'{sum(r["rubric"]["must"] for r in rows)}/{sum(r["rubric"]["of"] for r in rows)}',
            "forbidden": sum(len(r["rubric"]["must_not"]) for r in rows),
            "critical": sum(1 for r in rows if r["judge"].get("critical_error")),
            "judge_avg": round(st.mean([st.mean([s.get(k, 0) for k in CRIT]) for s in sc]), 2) if sc else None,
            **{k[:12]: m(k) for k in ("legal_accuracy", "reasoning_depth", "opposing_arguments", "calibrated_confidence")},
            "s_turn_med": round(st.median(turns), 1), "s_turn_max": max(turns),
            "cost_avg": round(st.mean([r["cost_gbp"] for r in rows]), 4), "cost_tot": round(sum(r["cost_gbp"] for r in rows), 3),
            "revised": f'{sum(1 for r in rows if (r.get("pipeline") or {}).get("revised"))}/{len(rows)}',
            "errors": sum(1 for r in rows if r["errors"]), "words": int(st.mean([r["rubric"]["words"] for r in rows]))}


arms = defaultdict(list)
for r in R:
    arms[r["arm"]].append(r)
print("== ALL scenarios (rep 0)")
for a, rows in arms.items():
    rows0 = [r for r in rows if r["rep"] == 0]
    if len(rows0) >= 20:
        print(a, json.dumps(summ(rows0)))
print("== HARD 8")
for a, rows in arms.items():
    h = [r for r in rows if r["id"] in HARD and r["rep"] == 0]
    if len(h) >= 6:
        print(a, json.dumps(summ(h)))
print("== A2 cost by level")
lv = defaultdict(list)
for r in arms["A2_routing"] + arms["A2X_deep_think"]:
    lv[(r.get("phase3") or {}).get("level")].append(r)
for k, rows in sorted(lv.items(), key=lambda x: str(x[0])):
    print(k, len(rows), "cost avg", round(st.mean([x["cost_gbp"] for x in rows]), 4), "time med",
          st.median([t for x in rows for t in x["turn_s"]]), "critic findings",
          [ (x.get("pipeline") or {}).get("critic_findings") for x in rows])
print("== low scores / critical")
for r in R:
    s = r["judge"].get("scores") or {}
    if r["judge"].get("critical_error") or (s and min(s.values()) <= 2) or r["rubric"]["must_not"] or r["errors"]:
        print(r["arm"], r["id"], r["rep"], {k: v for k, v in s.items() if v <= 3}, r["judge"].get("critical_error"),
              r["rubric"]["must_not"], (r["judge"].get("note") or "")[:150], r["errors"][:1])
if "--show" in sys.argv:
    for r in R:
        if r["id"] == sys.argv[-1]:
            print("\n#####", r["arm"], r["rep"], "\n", r["answer"][:1800])
