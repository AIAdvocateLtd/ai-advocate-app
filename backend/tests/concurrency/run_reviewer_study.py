"""Reviewer validation study: are the independent reviewer's findings genuine legal improvements?
For fictional benchmark questions (everyday config) it captures the checked draft, the reviewer's findings and the released
answer, then (1) a blind judge compares draft vs released answer, (2) a judge rates each finding against the draft."""
import asyncio
import json
import os
import signal
import sys

import httpx
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_speed_benchmark as rb  # noqa: E402

IDS = ["et_deadline", "hours_cut", "consumer", "deposit", "contract_b2b", "late_pay", "strategic", "family", "holiday_pay", "renters_rights"]
LOG = "/tmp/review_study.jsonl"
RATE = ("You are a senior UK lawyer auditing an independent reviewer's findings on an AI legal assistant's draft answer. For EACH "
        "finding decide: genuine_material (a real legal error/omission that would change the customer's position, a deadline, forum or "
        "central conclusion), genuine_minor (real but not decisive), false_positive (the draft was already right, or the finding is "
        "legally wrong), style (presentation only). Return ONLY JSON {\"ratings\": [{\"i\": 0, \"rating\": \"...\", \"why\": \"short\"}]}.")


async def rate(q, draft, findings):
    import litellm
    from emergentintegrations.llm.utils import get_integration_proxy_url
    fl = "\n".join(f"{i}. {f}" for i, f in enumerate(findings))
    r = await litellm.acompletion(model="gpt-6-sol", api_key=os.environ["EMERGENT_LLM_KEY"], api_base=get_integration_proxy_url() + "/llm",
                                  custom_llm_provider="openai", max_tokens=6000, reasoning_effort="low", allowed_openai_params=["reasoning_effort"],
                                  messages=[{"role": "system", "content": RATE},
                                            {"role": "user", "content": f"QUESTION:\n{q}\n\nDRAFT:\n{draft[:12000]}\n\nFINDINGS:\n{fl}"}])
    t = r.choices[0].message.content or ""
    return json.loads(t[t.index("{"): t.rindex("}") + 1])["ratings"]


async def main():
    if os.path.exists(LOG):
        os.remove(LOG)
    rb.SPEED.clear()
    rb.SPEED.update({"enabled": True, "parallel": True, "fast_path": True, "live_status": True, "everyday": True})
    cases = [c for c in rb.CASES if c[0] in IDS]
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])["aa_bench_rev"]
    h = await rb.seed(db, True)
    os.environ["REVIEW_LOG"] = LOG
    proc = rb.start(db.name, 8776)
    got = {}
    try:
        async with httpx.AsyncClient() as c:
            for _ in range(120):
                try:
                    if (await c.get("http://127.0.0.1:8776/api/")).status_code == 200:
                        break
                except Exception:
                    pass
                await asyncio.sleep(0.5)
            for cid, q, _, _ in cases:
                n0 = sum(1 for _ in open(LOG)) if os.path.exists(LOG) else 0
                await rb.ask(c, "http://127.0.0.1:8776/api", h, q)
                lines = open(LOG).read().splitlines() if os.path.exists(LOG) else []
                got[cid] = json.loads(lines[-1]) if len(lines) > n0 else None
                print("r", cid, bool(got[cid]), flush=True)
    finally:
        proc.send_signal(signal.SIGTERM)
        await db.client.drop_database(db.name)
    rows = []
    for cid, q, _, _ in cases:
        g = got.get(cid)
        if not g:
            rows.append({"id": cid, "reviewed": False})
            continue
        js = [await rb.judge(q, g["checked"], g["final"]) for _ in range(2)]
        ratings = await rate(q, g["checked"], g["review"]) if g["review"] else []
        rows.append({"id": cid, "reviewed": True, "findings": g["review"], "ratings": ratings, "revised": g["revised"],
                     "judge_draft": round(sum(j["A"] for j in js) / 2, 2), "judge_final": round(sum(j["B"] for j in js) / 2, 2),
                     "wins": "".join({"A": "draft", "B": "final"}.get(j["better"], "equal")[0] for j in js)})
        print(json.dumps({k: rows[-1].get(k) for k in ("id", "judge_draft", "judge_final", "wins")}),
              [r.get("rating") for r in ratings], flush=True)
    json.dump(rows, open("/app/test_reports/lex_reviewer_study.json", "w"), indent=1, default=str)
    print("saved")


if __name__ == "__main__":
    asyncio.run(main())
