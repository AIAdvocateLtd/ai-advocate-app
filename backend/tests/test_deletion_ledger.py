"""Account deletion ledger: a deleted (fictional) account restored from an old backup is blocked and re-erased."""
import asyncio
import os
import uuid
from datetime import datetime, timezone

import bcrypt
import pytest
import requests
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
API = "http://localhost:8001/api"
PW = "LedgerTest123!"


def _db():
    return AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro) if False else asyncio.run(coro)


def _snapshot(uid, email):
    now = datetime.now(timezone.utc).isoformat()
    user = {"id": uid, "email": email, "password_hash": bcrypt.hashpw(PW.encode(), bcrypt.gensalt(4)).decode(),
            "full_name": "TEST Ledger Person", "email_verified": True, "account_class": "test", "tier": "free",
            "created_at": now}
    conv = {"id": str(uuid.uuid4()), "user_id": uid, "session_id": "s-" + uid, "user_message": "TEST fictional",
            "created_at": now}
    case = {"id": str(uuid.uuid4()), "user_id": uid, "name": "TEST case", "created_at": now}
    return user, conv, case


async def _insert(user, conv, case):
    db = _db()
    await db.users.insert_one(dict(user))
    await db.conversations.insert_one(dict(conv))
    await db.cases.insert_one(dict(case))


def test_deleted_account_cannot_come_back_after_restore():
    uid = str(uuid.uuid4())
    email = f"ledger.{uid[:8]}@example.com"
    user, conv, case = _snapshot(uid, email)
    run(_insert(user, conv, case))  # "backup" taken now
    tok = requests.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=30).json()["access_token"]
    r = requests.delete(f"{API}/users/me", json={"password": PW, "confirm": "DELETE"},
                        headers={"Authorization": f"Bearer {tok}"}, timeout=60)
    assert r.status_code == 200 and r.json()["deleted"]

    async def after_delete():
        db = _db()
        assert await db.deletion_ledger.find_one({"kind": "account", "id": uid})
        assert not await db.conversations.find_one({"user_id": uid})
        # simulate restoring the earlier backup: account + content reappear, ledger entry lost from the database
        await db.users.delete_one({"id": uid})
        await db.deletion_ledger.delete_one({"kind": "account", "id": uid})
    run(after_delete())
    run(_insert(user, conv, case))

    import sys
    sys.path.insert(0, "/app/backend")
    import account_erasure

    async def reconcile():
        rep = await account_erasure.reconcile_accounts(_db(), os.environ["JWT_SECRET"])
        db = _db()
        u = await db.users.find_one({"id": uid}, {"_id": 0})
        return rep, u, await db.conversations.find_one({"user_id": uid}), await db.cases.find_one({"user_id": uid}), \
            await db.deletion_ledger.find_one({"kind": "account", "id": uid})
    rep, u, c1, c2, led = run(reconcile())
    assert rep["offsite_ok"], rep  # off-database copy brought the lost ledger entry back
    assert led is not None
    assert rep["re_erased"] >= 1
    assert u["deleted"] and u["email"].startswith("deleted-") and u["deletion"]["status"] == "complete"
    assert c1 is None and c2 is None
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code in (400, 401)
    r = requests.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    assert r.status_code == 401


def test_restored_account_blocked_before_reconcile():
    uid = str(uuid.uuid4())
    email = f"ledger.{uid[:8]}@example.com"
    user, conv, case = _snapshot(uid, email)
    run(_insert(user, conv, case))
    tok = requests.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=30).json()["access_token"]
    assert requests.delete(f"{API}/users/me", json={"password": PW, "confirm": "DELETE"},
                        headers={"Authorization": f"Bearer {tok}"}, timeout=60).status_code == 200

    async def restore_user_only():
        db = _db()
        await db.users.delete_one({"id": uid})
        await db.users.insert_one(dict(user))  # ledger still present in the database
    run(restore_user_only())
    assert requests.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=30).status_code in (400, 401)
    assert requests.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {tok}"}, timeout=30).status_code == 401

    import sys
    sys.path.insert(0, "/app/backend")
    import account_erasure
    run(account_erasure.reconcile_accounts(_db(), os.environ["JWT_SECRET"]))


def test_new_signup_with_same_email_is_not_blocked():
    """The ledger holds account IDs, not emails: a person may register again later."""
    import sys
    sys.path.insert(0, "/app/backend")
    import account_erasure
    assert not run(account_erasure.is_erased(_db(), str(uuid.uuid4())))
