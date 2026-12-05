# Iteration 87: Customer Support everyday vs development feedback split + auto-activated flags (live preview API)
import os, uuid, asyncio
from datetime import datetime, timezone
import pytest, requests
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
ADMIN = {"email": "admin@aiadvocate.co.uk", "password": "AdminLex2026!"}

SUF = uuid.uuid4().hex[:8]
U_TEST, U_CUST, U_GONE = f"zz-test-u-test-{SUF}", f"zz-test-u-cust-{SUF}", f"zz-test-u-gone-{SUF}"
F_TEST, F_CUST, F_GONE = f"zz-test-fb-test-{SUF}", f"zz-test-fb-cust-{SUF}", f"zz-test-fb-gone-{SUF}"


_LOOP = asyncio.new_event_loop()


def _db():
    return AsyncIOMotorClient(os.environ["MONGO_URL"], io_loop=_LOOP)[os.environ["DB_NAME"]]


def _run(coro):
    return _LOOP.run_until_complete(coro)


@pytest.fixture(scope="module")
def admin_h():
    r = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN, timeout=30)
    if r.status_code != 200 or "access_token" not in r.json():
        pytest.skip(f"admin login failed {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module", autouse=True)
def synthetic_rows():
    now = datetime.now(timezone.utc).isoformat()

    async def setup():
        db = _db()
        await db.users.insert_many([
            {"id": U_TEST, "email": f"TEST_dev_{SUF}@advocate.app", "account_class": "test", "created_at": now},
            {"id": U_CUST, "email": f"TEST_cust_{SUF}@advocate.app", "account_class": "customer", "created_at": now}])
        await db.feedback.insert_many([
            {"id": F_TEST, "user_id": U_TEST, "rating": "down", "comment": "TEST_dev", "surface": "lex_chat", "created_at": now, "resolved_at": None},
            {"id": F_CUST, "user_id": U_CUST, "rating": "down", "comment": "TEST_cust", "surface": "lex_chat", "created_at": now, "resolved_at": None},
            {"id": F_GONE, "user_id": U_GONE, "rating": "down", "comment": "TEST_gone", "surface": "lex_chat", "created_at": now, "resolved_at": None}])

    async def teardown():
        db = _db()
        await db.feedback.delete_many({"id": {"$in": [F_TEST, F_CUST, F_GONE]}})
        await db.users.delete_many({"id": {"$in": [U_TEST, U_CUST]}})

    _run(setup())
    yield
    _run(teardown())


def _ids(h, scope=None):
    url = f"{BASE_URL}/api/admin/control/support" + (f"?scope={scope}" if scope else "")
    r = requests.get(url, headers=h, timeout=30)
    assert r.status_code == 200, r.text
    return {x["id"]: x for x in r.json()["lex_reports"]}


def test_everyday_excludes_test_and_keeps_customer_and_deleted(admin_h):
    ev = _ids(admin_h)
    assert F_TEST not in ev
    assert F_CUST in ev and ev[F_CUST]["reporter"] == "customer"
    assert F_GONE in ev and ev[F_GONE]["reporter"] == "account_deleted"
    # no development-class reporters at all in the everyday view
    assert all(x["reporter"] != "development" for x in ev.values())


def test_development_scope_has_only_dev(admin_h):
    dv = _ids(admin_h, "development")
    assert F_TEST in dv and dv[F_TEST]["reporter"] == "development"
    assert F_CUST not in dv and F_GONE not in dv


def test_is_test_flag_counts_as_development(admin_h):
    _run(_db().users.update_one({"id": U_CUST}, {"$set": {"is_test": True}}))
    try:
        assert F_CUST in _ids(admin_h, "development")
        assert F_CUST not in _ids(admin_h)
    finally:
        _run(_db().users.update_one({"id": U_CUST}, {"$unset": {"is_test": ""}}))


def test_invalid_scope_rejected(admin_h):
    r = requests.get(f"{BASE_URL}/api/admin/control/support?scope=all", headers=admin_h, timeout=30)
    assert r.status_code == 422


def test_support_requires_admin():
    r = requests.get(f"{BASE_URL}/api/admin/control/support", timeout=30)
    assert r.status_code in (401, 403)


def test_privacy_guard_flags_on():
    d = requests.get(f"{BASE_URL}/api/privacy/guard", timeout=30).json()
    assert d["extra_languages"] is False and d["device_media"] is True and d["device_voice"] is False
