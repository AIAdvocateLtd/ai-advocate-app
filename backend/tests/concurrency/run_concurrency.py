"""Concurrency + connection-recovery measurements against harness.py (fictional accounts, controlled AI responses)."""
import asyncio
import base64
import glob
import json
import os
import signal
import subprocess
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import httpx
import jwt
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
load_dotenv(os.path.join(HERE, "..", "..", ".env"))
from app_crypto import encrypt_text  # noqa: E402

DBN = "aa_concurrency_test"
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}/api"
assert DBN != os.environ["DB_NAME"] and DBN.startswith("aa_concurrency_test")  # never touches the app's database
db = AsyncIOMotorClient(os.environ["MONGO_URL"])[DBN]
R = {}
proc = None


def start_harness():
    global proc
    env = {**os.environ, "HARNESS_DB": DBN, "HARNESS_PORT": str(PORT)}
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "harness.py")], env=env,
                            stdout=open("/tmp/harness.log", "a"), stderr=subprocess.STDOUT)


async def wait_up():
    async with httpx.AsyncClient() as c:
        for _ in range(120):
            try:
                if (await c.get(f"{BASE}/", timeout=2)).status_code == 200:
                    return
            except Exception:
                pass
            await asyncio.sleep(0.5)
    raise RuntimeError("harness did not start")


def rss_mb():
    with open(f"/proc/{proc.pid}/status") as f:
        for ln in f:
            if ln.startswith("VmRSS"):
                return int(ln.split()[1]) / 1024
    return 0


async def seed():
    await db.client.drop_database(DBN)
    users = {}
    pw = bcrypt.hashpw(b"Fictional-Test-2026!", bcrypt.gensalt()).decode()
    for k in ("alice", "bob", "carol"):
        uid = str(uuid.uuid4())
        await db.users.insert_one({"id": uid, "email": f"{k}.concurrency@example.test", "full_name": f"{k.title()} Fictional",
                                   "password_hash": pw, "email_verified": True, "terms_accepted": True, "country": "GB",
                                   "language": "en-GB", "jurisdiction": "england", "account_class": "test",
                                   "comp_pro_until": "2027-12-31T00:00:00+00:00", "created_at": datetime.now(timezone.utc).isoformat()})
        users[k] = {"id": uid, "tok": jwt.encode({"sub": uid, "email": f"{k}@x", "tv": 0,
                                                  "exp": datetime.now(timezone.utc) + timedelta(hours=2)},
                                                 os.environ["JWT_SECRET"], algorithm="HS256")}
        await db.vault_meta.insert_one({"user_id": uid, "pin_verifier": "x" * 64, "pin_salt": "s", "items_count": 0})
    # Large fictional archive for Alice and Bob: 400 conversation turns + 12 Vault files of 3 MB each
    blob = encrypt_text(base64.b64encode(os.urandom(3 * 1024 * 1024)).decode())
    for k in ("alice", "bob"):
        uid = users[k]["id"]
        await db.conversations.insert_many([{
            "id": str(uuid.uuid4()), "user_id": uid, "session_id": f"s{i // 4}", "category": "ask_lex",
            "user_message": encrypt_text(f"Fictional question {i} about a tenancy deposit " * 20),
            "assistant_response": encrypt_text(f"Fictional answer {i}. Housing Act 2004 s.213. " * 120),
            "created_at": datetime.now(timezone.utc).isoformat()} for i in range(400)])
        await db.vault_items.insert_many([{
            "id": str(uuid.uuid4()), "user_id": uid, "title": f"Fictional evidence {i}", "category": "evidence",
            "file_b64": blob, "file_iv": "iv", "file_mime": "application/pdf", "file_name": f"ev{i}.pdf",
            "file_size_bytes": 3 * 1024 * 1024, "deleted": False, "created_at": datetime.now(timezone.utc).isoformat()}
            for i in range(12)])
    return users


def H(u):
    return {"Authorization": f"Bearer {u['tok']}"}


PROBE = """
import sys, time, httpx
c = httpx.Client()
while True:
    t = time.monotonic()
    try:
        s = c.get(sys.argv[1], timeout=10).status_code
    except Exception:
        s = 0
    print(f"{time.monotonic() - t:.4f} {s}", flush=True)
    time.sleep(0.1)
"""


async def health_probe(stop: asyncio.Event, out: list):
    """Separate process, like the platform's probe: the test client's own work can't distort the timings."""
    p = await asyncio.create_subprocess_exec(sys.executable, "-c", PROBE, f"{BASE}/", stdout=asyncio.subprocess.PIPE)
    async def read():
        async for ln in p.stdout:
            a, b = ln.split()
            out.append((float(a), int(b)))
    rt = asyncio.create_task(read())
    await stop.wait()
    p.kill()
    await p.wait()
    rt.cancel()


async def mem_probe(stop: asyncio.Event, out: list):
    while not stop.is_set():
        out.append((rss_mb(), len(glob.glob("/tmp/aa-archive-*.zip"))))
        await asyncio.sleep(0.25)


async def ask(u, msg, sid=None, drop_after_session=False):
    """Streams one Lex question. Returns timing, events and the request id."""
    t0 = time.monotonic()
    ev = []
    async with httpx.AsyncClient(timeout=120) as c:
        async with c.stream("POST", f"{BASE}/lex/chat/stream", headers=H(u),
                            json={"message": msg, "session_id": sid, "language": "en-GB", "country": "GB", "category": "ask_lex"}) as r:
            if r.status_code != 200:
                return {"status": r.status_code, "body": (await r.aread()).decode()[:200], "secs": time.monotonic() - t0}
            buf = ""
            async for chunk in r.aiter_text():
                buf += chunk
                while "\n\n" in buf:
                    line, buf = buf.split("\n\n", 1)
                    if line.startswith("data:"):
                        p = json.loads(line[5:])
                        ev.append(p)
                        if drop_after_session and p.get("type") == "session":
                            return {"dropped": True, "session_id": p["session_id"], "request_id": p.get("request_id"),
                                    "secs": time.monotonic() - t0}
    done = next((e for e in ev if e.get("type") == "done"), None)
    ses = next((e for e in ev if e.get("type") == "session"), {})
    return {"status": 200, "secs": round(time.monotonic() - t0, 2), "types": [e["type"] for e in ev],
            "session_id": ses.get("session_id"), "request_id": ses.get("request_id"),
            "answer_ok": bool(done and "s.111" in (done.get("full_text") or "")),
            "citations": len((done or {}).get("citations") or []), "deadlines": len((done or {}).get("proposed_reminders") or [])}


async def recover(u, rid, sid, max_s=90):
    """What the app does after a drop: poll the request status, then load the saved answer (no re-send)."""
    t0 = time.monotonic()
    seen = []
    async with httpx.AsyncClient(timeout=10) as c:
        while time.monotonic() - t0 < max_s:
            try:
                st = (await c.get(f"{BASE}/lex/requests/{rid}", headers=H(u))).json()
            except Exception:
                await asyncio.sleep(1)
                continue
            if not seen or seen[-1] != st["status"]:
                seen.append(st["status"])
            if st["status"] != "pending":
                turns = (await c.get(f"{BASE}/lex/sessions/{sid}", headers=H(u))).json() if st["status"] == "completed" else []
                last = turns[-1] if turns else {}
                return {"states": seen, "final": st["status"], "refunded": st.get("refunded"), "secs": round(time.monotonic() - t0, 1),
                        "answer_ok": "s.111" in (last.get("assistant_response") or ""), "citations": len(last.get("citations") or []),
                        "deadlines": len(last.get("proposed_reminders") or [])}
            await asyncio.sleep(1)
    return {"states": seen, "final": "timeout"}


async def lex_usage(uid):
    return sum([d.get("count", 0) async for d in db.usage.find({"user_id": uid, "feature": "lex_chat"})])


async def ai_calls():
    return await db.lex_requests.count_documents({})


async def archive(u, pw="", abort=False):
    t0 = time.monotonic()
    async with httpx.AsyncClient(timeout=180) as c:
        async with c.stream("POST", f"{BASE}/users/me/archive", headers=H(u), json={"password": pw}) as r:
            n = 0
            async for b in r.aiter_bytes():
                n += len(b)
                if abort and n > 64 * 1024:
                    break
    return {"status": r.status_code, "mb": round(n / 1048576, 1), "secs": round(time.monotonic() - t0, 2), "aborted": abort}


async def vault_cycle(u, n=4, mb=8):
    t0 = time.monotonic()
    ids = []
    async with httpx.AsyncClient(timeout=120) as c:
        for i in range(n):
            body = {"title": f"Fictional upload {i}", "category": "evidence", "file_b64": base64.b64encode(os.urandom(mb * 1024 * 1024 * 3 // 4)).decode(),
                    "file_iv": "iv", "file_name": f"up{i}.pdf", "file_size_bytes": mb * 1024 * 1024 * 3 // 4, "client_id": f"c{i}-{u['id'][:6]}"}
            r = await c.post(f"{BASE}/vault/items", headers=H(u), json=body)
            ids.append(r.json().get("id"))
        ok = 0
        for i in ids:
            r = await c.get(f"{BASE}/vault/items/{i}", headers=H(u))
            ok += r.status_code == 200
    return {"uploaded": len([i for i in ids if i]), "downloaded": ok, "secs": round(time.monotonic() - t0, 2)}


def pct(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(len(xs) * p))] * 1000) if xs else None


async def scenario_concurrent(U):
    stop, hp, mp = asyncio.Event(), [], []
    probes = [asyncio.create_task(health_probe(stop, hp)), asyncio.create_task(mem_probe(stop, mp))]
    base_rss = rss_mb()
    u_before = {k: await lex_usage(U[k]["id"]) for k in U}
    t0 = time.monotonic()
    sid_c = str(uuid.uuid4())
    tasks = {
        "archive_alice_pw": archive(U["alice"], "Fictional-Archive-Pass"),
        "archive_bob_plain": archive(U["bob"]),
        "archive_alice_2": archive(U["alice"]),
        "archive_bob_aborted": archive(U["bob"], abort=True),
        "lex_bob_1": ask(U["bob"], "I was dismissed on 1 December 2026. What is my deadline?"),
        "lex_carol_dropped": ask(U["carol"], "I was dismissed on 2 December 2026 without a meeting. What can I do?", sid_c, True),
        "vault_carol": vault_cycle(U["carol"]),
    }
    names = list(tasks)
    res = dict(zip(names, await asyncio.gather(*tasks.values(), return_exceptions=True)))
    # While Carol's dropped request may still run: re-send the identical question (what a phone retry does)
    res["lex_carol_resend"] = await ask(U["carol"], "I was dismissed on 2 December 2026 without a meeting. What can I do?", sid_c)
    d = res["lex_carol_dropped"]
    res["carol_recovery"] = await recover(U["carol"], d["request_id"], d["session_id"]) if isinstance(d, dict) and d.get("request_id") else d
    res["lex_alice_after"] = await ask(U["alice"], "Can my landlord keep my deposit?")
    await asyncio.sleep(1.0)
    stop.set()
    await asyncio.gather(*probes)
    lat = [x for x, _ in hp]
    R["concurrent"] = {
        "wall_secs": round(time.monotonic() - t0, 1),
        "health": {"probes": len(hp), "p50_ms": pct(lat, .5), "p95_ms": pct(lat, .95), "max_ms": pct(lat, 1.0),
                   "over_1s": sum(1 for x in lat if x > 1), "non_200": sum(1 for _, s in hp if s != 200)},
        "memory_mb": {"baseline": round(base_rss), "peak": round(max(m for m, _ in mp)), "end": round(rss_mb())},
        "archive_temp_files": {"peak_during": max(n for _, n in mp), "after": len(glob.glob("/tmp/aa-archive-*.zip"))},
        "results": {k: (str(v) if isinstance(v, Exception) else v) for k, v in res.items()},
        "lex_allowance_used": {k: await lex_usage(U[k]["id"]) - u_before[k] for k in U},
        "lex_runs_recorded": {k: await db.lex_requests.count_documents({"user_id": U[k]["id"]}) for k in U},
    }


async def scenario_restart(U):
    global proc
    u = U["carol"]
    before = await lex_usage(u["id"])
    sid = str(uuid.uuid4())
    d = await ask(u, "SLOWQ I was dismissed on 3 December 2026. Please analyse.", sid, True)
    await asyncio.sleep(3)
    mid = await lex_usage(u["id"])
    proc.send_signal(signal.SIGKILL)  # what a liveness-probe pod kill does
    proc.wait()
    t_kill = time.monotonic()
    start_harness()
    await wait_up()
    rec = await recover(u, d["request_id"], d["session_id"], 30)
    after = await lex_usage(u["id"])
    retry = await ask(u, "SLOWQ I was dismissed on 3 December 2026. Please analyse.", sid)
    R["restart"] = {"restart_secs": round(time.monotonic() - t_kill, 1), "recovery": rec,
                    "allowance": {"before": before, "while_running": mid, "after_restart": after, "after_retry": await lex_usage(u["id"])},
                    "resend_after_restart": {k: retry.get(k) for k in ("status", "answer_ok", "secs")}}


async def scenario_stuck(U):
    u = U["bob"]
    rid = str(uuid.uuid4())
    old = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
    await db.lex_requests.insert_one({"id": rid, "user_id": u["id"], "session_id": "x", "fp": "f", "status": "pending",
                                      "deep_think": False, "refunded": False, "started_at": old, "updated_at": old})
    async with httpx.AsyncClient() as c:
        r0 = await c.get(f"{BASE}/lex/requests/{rid}", headers=H(u))
        if r0.status_code != 200:
            print("STUCK", r0.status_code, r0.text[:300])
        st = r0.json()
        other = (await c.get(f"{BASE}/lex/requests/{rid}", headers=H(U["alice"]))).status_code
    R["stuck_request"] = {"status_after_20min": st["status"], "refunded": st["refunded"], "other_customer_http": other}


async def main():
    U = await seed()
    start_harness()
    await wait_up()
    try:
        await scenario_concurrent(U)
        await scenario_stuck(U)
        await scenario_restart(U)
        R["pending_left_anywhere"] = await db.lex_requests.count_documents({"status": "pending"})
        R["temp_archives_left"] = len(glob.glob("/tmp/aa-archive-*.zip"))
    finally:
        print(json.dumps(R, indent=1, default=str))
        proc.send_signal(signal.SIGTERM)
        await db.client.drop_database(DBN)
    print(json.dumps(R, indent=1, default=str))
    json.dump(R, open("/app/test_reports/concurrency_results.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    asyncio.run(main())
