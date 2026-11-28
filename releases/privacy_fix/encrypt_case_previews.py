"""Remediation for plaintext copies of encrypted chat/transcript/witness text in case_items.preview.
DRY RUN by default (counts only, prints no content). Run with --apply ONLY after owner approval, per environment.
Idempotent: already-encrypted values (enc: prefix) are skipped. No records are deleted.
--only-synthetic limits --apply to records owned by @advocate.app test accounts.
Verification without exposing text: each value is decrypted straight after writing and its SHA-256 compared with the
SHA-256 of the original; only counts are printed. Recovery: values stay decryptable with the existing data key
(see /app/memory/KEY_RECOVERY.md); take the normal database backup before --apply in production."""
import hashlib
import os
import sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from pymongo import MongoClient
import app_crypto

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
q = {"$or": [{"item_type": {"$in": ["chat", "video", "audio"]}}, {"kind": "witness_statement"}],
     "preview": {"$exists": True, "$nin": ["", None], "$not": {"$regex": "^enc:"}}}
if "--only-synthetic" in sys.argv:
    test_ids = [u["id"] for u in db.users.find({"email": {"$regex": r"@advocate\.app$"}}, {"id": 1})]
    q["user_id"] = {"$in": test_ids}
n = db.case_items.count_documents(q)
print(f"plaintext previews to encrypt: {n}")
if "--apply" in sys.argv and n:
    assert app_crypto.is_enabled(), "AA_DATA_KEY missing"
    done = bad = 0
    sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
    for it in db.case_items.find(q, {"_id": 1, "preview": 1}):
        enc = app_crypto.encrypt_text(it["preview"])
        if app_crypto.decrypt_text(enc) is None or sha(app_crypto.decrypt_text(enc)) != sha(it["preview"]):
            bad += 1
            continue
        db.case_items.update_one({"_id": it["_id"], "preview": it["preview"]}, {"$set": {"preview": enc}})
        done += 1
    print(f"encrypted and verified: {done}; skipped (verification failed, left unchanged): {bad}")
    print(f"plaintext remaining: {db.case_items.count_documents(q)}")
