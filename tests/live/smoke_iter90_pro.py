# Iteration 90 regression smoke as QA Pro (one paid call of each feature, fictional facts only)
import json, sys, time, uuid
import requests

URL = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0].rstrip("/") + "/api"
tok = requests.post(f"{URL}/auth/login", json={"email": (sys.argv[2] if len(sys.argv) > 2 else "qa.pro.preview@aiadvocate.co.uk"), "password": "QaPreview2026!pro"}, timeout=30).json()["access_token"]
H = {"Authorization": f"Bearer {tok}"}
SID = f"t1-iter90-{uuid.uuid4().hex[:8]}"
WARN = ("usage", "allowance", "units left", "limit", "cool-down", "short break", "restricted", "fair-use", "fair use")


def log(name, r, t0):
    try:
        d = r.json()
    except Exception:
        d = {"raw": r.text[:300]}
    keys = list(d.keys()) if isinstance(d, dict) else type(d).__name__
    body = json.dumps(d)[:200000]
    warn = [w for w in WARN if w in body.lower()]
    print(f"\n=== {name}: HTTP {r.status_code} in {time.time()-t0:.0f}s keys={keys} warn_words={warn}", flush=True)
    return d


def post(name, path, **kw):
    t0 = time.time()
    try:
        r = requests.post(f"{URL}{path}", **({"headers": H} | kw), timeout=280)
    except Exception as e:
        print(f"\n=== {name}: EXC {e}", flush=True)
        return {}
    return log(name, r, t0)


def chat(msg):
    chat.turn = getattr(chat, "turn", 0) + 1
    # streaming endpoint (what the app uses); buffered /lex/chat exceeds the 60s ingress timeout
    t0, text, done, other = time.time(), "", {}, []
    with requests.post(f"{URL}/lex/chat/stream", headers=H, json={"message": msg, "session_id": SID, "language": "en-GB", "country": "GB"},
                       stream=True, timeout=300) as r:
        if r.status_code != 200:
            print(f"\n=== chat-stream HTTP {r.status_code}: {r.text[:300]}", flush=True)
            return {}
        for line in r.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data:"):
                continue
            try:
                ev = json.loads(line[5:].strip())
            except ValueError:
                continue
            k = ev.get("type")
            if k == "token":
                text += ev.get("text") or ""
            elif k == "done":
                done = ev
            else:
                other.append({x: (str(y)[:160]) for x, y in ev.items() if x not in ("citations",)})
    full = done.get("full_text") or text
    if not full:  # stream cut by the proxy: the backend keeps running; read the saved answer back from Mongo
        import os, asyncio
        from dotenv import load_dotenv
        from motor.motor_asyncio import AsyncIOMotorClient
        sys.path.insert(0, "/app/backend")
        load_dotenv("/app/backend/.env")
        from app_crypto import decrypt_text

        async def _wait():
            db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
            for _ in range(60):
                if await db.conversations.count_documents({"session_id": SID}) >= chat.turn:
                    d = await db.conversations.find_one({"session_id": SID}, {"_id": 0, "assistant_response": 1}, sort=[("created_at", -1)])
                    return decrypt_text(d.get("assistant_response"))
                await asyncio.sleep(5)
        cut = time.time() - t0
        full = asyncio.run(_wait()) or ""
        print(f"[STREAM CUT at {cut:.0f}s; saved answer len={len(full)} after {time.time()-t0:.0f}s]", flush=True)
        time.sleep(8)
    print(f"\n=== chat-stream in {time.time()-t0:.0f}s len={len(full)} non-token events={json.dumps(other)[:900]}", flush=True)
    warn = [w for w in WARN if w in json.dumps(other).lower()]
    print("warn words in events:", warn)
    return {"response": full}


which = sys.argv[1] if len(sys.argv) > 1 else "all"
print("session", SID, flush=True)
if which in ("all", "chat"):
    d = chat("I'm a fictional test tenant called Zara Pemberton-Quill. My landlord at 14 Larkspur Mews, Swindon kept my £1,375 deposit "
             "when I moved out on 3 March 2026. Is the deposit protected and what can I do?")
    print("T1 reply:", str(d.get("response") or d.get("reply") or d)[:700])
    d = chat("Also, the landlord says there was carpet damage but never sent a check-out report. Does that matter?")
    print("T2 reply:", str(d.get("response") or d.get("reply") or d)[:500])
    d = chat("Before we go on, remind me: what exact deposit amount, move-out date and street name did I tell you in my first message?")
    t3 = str(d.get("response") or d.get("reply") or d)
    print("T3 reply:", t3[:900])
    print("RECALL:", {"1,375": "1,375" in t3 or "1375" in t3, "3 March": "3 March" in t3 or "3rd March" in t3, "Larkspur": "Larkspur" in t3})
    # their argument + best & worst on this session
    d = post("devil", "/lex/devil-advocate", json={"session_id": SID, "language": "en-GB", "country": "GB"})
    print("Their argument:", str(d.get("devil_advocate") or d)[:600])
    d = post("ladder", "/lex/outcome-ladder", json={"session_id": SID, "language": "en-GB", "country": "GB"})
    print("Best/worst:", json.dumps(d)[:700])
if which in ("all", "tools"):
    d = post("practice", "/lex/practice", json={"session_id": f"{SID}-p", "role": "prosecutor", "message": "I'm ready to begin.",
                                                "language": "en-GB", "country": "GB", "facts": "Fictional: accused of taking a bicycle from outside a library in Swindon."})
    print("Trainer:", json.dumps(d)[:600])
    d = post("letter", "/letters/generate", json={"template_id": "deposit_return", "your_name": "TEST_Zara Pemberton-Quill", "recipient": "Fictional Landlord Ltd",
                                                 "facts": "Fictional: £1,375 deposit not returned after move-out on 3 March 2026, no check-out report."})
    print("Letter:", json.dumps(d)[:600])
    contract = ("TENANCY AGREEMENT (FICTIONAL TEST)\n1. The Tenant shall pay rent of £950 per month.\n2. The Landlord may enter the property at any time without notice.\n"
                "3. The deposit of £2,000 is non-refundable.\n4. The Tenant is liable for all repairs including structural repairs.\n5. Term: 12 months from 1 May 2026.\n")
    d = post("contract", "/contract/analyze", files={"file": ("TEST_contract.txt", contract.encode(), "text/plain")}, data={"language": "en-GB", "country": "GB"})
    print("Contract (raw upload, expected privacy hold):", json.dumps(d)[:300])
if which in ("all", "tools", "contract"):
    contract = ("TENANCY AGREEMENT (FICTIONAL TEST)\n1. The Tenant shall pay rent of £950 per month.\n2. The Landlord may enter the property at any time without notice.\n"
                "3. The deposit of £2,000 is non-refundable.\n4. The Tenant is liable for all repairs including structural repairs.\n5. Term: 12 months from 1 May 2026.\n")
    body = b"[Text extracted on the customer's device]\n" + contract.encode()
    d = post("contract-device", "/contract/analyze", headers={**H, "x-aa-device-text": "1"}, files={"file": ("contract.txt", body, "text/plain")}, data={"language": "en-GB", "country": "GB"})
    print("Contract (device text):", json.dumps(d)[:900])
    d = post("emergency", "/emergency/rights", json={"language": "en-GB", "country": "GB", "note": "Fictional test: stopped by police in the street"})
    print("Emergency:", json.dumps(d)[:600])
