"""Focused: legal archive (plain + AES), Vault usage, Business mode access and personal/business separation (no AI calls)."""
import io
import os
import uuid

import pyzipper
import pytest
import requests
from pymongo import MongoClient

API = "http://localhost:8001/api"
_env = dict(l.split("=", 1) for l in open("/app/backend/.env").read().splitlines() if "=" in l and not l.startswith("#"))
DB = MongoClient(_env["MONGO_URL"].strip('"'))[_env["DB_NAME"].strip('"')]


def h(email, pw):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def qa():
    return h("qa.pro3.preview@aiadvocate.co.uk", "QaPreview2026!pro")


def test_archive_plain_and_encrypted(qa):
    r = requests.post(f"{API}/users/me/archive", json={}, headers=qa, timeout=200)
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    names = pyzipper.AESZipFile(io.BytesIO(r.content)).namelist()
    assert {"README.txt", "records.html", "records.json", "vault/manifest.json"} <= set(names)
    assert requests.post(f"{API}/users/me/archive", json={"password": "short"}, headers=qa).status_code == 400
    r = requests.post(f"{API}/users/me/archive", json={"password": "CorrectHorse99"}, headers=qa, timeout=200)
    z = pyzipper.AESZipFile(io.BytesIO(r.content))
    with pytest.raises(RuntimeError):
        z.read("README.txt")
    z.setpassword(b"CorrectHorse99")
    assert b"legal archive" in z.read("README.txt")


def test_vault_usage(qa):
    u = requests.get(f"{API}/vault/items", headers=qa).json()["usage"]
    assert u["item_cap"] > 0 and u["remaining"] == u["item_cap"] - u["items"] and u["max_file_bytes"] == 12 * 1024 * 1024


def test_business_hidden_for_ordinary_accounts():
    import sys
    sys.path.insert(0, "/app/backend")
    import business
    assert not business.eligible({"account_class": "customer"}) and not business.eligible({})
    assert business.eligible({"account_class": "test"}) and business.eligible({"account_class": "internal"})
    assert business.eligible({"preview_qa": True})
    assert business.space_q(None) == {}  # without access nothing changes for the customer


def test_business_separation(qa):
    uid = DB.users.find_one({"email": "qa.pro3.preview@aiadvocate.co.uk"})["id"]
    assert requests.post(f"{API}/business/profiles", json={"name": "B", "company_number": "bad!"}, headers=qa).status_code == 400
    p = requests.post(f"{API}/business/profiles", json={"name": "Fictional Test Ltd", "legal_form": "ltd", "nation": "wales"}, headers=qa).json()
    assert DB.business_profiles.find_one({"id": p["id"]}).get("name_enc") and "name" not in DB.business_profiles.find_one({"id": p["id"]})
    sid = "biz-test-" + uuid.uuid4().hex[:6]
    DB.conversations.insert_one({"id": str(uuid.uuid4()), "user_id": uid, "session_id": sid, "user_message": "x",
                                 "space": "biz:" + p["id"], "created_at": "2099-01-01T00:00:00+00:00"})
    try:
        assert all(s["session_id"] != sid for s in requests.get(f"{API}/lex/sessions", headers=qa).json())  # personal: hidden
        assert requests.post(f"{API}/business/mode", json={"mode": "business", "profile_id": p["id"]}, headers=qa).status_code == 200
        ss = requests.get(f"{API}/lex/sessions", headers=qa).json()
        assert [s["session_id"] for s in ss] == [sid]  # business: only that business
        c = requests.post(f"{API}/cases", json={"name": "Biz case"}, headers=qa).json()
        assert DB.cases.find_one({"id": c["id"]})["space"] == "biz:" + p["id"]
        assert requests.delete(f"{API}/business/profiles/{p['id']}", headers=qa).status_code == 409  # records still filed under it
        DB.cases.delete_one({"id": c["id"]})
    finally:
        DB.conversations.delete_many({"session_id": sid})
        requests.post(f"{API}/business/mode", json={"mode": "personal"}, headers=qa)
    assert requests.delete(f"{API}/business/profiles/{p['id']}", headers=qa).json()["deleted"] is True


def test_business_tools_separated_and_nation(qa):
    """Vault, letters/files, reminders, contracts filed by space; business nation used; personal nation unchanged."""
    uid = DB.users.find_one({"email": "qa.pro3.preview@aiadvocate.co.uk"})["id"]
    personal_nation = requests.get(f"{API}/auth/me", headers=qa).json().get("jurisdiction")
    a = requests.post(f"{API}/business/profiles", json={"name": "Fictional A Ltd", "legal_form": "ltd", "nation": "scotland"}, headers=qa).json()
    b = requests.post(f"{API}/business/profiles", json={"name": "Fictional B LLP", "legal_form": "llp", "nation": "wales"}, headers=qa).json()
    made = []
    try:
        def in_space(pid):
            requests.post(f"{API}/business/mode", json={"mode": "business", "profile_id": pid} if pid else {"mode": "personal"}, headers=qa)
        in_space(a["id"])
        assert requests.get(f"{API}/auth/me", headers=qa).json().get("jurisdiction") == personal_nation  # settings untouched
        r = requests.post(f"{API}/reminders", json={"title": "A filing", "due_at": "2099-03-01T09:00:00+00:00"}, headers=qa).json()
        made.append(r["id"])
        assert DB.reminders.find_one({"id": r["id"]})["space"] == "biz:" + a["id"]
        DB.vault_items.insert_one({"id": "v-" + a["id"], "user_id": uid, "title": "A doc", "space": "biz:" + a["id"], "created_at": "2099-01-01"})
        DB.legal_files.insert_one({"id": "f-" + a["id"], "user_id": uid, "kind": "letter", "title": "A letter", "letter": "x",
                                   "space": "biz:" + a["id"], "created_at": "2099-01-01"})
        ids = lambda: ({x["id"] for x in requests.get(f"{API}/reminders", headers=qa).json()["reminders"]},
                       {x["id"] for x in requests.get(f"{API}/vault/items", headers=qa).json()["items"]},
                       {x["id"] for x in requests.get(f"{API}/legal-files", headers=qa).json()})
        rem, vault, files = ids()
        assert r["id"] in rem and "v-" + a["id"] in vault and "f-" + a["id"] in files
        assert requests.get(f"{API}/vault/items/v-{a['id']}", headers=qa).status_code == 200
        for pid in (b["id"], None):  # other business and personal: none of A's records, not even by id
            in_space(pid)
            rem, vault, files = ids()
            assert r["id"] not in rem and "v-" + a["id"] not in vault and "f-" + a["id"] not in files
            assert requests.get(f"{API}/vault/items/v-{a['id']}", headers=qa).status_code == 404
    finally:
        DB.reminders.delete_many({"id": {"$in": made}})
        DB.vault_items.delete_one({"id": "v-" + a["id"]})
        DB.legal_files.delete_one({"id": "f-" + a["id"]})
        requests.post(f"{API}/business/mode", json={"mode": "personal"}, headers=qa)
        for p in (a, b):
            requests.delete(f"{API}/business/profiles/{p['id']}", headers=qa)


def test_business_nation_reaches_lex_jurisdiction():
    import sys
    import asyncio
    sys.path.insert(0, "/app/backend")
    import business
    assert "nation: Scotland" in business.prompt_block({"name": "X", "nation": "scotland", "legal_form": "ltd"})
    business.CURRENT.set("biz:abc")
    assert business.stamp() == {"space": "biz:abc"} and business.listq() == {"space": "biz:abc"}
    business.CURRENT.set("personal")
    assert business.listq() == {"space": {"$in": [None, "personal"]}}
    business.CURRENT.set(None)
    assert business.stamp() == {} and business.listq() == {}
