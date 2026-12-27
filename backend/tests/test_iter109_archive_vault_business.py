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
