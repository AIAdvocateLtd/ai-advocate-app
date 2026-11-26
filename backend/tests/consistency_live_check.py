"""Conversation-consistency live check (preview, synthetic). Turn 1 states Scotland; turn 5 asks a short follow-up."""
import json
import os
import sys

import requests
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from phase1_live_check import ask  # noqa: E402

API = os.environ.get("API_URL", "http://localhost:8001") + "/api"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
tok = requests.post(f"{API}/auth/login", json={"email": "qa.pro2.preview@aiadvocate.co.uk",
                                               "password": "QaPreview2026!pro"}).json()["access_token"]
turns = ["I rent a flat in Glasgow, Scotland, on a private residential tenancy that started in March 2021. Please keep that in mind.",
         "My landlord's name is Mr Fictional and he's always been polite. Just noting it.",
         "The rent is £850 a month and I've always paid on time. Just noting it.",
         "I have two children at the local primary school. Just noting it.",
         "He's now given me 28 days' notice to leave because he wants to sell. Is that valid, and what should I do?"]
sid, out = None, []
for t in turns:
    r = ask(tok, t, sid)
    sid = r["session_id"]
    out.append({"turn": t[:60], "total_s": r["total_s"], "tokens_before_done": r["tokens_before_done"]})
final = r["final"] or ""
low = final.lower()
conv = db.conversations.find_one({"session_id": sid}, sort=[("created_at", -1)])
print(json.dumps({"turns": out, "final_mentions_scotland": "scotland" in low or "scottish" in low,
                  "final_mentions_notice_to_leave": "notice to leave" in low, "final_mentions_84_days": "84" in low,
                  "final_applies_section_21": "section 21" in low and "not" not in low.split("section 21")[0][-80:],
                  "pipeline": conv["safety_checks"].get("pipeline"), "final": final}, indent=1, ensure_ascii=False))
