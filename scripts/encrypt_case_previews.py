"""Remediation for plaintext copies of encrypted chat/transcript/witness text in case_items.preview.
DRY RUN by default (counts only, prints no content). Run with --apply ONLY after owner approval, per environment.
Idempotent: already-encrypted values (enc: prefix) are skipped. No records are deleted."""
import os, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from pymongo import MongoClient
import app_crypto

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
q = {"$or": [{"item_type": {"$in": ["chat", "video", "audio"]}}, {"kind": "witness_statement"}],
     "preview": {"$exists": True, "$nin": ["", None], "$not": {"$regex": "^enc:"}}}
n = db.case_items.count_documents(q)
print(f"plaintext previews to encrypt: {n}")
if "--apply" in sys.argv and n:
    assert app_crypto.is_enabled(), "AA_DATA_KEY missing"
    done = 0
    for it in db.case_items.find(q, {"_id": 1, "preview": 1}):
        db.case_items.update_one({"_id": it["_id"], "preview": it["preview"]},
                                 {"$set": {"preview": app_crypto.encrypt_text(it["preview"])}})
        done += 1
    print(f"encrypted: {done}")
