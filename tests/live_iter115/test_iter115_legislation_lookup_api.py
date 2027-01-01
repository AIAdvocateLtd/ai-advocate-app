# Iter 115: Instant Legal Lookups endpoint (/api/legislation/provision) + Control Centre lex_performance
import os
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
EP = f"{BASE_URL}/api/legislation/provision"
GOOD = "https://www.legislation.gov.uk/ukpga/1996/18/section/94"


@pytest.fixture(scope="module")
def token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": "admin@aiadvocate.co.uk", "password": "AdminLex2026!"}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def h(token):
    return {"Authorization": f"Bearer {token}"}


# Auth
def test_requires_auth():
    r = requests.get(EP, params={"url": GOOD}, timeout=30)
    assert r.status_code == 401


# URL validation
@pytest.mark.parametrize("bad", [
    "https://evil.example/ukpga/2015/15/section/24",
    "http://www.legislation.gov.uk/ukpga/1996/18/section/94",
    "https://www.legislation.gov.uk/ukpga/1996/18/section/94/../../../etc",
    "https://www.legislation.gov.uk/ukpga/1996/18/section/94?x=1",
    "https://www.legislation.gov.uk.evil.com/ukpga/1996/18/section/94",
    "https://www.legislation.gov.uk/ukpga/1996/18",
    "",
])
def test_rejects_bad_urls(h, bad):
    r = requests.get(EP, params={"url": bad}, headers=h, timeout=30)
    assert r.status_code == 400, r.text
    assert "legislation.gov.uk" in r.json().get("detail", "")


def test_missing_url_param(h):
    r = requests.get(EP, headers=h, timeout=30)
    assert r.status_code == 422


# No stored record while site in maintenance -> 404, or 200 if reachable/stored
def test_unknown_provision_404_not_500(h):
    r = requests.get(EP, params={"url": "https://www.legislation.gov.uk/ukpga/2015/15/section/24"}, headers=h, timeout=60)
    assert r.status_code in (404, 200), r.text
    if r.status_code == 404:
        assert "no verified official record" in r.json()["detail"]
    else:
        d = r.json()
        for k in ("status", "fresh", "verified_at", "licence", "url"):
            assert k in d


# Rate limit (run last; uses up the per-minute budget)
def test_rate_limit_429(h):
    codes = []
    for i in range(34):
        r = requests.get(EP, params={"url": f"https://www.legislation.gov.uk/ukpga/1996/18/section/{100 + i}"}, headers=h, timeout=60)
        codes.append(r.status_code)
        if r.status_code == 429:
            break
    assert 429 in codes, codes
    assert 500 not in codes
    r = requests.get(EP, params={"url": GOOD}, headers=h, timeout=30)
    assert r.status_code == 429
    assert "Too many lookups" in r.json()["detail"]


# Control Centre aggregated perf
def test_control_overview_lex_performance(h):
    r = requests.get(f"{BASE_URL}/api/admin/control/overview", params={"period": "30d"}, headers=h, timeout=60)
    assert r.status_code == 200, r.text
    p = r.json().get("lex_performance")
    print("lex_performance:", p)
    if p is None:
        pytest.skip("no lex_performance in overview")
    for k in ("answers", "measured", "total_s", "deep_model_share", "everyday_share", "cost_per_answer_gbp", "requests"):
        assert k in p
    txt = str(p).lower()
    for banned in ("message", "question", "answer_text", "content", "email"):
        assert banned not in txt.replace("answers", "")
