# Iteration 94: case document items + auto-name 60-char cap + security events API (hybrid refinements retest)
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
TEST_EMAIL = "test@advocate.app"
TEST_PW = "Test12345!"


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": TEST_EMAIL, "password": TEST_PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s.headers.update({"Authorization": f"Bearer {r.json()['access_token']}"})
    return s


@pytest.fixture(scope="module")
def case_ids(client):
    ids = []
    yield ids
    for cid in ids:
        client.delete(f"{BASE_URL}/api/cases/{cid}")


# Cases: document item is filed and returned by GET /cases/{id}
class TestCaseDocumentItems:
    def test_document_item_persisted(self, client, case_ids):
        long_name = "TEST_" + ("Deposit dispute with landlord over retained money " * 3)
        r = client.post(f"{BASE_URL}/api/cases", json={"name": long_name, "category": "housing"})
        assert r.status_code == 200
        cid = r.json()["id"]
        case_ids.append(cid)
        for fn in ("TEST_tenancy_notes.txt", "TEST_second_doc.txt"):
            a = client.post(f"{BASE_URL}/api/cases/{cid}/items",
                            json={"item_type": "document", "item_id": f"TEST_doc_{fn}", "title": fn,
                                  "preview": "Landlord kept my £900 deposit, no protection scheme."})
            assert a.status_code == 200
            assert a.json()["item_type"] == "document"
        g = client.get(f"{BASE_URL}/api/cases/{cid}")
        assert g.status_code == 200
        docs = [i for i in g.json()["items"] if i["item_type"] == "document"]
        assert sorted(d["title"] for d in docs) == ["TEST_second_doc.txt", "TEST_tenancy_notes.txt"]
        assert g.json()["items_count"] == 2

    # auto-name: stored name must never exceed 60 chars (1 Lex call)
    def test_auto_name_max_60(self, client, case_ids):
        cid = case_ids[0]
        r = client.post(f"{BASE_URL}/api/cases/{cid}/auto-name", timeout=90)
        assert r.status_code == 200
        name = r.json()["name"]
        assert isinstance(name, str) and 0 < len(name) <= 60, name
        g = client.get(f"{BASE_URL}/api/cases/{cid}").json()
        assert len(g["name"]) <= 60, g["name"]
        assert g["name"] == name

    def test_auto_name_404(self, client):
        r = client.post(f"{BASE_URL}/api/cases/TEST_nonexistent/auto-name")
        assert r.status_code == 404


# Security events: listing returns unacknowledged flag shape
class TestSecurityEvents:
    def test_list_events(self, client):
        r = client.get(f"{BASE_URL}/api/security/events")
        assert r.status_code == 200
        assert isinstance(r.json()["events"], list)

    def test_ack_unknown_event(self, client):
        r = client.post(f"{BASE_URL}/api/security/events/TEST_unknown_evt/ack")
        assert r.status_code == 200
        assert r.json()["acknowledged"] is False
