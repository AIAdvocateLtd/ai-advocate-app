"""Deletion-record isolation and backup restoration (fictional accounts, separate scratch database, in-memory store)."""
import asyncio, json, os, sys, uuid
import pytest
from cryptography.fernet import Fernet
from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402
import account_erasure as A  # noqa: E402


class MemStore:
    def __init__(self): self.objs = {}
    def get(self, k):
        if k not in self.objs: raise RuntimeError("404 not found")
        return self.objs[k]
    def put(self, k, b): self.objs[k] = b


def run(c): return asyncio.get_event_loop().run_until_complete(c)


@pytest.fixture()
def env(monkeypatch):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"] + "_ledger_test"]
    run(db.client.drop_database(db.name))
    store = MemStore()
    monkeypatch.setattr(A, "_offsite", lambda: store)
    monkeypatch.delenv("DELETION_LEDGER_KEY", raising=False)
    yield db, store
    run(db.client.drop_database(db.name))


def _uid(): return "fict-" + uuid.uuid4().hex[:12]


@pytest.mark.parametrize("environment", ["production", "preview"])
def test_foreign_records_quarantined_or_removed(env, monkeypatch, environment):
    db, store = env
    monkeypatch.setattr(A, "ENV", environment)
    mine, foreign = _uid(), _uid()
    run(db.users.insert_one({"id": mine, "deleted": True, "email": f"deleted-{mine}@ai-advocate.local", "deletion": {"status": "complete"}}))
    run(db.deletion_ledger.insert_one({"kind": "account", "id": mine, "at": A._now()}))
    run(db.deletion_ledger.insert_one({"kind": "account", "id": foreign, "at": A._now(), "restored_from": "offsite"}))
    out = run(A.reconcile_accounts(db, "s"))
    f = run(db.deletion_ledger.find_one({"id": foreign}))
    if environment == "production":
        assert f["quarantined"] == "other_environment" and f["quarantine_note"] == "Other environment — ignored"
    else:
        assert f is None
    assert not run(A.is_erased(db, foreign)) and run(A.is_erased(db, mine))  # genuine record preserved
    doc = json.loads(Fernet(run(db.app_settings.find_one({"_id": "deletion_ledger_key"}))["key"]).decrypt(store.objs[A.LEDGER_OBJECT]))
    assert doc["env"] == environment and set(doc["accounts"]) == {mine}  # own copy holds only this environment's IDs
    assert out["offsite_ok"] and A.LEGACY_OBJECT not in store.objs or environment == "production"


def test_copy_from_other_environment_rejected(env, monkeypatch):
    db, store = env
    monkeypatch.setattr(A, "ENV", "production")
    run(db.app_settings.insert_one({"_id": "deletion_ledger_isolated", "at": A._now()}))
    stranger = _uid()  # written with another environment's key: cannot be read or forged
    store.objs[A.LEDGER_OBJECT] = Fernet(Fernet.generate_key()).encrypt(json.dumps({"env": "production", "accounts": {stranger: A._now()}}).encode())
    r = run(A.sync_offsite(db))
    assert not r["ok"] and r["reason"] == "copy not written by this environment"
    assert not run(A.is_erased(db, stranger))
    st = run(A.sync_status(db))
    assert st["status"] == "error" and st["warning"] and "stranger" not in json.dumps(st)
    k = run(db.app_settings.find_one({"_id": "deletion_ledger_key"}))["key"]  # right key, wrong environment label
    store.objs[A.LEDGER_OBJECT] = Fernet(k).encrypt(json.dumps({"env": "preview", "accounts": {stranger: A._now()}}).encode())
    assert run(A.sync_offsite(db))["reason"] == "copy labelled with another environment" and not run(A.is_erased(db, stranger))


def test_backup_restore_re_erases_from_own_copy(env, monkeypatch):
    db, store = env
    monkeypatch.setattr(A, "ENV", "production")
    run(A.reconcile_accounts(db, "s"))  # startup run (one-off isolation) happens before any new deletion
    uid = _uid()
    run(db.users.insert_one({"id": uid, "email": "fictional.restore@example.test", "account_class": "test"}))
    run(db.conversations.insert_one({"user_id": uid, "id": "c1"}))
    run(A.erase_user(db, uid, "fictional.restore@example.test", "s"))
    assert run(db.users.find_one({"id": uid}))["account_class"] == "test"  # class kept for cost reporting
    # simulated restore of an older backup: account, data and ledger entry are back to before the deletion
    run(db.users.replace_one({"id": uid}, {"id": uid, "email": "fictional.restore@example.test"}))
    run(db.conversations.insert_one({"user_id": uid, "id": "c2"}))
    run(db.deletion_ledger.delete_many({"kind": "account"}))
    out = run(A.reconcile_accounts(db, "s"))
    assert out["re_erased"] == 1 and not run(db.conversations.find_one({"user_id": uid}))
    st = run(A.sync_status(db))
    assert st["status"] == "ok" and not st["warning"] and st["environment"] == "production" and st["record_count"] == 1
