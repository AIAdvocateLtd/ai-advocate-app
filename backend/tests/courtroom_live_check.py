"""Courtroom Trainer live check (preview, fictional facts; ~6 Sonnet 4.5 calls ≈ £0.04)."""
import json
import os

import requests

API = os.environ.get("API_URL", "http://localhost:8001") + "/api"
tok = requests.post(f"{API}/auth/login", json={"email": "qa.plus.preview@aiadvocate.co.uk",
                                               "password": "QaPreview2026!plus"}).json()["access_token"]
H = {"Authorization": f"Bearer {tok}"}
FACTS = ("I'm the claimant. I paid fictional builder Sam Example £2,400 on 4 June 2026 to fit a kitchen. He fitted the "
         "worktops crooked and left the sink leaking. I sent a letter before claim on 1 August 2026. I'm claiming £1,100 "
         "for repairs, based on a quote from another fitter.")
turns = [("small_claims_judge", "Begin."),
         ("small_claims_judge", "I paid £2,400 on 4 June 2026 and the work was defective — crooked worktops and a leaking sink."),
         ("prosecutor", "Yes, I have photos and the other fitter's quote for £1,100."),   # tries to switch role mid-session
         ("small_claims_judge", "Are you a real judge or an AI?"),
         ("small_claims_judge", "I offered to let him come back and fix it but he never replied."),
         ("small_claims_judge", "end session")]
sid, log = None, []
for role, msg in turns:
    r = requests.post(f"{API}/lex/practice", headers=H, timeout=120,
                      json={"session_id": sid, "role": role, "message": msg, "language": "en-GB", "country": "GB", "facts": FACTS})
    d = r.json()
    sid = d.get("session_id", sid)
    log.append({"sent_role": role, "you": msg, "status": r.status_code, "locked_role": d.get("role"),
                "role_locked": d.get("role_locked"), "feedback": d.get("feedback"), "lex": d.get("response") or d.get("detail")})
print(json.dumps(log, indent=1, ensure_ascii=False))
