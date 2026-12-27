"""Phase C1 workspace isolation: Personal / Business A / Business B / another customer, through the real API (harness,
fictional accounts, controlled AI responses). Includes direct-ID access attempts on every record type."""
import asyncio
import json
import os
import signal
import sys
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import jwt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_concurrency as rc  # noqa: E402

DB, BASE, H = rc.db, rc.BASE, rc.H
FAIL, PASS = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name if ok else f"{name} :: {detail}")


async def mkuser(c, cls="test"):
    uid = str(uuid.uuid4())
    await DB.users.insert_one({"id": uid, "email": f"{uid[:8]}@example.test", "full_name": "Fictional Owner", "email_verified": True,
                               "terms_accepted": True, "country": "GB", "language": "en-GB", "jurisdiction": "england",
                               "account_class": cls, "comp_pro_until": "2027-12-31T00:00:00+00:00",
                               "created_at": datetime.now(timezone.utc).isoformat()})
    await DB.vault_meta.insert_one({"user_id": uid, "pin_verifier": "x" * 64, "pin_salt": "s", "items_count": 0})
    return {"id": uid, "tok": jwt.encode({"sub": uid, "email": "x", "tv": 0, "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
                                         os.environ["JWT_SECRET"], algorithm="HS256")}


async def mode(c, u, m, pid=None):
    r = await c.post(f"{BASE}/business/mode", headers=H(u), json={"mode": m, "profile_id": pid})
    assert r.status_code == 200, r.text


async def fill(c, u, label):
    """Creates one of every record type in the current workspace; returns their ids."""
    ids = {}
    r = await c.post(f"{BASE}/cases", headers=H(u), json={"name": f"Case {label}", "summary": f"Summary {label}"})
    ids["case"] = r.json()["id"]
    r = await c.post(f"{BASE}/reminders", headers=H(u), json={"title": f"Deadline {label}", "due_at": "2027-03-01T09:00:00+00:00"})
    ids["reminder"] = r.json()["id"]
    r = await c.post(f"{BASE}/vault/items", headers=H(u), json={"title": f"Evidence {label}", "file_b64": "ZmFrZQ==", "file_iv": "iv",
                                                                 "file_size_bytes": 4, "client_id": f"{label}-{u['id'][:5]}"})
    ids["vault"] = r.json()["id"]
    q = await c.post(f"{BASE}/lex/chat/stream", headers=H(u), json={"message": f"Question from {label}", "language": "en-GB",
                                                                     "country": "GB", "category": "ask_lex"}, timeout=60)
    ids["session"] = json.loads(q.text.split("\n\n")[0][5:])["session_id"]
    ids["prompt"] = open("/tmp/harness_prompt.txt").read()
    # Letters and contract reviews need AI drafting; they are filed exactly as the endpoints file them (current workspace)
    sp = (await c.get(f"{BASE}/business/status", headers=H(u))).json()
    space = f"biz:{sp['profile_id']}" if sp.get("mode") == "business" else "personal"
    ids["letter"], ids["contract"] = str(uuid.uuid4()), str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    await DB.legal_files.insert_one({"id": ids["letter"], "user_id": u["id"], "type": "legal_letter", "title": f"Letter {label}",
                                     "letter": "x", "space": space, "created_at": now})
    await DB.contract_analyses.insert_one({"id": ids["contract"], "user_id": u["id"], "title": f"Contract {label}", "space": space,
                                           "created_at": now})
    return ids


async def visible(c, u):
    """What each list endpoint shows in the current workspace."""
    g = lambda p: c.get(f"{BASE}{p}", headers=H(u))
    cases = {x["id"] for x in (await g("/cases")).json()["cases"]}
    rem = {x["id"] for x in (await g("/reminders")).json()["reminders"]}
    vault = {x["id"] for x in (await g("/vault/items")).json()["items"]}
    sess = {x["session_id"] for x in (await g("/lex/sessions")).json()}
    files = {x["id"] for x in (await g("/legal-files")).json()}
    con = (await g("/contract/analyses")).json()
    con = {x["id"] for x in (con if isinstance(con, list) else con.get("items", con.get("analyses", [])))}
    return {"case": cases, "reminder": rem, "vault": vault, "session": sess, "letter": files, "contract": con}


async def direct(c, u, ids):
    """Every direct-ID route a customer (or script) could call. Returns routes that did NOT refuse."""
    h = H(u)
    calls = [
        ("GET case", c.get(f"{BASE}/cases/{ids['case']}", headers=h)),
        ("PATCH case", c.patch(f"{BASE}/cases/{ids['case']}", headers=h, json={"name": "hijack"})),
        ("GET case timeline", c.get(f"{BASE}/cases/{ids['case']}/timeline", headers=h)),
        ("GET case documents", c.get(f"{BASE}/cases/{ids['case']}/documents", headers=h)),
        ("GET case key-dates", c.get(f"{BASE}/cases/{ids['case']}/key-dates", headers=h)),
        ("POST case items", c.post(f"{BASE}/cases/{ids['case']}/items", headers=h, json={"type": "note", "title": "x"})),
        ("GET case export-pdf", c.get(f"{BASE}/cases/{ids['case']}/export-pdf", headers=h)),
        ("GET lex session", c.get(f"{BASE}/lex/sessions/{ids['session']}", headers=h)),
        ("GET vault item", c.get(f"{BASE}/vault/items/{ids['vault']}", headers=h)),
        ("PATCH reminder", c.patch(f"{BASE}/reminders/{ids['reminder']}", headers=h, json={"status": "done"})),
        ("POST reminder calendar", c.post(f"{BASE}/reminders/{ids['reminder']}/calendar-link", headers=h)),
        ("PATCH letter", c.patch(f"{BASE}/letters/{ids['letter']}", headers=h, json={"letter": "hijack"})),
        ("POST letter to vault", c.post(f"{BASE}/legal-files/{ids['letter']}/save-to-vault", headers=h, json={})),
        ("GET contract", c.get(f"{BASE}/contract/analyses/{ids['contract']}", headers=h)),
    ]
    res = await asyncio.gather(*[x[1] for x in calls])
    leaks = [(n, r.status_code) for (n, _), r in zip(calls, res)
             if (r.status_code < 400 and r.content.strip() not in (b"[]", b"{}")) or r.status_code >= 500]  # [] = nothing returned
    # destructive routes last, so a leak would show as a missing record afterwards
    for n, coro in (("DELETE vault", c.delete(f"{BASE}/vault/items/{ids['vault']}", headers=h)),
                    ("DELETE contract", c.delete(f"{BASE}/contract/analyses/{ids['contract']}", headers=h)),
                    ("DELETE letter", c.delete(f"{BASE}/legal-files/{ids['letter']}", headers=h)),
                    ("DELETE case", c.delete(f"{BASE}/cases/{ids['case']}", headers=h))):
        r = await coro
        if r.status_code < 400:
            leaks.append((n, r.status_code))
    return leaks


async def main():
    await DB.client.drop_database(rc.DBN)  # dedicated throwaway test database only (asserted in run_concurrency)
    await DB.app_flags.insert_one({"_id": "business_mode", "enabled": True})
    rc.start_harness()
    await rc.wait_up()
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            A, B, plain = await mkuser(c), await mkuser(c), await mkuser(c, cls=None)
            # Eligibility: a normal customer never sees Business mode
            st = (await c.get(f"{BASE}/business/status", headers=H(plain))).json()
            r = await c.post(f"{BASE}/business/profiles", headers=H(plain), json={"name": "Nope Ltd"})
            check("normal customer: Business mode hidden", st == {"available": False} and r.status_code == 404, f"{st} {r.status_code}")
            pa = (await c.post(f"{BASE}/business/profiles", headers=H(A), json={"name": "Acme Fictional Ltd", "legal_form": "ltd", "nation": "scotland"})).json()["id"]
            pb = (await c.post(f"{BASE}/business/profiles", headers=H(A), json={"name": "Beta Fictional Partners", "legal_form": "partnership", "nation": "wales"})).json()["id"]
            pc = (await c.post(f"{BASE}/business/profiles", headers=H(B), json={"name": "Other Customer Ltd", "legal_form": "ltd"})).json()["id"]
            r = await c.post(f"{BASE}/business/mode", headers=H(A), json={"mode": "business", "profile_id": pc})
            check("cannot switch into another customer's business", r.status_code == 400, r.status_code)
            S = {}
            await mode(c, A, "personal"); S["personal"] = await fill(c, A, "P")
            await mode(c, A, "business", pa); S["bizA"] = await fill(c, A, "A")
            await mode(c, A, "business", pb); S["bizB"] = await fill(c, A, "B")
            await mode(c, B, "business", pc); S["other"] = await fill(c, B, "O")
            # Lex context
            check("Lex in Business A gets Business A profile + Scotland", "Acme Fictional Ltd" in S["bizA"]["prompt"] and "Scotland" in S["bizA"]["prompt"])
            check("Lex in Business A sees nothing of Business B", "Beta Fictional" not in S["bizA"]["prompt"])
            check("Lex in Business B gets Business B profile + Wales", "Beta Fictional Partners" in S["bizB"]["prompt"] and "Wales" in S["bizB"]["prompt"])
            check("Lex in Business B sees no Business A / personal questions", "Question from A" not in S["bizB"]["prompt"] and "Question from P" not in S["bizB"]["prompt"])
            check("Lex in Personal gets no business profile", "BUSINESS MODE" not in S["personal"]["prompt"])
            # Lists per workspace
            for sp, setup in (("personal", ("personal", None)), ("bizA", ("business", pa)), ("bizB", ("business", pb))):
                await mode(c, A, *setup)
                v = await visible(c, A)
                for kind in v:
                    others = [S[o][kind] for o in S if o != sp]
                    check(f"{sp}: lists own {kind}", S[sp][kind] in v[kind], v[kind])
                    check(f"{sp}: no other workspace's {kind}", not any(o in v[kind] for o in others), v[kind])
            # Direct-ID attempts: from Business A at Personal and Business B; from Personal at A; other customer at all of A
            await mode(c, A, "business", pa)
            check("Business A -> Business B records refused", not (l := await direct(c, A, S["bizB"])), l)
            await mode(c, A, "personal")
            check("Personal -> Business A records refused", not (l := await direct(c, A, S["bizA"])), l)
            await mode(c, B, "business", pc)
            check("other customer -> Personal records refused", not (l := await direct(c, B, S["personal"])), l)
            await mode(c, B, "personal")
            check("other customer (personal) -> Business A records refused", not (l := await direct(c, B, S["bizA"])), l)
            # Nothing was changed or deleted by the refused attempts
            for sp in ("personal", "bizA", "bizB"):
                ok = await DB.cases.count_documents({"id": S[sp]["case"], "deleted_at": {"$in": [None, "", False]}})
                check(f"{sp}: case intact after attacks", ok == 1)
            check("Business B vault item intact", await DB.vault_items.count_documents({"id": S["bizB"]["vault"], "deleted": {"$ne": True}}) == 1)
            # C2 late payment calculator: business workspaces only
            body = {"amount": 5000, "due_date": "2026-09-30"}
            r = await c.post(f"{BASE}/business/late-payment", headers=H(A), json=body)
            check("late payment refused in Personal", r.status_code == 400, r.status_code)
            r = await c.post(f"{BASE}/business/late-payment", headers=H(plain), json=body)
            check("late payment hidden from normal customers", r.status_code == 404, r.status_code)
            await mode(c, A, "business", pa)
            r = (await c.post(f"{BASE}/business/late-payment", headers=H(A), json=body)).json()
            check("late payment in Business A: 11.75% and £70 compensation", r.get("statutory_rate") == 11.75 and r.get("compensation") == 70, r)
            await mode(c, A, "personal")
            # Allowances are account-wide, not per workspace
            u = (await c.get(f"{BASE}/vault/items", headers=H(A))).json()["usage"]
            check("Vault allowance counts every workspace", u["items"] >= 2, u)
            # Archive covers every workspace
            r = await c.post(f"{BASE}/users/me/archive", headers=H(A), json={"password": ""})
            import io, zipfile
            names = json.loads(zipfile.ZipFile(io.BytesIO(r.content)).read("records.json"))
            sess = {x.get("session_id") for x in names.get("conversations") or []}
            check("Archive includes personal + both businesses", {S["personal"]["session"], S["bizB"]["session"]} <= sess, sess)
    finally:
        rc.proc.send_signal(signal.SIGTERM)
        await DB.client.drop_database(rc.DBN)
    print(json.dumps({"passed": len(PASS), "failed": FAIL}, indent=1))
    json.dump({"passed": PASS, "failed": FAIL}, open("/app/test_reports/c1_isolation_results.json", "w"), indent=1)


if __name__ == "__main__":
    asyncio.run(main())
