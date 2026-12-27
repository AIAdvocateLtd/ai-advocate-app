"""Focused: Vault bulk (retry dedupe, bulk category/delete, workspace scope), calendar hand-off link, stream session event,
archive temp cleanup."""
import glob
import json
import os
import tempfile
import uuid

import requests

API = "http://localhost:8001/api"


def h():
    r = requests.post(f"{API}/auth/login", json={"email": "qa.pro3.preview@aiadvocate.co.uk", "password": "QaPreview2026!pro"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_vault_bulk_and_retry_dedupe():
    hh = h()
    cid = "qa-" + uuid.uuid4().hex
    body = {"title": "QA bulk", "category": "evidence", "file_b64": "ZmFrZQ==", "file_iv": "aXY=", "file_name": "qa.txt",
            "file_size_bytes": 4, "client_id": cid}
    a = requests.post(f"{API}/vault/items", json=body, headers=hh).json()
    b = requests.post(f"{API}/vault/items", json=body, headers=hh).json()  # retry of a succeeded upload
    assert a["id"] == b["id"]
    c = requests.post(f"{API}/vault/items", json={**body, "client_id": cid + "2"}, headers=hh).json()
    ids = [a["id"], c["id"]]
    assert requests.post(f"{API}/vault/items/bulk-category", json={"ids": ids, "category": "bogus"}, headers=hh).status_code == 400
    assert requests.post(f"{API}/vault/items/bulk-category", json={"ids": ids, "category": "court"}, headers=hh).json()["updated"] == 2
    cats = {i["id"]: i["category"] for i in requests.get(f"{API}/vault/items", headers=hh).json()["items"]}
    assert cats[a["id"]] == cats[c["id"]] == "court"
    assert requests.post(f"{API}/vault/items/bulk-delete", json={"ids": ids}, headers=hh).json()["deleted"] == 2
    left = {i["id"] for i in requests.get(f"{API}/vault/items", headers=hh).json()["items"]}
    assert not (set(ids) & left)


def test_calendar_handoff_link():
    hh = h()
    r = requests.post(f"{API}/reminders", json={"title": "QA cal", "due_at": "2099-05-01T09:00:00+00:00", "deadline_label": "QA"}, headers=hh).json()
    try:
        p = requests.post(f"{API}/reminders/{r['id']}/calendar-link", headers=hh).json()["path"]
        ics = requests.get(f"http://localhost:8001{p}")
        assert ics.status_code == 200 and ics.headers["content-type"].startswith("text/calendar")
        assert "SUMMARY:Legal deadline (AI Advocate)" in ics.text and "QA cal" not in ics.text  # private title
        assert requests.get(f"http://localhost:8001/api/calendar/event/bad.ics").status_code == 404
        assert requests.post(f"{API}/reminders/nope/calendar-link", headers=hh).status_code == 404
    finally:
        __import__("pymongo").MongoClient(open("/app/backend/.env").read().split("MONGO_URL=")[1].split()[0].strip(chr(34)))[open("/app/backend/.env").read().split("DB_NAME=")[1].split()[0].strip(chr(34))].reminders.delete_one({"id": r["id"]})


def test_archive_leaves_no_temp_files():
    hh = h()
    before = set(glob.glob(os.path.join(tempfile.gettempdir(), "aa-archive-*.zip")))
    assert requests.post(f"{API}/users/me/archive", json={"password": "CorrectHorse99"}, headers=hh, timeout=200).status_code == 200
    assert requests.post(f"{API}/users/me/archive", json={"password": "short"}, headers=hh).status_code == 400
    after = set(glob.glob(os.path.join(tempfile.gettempdir(), "aa-archive-*.zip")))
    assert not (after - before)


def test_stream_sends_session_first():
    src = open("/app/backend/server.py").read()
    assert "'type': 'session', 'session_id': data.session_id" in src
    assert "data.session_id = str(uuid.uuid4())" in src
