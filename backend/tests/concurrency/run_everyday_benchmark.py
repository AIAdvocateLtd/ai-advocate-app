"""Everyday-model benchmark: new variant (D) vs the stored original answers (A) from lex_speed_benchmark.json.
Reuses the original answers instead of paying for them again. 3 blind judge passes per pair, per-case cost."""
import asyncio
import json
import os
import signal
import sys

import httpx
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_speed_benchmark as rb  # noqa: E402

VARIANT = json.loads(os.environ.get("VARIANT", '{"enabled": true, "parallel": true, "fast_path": true, "live_status": true, '
                                               '"everyday": true, "router_v2": false, "targeted_revise": false}'))
OUT = os.environ.get("BENCH_OUT", "/app/test_reports/lex_everyday_benchmark.json")
# corrected expectation: ERA 2025 six-month limit applies to dismissals from 1 Oct 2026 (both original answers said so)
FIX = {"et_deadline": ([[r"early conciliation|acas"], [r"9 may 2027"]], [r"9 february 2027"])}


async def run(cases):
    rb.SPEED.clear()
    rb.SPEED.update(VARIANT)
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])["aa_bench_d"]
    h = await rb.seed(db, True)
    proc = rb.start(db.name, 8773)
    out = {}
    try:
        async with httpx.AsyncClient() as c:
            for _ in range(120):
                try:
                    if (await c.get("http://127.0.0.1:8773/api/")).status_code == 200:
                        break
                except Exception:
                    pass
                await asyncio.sleep(0.5)
            for cid, q, _, _ in cases:
                before = sum(u.get("cost_gbp") or 0 for u in await db.llm_usage.find({}, {"cost_gbp": 1}).to_list(5000))
                out[cid] = await rb.ask(c, "http://127.0.0.1:8773/api", h, q)
                await asyncio.sleep(1.5)
                after = sum(u.get("cost_gbp") or 0 for u in await db.llm_usage.find({}, {"cost_gbp": 1}).to_list(5000))
                conv = await db.conversations.find_one({}, {"_id": 0, "safety_checks.pipeline": 1, "model_used": 1},
                                                       sort=[("created_at", -1)])
                out[cid].update(cost_gbp=round(after - before, 4), model=(conv or {}).get("model_used"),
                                pipeline=((conv or {}).get("safety_checks") or {}).get("pipeline"))
                print("d", cid, out[cid]["total_s"], out[cid]["model"], out[cid]["cost_gbp"], flush=True)
    finally:
        proc.send_signal(signal.SIGTERM)
        await db.client.drop_database(db.name)
    return out


async def main():
    base = json.load(open("/app/test_reports/lex_speed_benchmark.json"))
    cases = [c for c in rb.CASES if not sys.argv[1:] or c[0] in sys.argv[1:]]
    D = await run(cases)
    rows = []
    for cid, q, must, mustnot in cases:
        must, mustnot = FIX.get(cid, (must, mustnot))
        a_text = base["texts"]["A"][cid]
        js = [await rb.judge(q, a_text, D[cid]["text"]) for _ in range(3)]
        rows.append({"id": cid, "D": {k: D[cid][k] for k in ("total_s", "first_visible_s", "cost_gbp", "model")},
                     "det_A": rb.det(a_text, must, mustnot), "det_D": rb.det(D[cid]["text"], must, mustnot),
                     "judge_A": round(sum(j["A"] for j in js) / 3, 2), "judge_D": round(sum(j["B"] for j in js) / 3, 2),
                     "wins": "".join({"A": "A", "B": "D"}.get(j["better"], "e") for j in js),
                     "regressions": [j["regression"] for j in js if j.get("regression") and j["regression"] != "none"],
                     "pipeline": D[cid]["pipeline"]})
        print(json.dumps({k: rows[-1][k] for k in ("id", "D", "judge_A", "judge_D", "wins")}), flush=True)
    json.dump({"variant": VARIANT, "rows": rows, "texts": {k: v["text"] for k, v in D.items()}}, open(OUT, "w"), indent=1, default=str)
    print("saved")


if __name__ == "__main__":
    asyncio.run(main())
