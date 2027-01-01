"""Free-plan everyday check: one real complex Free question (deeper reasoning, same units as before), then the
existing unit limit and cost backstop must refuse further questions before any AI call. Throwaway DB, fictional user."""
import asyncio
import json
import os
import signal
import sys

import httpx
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_speed_benchmark as rb  # noqa: E402

Q = "My new washing machine stopped working after three weeks and the shop says I must contact the manufacturer. What are my rights?"
BASE = "http://127.0.0.1:8777/api"


async def lex_calls(db, uid):
    return await db.llm_usage.count_documents({"user_id": uid, "call_site": {"$regex": "^lex"}})


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])["aa_bench_free"]
    h = await rb.seed(db, False)  # no lex_speed doc: production defaults
    u = await db.users.find_one({}, {"_id": 0, "id": 1})
    await db.users.update_one({"id": u["id"]}, {"$unset": {"comp_pro_until": ""}})  # plain Free customer
    proc = rb.start(db.name, 8777)
    out = {}
    try:
        async with httpx.AsyncClient() as c:
            for _ in range(120):
                try:
                    if (await c.get(BASE + "/")).status_code == 200:
                        break
                except Exception:
                    pass
                await asyncio.sleep(0.5)
            r = await rb.ask(c, BASE, h, Q)
            # elevation guard: with £1.00 already used this month (over 60% of the £1.50 backstop) the next answer runs normally
            await db.llm_usage.insert_one({"user_id": u["id"], "ts": "2027-01-01T12:00:00+00:00", "cost_gbp": 1.0, "call_site": "bench-guard", "status": "ok"})
            rg = await rb.ask(c, BASE, h, Q.replace("washing machine", "fridge"))
            await asyncio.sleep(1.5)
            cg = await db.conversations.find_one({}, {"_id": 0, "safety_checks.pipeline": 1}, sort=[("created_at", -1)])
            out["guard"] = {"total_s": rg["total_s"], "pipeline_level_keys": {k: v for k, v in ((cg or {}).get("safety_checks") or {}).get("pipeline", {}).items() if k in ("everyday", "critic_ms", "revised")}}
            await db.llm_usage.delete_one({"call_site": "bench-guard"})
            await asyncio.sleep(1.5)
            conv = await db.conversations.find_one({}, {"_id": 0, "safety_checks.pipeline": 1, "model_used": 1, "juris": 1}, sort=[("created_at", -1)])
            usage = await db.usage.find_one({"feature": "units"}, {"_id": 0, "count": 1})
            p3 = ((conv or {}).get("juris") or {}).get("phase3")
            out["answer"] = {"total_s": r["total_s"], "model": (conv or {}).get("model_used"), "units_used": (usage or {}).get("count"),
                             "phase3": p3, "everyday": ((conv or {}).get("safety_checks") or {}).get("pipeline", {}).get("everyday"),
                             "cost_gbp": round(sum(x.get("cost_gbp") or 0 for x in await db.llm_usage.find({"user_id": u["id"]}).to_list(500)), 4)}
            # existing unit limit: 30 of 30 used -> refused with no Lex AI call
            n0 = await lex_calls(db, u["id"])
            await db.usage.update_one({"feature": "units"}, {"$set": {"count": 30}})
            r2 = await rb.ask(c, BASE, h, Q + " Please explain again.")
            out["units_exhausted"] = {"text": r2["text"][:200], "new_lex_calls": await lex_calls(db, u["id"]) - n0}
            # existing cost backstop (£1.50 estimated per Free month) -> refused with no Lex AI call
            await db.usage.update_one({"feature": "units"}, {"$set": {"count": 0}})
            await db.llm_usage.insert_one({"user_id": u["id"], "ts": "2027-01-01T12:00:00+00:00", "cost_gbp": 1.6, "call_site": "bench-backstop", "status": "ok"})
            n1 = await lex_calls(db, u["id"])
            r3 = await rb.ask(c, BASE, h, Q + " One more time please.")
            out["cost_backstop"] = {"text": r3["text"][:200], "new_lex_calls": await lex_calls(db, u["id"]) - n1}
    finally:
        proc.send_signal(signal.SIGTERM)
        await db.client.drop_database(db.name)
    print(json.dumps(out, indent=1, default=str))
    json.dump(out, open("/app/test_reports/lex_free_everyday_check.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    asyncio.run(main())
