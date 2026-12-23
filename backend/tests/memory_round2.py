import json, os, sys, time, uuid, requests
from datetime import datetime, timezone
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
API = "http://localhost:8001/api"
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
EMAIL, PW, PLAN, OUT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
T = requests.post(f"{API}/auth/login", json={"email": EMAIL, "password": PW}).json()["access_token"]
H = {"Authorization": f"Bearer {T}"}
UID = DB.users.find_one({"email": EMAIL})["id"]


def usage(since):
    rows = list(DB.llm_usage.find({"user_id": UID, "ts": {"$gte": since}}, {"_id": 0, "call_site": 1, "cost_gbp": 1, "model": 1,
                                                                            "tokens_in": 1, "tokens_out": 1}))
    return {"calls": len(rows), "gbp": round(sum(r.get("cost_gbp") or 0 for r in rows), 4),
            "tin": sum(r.get("tokens_in") or 0 for r in rows), "tout": sum(r.get("tokens_out") or 0 for r in rows),
            "sites": sorted({(r.get("call_site") or "?")[:20] for r in rows})}


def ask(msg, sid, lang):
    since = datetime.now(timezone.utc).isoformat()
    t = time.time(); txt = ""; meta = None
    with requests.post(f"{API}/lex/chat/stream", headers=H, json={"message": msg, "session_id": sid, "auto_detect": False,
                       "language": lang, "country": "GB"}, stream=True, timeout=400) as r:
        if r.status_code != 200:
            return {"msg": msg, "secs": 0, "memory": None, "usage": {}, "answer": f"HTTP {r.status_code}: {r.text[:300]}"}
        for line in r.iter_lines():
            if line.startswith(b"data: "):
                d = json.loads(line[6:])
                if d.get("type") == "done":
                    txt, meta = d.get("full_text", ""), d.get("memory")
    secs = round(time.time() - t)
    time.sleep(20)  # let post-answer memory capture finish so its cost is counted
    return {"msg": msg, "secs": secs, "memory": meta, "usage": usage(since), "answer": txt[:3500]}


out = []
for step in json.load(open(PLAN)):
    if "backdate" in step:  # simulate an older conversation: move its records back in time
        when = step["backdate"]
        DB.conversations.update_many({"user_id": UID, "session_id": step["sid"]}, {"$set": {"created_at": when}})
        DB.lex_memory.update_many({"user_id": UID, "source.session_id": step["sid"]}, {"$set": {"created_at": when, "updated_at": when}})
        continue
    if "memory" in step:
        requests.put(f"{API}/memory/settings", headers=H, json={"enabled": step["memory"]}); continue
    if "get" in step:
        out.append({"get": step["get"], "res": requests.get(f"{API}{step['get']}", headers=H).json()}); continue
    out.append(ask(step["msg"], step["sid"], step.get("lang", "en-GB")))
    print(json.dumps({k: out[-1][k] for k in ("msg", "secs", "memory", "usage")}, ensure_ascii=False)[:400], flush=True)
    json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
print("DONE")
