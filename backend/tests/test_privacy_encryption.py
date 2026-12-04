"""At-rest encryption of case-file notes/titles and Solicitor Sanity Check content; administrators see metadata only."""
import asyncio
import os
import pathlib
import re

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(pathlib.Path(__file__).resolve().parents[1] / ".env")
from app_crypto import PREFIX, is_enabled  # noqa: E402
from enc_fields import EncryptedFields  # noqa: E402


def _run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


def test_encryption_is_configured():
    assert is_enabled()


def test_writes_are_encrypted_reads_are_transparent_and_legacy_is_migrated_without_loss():
    async def go():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        raw = db.get_collection("zz_test_enc_fields")
        col = EncryptedFields(raw, ("title", "preview"))
        await raw.delete_many({"id": {"$in": ["legacy", "new"]}})  # synthetic test rows only
        legacy = {"id": "legacy", "title": "Synthetic legacy title — café", "preview": "Synthetic preview " * 30}
        await raw.insert_one(dict(legacy))
        await col.insert_one({"id": "new", "title": "Synthetic new title", "preview": "", "kind": "note"})
        await col.update_one({"id": "new"}, {"$set": {"preview": "Synthetic updated preview"}})
        stored = await raw.find_one({"id": "new"})
        assert stored["title"].startswith(PREFIX) and stored["preview"].startswith(PREFIX) and stored["kind"] == "note"
        assert (await col.find_one({"id": "legacy"}, {"_id": 0}))["title"] == legacy["title"]  # legacy reads before migration
        assert (await col.migrate())["encrypted"] == 1 and (await col.migrate())["encrypted"] == 0  # idempotent
        assert (await raw.find_one({"id": "legacy"}))["title"].startswith(PREFIX)
        rows = [d async for d in col.find({}, {"_id": 0}).sort("id", 1)]
        assert rows[0]["title"] == legacy["title"] and rows[0]["preview"] == legacy["preview"]  # nothing lost
        assert rows[1]["preview"] == "Synthetic updated preview"
        assert (await col.find({}, {"_id": 0}).sort("id", -1).limit(1).to_list(5))[0]["id"] == "new"
        await raw.delete_many({"id": {"$in": ["legacy", "new"]}})
    _run(go())


def test_server_wraps_both_collections_and_admin_list_is_metadata_only():
    src = (pathlib.Path(__file__).resolve().parents[1] / "server.py").read_text(encoding="utf-8")
    assert 'db.case_items = EncryptedFields(db.case_items, ("title", "preview", "filename"))' in src
    assert re.search(r'db\.sanity_checks = EncryptedFields\(db\.sanity_checks, \("question", "lex_answer", "user_notes", '
                     r'"firm_response_text", "firm_additional_concerns"\)\)', src)
    block = src[src.index('@api_router.get("/admin/sanity-checks")'):src.index('@api_router.get("/admin/stripe-price-audit")')]
    for field in ("question", "lex_answer", "user_notes", "firm_response_text", "user_email", "user_name"):
        assert f'"{field}"' not in block
