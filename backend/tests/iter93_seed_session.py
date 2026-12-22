# Iter93 helper: insert/remove a fictional 3-turn unlinked chat session for admin to prove /timeline no longer auto-creates cases
import asyncio, os, sys, uuid, datetime
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient

SID = "TEST_iter93_session"

async def main(action):
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    u = await db.users.find_one({"email": "admin@aiadvocate.co.uk"}, {"_id": 0, "id": 1})
    if action == "add":
        now = datetime.datetime.now(datetime.timezone.utc)
        for i in range(3):
            await db.conversations.insert_one({"id": f"TEST_iter93_{i}", "user_id": u["id"], "session_id": SID, "category": "ask_lex",
                "user_message": f"TEST_ fictional question {i}", "assistant_response": "TEST_ fictional answer",
                "created_at": (now + datetime.timedelta(seconds=i)).isoformat(), "linked_case_id": None})
        print("added")
    else:
        r = await db.conversations.delete_many({"user_id": u["id"], "session_id": SID})
        c = await db.case_items.count_documents({"item_id": SID})
        print("deleted", r.deleted_count, "case_items referencing", c)

asyncio.run(main(sys.argv[1]))
