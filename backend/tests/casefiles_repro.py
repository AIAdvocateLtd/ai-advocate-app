"""Case Files synthetic reproduction (preview, fictional data). Budget-approved ≤ £0.10: makes at most 2 AI calls."""
import io
import json
import os
import time

import requests
from pymongo import MongoClient

API = os.environ.get("API_URL", "http://localhost:8001") + "/api"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
tok = requests.post(f"{API}/auth/login", json={"email": "qa.pro.preview@aiadvocate.co.uk",
                                               "password": "QaPreview2026!pro"}).json()["access_token"]
H = {"Authorization": f"Bearer {tok}"}
out, made = {}, []


def case(name):
    c = requests.post(f"{API}/cases", headers=H, json={"name": name, "category": "property",
                                                     "summary": "SYNTHETIC TEST CASE - fictional tenant v fictional landlord"}).json()
    made.append(c["id"])
    return c["id"]


def attach(cid, i, text):
    requests.post(f"{API}/cases/{cid}/items", headers=H, json={"item_type": "note", "item_id": f"syn-{i}",
                  "title": f"Note {i}", "preview": text, "timestamp_utc": f"2026-0{1 + i % 9}-1{i % 9}T10:00:00Z"})


def summarise(cid):
    t = time.monotonic()
    r = requests.post(f"{API}/cases/{cid}/timeline/summarise", headers=H, timeout=180)
    return {"status": r.status_code, "secs": round(time.monotonic() - t, 1),
            "detail": r.json().get("detail") if r.status_code != 200 else None,
            "keys": sorted(r.json().keys()) if r.status_code == 200 else None}


try:
    # A. no events (free)
    out["A_empty_case"] = summarise(case("SYN empty case"))
    # B. a small case + one fictional uploaded document (1 AI call)
    b = case("SYN deposit dispute")
    for i, t in enumerate(["Tenancy started 1 Feb 2025, deposit £1,200 paid to fictional landlord Mr Fictional.",
                           "Moved out 31 Jan 2026; landlord kept whole deposit claiming carpet damage.",
                           "Emailed landlord 14 Feb 2026 asking which scheme protected the deposit; no reply."]):
        attach(b, i, t)
    doc = io.BytesIO(b"FICTIONAL CHECK-OUT REPORT. Carpet: light wear consistent with 12 months. No damage noted. Signed J. Doe.")
    up = requests.post(f"{API}/cases/{b}/upload-file", headers=H, files={"file": ("checkout.txt", doc, "text/plain")},
                       data={"title": "Check-out report", "description": "Inventory clerk report"})
    out["B_upload_status"] = up.status_code
    stored = db.case_items.find_one({"case_id": b, "title": "Check-out report"}, {"_id": 0})
    out["B_upload_stores_file_text"] = any("No damage noted" in str(v) for v in (stored or {}).values())
    tl = requests.get(f"{API}/cases/{b}/timeline", headers=H).json()
    out["B_timeline_event_count"] = len(tl.get("events", []))
    out["B_timeline_mentions_doc_contents"] = "No damage noted" in json.dumps(tl)
    out["B_summarise"] = summarise(b)
    # C. a large case: 40 detailed events (1 AI call) to test output length vs the 2,500-token cap
    c = case("SYN long disrepair case")
    for i in range(40):
        attach(c, i, f"Event {i}: fictional tenant reported damp/mould in room {i % 4}; fictional landlord replied "
                     f"on day {i}; photos taken; council officer visit booked; letter reference SYN-{i:03d}; "
                     "tenant's child had asthma symptoms; repair promised but not done. " * 2)
    out["C_summarise_40_events"] = summarise(c)
finally:
    for cid in made:
        db.case_items.delete_many({"case_id": cid})
        db.cases.delete_one({"id": cid})
    out["cleanup_cases_deleted"] = len(made)
print(json.dumps(out, indent=1))
