# Iteration 99: subscription key-info endpoint, CORS allow-list, webhook signature check (public URL)
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")

PRICES = {"plus": ("19.99", "month"), "pro": ("34.99", "month"), "yearly": ("319.99", "year")}


# Key-info: every plan x language returns full structure
@pytest.mark.parametrize("plan", ["plus", "pro", "yearly"])
@pytest.mark.parametrize("lang", ["en-GB", "ar-IQ", "fr-FR"])
def test_key_info(plan, lang):
    r = requests.get(f"{BASE_URL}/api/subscription/key-info", params={"plan": plan, "lang": lang}, timeout=20)
    assert r.status_code == 200
    d = r.json()
    for k in ("title", "lines", "terms_url", "start", "not_now"):
        assert d.get(k), k
    assert d["terms_url"] == "https://aiadvocate.co.uk/terms"
    text = " ".join(d["lines"])
    assert PRICES[plan][0] in text
    if lang == "en-GB":
        assert d["title"] == "Before you subscribe"
        assert f"per {PRICES[plan][1]}" in text
        assert "14-day right" in text
        assert f"minimum you commit to is £{PRICES[plan][0]}" in text
    if lang == "ar-IQ":
        assert any("\u0600" <= c <= "\u06ff" for c in d["title"])
    if plan == "yearly":
        assert "26.67" in text
        assert len(d["lines"]) == 6
    else:
        assert len(d["lines"]) == 5


def test_key_info_bogus_plan():
    r = requests.get(f"{BASE_URL}/api/subscription/key-info", params={"plan": "bogus", "lang": "en-GB"}, timeout=20)
    assert r.status_code == 400


# CORS: allow-listed origins pass preflight, others are rejected
@pytest.mark.parametrize("origin", ["https://ai-law-guide-1.preview.emergentagent.com", "https://aiadvocate.co.uk",
                                    "capacitor://localhost", "https://localhost"])
def test_cors_allowed(origin):
    r = requests.options(f"{BASE_URL}/api/auth/login", headers={"Origin": origin, "Access-Control-Request-Method": "POST",
                                                               "Access-Control-Request-Headers": "content-type"}, timeout=20)
    assert r.status_code == 200
    assert r.headers.get("access-control-allow-origin") == origin
    assert r.headers.get("access-control-allow-credentials") == "true"


def test_cors_evil_rejected():
    r = requests.options(f"{BASE_URL}/api/auth/login", headers={"Origin": "https://evil.example.com", "Access-Control-Request-Method": "POST"}, timeout=20)
    assert r.status_code == 400
    assert r.headers.get("access-control-allow-origin") in (None, "")


def test_cors_simple_get_evil_no_acao():
    r = requests.get(f"{BASE_URL}/api/subscription/key-info", params={"plan": "plus"}, headers={"Origin": "https://evil.example.com"}, timeout=20)
    assert r.headers.get("access-control-allow-origin") not in ("*", "https://evil.example.com")


# Webhook: no signature -> 400
def test_webhook_no_signature():
    r = requests.post(f"{BASE_URL}/api/stripe/webhook", data=b"{}", headers={"Content-Type": "application/json"}, timeout=20)
    assert r.status_code == 400
