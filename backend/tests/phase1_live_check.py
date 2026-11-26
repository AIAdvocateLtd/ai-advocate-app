"""Phase 1 live check (preview only, synthetic questions). Usage: python tests/phase1_live_check.py on|off "question" [email] [password]"""
import json
import os
import sys
import time

import requests
from pymongo import MongoClient

API = os.environ.get("API_URL", "http://localhost:8001") + "/api"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def set_flag(on: bool):
    db.app_flags.update_one({"_id": "lex_phase1"}, {"$set": {"enabled": on}}, upsert=True)


def ask(token: str, message: str, session_id=None, category="ask_lex"):
    t0 = time.monotonic()
    r = requests.post(f"{API}/lex/chat/stream", headers={"Authorization": f"Bearer {token}"}, stream=True, timeout=300,
                      json={"message": message, "session_id": session_id, "language": "en-GB", "country": "GB",
                            "category": category, "deep_think": False, "auto_detect": False})
    first_token_at, tokens, done, meta, pings = None, [], None, None, 0
    for raw in r.iter_lines(decode_unicode=True):
        if not raw:
            continue
        if raw.startswith(":"):
            pings += 1
            continue
        ev = json.loads(raw[5:].strip())
        if ev["type"] == "meta":
            meta = ev
        elif ev["type"] == "token":
            first_token_at = first_token_at or time.monotonic() - t0
            tokens.append(ev["text"])
        elif ev["type"] == "done":
            done = ev
    total = time.monotonic() - t0
    return {"session_id": (meta or {}).get("session_id"), "tokens_before_done": len(tokens), "first_token_s": first_token_at,
            "total_s": round(total, 1), "keepalives": pings, "final": (done or {}).get("full_text"),
            "streamed_text_differs": bool(tokens) and "".join(tokens) != (done or {}).get("full_text")}


if __name__ == "__main__":
    mode, question = sys.argv[1], sys.argv[2]
    email = sys.argv[3] if len(sys.argv) > 3 else "qa.pro.preview@aiadvocate.co.uk"
    pw = sys.argv[4] if len(sys.argv) > 4 else "QaPreview2026!pro"
    set_flag(mode == "on")
    time.sleep(31)  # flag cache
    tok = requests.post(f"{API}/auth/login", json={"email": email, "password": pw}).json()["access_token"]
    out = ask(tok, question)
    conv = db.conversations.find_one({"session_id": out["session_id"]}, sort=[("created_at", -1)])
    out["pipeline"] = (conv or {}).get("safety_checks", {}).get("pipeline")
    out["model"] = (conv or {}).get("model_used")
    print(json.dumps(out, indent=1, ensure_ascii=False))
