# Phase B: Lex memory API (B1) + Word export (B3) live tests. Delete-all is opt-in (RUN_MEMORY_DELETE_ALL=1).
import io
import os
import zipfile

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PRO = ("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")
FREE = ("qa.free5.preview@aiadvocate.co.uk", "QaPreview2026!free")


def _login(creds):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": creds[0], "password": creds[1]}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {creds[0]}: {r.status_code} {r.text[:200]}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json().get('token') or r.json().get('access_token')}"
    return s


@pytest.fixture(scope="module")
def pro():
    return _login(PRO)


@pytest.fixture(scope="module")
def free():
    return _login(FREE)


# Memory: listing shape
def test_memory_list_shape(pro):
    r = pro.get(f"{BASE_URL}/api/memory")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["settings"]["available"] is True
    assert isinstance(d["settings"]["enabled"], bool)
    assert isinstance(d["statuses"], dict) and d["statuses"]
    assert len(d["items"]) >= 2, f"expected fictional notes, got {len(d['items'])}"
    for it in d["items"]:
        for k in ("id", "text", "status", "subject", "matter", "recorded_at"):
            assert k in it, f"missing {k} in {it}"
    assert "\"_id\":" not in r.text


# Memory: disabling does not delete
def test_disable_keeps_items(pro):
    before = pro.get(f"{BASE_URL}/api/memory").json()
    n = len(before["items"])
    r = pro.put(f"{BASE_URL}/api/memory/settings", json={"enabled": False})
    assert r.status_code == 200 and r.json()["enabled"] is False
    d = pro.get(f"{BASE_URL}/api/memory").json()
    assert d["settings"]["enabled"] is False
    assert len(d["items"]) == n
    r = pro.put(f"{BASE_URL}/api/memory/settings", json={"enabled": True})
    assert r.json()["enabled"] is True
    assert pro.get(f"{BASE_URL}/api/memory").json()["settings"]["enabled"] is True


# Memory: correct one note + validation
def test_patch_note(pro):
    it = pro.get(f"{BASE_URL}/api/memory").json()["items"][0]
    r = pro.patch(f"{BASE_URL}/api/memory/{it['id']}", json={"text": "TEST_corrected note"})
    assert r.status_code == 200
    got = [x for x in pro.get(f"{BASE_URL}/api/memory").json()["items"] if x["id"] == it["id"]][0]
    assert got["text"] == "TEST_corrected note"
    assert pro.patch(f"{BASE_URL}/api/memory/{it['id']}", json={"text": "   "}).status_code == 400
    assert pro.patch(f"{BASE_URL}/api/memory/{it['id']}", json={"status": "bogus"}).status_code == 400
    # restore original text
    pro.patch(f"{BASE_URL}/api/memory/{it['id']}", json={"text": it["text"]})


# Memory: isolation across users
def test_isolation(pro, free):
    pro_items = pro.get(f"{BASE_URL}/api/memory").json()["items"]
    r = free.get(f"{BASE_URL}/api/memory")
    assert r.status_code == 200
    free_ids = {x["id"] for x in r.json()["items"]}
    assert not free_ids & {x["id"] for x in pro_items}
    rid = pro_items[0]["id"]
    assert free.patch(f"{BASE_URL}/api/memory/{rid}", json={"text": "hack"}).status_code == 404
    assert free.delete(f"{BASE_URL}/api/memory/{rid}").status_code == 404
    assert rid in {x["id"] for x in pro.get(f"{BASE_URL}/api/memory").json()["items"]}


# Memory: export
def test_export(pro):
    r = pro.get(f"{BASE_URL}/api/memory/export")
    assert r.status_code == 200
    assert "attachment" in r.headers.get("content-disposition", "") and ".json" in r.headers["content-disposition"]
    d = r.json()
    assert isinstance(d["memories"], list) and len(d["memories"]) >= 1
    assert d["account"] == PRO[0]


# Memory: delete one
def test_delete_one(pro):
    items = pro.get(f"{BASE_URL}/api/memory").json()["items"]
    rid = items[-1]["id"]
    assert pro.delete(f"{BASE_URL}/api/memory/{rid}").status_code == 200
    after = pro.get(f"{BASE_URL}/api/memory").json()["items"]
    assert rid not in {x["id"] for x in after} and len(after) == len(items) - 1
    assert pro.delete(f"{BASE_URL}/api/memory/{rid}").status_code == 404


# Memory: exclude a matter then re-allow
def test_exclude_matter(pro):
    items = pro.get(f"{BASE_URL}/api/memory").json()["items"]
    cands = [x for x in items if x.get("matter_key")]
    if not cands:
        pytest.skip("no item with matter_key")
    mk = cands[0]["matter_key"]
    r = pro.post(f"{BASE_URL}/api/memory/exclude", json={"matter_key": mk, "excluded": True})
    assert r.status_code == 200 and r.json()["excluded"] is True and r.json()["notes_removed"] >= 1
    d = pro.get(f"{BASE_URL}/api/memory").json()
    assert mk in d["settings"]["excluded_matters"]
    assert not [x for x in d["items"] if x.get("matter_key") == mk]
    r = pro.post(f"{BASE_URL}/api/memory/exclude", json={"matter_key": mk, "excluded": False})
    assert r.status_code == 200 and r.json()["excluded"] is False
    assert mk not in pro.get(f"{BASE_URL}/api/memory").json()["settings"]["excluded_matters"]
    assert pro.post(f"{BASE_URL}/api/memory/exclude", json={"excluded": True}).status_code == 400


# Word export
def test_docx_export(pro):
    body = "# Heading\n- bullet one\n**bold** text\nمرحبا\n1. numbered"
    r = pro.post(f"{BASE_URL}/api/export/docx", json={"title": "TEST_Letter", "subtitle": "sub", "body": body,
                                                         "filename": "my letter.pdf"})
    assert r.status_code == 200, r.text[:300]
    assert "wordprocessingml" in r.headers.get("content-type", "")
    assert r.content[:2] == b"PK"
    cd = r.headers.get("content-disposition", "")
    assert ".docx" in cd, cd
    xml = zipfile.ZipFile(io.BytesIO(r.content)).read("word/document.xml").decode()
    for t in ("Heading", "bullet one", "bold", "مرحبا", "TEST_Letter"):
        assert t in xml
    assert "<w:b/>" in xml or "<w:b " in xml
    assert "<w:bidi/>" in xml


def test_docx_unauth():
    r = requests.post(f"{BASE_URL}/api/export/docx", json={"body": "x"})
    assert r.status_code == 401


# Delete all (opt-in, run last): conversations must survive
@pytest.mark.skipif(os.environ.get("RUN_MEMORY_DELETE_ALL") != "1", reason="destructive; opt-in")
def test_delete_all_keeps_sessions(pro):
    s_before = pro.get(f"{BASE_URL}/api/lex/sessions")
    assert s_before.status_code == 200
    r = pro.delete(f"{BASE_URL}/api/memory")
    assert r.status_code == 200 and "deleted" in r.json()
    assert pro.get(f"{BASE_URL}/api/memory").json()["items"] == []
    s_after = pro.get(f"{BASE_URL}/api/lex/sessions")
    assert s_after.status_code == 200
    assert len(str(s_after.json())) > 0
    assert s_after.json() == s_before.json() or len(s_after.text) >= len(s_before.text) * 0.9
