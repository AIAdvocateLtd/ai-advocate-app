# Iter106: erased accounts read-only (409), letter export endpoints, memory choice, flag_conflicts Date check
import os, sys, datetime, pytest, requests

sys.path.insert(0, "/app/backend")
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
ADMIN = ("admin@aiadvocate.co.uk", "AdminLex2026!")
MEMB = ("qa.memB.preview@aiadvocate.co.uk", "QaPreview2026!pro")


def _login(email, pw):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def admin():
    return _login(*ADMIN)


# --- Admin: Recently deleted list, erased rows masked
def test_deleted_list_erased_rows_masked(admin):
    r = admin.get(f"{BASE_URL}/api/admin/users/deleted", timeout=30)
    assert r.status_code == 200
    users = r.json()["users"]
    erased = [u for u in users if u.get("erased")]
    assert erased, "no erased rows"
    for u in erased:
        assert "email" not in u and "full_name" not in u
        assert u["reference"].startswith("Account …") and u["reference"].endswith(u["id"][-6:])


# --- Admin: restore/purge refuse erased accounts with 409
@pytest.mark.parametrize("action", ["restore", "purge"])
def test_restore_purge_erased_409(admin, action):
    uid = admin.get(f"{BASE_URL}/api/admin/users/deleted", timeout=30).json()["users"]
    erased = [u for u in uid if u.get("erased")][0]
    email = f"deleted-{erased['id']}@ai-advocate.local"
    r = admin.post(f"{BASE_URL}/api/admin/users/{action}", json={"email": email}, timeout=30)
    assert r.status_code == 409, r.text
    assert "permanently erased" in r.json().get("detail", "")


# --- Letter-only exports (no AI)
def test_export_docx_and_pdf_inline(admin):
    body = "Dear Sir or Madam,\n\nI appeal my dismissal.\n\nYours faithfully,\nTest Person"
    r = admin.post(f"{BASE_URL}/api/export/docx", json={"title": "Letter", "body": body, "filename": "letter"}, timeout=60)
    assert r.status_code == 200 and r.content[:2] == b"PK", r.text[:200]
    r2 = admin.post(f"{BASE_URL}/api/pdf/inline", json={"title": "Letter", "body": body, "filename": "letter.pdf"}, timeout=60)
    assert r2.status_code == 200 and r2.content[:4] == b"%PDF", r2.text[:200]


# --- flag_conflicts adds Date check note on differing time-limit date
def test_flag_conflicts_date_check():
    import deadline_calc
    items = [{"title": "Employment tribunal claim deadline", "due": "2027-05-14"}]
    ans = "You must contact Acas before the time limit of 14 March 2027 to bring a claim.\n\nNext steps: gather documents."
    out, rep = deadline_calc.flag_conflicts(ans, items, "I was dismissed on 15 December 2026")
    assert rep["conflicts"] == 1 and "Date check" in out
    same, rep2 = deadline_calc.flag_conflicts("The time limit is 14 May 2027.", items, "")
    assert rep2["conflicts"] == 0 and "Date check" not in same


# --- BUG (iter106): commencement/rule dates ("on or after 1 October 2026", "from 1 January 2027") must NOT trigger Date check
def test_flag_conflicts_ignores_commencement_dates():
    import deadline_calc
    items = [{"title": "ET1 claim", "due": "2027-06-14"}]
    ans = ("The time limit ends on 14 June 2027.\n\nFor dismissals on or after 1 October 2026 the limit is 6 months less one day.\n\n"
           "For dismissals before 1 January 2027 you need 2 years' service.\n\nNext steps")
    out, rep = deadline_calc.flag_conflicts(ans, items, "I was dismissed on 15 December 2026")
    assert rep["conflicts"] == 0, f"false-positive Date check: {out[-600:]}"


# --- Memory choice: memB after $unset lex_memory gets choice_needed, then "without memory" clears it
def test_memory_choice_flow():
    s = _login(*MEMB)
    d = s.get(f"{BASE_URL}/api/memory", timeout=30).json()["settings"]
    print("before", d)
    if not d.get("choice_needed"):
        pytest.skip("memB already chose (UI test may have chosen)")
    r = s.put(f"{BASE_URL}/api/memory/settings", json={"enabled": False}, timeout=30)
    assert r.status_code == 200
    d2 = s.get(f"{BASE_URL}/api/memory", timeout=30).json()["settings"]
    assert d2["enabled"] is False and d2["choice_needed"] is False
