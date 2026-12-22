import os,sys,asyncio,uuid
from datetime import datetime,timezone,timedelta
from dotenv import load_dotenv; load_dotenv('/app/backend/.env')
from motor.motor_asyncio import AsyncIOMotorClient
db=AsyncIOMotorClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
async def m():
    if sys.argv[1]=="create":
        now=datetime.now(timezone.utc); cid="TEST_iter99_"+uuid.uuid4().hex[:8]
        await db.statutory_cases.insert_one({"id":cid,"subscription_id":"sub_TEST_iter99_fake","user_id":"TEST_iter99_user","email":"test_iter99_fictional@example.com",
          "at":now.isoformat(),"cancelled_at":now.isoformat(),"refund_due_by":(now+timedelta(days=14)).isoformat(),"channel":"in_app",
          "facts":{"statutory_refund_gbp":18.56,"calculation":"£19.99 paid less £1.43 for 2 of 28 days used","in_window":True},"status":"pending",
          "reason":"TEST fictional case"})
        print(cid)
    elif sys.argv[1]=="show":
        print(await db.statutory_cases.find_one({"id":sys.argv[2]},{"_id":0,"status":1,"note":1}))
    else:
        r=await db.statutory_cases.delete_one({"id":sys.argv[2]}); print("deleted",r.deleted_count)
        r=await db.subscription_audit.delete_many({"details.case_id":sys.argv[2]}); print("audit deleted",r.deleted_count)
asyncio.run(m())
