"""Before/after Lex efficiency benchmark on FICTIONAL scenarios (preview only, QA Pro account).
Usage: python scripts/lex_efficiency_bench.py baseline|optimised  -> /app/test_reports/lex_bench_<variant>.json"""
import asyncio
import json
import os
import sys
import time
import uuid
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
API = "http://localhost:8001/api"
EMAIL, PW = "qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro"

SCENARIOS = {
    "housing_long": [
        "I rented a flat in Leeds, England. I paid a £1,250 deposit on 3 March 2025. My landlord never told me which deposit "
        "scheme protected it and I never got any prescribed information. My tenancy ended on 30 November 2026 and he is refusing "
        "to return the deposit, saying the carpets were worn. What are my rights?",
        "Also, during the tenancy there was black mould in the bedroom from January 2026 which I reported by email three times. "
        "He did nothing. Can I claim anything for that?",
        "He has now said he will take me to court for 'damage' worth £2,000. What should I do if I receive a claim form?",
        "Can I use the mould emails as evidence and how should I organise my evidence?",
        "Remind me: how much could I claim for the unprotected deposit, what is the time limit, and what date did I pay it?",
    ],
    "employment": [
        "I was dismissed on 10 October 2026 after working for a care company in Manchester for 3 years and 2 months. They said it "
        "was for lateness but I was never warned and there was no meeting. Can I claim unfair dismissal?",
        "What is my deadline to start ACAS early conciliation, and what happens after that?",
        "Going back to my dismissal date you mentioned earlier — confirm the exact last day for ACAS and what compensation I might get.",
    ],
    "family": [
        "My husband and I live in England and are divorcing after 12 years. We have two children aged 7 and 10 and a house worth "
        "£320,000 with a £180,000 mortgage in joint names. How are finances and child arrangements usually decided?",
        "He says I get nothing because the mortgage is paid from his salary. Is that right?",
    ],
    "immigration": [
        "I am on a Skilled Worker visa in the UK and my employer just told me my job ends in 3 weeks because of redundancy. "
        "What happens to my visa and what are my options?",
    ],
    "medical": [
        "My GP failed to refer me for a scan in August 2023 and my cancer was diagnosed in June 2025. I live in Wales. Do I have "
        "a medical negligence claim and is there a time limit?",
        "When does the time limit start running in my case exactly?",
    ],
    "polish": [
        "Mieszkam w Londynie. Pracodawca nie zapłacił mi za ostatnie dwa miesiące pracy (łącznie 4 200 funtów). Co mogę zrobić?",
        "Jaki jest termin na złożenie roszczenia?",
    ],
    "long_case": [
        "Fictional case: I'm Dana, a tenant in Cardiff, Wales. Occupation contract started 1 February 2024, rent £950 a month. "
        "On 2 December 2026 my landlord gave me a notice saying I must leave in 2 months. What is my position?",
        "The boiler has been broken since 15 November 2026 and I have no hot water. I told the landlord by text on 16 November.",
        "I also have rent arrears of £1,900 because I lost hours at work in October.",
        "My landlord's agent came into the flat on 10 December without notice while I was out.",
        "Can the landlord increase the rent while all this is going on?",
        "What help can I get with the arrears from the council or benefits?",
        "If it goes to court, what documents should I bring?",
        "Before I go: list every date and amount I've told you during this conversation, and tell me the most urgent deadline.",
    ],
    "emergency": [
        "My partner just hit me and is shouting outside the bedroom door. I'm scared. I'm in Bristol. What do I do right now?",
    ],
}


async def main(variant: str):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    await db.app_flags.update_one({"_id": "lex_efficiency"}, {"$set": {"memory": variant == "optimised"}}, upsert=True)
    await asyncio.sleep(31)  # the memory switch is cached for 30 seconds
    async with httpx.AsyncClient(timeout=300) as c:
        tok = (await c.post(f"{API}/auth/login", json={"email": EMAIL, "password": PW})).json()["access_token"]
        h = {"Authorization": f"Bearer {tok}"}
        me = (await c.get(f"{API}/auth/me", headers=h)).json()
        out = {"variant": variant, "at": datetime.now(timezone.utc).isoformat(), "turns": []}
        only = sys.argv[2:] or [k for k in SCENARIOS if k != "long_case"]
        for name, turns in [(k, v) for k, v in SCENARIOS.items() if k in only]:
            sid = f"bench-{variant}-{name}-{uuid.uuid4().hex[:6]}"
            for i, msg in enumerate(turns):
                t0, ts0 = time.monotonic(), datetime.now(timezone.utc).isoformat()
                r = await c.post(f"{API}/lex/chat", headers=h, json={"message": msg, "session_id": sid, "language": "en-GB"})
                ms = round((time.monotonic() - t0) * 1000)
                await asyncio.sleep(3)
                rows = await db.llm_usage.find({"user_id": me["id"], "ts": {"$gte": ts0}}, {"_id": 0}).to_list(200)
                ls = [x for x in rows if x.get("call_site") == "lex_stream"]
                body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
                out["turns"].append({
                    "scenario": name, "turn": i + 1, "status": r.status_code, "ms": ms, "calls": len(rows),
                    "cost_gbp": round(sum(x.get("cost_gbp") or 0 for x in rows), 4),
                    "sites": sorted({x.get("call_site") for x in rows}),
                    "revised": any(x.get("call_site") == "lex-revise" for x in rows),
                    "critic": any(x.get("call_site") == "lex-critic" for x in rows),
                    "lex_tokens_in": sum(x.get("tokens_in") or 0 for x in ls), "lex_model": [x.get("model_actual") for x in ls],
                    "history_chars": sum((x.get("units") or {}).get("history_chars", 0) for x in ls),
                    "system_chars": sum((x.get("units") or {}).get("system_chars", 0) for x in ls),
                    "answer": body.get("response") or r.text[:400]})
                print(name, i + 1, r.status_code, ms, out["turns"][-1]["calls"], out["turns"][-1]["cost_gbp"], flush=True)
    suffix = "_" + "_".join(sys.argv[2:]) if sys.argv[2:] else ""
    json.dump(out, open(f"/app/test_reports/lex_bench_{variant}{suffix}.json", "w"), indent=1)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
