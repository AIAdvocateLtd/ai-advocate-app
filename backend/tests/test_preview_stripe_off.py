# Preview Stripe kill-switch: payments must be off in preview (no Stripe calls), read-only plan info still works.
# Run with AIA_LIVE_AI=1 (hits the preview URL; no AI calls are made).
import os
import requests
import pytest

BASE_URL = None
for line in open("/app/frontend/.env"):
    if line.startswith("REACT_APP_BACKEND_URL="):
        BASE_URL = line.split("=", 1)[1].strip().rstrip("/")


@pytest.fixture(scope="module")
def qa_token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "qa.preview@example.com", "password": "QaPreview2026!"})
    if r.status_code != 200:
        pytest.skip(f"QA login failed {r.status_code}")
    return r.json()["access_token"]


def test_payments_status_off():
    r = requests.get(f"{BASE_URL}/api/payments/status")
    assert r.status_code == 200
    assert r.json() == {"environment": "preview", "stripe_mode": "off"}


@pytest.mark.parametrize("plan", ["plus", "pro", "yearly"])
def test_checkout_503(qa_token, plan):
    r = requests.post(f"{BASE_URL}/api/subscription/checkout", json={"tier": plan, "plan": plan, "origin_url": BASE_URL},
                      headers={"Authorization": f"Bearer {qa_token}"})
    assert r.status_code == 503
    d = r.json()
    assert d["detail"].startswith("Payments are switched off in this preview")
    assert d.get("payments_disabled") is True
    assert "sk_" not in r.text


def test_checkout_503_unauthenticated():
    r = requests.post(f"{BASE_URL}/api/subscription/checkout", json={"tier": "plus"})
    assert r.status_code == 503


@pytest.mark.parametrize("path", ["/api/stripe/webhook", "/api/webhook/stripe"])
def test_webhook_503(path):
    r = requests.post(f"{BASE_URL}{path}", json={"id": "evt_unknown"})
    assert r.status_code == 503
    assert "switched off" in r.json()["detail"]


@pytest.mark.parametrize("path", ["/api/subscription/cancel", "/api/subscription/portal"])
def test_other_stripe_posts_503(qa_token, path):
    r = requests.post(f"{BASE_URL}{path}", json={}, headers={"Authorization": f"Bearer {qa_token}"})
    assert r.status_code == 503


def test_tiers_200():
    r = requests.get(f"{BASE_URL}/api/subscription/tiers")
    assert r.status_code == 200
    assert "sk_" not in r.text


@pytest.mark.parametrize("plan", ["plus", "pro", "yearly"])
def test_key_info_200(plan):
    r = requests.get(f"{BASE_URL}/api/subscription/key-info", params={"plan": plan})
    assert r.status_code == 200, r.text
    assert isinstance(r.json(), dict) and r.json()
