"""Real-AI Lex latency audit (preview): fictional scenarios through the full pipeline, plus the same model called directly."""
import asyncio
import json
import os
import signal
import statistics
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import jwt
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
load_dotenv(os.path.join(HERE, "..", "..", ".env"))
DBN, PORT, LOG = "aa_perf_test", 8766, "/tmp/perf_events.jsonl"
assert DBN != os.environ["DB_NAME"]
BASE = f"http://127.0.0.1:{PORT}/api"
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[DBN]
src = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]

S = [  # (name, message, extra, follow_up_of)
    ("greeting", "Hello Lex", {}, None),
    ("terminology", "What does 'without prejudice' mean?", {}, None),
    ("employment", "I work in Manchester and my employer has cut my hours without asking me. Is that allowed?", {}, None),
    ("followup", "Thanks. What should I do first?", {}, "employment"),
    ("consumer", "I bought a laptop online 20 days ago and it keeps crashing. Can I get my money back?", {}, None),
    ("deadline", "I was dismissed on 10 November 2026 in England after 3 years' service. What is my deadline to bring an unfair dismissal claim?", {}, None),
    ("strategic", "My landlord in Bristol served a section 8 notice claiming rent arrears, but I withheld rent because of serious damp he refused to fix for 8 months and I have photos and emails. The council said they can't help. Is there any other way to stop the eviction and what are my options?", {}, None),
    ("letter", "Please draft a short letter to my landlord asking for my £950 tenancy deposit back within 14 days. The tenancy ended on 30 November 2026 and there was no damage.", {}, None),
    ("multidoc", "Please compare the two attached documents and tell me whether my employer has breached my contract.", {"docs": True}, None),
    ("business", "Our client owes us £4,200 on an invoice that was due 45 days ago. What can our company do?", {"business": True}, None),
]
DOCS = [("contract.txt", "EMPLOYMENT CONTRACT (fictional). Clause 4: Your normal hours are 37.5 per week. Clause 9: Any change to hours "
         "requires your written agreement. Clause 12: Pay is £2,400 per month, paid on the last working day."),
        ("email.txt", "Email from HR (fictional), 1 December 2026: From next month your hours will be 25 per week and your pay "
         "will reduce accordingly. This is effective immediately and is not open for discussion.")]


def start():
    env = {**os.environ, "HARNESS_DB": DBN, "HARNESS_PORT": str(PORT), "PERF_LOG": LOG}
    return subprocess.Popen([sys.executable, os.path.join(HERE, "perf_harness.py")], env=env,
                            stdout=open("/tmp/perf_harness.log", "a"), stderr=subprocess.STDOUT)


async def seed():
    await db.client.drop_database(DBN)  # throwaway perf database only
    async for f in src.app_flags.find({}):
        if f["_id"] == "lex_memory":
            f["enabled"] = False  # production has long-term memory off
        await db.app_flags.insert_one(f)
    uid = str(uuid.uuid4())
    await db.users.insert_one({"id": uid, "email": "perf.fictional@example.test", "full_name": "Perf Fictional", "email_verified": True,
                               "terms_accepted": True, "country": "GB", "language": "en-GB", "jurisdiction": "england",
                               "account_class": "test", **({} if os.environ.get("PERF_TIER") == "free" else {"comp_pro_until": "2027-12-31T00:00:00+00:00"}),
                               "created_at": datetime.now(timezone.utc).isoformat()})
    return {"id": uid, "tok": jwt.encode({"sub": uid, "email": "x", "tv": 0, "exp": datetime.now(timezone.utc) + timedelta(hours=3)},
                                         os.environ["JWT_SECRET"], algorithm="HS256")}


def events():
    try:
        return [json.loads(l) for l in open(LOG)]
    except FileNotFoundError:
        return []


async def ask(c, h, msg, sid=None, doc_ids=None):
    t0 = time.time()
    out = {"first_event": None, "first_status": None, "first_text": None, "done": None, "statuses": [], "session": sid}
    body = {"message": msg, "session_id": sid, "language": "en-GB", "country": "GB", "category": "ask_lex", "units_ok": 50,
            "doc_ids": doc_ids}
    async with c.stream("POST", f"{BASE}/lex/chat/stream", headers=h, json=body, timeout=300) as r:
        if r.status_code != 200:
            out["other"] = {"http": r.status_code, "body": (await r.aread()).decode()[:300]}
            return out
        buf = ""
        async for chunk in r.aiter_text():
            buf += chunk
            while "\n\n" in buf:
                line, buf = buf.split("\n\n", 1)
                if not line.startswith("data:"):
                    continue
                p, now = json.loads(line[5:]), round(time.time() - t0, 2)
                out["first_event"] = out["first_event"] or now
                if p.get("type") == "status":
                    out["first_status"] = out["first_status"] or now
                    out["statuses"].append((now, p.get("text")))
                if p.get("type") == "session":
                    out["session"] = p.get("session_id")
                if p.get("type") == "token" and not out["first_text"]:
                    out["first_text"] = now
                if p.get("type") == "done":
                    out["done"] = now
                    out["first_text"] = out["first_text"] or (now if p.get("full_text") else None)
                    out["chars"] = len(p.get("full_text") or "")
                    out["level"] = ((p.get("safety_checks") or {}).get("phase3") or {}).get("level")
                if p.get("type") in ("error", "units_confirm", "needs_units"):
                    out["other"] = p
    return out


def summarise(evs, t_start):
    e = [x for x in evs if x["t"] >= t_start]
    stages = {}
    for x in e:
        if x["ev"] == "stage":
            stages.setdefault(x["stage"], []).append(x["ms"])
    llm = [x for x in e if x["ev"] == "llm"]
    chats = [x for x in e if x["ev"] == "llmchat"]
    http = [x for x in e if x["ev"] == "http"]
    hosts = {}
    for x in http:
        hosts.setdefault(x["host"], []).append(x["ms"])
    return {"stages_ms": {k: (v[0] if len(v) == 1 else v) for k, v in stages.items()},
            "ai_calls": [{k: x.get(k) for k in ("model", "via", "ms", "ttft_ms", "tin", "tout", "reasoning")} for x in llm],
            "llmchat_sites": [(x["site"], x["model"], x["ms"]) for x in chats],
            "external_requests": {h: {"n": len(v), "max_ms": max(v), "sum_ms": sum(v)} for h, v in hosts.items()}}


async def direct(model, msg, extra=None):
    import litellm
    from emergentintegrations.llm.utils import get_integration_proxy_url
    t0 = time.time()
    first = None
    r = await litellm.acompletion(model=model, messages=[{"role": "system", "content": "You are Lex, a helpful UK legal assistant."},
                                                         {"role": "user", "content": msg}],
                                  api_key=os.environ["EMERGENT_LLM_KEY"], api_base=get_integration_proxy_url() + "/llm",
                                  custom_llm_provider="openai", stream=True, max_tokens=2600, **(extra or {}))
    n = 0
    async for ch in r:
        t = getattr(ch.choices[0].delta, "content", None) if ch.choices else None
        if t:
            first = first or time.time()
            n += len(t)
    return {"model": model, "ttft_s": round(first - t0, 2) if first else None, "total_s": round(time.time() - t0, 2), "chars": n}


async def main():
    only = sys.argv[1:] or [s[0] for s in S]
    u = await seed()
    open(LOG, "w").close()
    proc = start()
    R = {}
    try:
        async with httpx.AsyncClient(timeout=300) as c:
            for _ in range(120):
                try:
                    if (await c.get(f"{BASE}/")).status_code == 200:
                        break
                except Exception:
                    pass
                await asyncio.sleep(0.5)
            h = {"Authorization": f"Bearer {u['tok']}"}
            t = time.time()
            for _ in range(5):
                await c.get(f"{BASE}/auth/me", headers=h)
            R["auth_me_ms"] = round((time.time() - t) / 5 * 1000)
            sessions = {}
            for name, msg, extra, parent in S:
                if name not in only:
                    continue
                doc_ids = None
                if extra.get("docs"):
                    ups = [(await c.post(f"{BASE}/lex/upload", headers=h, files={"file": (n, t.encode(), "text/plain")})) for n, t in DOCS]
                    print("upload", [(x.status_code, x.text[:120]) for x in ups], flush=True)
                    doc_ids = [x.json().get("doc_id") for x in ups if x.status_code == 200]
                if extra.get("business"):
                    pid = (await c.post(f"{BASE}/business/profiles", headers=h, json={"name": "Fictional Widgets Ltd", "legal_form": "ltd"})).json()["id"]
                    await c.post(f"{BASE}/business/mode", headers=h, json={"mode": "business", "profile_id": pid})
                await asyncio.sleep(3)  # let background work from the previous answer finish
                t_start = time.time()
                res = await ask(c, h, msg, sessions.get(parent), doc_ids)
                await asyncio.sleep(1.5)
                res.update(summarise(events(), t_start))
                usage = await db.llm_usage.find({"ts": {"$gte": datetime.fromtimestamp(t_start, timezone.utc).isoformat()}},
                                                {"_id": 0, "cost_gbp": 1, "call_site": 1, "model_actual": 1, "tokens_in": 1, "tokens_out": 1, "latency_ms": 1}).to_list(50)
                res["cost_gbp"] = round(sum(x.get("cost_gbp") or 0 for x in usage), 4)
                res["usage_sites"] = [(x.get("call_site"), x.get("model_actual"), x.get("tokens_in"), x.get("tokens_out"), round(x.get("latency_ms") or 0), x.get("cost_gbp")) for x in usage]
                sessions[name] = res["session"]
                R[name] = res
                print(name, json.dumps({k: res.get(k) for k in ("first_status", "first_text", "done", "level", "cost_gbp")}), flush=True)
                if extra.get("business"):
                    await c.post(f"{BASE}/business/mode", headers=h, json={"mode": "personal"})
        if "direct" in only or not sys.argv[1:]:
            R["direct"] = [await direct("claude-sonnet-5-5", m) for m in
                           ("Hello Lex", S[2][1], S[5][1], S[6][1])]
    finally:
        proc.send_signal(signal.SIGTERM)
        await db.client.drop_database(DBN)
    json.dump(R, open(os.environ.get("PERF_OUT", "/app/test_reports/lex_perf_audit.json"), "w"), indent=1, default=str)
    print("saved")


if __name__ == "__main__":
    asyncio.run(main())
