import json, statistics as st
R = [json.loads(l) for l in open('/app/test_reports/phase3_final/results.jsonl')]
OLD = [json.loads(l) for l in open('/app/test_reports/phase3_bench/results.jsonl')]
IDS = ["O1_outdated_procedure", "C1_faulty_goods", "E2_multiturn_18_months", "E3_deduction_transitional", "H2_deposit_ew",
       "H3_s21_outdated_england", "F2_divorce_ni", "D2_small_claims_scotland", "K1_contract_notice",
       "I1_immigration_safeguard", "MD1_building_dispute_docs"]
def jav(j): s = (j or {}).get("scores") or {}; return sum(s.values()) / len(s) if s else None
def summ(name, rows, src_rows=None):
    js = [jav(r["judge"]) for r in rows if jav(r["judge"]) is not None]
    la = [(r["judge"].get("scores") or {}).get("legal_accuracy") for r in rows if r["judge"].get("scores")]
    crit = sum(1 for r in rows if r["judge"].get("critical_error"))
    rub = f'{sum(r["rubric"]["must"] for r in rows)}/{sum(r["rubric"]["of"] for r in rows)}'
    src = src_rows or rows
    turns = [t for r in src for t in r.get("turn_s", [])]
    pipes = [p for r in src for p in (r.get("pipelines") or [r.get("pipeline")]) if p]
    cost = [r["cost_gbp"] for r in src if r.get("cost_gbp") is not None]
    out = {"n": len(rows), "judge": round(st.mean(js), 2), "legal_acc": round(st.mean(la), 2), "critical": crit, "rubric": rub}
    if turns:
        out.update(turn_med=round(st.median(turns), 1), turn_max=max(turns), cost_avg=round(st.mean(cost), 4))
    if pipes:
        out.update(rewrites=f'{sum(1 for p in pipes if p.get("revised"))}/{len(pipes)}',
                   v1_would=f'{sum(1 for p in pipes if p.get("would_rewrite_v1", p.get("revised")))}/{len(pipes)}')
    print(name.ljust(22), json.dumps(out))
for arm, src in (("A0_production", "A0_production"), ("A2_routing", "A2_routing")):
    rj = [r for r in R if r["arm"] == arm + "_rejudged"]
    srcrows = [o for o in OLD if o["arm"] == src and o["id"] in IDS and o.get("rep", 0) == 0]
    summ(arm + " (rejudged)", rj, srcrows)
for arm in ("F3_final", "F3_v2"):
    summ(arm, [r for r in R if r["arm"] == arm and r["id"] in IDS and r["rep"] == 0])
print("-- per scenario judge avg: A0 / A2 / F3_v2")
for i in IDS:
    g = lambda arm: next((round(jav(r["judge"]), 2) for r in R if r["arm"] == arm and r["id"] == i and r.get("rep", 0) == 0 and jav(r["judge"])), None)
    print(i.ljust(28), g("A0_production_rejudged"), g("A2_routing_rejudged"), g("F3_final"), g("F3_v2"))
v2 = [r for r in R if r["arm"] == "F3_v2"]
for r in v2:
    for p, l in zip(r["pipelines"], r["phase3"]):
        if p:
            print(r["id"][:20].ljust(20), (l or {}).get("level"), "rev", p.get("revised"), "mat", p.get("material"), "crit", p.get("critic_findings"),
                  "prep", round(p.get("prep_ms", 0) / 1000, 1), "res", round(p.get("research_ms", 0) / 1000, 1), "draft", round(p.get("draft_ms", 0) / 1000, 1),
                  "critic", round(p.get("critic_ms", 0) / 1000, 1), "revise", round(p.get("revise_ms", 0) / 1000, 1))
