"""Final release checks in preview (fictional data, existing QA accounts only)."""
import json, os, asyncio, time
import requests
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
LOOP = asyncio.new_event_loop()
asyncio.set_event_loop(LOOP)
DB = AsyncIOMotorClient(os.environ["MONGO_URL"], io_loop=LOOP)[os.environ["DB_NAME"]]
q = lambda c: LOOP.run_until_complete(c)
CR = {"pro": ("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro"), "plus": ("qa.plus.preview@aiadvocate.co.uk", "QaPreview2026!plus"),
      "free": ("qa.free.preview@aiadvocate.co.uk", "QaPreview2026!free")}


def H(t):
    r = requests.post(f"{API}/auth/login", json={"email": CR[t][0], "password": CR[t][1]}, timeout=60).json()
    return {"Authorization": f"Bearer {r['access_token']}"}


hf, hp, hpro = H("free"), H("plus"), H("pro")
la = {"case_type": "civil", "case_category": "eviction", "situation": "Fictional. My landlord in Leeds is evicting me and I have no savings."}
print("free legal-aid", requests.post(f"{API}/legal-aid/draft-application", headers=hf, json=la, timeout=120).status_code)
print("free et1", requests.post(f"{API}/forms/et1/draft", headers=hf, json={}, timeout=120).status_code)
imm = {"case_type": "civil", "case_category": "immigration", "situation": "Fictional. The Home Office refused my Skilled Worker visa extension; help me apply for legal aid to appeal."}
print("plus legal-aid immigration", requests.post(f"{API}/legal-aid/draft-application", headers=hp, json=imm, timeout=120).status_code)
r = requests.post(f"{API}/legal-letter", headers=hp, json={"letter_type": "deposit return", "your_name": "Alex Test", "recipient": "Fictional Lettings Ltd",
                                                            "details": "Fictional test. My £900 deposit was not returned 30 days after I left my Bristol flat.", "tone": "firm", "language": "en-GB"}, timeout=180)
print("plus letter", r.status_code, len(r.json().get("letter", "")))
uid_plus = requests.get(f"{API}/auth/me", headers=hp, timeout=30).json().get("id")
doc = q(DB.legal_files.find_one({"user_id": uid_plus, "type": "letter"}, sort=[("created_at", -1)]))
print("stored encrypted:", str(doc.get("content", ""))[:7], "| mine readable:", "deposit" in json.dumps(requests.get(f"{API}/letters/mine", headers=hp, timeout=30).json()[:1]).lower())
print("pdf owner", requests.get(f"{API}/pdf/file/{doc['id']}", headers=hp, timeout=60).status_code, "pdf other user", requests.get(f"{API}/pdf/file/{doc['id']}", headers=hpro, timeout=60).status_code)
print("export has letter readable:", "deposit" in requests.get(f"{API}/backup/export", headers=hp, timeout=60).text.lower())
t0 = datetime.now(timezone.utc).isoformat()
d = requests.post(f"{API}/lex/upload", headers=hpro, files={"file": ("n.txt", open("/tmp/letter.txt", "rb"), "text/plain")}, timeout=60).json()["doc_id"]
a = requests.post(f"{API}/document/analyze", headers=hpro, data={"doc_id": d, "country": "GB", "language": "en-GB"}, timeout=240).json()
rows = q(DB.llm_usage.find({"call_site": "doc", "ts": {"$gte": t0}}, {"_id": 0, "tokens_in": 1, "tokens_out": 1, "cost_gbp": 1, "cost_source": 1}).to_list(5))
print("letter reader", a.get("legal_verification", {}).get("status"), "| asks question:", "confirm" in (a.get("summary") or "").lower(), "| usage rows:", rows)
print("upload encrypted:", str(q(DB.lex_uploads.find_one({"id": d})).get("text", ""))[:7])
case = q(DB.case_items.find_one({"kind": "case_review", "status": "done"}, sort=[("created_at", -1)]))
print("case review reopen (pro):", requests.get(f"{API}/cases/{case['case_id']}/review", headers=hpro, timeout=30).json().get("status"),
      "| plus POST:", requests.post(f"{API}/cases/{case['case_id']}/review", headers=hp, json={}, timeout=30).status_code,
      "| free POST:", requests.post(f"{API}/cases/{case['case_id']}/review", headers=hf, json={}, timeout=30).status_code)
print("tiers", [(t["id"], t.get("price_gbp") or t.get("price")) for t in requests.get(f"{API}/subscription/tiers", timeout=30).json()["tiers"]])
