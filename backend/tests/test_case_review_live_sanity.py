# Live sanity: One-Tap Case Review tier gating (402 for Plus/Free), cached review for Pro, tier prices unchanged
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip().rstrip("/")

PRO = ("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")
PLUS = ("qa.plus.preview@aiadvocate.co.uk", "QaPreview2026!plus")
FREE = ("qa.free5.preview@aiadvocate.co.uk", "QaPreview2026!free")


def _login(creds):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": creds[0], "password": creds[1]}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {creds[0]}: {r.status_code}")
    d = r.json()
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {d.get('token') or d.get('access_token')}"
    return s


def _first_case(s):
    r = s.get(f"{BASE_URL}/api/cases", timeout=30)
    assert r.status_code == 200
    data = r.json()
    cases = data if isinstance(data, list) else data.get("cases", [])
    return cases


def test_tier_prices_unchanged():
    r = requests.get(f"{BASE_URL}/api/subscription/tiers", timeout=30)
    assert r.status_code == 200
    txt = r.text
    for p in ["19.99", "34.99", "319.99"]:
        assert p in txt, f"{p} missing in tiers"


@pytest.mark.parametrize("creds", [PLUS, FREE])
def test_review_post_non_pro_402(creds):
    s = _login(creds)
    cases = _first_case(s)
    cid = cases[0]["id"] if cases else "nonexistent-case"
    r = s.post(f"{BASE_URL}/api/cases/{cid}/review", json={"refresh": False}, timeout=30)
    assert r.status_code == 402, r.text
    assert "Pro" in r.json().get("detail", "")


def test_pro_saved_review_cached():
    s = _login(PRO)
    cases = [c for c in _first_case(s) if "Warehouse dismissal" in (c.get("name") or c.get("title") or "")]
    if not cases:
        pytest.skip("warehouse case not found")
    cid = cases[0]["id"]
    g = s.get(f"{BASE_URL}/api/cases/{cid}/review", timeout=30)
    assert g.status_code == 200 and g.json().get("status") == "done"
    p = s.post(f"{BASE_URL}/api/cases/{cid}/review", json={"refresh": False}, timeout=30)
    assert p.status_code == 200
    d = p.json()
    assert d.get("cached") is True
    assert d.get("outlook") in {"stronger", "balanced", "weaker", "unclear"}
    assert "%" not in str(d.get("outlook"))
