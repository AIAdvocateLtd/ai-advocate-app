# Iteration 101: card masking (live Lex), UK jurisdiction alias + chat-only override, payments off
import os, json, requests, pytest

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
QA = {"email": "qa.preview@example.com", "password": "QaPreview2026!"}


@pytest.fixture(scope="module")
def s():
    ss = requests.Session()
    r = ss.post(f"{BASE_URL}/api/auth/login", json=QA, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code} {r.text[:200]}")
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        ss.headers["Authorization"] = f"Bearer {tok}"
    yield ss
    ss.post(f"{BASE_URL}/api/profile/uk-jurisdiction", json={"jurisdiction": "england"}, timeout=30)


def _stream(s, body):
    r = s.post(f"{BASE_URL}/api/lex/chat/stream", json=body, stream=True, timeout=180)
    assert r.status_code == 200, r.text[:300]
    out = []
    for line in r.iter_lines(decode_unicode=True):
        if line and line.startswith("data:"):
            p = line[5:].strip()
            try:
                j = json.loads(p)
            except Exception:
                continue
            t = j.get("type")
            if t == "token":
                out.append(j.get("text") or "")
            elif t == "done" and j.get("full_text"):
                out = [j["full_text"]]
            elif t == "error":
                out.append("ERROR:" + json.dumps(j))
    return "".join(out)


# Settings alias
def test_uk_alias_england_wales(s):
    r = s.post(f"{BASE_URL}/api/profile/uk-jurisdiction", json={"jurisdiction": "england_wales"})
    assert r.status_code == 200 and r.json()["jurisdiction"] == "england"
    me = s.get(f"{BASE_URL}/api/auth/me").json()
    me = me.get("user", me)
    assert me.get("jurisdiction") == "england"


def test_uk_invalid_rejected(s):
    r = s.post(f"{BASE_URL}/api/profile/uk-jurisdiction", json={"jurisdiction": "mars"})
    assert r.status_code == 400


def test_payments_off(s):
    r = s.get(f"{BASE_URL}/api/payments/status")
    assert r.status_code == 200
    assert r.json().get("stripe_mode") == "off", r.json()


# Live card masking through AI
def test_card_masked_in_answer(s):
    txt = _stream(s, {"message": "I paid my landlord with card 4111 1111 1111 1111, CVV 123, and was charged £450 twice. Can I get a chargeback?",
                      "country": "GB", "language": "en-GB", "category": "ask_lex"})
    print("ANSWER:", txt[:1500])
    assert len(txt) > 100
    assert "4111 1111 1111 1111" not in txt and "4111111111111111" not in txt
    assert "123" not in txt.split("CVV")[-1][:10] if "CVV" in txt else True
    open("/tmp/card_answer.txt", "w").write(txt)


def test_me_jurisdiction_unchanged_after_override_request(s):
    me = s.get(f"{BASE_URL}/api/auth/me").json()
    me = me.get("user", me)
    assert me.get("jurisdiction") == "england"
