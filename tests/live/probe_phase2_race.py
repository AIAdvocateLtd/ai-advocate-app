import sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "/app/tests/live")
from test_phase2_case_intel_live import API, USER, _login, _pdf, _upload, _new_case, CREATED_CASES, TEXT

s = _login(*USER)
try:
    cid = _new_case(s)
    data = _pdf([TEXT + "restore"])
    d1 = _upload(s, cid, "TEST_r.pdf", data, "application/pdf").json(); time.sleep(2)
    s.delete(f"{API}/case-items/{d1['id']}")
    d2 = _upload(s, cid, "TEST_r.pdf", data, "application/pdf").json(); time.sleep(2)
    rr = s.post(f"{API}/recycle-bin/restore/case_item/{d1['id']}")
    docs = s.get(f"{API}/cases/{cid}/documents").json()["documents"]
    items = s.get(f"{API}/cases/{cid}").json()["items"]
    print("restore", rr.status_code, "docs", [(d["item_id"][:6], d["version"], d["sha256"][:6]) for d in docs], "items", len(items))
    # concurrent identical uploads
    cid2 = _new_case(s)
    big = _pdf([TEXT + f"p{i}" for i in range(60)])
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda _: _upload(s, cid2, "TEST_conc.pdf", big, "application/pdf").json(), range(4)))
    time.sleep(4)
    items = s.get(f"{API}/cases/{cid2}").json()["items"]
    docs = s.get(f"{API}/cases/{cid2}/documents").json()["documents"]
    print("concurrent: ids", len({r["id"] for r in res}), "items", len(items), "docs", [(d["version"], d["status"]) for d in docs])
finally:
    for c in CREATED_CASES:
        s.delete(f"{API}/cases/{c}")
