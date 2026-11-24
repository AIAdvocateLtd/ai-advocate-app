"""Live preview checks for the three Pro enhancements (real models, fictional data). Prints costs from llm_usage."""
import json, os, sys, time, asyncio
import requests
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
DB = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
CREDS = {"pro": ("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro"), "plus": ("qa.plus.preview@aiadvocate.co.uk", "QaPreview2026!plus"),
         "free": ("qa.free.preview@aiadvocate.co.uk", "QaPreview2026!free")}
OUT = {}


def tok(t):
    r = requests.post(f"{API}/auth/login", json={"email": CREDS[t][0], "password": CREDS[t][1]}, timeout=90).json()
    return {"Authorization": f"Bearer {r.get('access_token') or r.get('token')}"}


def cost_since(uid, since):
    async def q():
        rows = await DB.llm_usage.find({"user_id": uid, "ts": {"$gte": since}}, {"_id": 0, "call_site": 1, "model": 1, "cost_gbp": 1, "tokens_out": 1}).to_list(200)
        return rows
    rows = asyncio.get_event_loop().run_until_complete(q())
    return round(sum(r.get("cost_gbp") or 0 for r in rows), 4), [(r.get("call_site"), r.get("model"), r.get("tokens_out"), r.get("cost_gbp")) for r in rows]


def chat(h, uid, label, msg):
    t0 = datetime.now(timezone.utc).isoformat(); s = time.time()
    r = requests.post(f"{API}/lex/chat", headers=h, json={"message": msg, "language": "en-GB", "country": "GB", "category": "employment"}, timeout=240)
    d = r.json()
    c, rows = cost_since(uid, t0)
    OUT[label] = {"status": r.status_code, "job": d.get("status"), "secs": round(time.time() - s, 1), "deep_think_used": d.get("deep_think_used"), "deep_think_auto": d.get("deep_think_auto"),
                  "words": len((d.get("response") or "").split()), "official_citations": sum(1 for x in d.get("citations") or [] if x.get("source") == "official"),
                  "cost_gbp": c, "calls": rows, "head": (d.get("response") or "")[:300]}
    print(label, json.dumps({k: v for k, v in OUT[label].items() if k != "head"}, default=str))


def review(h, uid, label, name, summary, category="employment", expect=200):
    c = requests.post(f"{API}/cases", headers=h, json={"name": name, "summary": summary, "category": category}, timeout=120).json()
    cid = c.get("id") or (c.get("case") or {}).get("id")
    t0 = datetime.now(timezone.utc).isoformat(); s = time.time()
    r = requests.post(f"{API}/cases/{cid}/review", headers=h, json={}, timeout=60)
    d = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    while r.status_code == 200 and d.get("status") == "running" and time.time() - s < 300:
        time.sleep(5)
        d = requests.get(f"{API}/cases/{cid}/review", headers=h, timeout=60).json()
    cost, rows = cost_since(uid, t0)
    OUT[label] = {"status": r.status_code, "secs": round(time.time() - s, 1), "cost_gbp": cost, "calls": rows, "case_id": cid,
                  "detail": d.get("detail"), "outlook": d.get("outlook"), "authorities": [a["name"] for a in d.get("authorities") or []],
                  "verification": (d.get("legal_verification") or {}).get("status"), "deadlines": d.get("deadlines"),
                  "conflicts": d.get("conflicts"), "evidence_weakening": d.get("evidence_weakening"), "has_pct": "%" in json.dumps(d),
                  "sections": {k: len(v) for k, v in d.items() if isinstance(v, list)}, "summary": (d.get("summary_for_professional") or "")[:400],
                  "procedures": d.get("procedures")}
    print(label, json.dumps(OUT[label], default=str)[:1800])
    if expect == 200 and r.status_code == 200:
        t1 = datetime.now(timezone.utc).isoformat()
        r2 = requests.post(f"{API}/cases/{cid}/review", headers=h, json={}, timeout=60).json()
        print(label + "-repeat cached:", r2.get("cached"), "cost", cost_since(uid, t1)[0])
    return cid


if __name__ == "__main__":
    which = sys.argv[1:]
    hp = tok("pro"); pro_uid = "0842c599-38fa-4ae4-a876-0e25ef5a351f"
    if "chat" in which:
        chat(hp, pro_uid, "simple", "What is the minimum notice period an employer must give in England?")
        chat(hp, pro_uid, "complex_dt", "I worked for a warehouse in Leeds for 14 months. On 3 November 2026 I reported to my manager that forklift "
             "brakes were failing and nobody fixed them. Two weeks later I was dismissed for 'attitude' without any meeting. My manager "
             "texted a colleague that I was 'a troublemaker'. What claims might I have, what are the time limits and what will the employer argue?")
        chat(hp, pro_uid, "complex_nodt", "I was employed as a care assistant in Manchester for 3 years. My employer cut my hours from 37 to 20 after I "
             "complained in writing on 10 October 2026 that I was not being paid for travel time between clients, which pushes my pay below "
             "the minimum wage. They say it is a business reorganisation and others were also affected, but only I lost hours. What are my "
             "options, what exceptions apply and what deadlines should I check?")
    if "review" in which:
        review(hp, pro_uid, "review_employment", "Warehouse dismissal (fictional)",
               "Fictional test. I worked at a Leeds warehouse for 14 months. On 3 November 2026 I emailed my manager that forklift brakes were failing. "
               "On 17 November 2026 I was dismissed for 'attitude' with no meeting or appeal. My manager texted a colleague I was 'a troublemaker'. "
               "I have the email and a screenshot of the text. I have not contacted ACAS yet.")
        review(hp, pro_uid, "review_conflict", "Deposit dispute with conflicting evidence (fictional)",
               "Fictional test. I rented a flat in Bristol from 1 March 2025 to 31 October 2026 and paid a £1,200 deposit. My check-in inventory says "
               "'carpet stained in bedroom' but the landlord's new check-out report says the carpet was new at the start and he is keeping £600. "
               "My move-out photos show the same stain. The landlord also says I left owing £200 rent but my bank statement shows all payments. "
               "The deposit protection certificate he gave me names a different property address.", category="property")
        review(hp, pro_uid, "review_conditional_deadline", "Unpaid wages, approximate date (fictional)",
               "Fictional test. My last day at a Birmingham restaurant was around mid-October 2026 — I am not sure of the exact date. "
               "They never paid my final two weeks' wages or holiday pay. I was dismissed after asking for my payslips.")
        review(hp, pro_uid, "review_immigration", "Visa refusal (fictional)",
               "Fictional test. The Home Office refused my Skilled Worker visa extension in November 2026 and said I must leave the UK. "
               "My employer's sponsor licence was suspended. Should I appeal or apply for administrative review?", category="immigration", expect=403)
    if "access" in which:
        for t in ("plus", "free"):
            h = tok(t)
            c = requests.post(f"{API}/cases", headers=h, json={"name": "Access test (fictional)", "summary": "Fictional test of access " * 10, "category": "employment"}, timeout=30)
            cid = (c.json() or {}).get("id")
            r = requests.post(f"{API}/cases/{cid or 'x'}/review", headers=h, json={}, timeout=30)
            print("access", t, "create", c.status_code, "review", r.status_code, r.text[:140])
        r = requests.post(f"{API}/cases/{OUT.get('review_employment', {}).get('case_id', 'none')}/review", headers=tok("plus"), json={}, timeout=30)
        tiers = requests.get(f"{API}/subscription/tiers", timeout=30).json()
        print("tiers", [(t["id"], t.get("price_gbp") or t.get("price")) for t in tiers["tiers"]])
    json.dump(OUT, open("/tmp/pro_live.json", "w"), default=str, indent=1)
