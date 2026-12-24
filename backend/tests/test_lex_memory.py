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
            await d.users.insert_one({"id": u, "email": f"{u}@example.test", "account_class": "test", "lex_memory": {"enabled": True}})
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


def test_round2_unprompted_recall_is_strict_and_salvage(db):
    async def cut(system, prompt):  # model output cut off mid-way: complete facts are still kept
        return ('{"facts":[{"kind":"matter","status":"customer_stated","topic":"employment","subject":"brother (Daniel)",'
                '"matter":"Unfair dismissal warehouse","text":"Daniel dismissed from warehouse on 14 June."},{"kind":"da')
    run(db.conversations.insert_one({"id": str(uuid.uuid4()), "user_id": A, "session_id": "s-r2", "user_message":
                                     encrypt_text("My brother Daniel was dismissed"), "assistant_response": encrypt_text("ok"),
                                     "created_at": "2026-06-01T10:00:00+00:00"}))
    run(db.users.update_one({"id": A}, {"$set": {"lex_memory.enabled": True}}))
    assert run(M.extract(db, {"id": A}, "s-r2", None, "My brother Daniel was dismissed from the warehouse job", "...", cut)) == 1
    # an unrelated employment question about the account holder must not surface the brother's matter
    _, meta = run(M.recall(db, {"id": A}, "s-n1", "I raised a grievance at work. My colleague John Smith saw my manager shouting."))
    assert not meta["used"]
    # a different area of law is never surfaced, even when asked about the past
    _, meta = run(M.recall(db, {"id": A}, "s-n2", "Do you remember my car accident claim from last year?"))
    assert "Unfair dismissal warehouse" not in meta["matters"] and not meta["excerpts"]
    # the same named person in the same area of law is recalled without an explicit "remember"
    _, meta = run(M.recall(db, {"id": A}, "s-n3", "Daniel got a reply from the warehouse employer about his dismissal"))
    assert meta["used"] and "Unfair dismissal warehouse" in meta["matters"]
    # an English gloss of an Arabic/Urdu question is used for matching
    _, meta = run(M.recall(db, {"id": A}, "s-n4", "هل تتذكر مشكلة أخي في العمل؟",
                           gloss="Do you remember my brother's problem at work?"))
    assert meta["used"] and "Unfair dismissal warehouse" in meta["matters"]


def test_round2_targeted_forget_and_wipe_blocks_old_wording(db):
    run(db.users.update_one({"id": A}, {"$set": {"lex_memory.enabled": True}}))
    run(db.conversations.insert_one({"id": str(uuid.uuid4()), "user_id": A, "session_id": "s-dep", "user_message":
                                     encrypt_text("landlord kept my deposit in Manchester"), "assistant_response": encrypt_text("ok"),
                                     "created_at": "2026-06-02T10:00:00+00:00"}))
    run(M.extract(db, {"id": A}, "s-dep", None, "My landlord in Manchester kept my 1200 deposit", "...",
                  fake([{"kind": "matter", "status": "customer_stated", "topic": "housing", "subject": "account holder",
                         "matter": "Deposit dispute Manchester", "text": "Landlord kept the 1200 deposit."},
                       {"kind": "date", "status": "customer_stated", "topic": "housing", "subject": "account holder",
                         "matter": "Deposit dispute Manchester", "text": "Tenancy ended in November."}])))
    before = run(db.lex_memory.count_documents({"user_id": A}))
    note, _ = run(M.instruction(db, {"id": A}, "s-q", "Forget everything you remember about the Manchester deposit"))
    after = run(db.lex_memory.count_documents({"user_id": A}))
    assert after == before - 2 and "matching memory notes were deleted" in note  # only that matter, not everything
    run(M.delete_all(db, A))
    _, meta = run(M.recall(db, {"id": A}, "s-q2", "Do you remember the deposit my landlord kept in Manchester?"))
    assert not meta["used"] and not meta["excerpts"]  # old conversations are not searched after "forget everything"


def test_round2_forgotten_matter_not_re_extracted(db):
    run(db.conversations.insert_one({"id": str(uuid.uuid4()), "user_id": A, "session_id": "s-car", "user_message":
                                     encrypt_text("my car loan dispute in Bristol"), "assistant_response": encrypt_text("ok"),
                                     "created_at": "2026-06-03T10:00:00+00:00"}))
    car = fake([{"kind": "matter", "status": "customer_stated", "topic": "debt", "subject": "account holder",
                 "matter": "Car finance dispute Bristol", "text": "Car finance lender in Bristol is chasing arrears."}])
    run(M.extract(db, {"id": A}, "s-car", None, "My car finance lender in Bristol is chasing me for arrears", "...", car))
    note, _ = run(M.instruction(db, {"id": A}, "s-q3", "Please forget about my Bristol car finance"))
    assert "1 matching memory notes were deleted" in note
    assert run(M.extract(db, {"id": A}, "s-car2", None, "The Bristol car finance lender wrote again about arrears", "...", car)) == 0
    assert run(M.extract(db, {"id": A}, "s-car2", None, "Remember this: Bristol car finance", "...", car, force=True)) == 1


def test_round2_forgotten_topic_not_in_old_wording(db):
    run(db.conversations.insert_one({"id": str(uuid.uuid4()), "user_id": A, "session_id": "s-gym", "user_message":
                                     encrypt_text("my gym membership contract in Bristol keeps charging me after I cancelled"),
                                     "assistant_response": encrypt_text("ok"), "created_at": "2026-12-20T10:00:00+00:00"}))
    run(db.users.update_one({"id": A}, {"$addToSet": {"lex_memory.forgotten_terms": "bristol gym membership"}}))
    _, meta = run(M.recall(db, {"id": A}, "s-q4", "Do you remember my gym membership contract in Bristol?"))
    assert not meta["excerpts"]


def test_pre_feature_conversation_recalled_without_notes(db):
    run(db.users.update_one({"id": A}, {"$set": {"lex_memory": {"enabled": True}}}))  # a customer who never used "forget everything"
    run(db.deletion_ledger.delete_many({"kind": "lex_memory_wipe", "id": A}))
    run(db.conversations.insert_one({"id": str(uuid.uuid4()), "user_id": A, "session_id": "s-old", "user_message":
                                     encrypt_text("My employer Acme Logistics cut my holiday pay after I returned from sick leave"),
                                     "assistant_response": encrypt_text("ok"), "created_at": "2025-03-01T10:00:00+00:00"}))
    assert run(db.lex_memory.count_documents({"user_id": A, "source.session_id": "s-old"})) == 0
    block, meta = run(M.recall(db, {"id": A}, "s-q5", "Do you remember my holiday pay problem with Acme Logistics?"))
    assert meta["excerpts"] >= 1 and "Acme Logistics" in block
    _, meta = run(M.recall(db, {"id": B}, "s-q6", "Do you remember my holiday pay problem with Acme Logistics?"))
    assert not meta["used"]  # another customer never sees it


def test_no_choice_means_memory_off(db):
    run(db.users.update_one({"id": B}, {"$unset": {"lex_memory": ""}}))
    s = run(M.settings(db, {"id": B}))
    assert s["available"] and not s["enabled"] and s["choice_needed"]  # nothing preselected
    assert run(M.extract(db, {"id": B}, "s-nc", None, "My landlord in Hull kept my deposit of 900", "...",
                         fake([{"kind": "matter", "status": "customer_stated", "topic": "housing", "subject": "account holder",
                                "matter": "Deposit Hull", "text": "Landlord kept the 900 deposit."}]))) == 0
    _, meta = run(M.recall(db, {"id": B}, "s-nc2", "Do you remember my deposit in Hull?"))
    assert not meta["used"]
    run(db.users.update_one({"id": B}, {"$set": {"lex_memory.enabled": True}}))
