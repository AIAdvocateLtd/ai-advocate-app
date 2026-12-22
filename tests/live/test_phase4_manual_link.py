# Phase 4 duplicate review: manual search, compare, link (confirmed + reason), unlink, audit, internal split
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
QA5 = "qa.free5.preview@aiadvocate.co.uk"
QA6 = "qa.free6.preview@aiadvocate.co.uk"


def _login(email, pw):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {_login('admin@aiadvocate.co.uk', 'AdminLex2026!')}"
    return s


@pytest.fixture(scope="module")
def qa_ids(admin):
    ids = {}
    for e in (QA5, QA6):
        r = admin.get(f"{BASE_URL}/api/admin/phase4/accounts/search", params={"q": e.split("@")[0]})
        assert r.status_code == 200
        m = [a for a in r.json()["accounts"] if a["email"] == e]
        assert m, f"{e} not found"
        ids[e] = m[0]
    return ids


@pytest.fixture(scope="module", autouse=True)
def always_unlink(admin, qa_ids):
    yield
    admin.post(f"{BASE_URL}/api/admin/phase4/unlink",
               json={"user_ids": [a["id"] for a in qa_ids.values()], "reason": "TEST_ cleanup"})


class TestAuth:
    def test_non_admin_forbidden(self):
        t = _login("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")
        r = requests.get(f"{BASE_URL}/api/admin/phase4/duplicates", headers={"Authorization": f"Bearer {t}"})
        assert r.status_code in (401, 403)

    def test_no_token(self):
        assert requests.get(f"{BASE_URL}/api/admin/phase4/link-audit").status_code in (401, 403)


class TestLists:
    def test_everyday_excludes_internal(self, admin):
        r = admin.get(f"{BASE_URL}/api/admin/phase4/duplicates")
        assert r.status_code == 200
        groups = r.json()["candidates"]
        emails = [a["email"] for g in groups for a in g["accounts"]]
        bad = [e for e in emails if e and ("preview@aiadvocate" in e or e.endswith("@advocate.app"))]
        print("everyday groups", len(groups), "suspicious", bad[:5])
        assert not [e for e in emails if e and "preview@aiadvocate" in e]

    def test_internal_list(self, admin):
        r = admin.get(f"{BASE_URL}/api/admin/phase4/duplicates", params={"internal": "true"})
        assert r.status_code == 200
        print("internal groups", len(r.json()["candidates"]))

    def test_search_short_400(self, admin):
        assert admin.get(f"{BASE_URL}/api/admin/phase4/accounts/search", params={"q": "qa"}).status_code == 400

    def test_search_fields(self, qa_ids):
        a = qa_ids[QA5]
        assert a["internal"] is True and isinstance(a["id"], str)
        for k in ("email", "tier", "created_at", "verified", "linked_group"):
            assert k in a


class TestLinkFlow:
    def test_compare(self, admin, qa_ids):
        r = admin.post(f"{BASE_URL}/api/admin/phase4/compare", json={"user_ids": [a["id"] for a in qa_ids.values()]})
        assert r.status_code == 200
        d = r.json()
        assert isinstance(d["signals"], list) and "strong_signals" in d and len(d["accounts"]) == 2

    def test_compare_one_400(self, admin, qa_ids):
        assert admin.post(f"{BASE_URL}/api/admin/phase4/compare", json={"user_ids": [qa_ids[QA5]["id"]]}).status_code == 400

    def test_link_requires_confirmed(self, admin, qa_ids):
        r = admin.post(f"{BASE_URL}/api/admin/phase4/link",
                       json={"user_ids": [a["id"] for a in qa_ids.values()], "reason": "TEST_ evidence long enough"})
        assert r.status_code == 400

    def test_link_requires_reason(self, admin, qa_ids):
        r = admin.post(f"{BASE_URL}/api/admin/phase4/link",
                       json={"user_ids": [a["id"] for a in qa_ids.values()], "reason": "short", "confirmed": True})
        assert r.status_code == 400

    def test_link_then_unlink_audited(self, admin, qa_ids):
        ids = [a["id"] for a in qa_ids.values()]
        r = admin.post(f"{BASE_URL}/api/admin/phase4/link",
                       json={"user_ids": ids, "reason": "TEST_ same device QA pytest", "confirmed": True})
        assert r.status_code == 200, r.text
        gid = r.json()["group"]
        assert gid in ids
        s = admin.get(f"{BASE_URL}/api/admin/phase4/accounts/search", params={"q": "qa.free5.preview"}).json()["accounts"]
        assert [a for a in s if a["email"] == QA5][0]["linked_group"] == gid
        au = admin.get(f"{BASE_URL}/api/admin/phase4/link-audit").json()["items"]
        assert au[0]["action"] == "linked" and au[0]["reason"] == "TEST_ same device QA pytest"
        assert "_id" not in au[0]
        u = admin.post(f"{BASE_URL}/api/admin/phase4/unlink", json={"user_ids": ids, "reason": "TEST_ restore"})
        assert u.status_code == 200 and u.json()["unlinked"] == 2
        s = admin.get(f"{BASE_URL}/api/admin/phase4/accounts/search", params={"q": "qa.free5.preview"}).json()["accounts"]
        assert [a for a in s if a["email"] == QA5][0]["linked_group"] is None
        au = admin.get(f"{BASE_URL}/api/admin/phase4/link-audit").json()["items"]
        assert au[0]["action"] == "unlinked"
