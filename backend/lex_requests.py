"""Lex request lifecycle (pending -> completed / failed / interrupted) so a dropped or restarted request never stays stuck."""
import hashlib
import uuid
from datetime import datetime, timezone, timedelta

STALE_AFTER = timedelta(minutes=12)  # longer than the longest verified answer; then it is treated as interrupted
REPLAY_WINDOW = timedelta(minutes=3)  # a re-sent identical question just after completion gets the saved answer


def _now():
    return datetime.now(timezone.utc)


def fingerprint(user_id: str, session_id: str, message: str) -> str:
    return hashlib.sha256(f"{user_id}|{session_id}|{(message or '').strip()}".encode()).hexdigest()


async def find_active(db, user_id: str, fp: str):
    """A pending (or just-completed) run of the same question in the same conversation: reuse it, never run or charge again."""
    doc = await db.lex_requests.find_one({"user_id": user_id, "fp": fp}, {"_id": 0}, sort=[("started_at", -1)])
    if not doc:
        return None
    if doc["status"] == "pending" and _now() - datetime.fromisoformat(doc["started_at"]) < STALE_AFTER:
        return doc
    if doc["status"] == "completed" and _now() - datetime.fromisoformat(doc["updated_at"]) < REPLAY_WINDOW:
        return doc
    return None


async def start(db, user_id: str, session_id: str, fp: str, deep_think: bool) -> str:
    rid = str(uuid.uuid4())
    t = _now().isoformat()
    await db.lex_requests.insert_one({"id": rid, "user_id": user_id, "session_id": session_id, "fp": fp,
                                      "status": "pending", "deep_think": bool(deep_think), "refunded": False,
                                      "started_at": t, "updated_at": t})
    return rid


async def finish(db, rid: str, status: str) -> None:
    await db.lex_requests.update_one({"id": rid, "status": "pending"},
                                     {"$set": {"status": status, "updated_at": _now().isoformat()}})


async def _interrupt(db, query: dict, refund) -> int:
    """Marks matching pending runs interrupted and refunds each exactly once (atomic per record)."""
    n = 0
    async for d in db.lex_requests.find({**query, "status": "pending"}, {"_id": 0, "id": 1}):
        r = await db.lex_requests.find_one_and_update(
            {"id": d["id"], "status": "pending"},
            {"$set": {"status": "interrupted", "refunded": True, "updated_at": _now().isoformat()}}, projection={"_id": 0})
        if r:
            await refund(r["user_id"], r.get("deep_think", False))
            n += 1
    return n


async def interrupt_all(db, refund) -> int:
    """At server start nothing is in flight: any run still pending was cut off by a restart."""
    return await _interrupt(db, {}, refund)


async def status(db, user_id: str, rid: str, refund):
    doc = await db.lex_requests.find_one({"id": rid, "user_id": user_id}, {"_id": 0, "fp": 0})
    if doc and doc["status"] == "pending" and _now() - datetime.fromisoformat(doc["started_at"]) > STALE_AFTER:
        await _interrupt(db, {"id": rid}, refund)
        doc = await db.lex_requests.find_one({"id": rid}, {"_id": 0, "fp": 0})
    return doc
