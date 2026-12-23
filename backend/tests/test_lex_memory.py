"""Phase B1 memory safety tests (fictional users, no AI calls)."""
import asyncio, json, os, uuid
import pytest
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
from motor.motor_asyncio import AsyncIOMotorClient
import lex_memory as M
from app_crypto import encrypt_text

A, B = "test-mem-" + uuid.uuid4().hex[:6], "test-mem-" + uuid.uuid4().hex[:6]


def run(coro):
    return asyncio.get_event_loop().run_until_complete(coro)


@pytest.fixture(scope="module")
def db():
    loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
    d = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    async def setup():
        await d.app_flags.update_one({"_id": "lex_memory"}, {"$set": {"enabled": True, "default_on": True}}, upsert=True)
        for u in (A, B):
            await d.users.insert_one({"id": u, "email": f"{u}@example.test", "account_class": "test"})
        for sid, uid, msg in [("s-wife", A, "My wife Amina visa refusal"), ("s-ll1", A, "landlord deposit Flat 3"),
                              ("s-ll2", A, "landlord repairs Flat 9"), ("s-b", B, "my brother employment tribunal")]:
            await d.conversations.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "session_id": sid,
                                              "user_message": encrypt_text(msg), "assistant_response": encrypt_text("ok"),
                                              "created_at": "2026-06-01T10:00:00+00:00"})
    run(setup())
    M._CACHE["at"] = 0
    yield d
    async def teardown():
        for u in (A, B):
            await d.users.delete_many({"id": u}); await d.conversations.delete_many({"user_id": u})
            await d.lex_memory.delete_many({"user_id": u}); await d.deletion_ledger.delete_many({"user_id": u})
            await d.deletion_ledger.delete_many({"id": {"$regex": f"^{u}"}})
    run(teardown())


def fake(facts):
    async def llm(system, prompt):
        return json.dumps({"facts": facts})
    return llm


def test_extract_and_recall_with_relationship(db):
    n = run(M.extract(db, {"id": A}, "s-wife", None, "My wife Amina got a spouse visa refusal dated 3 March 2026", "...",
                      fake([{"kind": "matter", "status": "established", "subject": "wife (Amina)", "matter": "Wife's spouse visa refusal",
                             "text": "Home Office refused Amina's spouse visa extension; letter dated 3 March 2026."},
                            {"kind": "allegation", "status": "other_party_claim", "subject": "wife (Amina)", "matter": "Wife's spouse visa refusal",
                             "text": "Home Office says the financial requirement was not met."}])))
    assert n == 2
    block, meta = run(M.recall(db, {"id": A}, "s-new", "Do you remember the immigration question about my wife?"))
    assert meta["used"] and "Wife's spouse visa refusal" in block and "other side's claim" in block
    assert "never attribute another person's situation" in block


def test_cross_customer_isolation(db):
    block, meta = run(M.recall(db, {"id": B}, "s-x", "Do you remember my wife's visa refusal?"))
    assert "Amina" not in block and not meta["facts"]


def test_ambiguous_matters_ask(db):
    run(M.extract(db, {"id": A}, "s-ll1", None, "landlord kept deposit for Flat 3 Mill Lane", "...",
                  fake([{"kind": "matter", "status": "customer_stated", "subject": "account holder", "matter": "Landlord deposit dispute Flat 3",
                         "text": "Landlord kept the £950 deposit for Flat 3 Mill Lane."}])))
    run(M.extract(db, {"id": A}, "s-ll2", None, "landlord will not do repairs at Flat 9", "...",
                  fake([{"kind": "matter", "status": "customer_stated", "subject": "account holder", "matter": "Landlord repairs dispute Flat 9",
                         "text": "Landlord has not repaired the boiler at Flat 9."}])))
    block, meta = run(M.recall(db, {"id": A}, "s-new2", "Do you remember my landlord dispute?"))
    assert meta["ambiguous"] and "ask one short question" in block


def test_no_memory_is_honest(db):
    block, meta = run(M.recall(db, {"id": A}, "s-new3", "Do you remember my car accident claim?"))
    assert not meta["used"] and "never pretend to remember" in block.lower()


def test_disabled_memory(db):
    run(db.users.update_one({"id": A}, {"$set": {"lex_memory.enabled": False}}))
    block, meta = run(M.recall(db, {"id": A}, "s-new4", "Do you remember my wife's visa?"))
    assert block == "" and not meta["used"]
    assert run(M.extract(db, {"id": A}, "s-wife", None, "My wife has another letter from the Home Office today", "...", fake([{"text": "x"}]))) == 0
    run(db.users.update_one({"id": A}, {"$set": {"lex_memory.enabled": True}}))


def test_source_soft_delete_hides_and_orphan_purge(db):
    run(db.conversations.update_many({"user_id": A, "session_id": "s-ll2"}, {"$set": {"deleted_at": "2026-12-01"}}))
    block, _ = run(M.recall(db, {"id": A}, "s-new5", "Do you remember the boiler repairs at Flat 9 with my landlord?"))
    assert "Flat 9" not in block
    run(db.conversations.delete_many({"user_id": A, "session_id": "s-ll2"}))  # recycle bin purged
    run(M.reapply(db))
    assert run(db.lex_memory.count_documents({"user_id": A, "source.session_id": "s-ll2"})) == 0


def test_delete_one_survives_backup_restore(db):
    r = run(db.lex_memory.find_one({"user_id": A, "source.session_id": "s-ll1"}, {"_id": 0}))
    assert run(M.delete_one(db, A, r["id"]))
    run(db.lex_memory.insert_one(dict(r)))  # simulated restore of an older backup
    run(M.reapply(db))
    assert run(db.lex_memory.count_documents({"id": r["id"]})) == 0


def test_exclusion_survives_restore_and_instruction(db):
    note, _ = run(M.instruction(db, {"id": A}, "s-wife", "Please don't remember this conversation"))
    assert "excluded" in note and run(db.lex_memory.count_documents({"user_id": A, "source.session_id": "s-wife"})) == 0
    run(db.users.update_one({"id": A}, {"$unset": {"lex_memory.excluded_sessions": ""}}))  # restored old user doc
    run(M.reapply(db))
    s = run(M.settings(db, {"id": A}))
    assert "s-wife" in s["excluded_sessions"]
    block, meta = run(M.recall(db, {"id": A}, "s-new6", "Do you remember my wife Amina's visa refusal?"))
    assert "Amina" not in block  # neither notes nor original excerpts from an excluded conversation


def test_delete_all_and_restore(db):
    run(M.extract(db, {"id": A}, "s-ll1", None, "landlord deposit again with new letter today", "...",
                  fake([{"kind": "correspondence", "status": "customer_stated", "subject": "account holder", "matter": "Landlord deposit dispute Flat 3",
                         "text": "Customer received a second letter from the landlord."}])))
    snap = run(db.lex_memory.find({"user_id": A}, {"_id": 0}).to_list(100))
    assert snap
    note, _ = run(M.instruction(db, {"id": A}, "s-x", "Forget everything you know about me"))
    assert "NOT deleted" in note and run(db.lex_memory.count_documents({"user_id": A})) == 0
    assert run(db.conversations.count_documents({"user_id": A})) > 0  # conversations untouched
    run(db.lex_memory.insert_many([dict(x) for x in snap]))
    run(M.reapply(db))
    assert run(db.lex_memory.count_documents({"user_id": A})) == 0
