# Edge-case probes for Phase 2 (live preview). Prints findings; cleans up its own cases/items.
import io, os, sys, time, uuid
sys.path.insert(0, "/app/tests/live")
from test_phase2_case_intel_live import API, DB, USER, _login, _pdf, _upload, _new_case, CREATED_CASES, TEXT

s = _login(*USER)


def wait(cid, did, t=8):
    end = time.time() + t
    while time.time() < end:
        for d in s.get(f"{API}/cases/{cid}/documents").json()["documents"]:
            if d["id"] == did and d["status"] != "processing":
                return d
        time.sleep(0.5)


try:
    # 1. rapid identical uploads
    cid = _new_case(s)
    data = _pdf([TEXT + "rapid"])
    a = _upload(s, cid, "TEST_rapid.pdf", data, "application/pdf").json()
    b = _upload(s, cid, "TEST_rapid.pdf", data, "application/pdf").json()
    time.sleep(3)
    items = s.get(f"{API}/cases/{cid}").json()["items"]
    docs = s.get(f"{API}/cases/{cid}/documents").json()["documents"]
    print("1 rapid dup: same_id=", a["id"] == b["id"], "dup flag=", b.get("duplicate"), "items=", len(items),
          "docs=", [(d["version"], d["status"]) for d in docs])

    # 2. delete then re-upload identical -> version?
    cid2 = _new_case(s)
    d1 = _upload(s, cid2, "TEST_v.pdf", data, "application/pdf").json()
    wait(cid2, d1["document"]["id"])
    s.delete(f"{API}/case-items/{d1['id']}")
    d2 = _upload(s, cid2, "TEST_v.pdf", data, "application/pdf").json()
    x = wait(cid2, d2["document"]["id"])
    print("2 reupload after delete: dup=", d2.get("duplicate"), "new item=", d2["id"] != d1["id"], "version=", x and x["version"])
    # restore old item -> two live items with same sha?
    rr = s.post(f"{API}/recycle-bin/case_item/{d1['id']}/restore")
    docs = s.get(f"{API}/cases/{cid2}/documents").json()["documents"]
    print("2b restore status", rr.status_code, "live docs after restore=", [(dd["item_id"][:6], dd["version"]) for dd in docs])

    # 3. legacy relink
    cid3 = _new_case(s)
    import hashlib
    ldata = (TEXT * 2).encode()
    lid = str(uuid.uuid4())
    DB.case_items.insert_one({"id": lid, "case_id": cid3, "user_id": DB.cases.find_one({"id": cid3})["user_id"],
                              "item_type": "document", "title": "TEST_legacy", "filename": "TEST_legacy.txt",
                              "sha256": hashlib.sha256(ldata).hexdigest(), "created_at": "2026-01-01T00:00:00+00:00"})
    DB.cases.update_one({"id": cid3}, {"$inc": {"items_count": 1}})
    r = _upload(s, cid3, "TEST_legacy.txt", ldata, "text/plain").json()
    c = s.get(f"{API}/cases/{cid3}").json()
    print("3 legacy relink: same id=", r["id"] == lid, "relinked=", r.get("relinked"), "items=", len(c["items"]),
          "items_count=", c.get("items_count"))
    w = wait(cid3, r["document"]["id"])
    print("3b status", w and w["status"])

    # 4. empty txt, damaged pdf, case-level purge
    cid4 = _new_case(s)
    e = _upload(s, cid4, "TEST_empty.txt", b"", "text/plain").json()
    print("4 empty txt:", (wait(cid4, e["document"]["id"]) or {}).get("status"), (wait(cid4, e["document"]["id"]) or {}).get("error"))
    dm = _upload(s, cid4, "TEST_bad.pdf", b"%PDF-1.4 garbage", "application/pdf").json()
    w = wait(cid4, dm["document"]["id"])
    print("4b damaged pdf:", w and (w["status"], w["error"]))
    t = _upload(s, cid4, "TEST_keep.txt", (TEXT * 2).encode(), "text/plain").json()
    wait(cid4, t["document"]["id"])
    s.delete(f"{API}/cases/{cid4}")
    print("4c upload to deleted case:", _upload(s, cid4, "TEST_z.txt", b"abc" * 20, "text/plain").status_code,
          "docs on deleted case:", s.get(f"{API}/cases/{cid4}/documents").status_code)
    pr = s.delete(f"{API}/recycle-bin/case/{cid4}")
    rec = DB.case_documents.find_one({"id": t["document"]["id"]})
    print("4d purge case:", pr.status_code, "shredded=", rec.get("shredded"), "key gone=", "wrapped_key" not in rec,
          "pages=", DB.case_doc_pages.count_documents({"doc_id": t["document"]["id"]}))
    CREATED_CASES.pop(cid4, None)

    # 5. tips param variants
    for p in ({"language": "EN", "country": "gb"}, {"language": "", "country": "GB"}, {}, {"language": "es-ES", "country": "GB"},
              {"language": "cy", "country": "GB"}, {"language": "en-GB", "country": ""}):
        j = s.get(f"{API}/tips/daily", params=p).json()
        print("5 tips", p, "->", j.get("source"), j.get("reason"), bool(j.get("tip")))
finally:
    for cid in list(CREATED_CASES):
        s.delete(f"{API}/cases/{cid}")
    print("cleanup cases:", list(CREATED_CASES))
