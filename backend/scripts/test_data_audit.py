"""Read-only, counts-only audit of test/QA data. Prints aggregates; never prints IDs, emails or content."""
import os, sys, json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pymongo import MongoClient
from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")
import control_centre  # noqa: E402

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
ADMINS = [e.strip().lower() for e in (os.environ.get("ADMIN_EMAILS") or "admin@aiadvocate.co.uk").split(",") if e.strip()]
COLLS = ["conversations", "cases", "case_items", "case_documents", "case_doc_pages", "case_memory", "lex_memory", "lex_uploads",
         "legal_files", "evidence_files", "vault_items", "reminders", "llm_usage", "usage", "practice_sessions", "witness_statements",
         "contract_analyses", "form_drafts", "live_notes", "emergency_events", "topup_grants", "subscription_audit", "p4_events"]
now = datetime.now(timezone.utc).isoformat()

cls_of, out = {}, {"users": Counter(), "why": Counter(), "deleted": Counter(), "comp_active": Counter(), "stripe_id": Counter(),
                   "verified": Counter(), "preview_qa_flag": Counter()}
for u in db.users.find({}, {"_id": 0, "id": 1, "email": 1, "account_class": 1, "account_class_reason": 1, "is_test": 1,
                            "is_demo": 1, "auth_provider": 1, "is_admin": 1, "is_owner": 1, "stripe_customer_id": 1,
                            "full_name": 1, "email_verified": 1, "signup_ip": 1, "created_at": 1, "deleted": 1,
                            "comp_pro_until": 1, "preview_qa": 1, "stripe_subscription_id": 1}):
    c, why = (u.get("account_class"), u.get("account_class_reason")) if u.get("account_class") else control_centre.classify(u, ADMINS)
    cls_of[u["id"]] = c
    out["users"][c] += 1
    out["why"][f"{c}: {why}"] += 1
    out["deleted"][c] += bool(u.get("deleted"))
    out["comp_active"][c] += bool(u.get("comp_pro_until") and str(u["comp_pro_until"]) > now)
    out["stripe_id"][c] += bool(u.get("stripe_customer_id"))
    out["verified"][c] += u.get("email_verified") is True
    out["preview_qa_flag"][c] += bool(u.get("preview_qa"))

recs, orphans = defaultdict(Counter), Counter()
for col in COLLS:
    for row in db[col].aggregate([{"$group": {"_id": "$user_id", "n": {"$sum": 1}}}]):
        uid = row["_id"]
        if uid is None:
            continue
        if uid in cls_of:
            recs[col][cls_of[uid]] += row["n"]
        else:
            orphans[col] += row["n"]
cost = Counter()
for row in db.llm_usage.aggregate([{"$group": {"_id": "$user_id", "gbp": {"$sum": "$cost_gbp"}}}]):
    cost[cls_of.get(row["_id"], "orphan/none")] += row["gbp"] or 0
print(json.dumps({"users": out["users"], "deleted": out["deleted"], "comp_active": out["comp_active"],
                  "stripe_customer_id": out["stripe_id"], "verified": out["verified"], "preview_qa_flag": out["preview_qa_flag"],
                  "classification_reasons": dict(out["why"].most_common(25)),
                  "records_by_class": {k: dict(v) for k, v in recs.items()}, "orphan_records": dict(orphans),
                  "llm_cost_gbp_by_class": {k: round(v, 2) for k, v in cost.items()},
                  "pending_comp_grants": db.pending_comp_grants.count_documents({}),
                  "p4_link_audit": db.p4_link_audit.count_documents({}), "deletion_ledger": dict(Counter(
                      r.get("kind") for r in db.deletion_ledger.find({}, {"kind": 1})))}, indent=1, default=str))
