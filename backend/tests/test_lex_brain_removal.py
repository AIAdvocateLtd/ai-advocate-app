# Regression: Lex's Brain feature removed; law-watch preserved; chat still works
import os, json, pytest, requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")


def _login(email, pw):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200 or "access_token" not in r.json():
        pytest.skip(f"login failed {email}: {r.status_code} {r.text[:200]}")
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def admin_h():
    return {"Authorization": f"Bearer {_login('admin@aiadvocate.co.uk', 'AdminLex2026!')}"}


@pytest.fixture(scope="module")
def user_h():
    return {"Authorization": f"Bearer {_login('test@advocate.app', 'Test12345!')}"}


# Removed routes -> 404 even with admin token
@pytest.mark.parametrize("method,path", [
    ("GET", "/api/admin/lex-lessons"),
    ("POST", "/api/admin/lex-lessons"),
    ("POST", "/api/admin/lex-lessons/run-now"),
    ("POST", "/api/cron/lex-learning"),
    ("POST", "/api/lex/feedback"),
])
def test_removed_routes_404(admin_h, method, path):
    r = requests.request(method, f"{BASE_URL}{path}", headers=admin_h, json={}, timeout=30)
    assert r.status_code == 404, f"{path}: {r.status_code} {r.text[:200]}"
    r2 = requests.request(method, f"{BASE_URL}{path}", json={}, timeout=30)
    assert r2.status_code == 404


# Law monitor preserved
def test_law_watch_admin(admin_h):
    for sub in ("status", "overview"):
        r = requests.get(f"{BASE_URL}/api/admin/law-watch/{sub}", headers=admin_h, timeout=60)
        assert r.status_code == 200, r.text[:300]
        print(sub, str(r.json())[:600])
        assert isinstance(r.json(), dict) and r.json()


def test_law_watch_cron_requires_secret():
    r = requests.post(f"{BASE_URL}/api/cron/law-watch", timeout=30)
    assert r.status_code == 401, r.text[:200]


# Ask Lex streaming still works
def test_chat_stream(admin_h):
    r = requests.post(f"{BASE_URL}/api/lex/chat/stream", headers=admin_h, stream=True, timeout=180, json={
        "message": "How long do I have to bring an unfair dismissal claim in England?"})
    assert r.status_code == 200, r.text[:300]
    body = "".join(c.decode("utf-8", "ignore") for c in r.iter_content(chunk_size=None))
    print(body[-1500:])
    assert len(body) > 200
    assert "error" not in body[-300:].lower() or "month" in body.lower()
    assert "month" in body.lower()
