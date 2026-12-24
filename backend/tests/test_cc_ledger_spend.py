# Control Centre: deletion-ledger status + AI spend by category (admin-only)
import os, re, pytest, requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
ADMIN = ("admin@aiadvocate.co.uk", "AdminLex2026!")
NORMAL = ("qa.memB.preview@aiadvocate.co.uk", "QaPreview2026!pro")


def _login(email, pw):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code} {r.text[:200]}")
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(*ADMIN)


@pytest.fixture(scope="module")
def normal():
    return _login(*NORMAL)


def test_ledger_status_admin(admin):
    r = admin.get(f"{BASE_URL}/api/admin/deletion-ledger/status", timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    print(d)
    assert d["environment"] == "preview"
    assert isinstance(d["record_count"], int)
    assert d["status"] == "ok"
    assert d["last_success_at"]
    assert d["warning"] is False
    # no IDs anywhere
    txt = r.text
    assert not re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-", txt)
    assert "ids" not in d


@pytest.mark.parametrize("days", [0, 30])
def test_categories_admin(admin, days):
    r = admin.get(f"{BASE_URL}/api/admin/llm-spend/categories", params={"days": days}, timeout=60)
    assert r.status_code == 200, r.text
    d = r.json()
    s = sum(c["gbp"] for c in d["categories"])
    print(days, d["total_gbp"], round(s, 2), len(d["categories"]))
    assert abs(s - d["total_gbp"]) <= 0.02
    assert sum(c["calls"] for c in d["categories"]) == d["calls"]
    assert len({c["category"] for c in d["categories"]}) == len(d["categories"])


@pytest.mark.parametrize("path", ["/api/admin/deletion-ledger/status", "/api/admin/llm-spend/categories?days=0"])
def test_normal_user_forbidden(normal, path):
    r = normal.get(f"{BASE_URL}{path}", timeout=30)
    assert r.status_code in (401, 403), r.status_code


@pytest.mark.parametrize("path", ["/api/admin/deletion-ledger/status", "/api/admin/llm-spend/categories?days=0"])
def test_anon_forbidden(path):
    r = requests.get(f"{BASE_URL}{path}", timeout=30)
    assert r.status_code in (401, 403), r.status_code
