# Live checks for Option A context-aware privacy screen (middleware backstop + Ask Lex stream)
import os, sys, json
import pytest, requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import restricted_data  # noqa: E402

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")

DIAB = "I was diagnosed with diabetes and my employer is disciplining me"
GP = "Can my employer contact my GP?"


@pytest.fixture(scope="module")
def token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "test@advocate.app", "password": "Test12345!"})
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    d = r.json()
    return d.get("token") or d.get("access_token")


def _h(t):
    return {"Authorization": f"Bearer {t}"}


# Module-level redact_json (same function the middleware uses)
def test_redact_json_generalises_disclosure():
    body, changed, lang = restricted_data.redact_json({"message": DIAB})
    assert changed and not lang
    assert "diabetes" not in json.dumps(body).lower()
    print("redacted:", body)


def test_redact_json_leaves_gp_question():
    body, changed, lang = restricted_data.redact_json({"message": GP})
    assert not changed and body["message"] == GP


@pytest.mark.parametrize("msg", [
    "Can occupational health access my medical records or contact my GP?",
    "Can my employer see my medical records?",
    "I'm disabled and my employer won't make adjustments. What can I do?",
    "Can the police search my car without a warrant?",
    "What is the time limit for a clinical negligence claim?",
])
def test_natural_questions_unchanged(msg):
    body, changed, _ = restricted_data.redact_json({"message": msg})
    assert not changed, body


# Live middleware backstop via /api/lex/classify
def test_live_classify_disclosure_redacted(token):
    r = requests.post(f"{BASE_URL}/api/lex/classify", json={"message": DIAB}, headers=_h(token), timeout=60)
    print(r.status_code, dict(r.headers).get("x-aa-privacy-note"), r.text[:300])
    assert r.status_code == 200
    assert r.headers.get("X-AA-Privacy-Note") == "redacted"


def test_live_classify_gp_unchanged(token):
    r = requests.post(f"{BASE_URL}/api/lex/classify", json={"message": GP}, headers=_h(token), timeout=60)
    print(r.status_code, r.text[:300])
    assert r.status_code == 200
    assert r.headers.get("X-AA-Privacy-Note") is None


def test_privacy_guard_enabled():
    r = requests.get(f"{BASE_URL}/api/privacy/guard", timeout=20)
    print(r.text)
    assert r.status_code == 200
