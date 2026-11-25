"""Concurrency check: Ask Lex + Letter Reader + Outcome Predictor at once while a probe measures server responsiveness."""
import json, time, threading
import requests

API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
h = {"Authorization": "Bearer " + requests.post(f"{API}/auth/login", json={"email": "qa.pro.preview@aiadvocate.co.uk", "password": "QaPreview2026!pro"}, timeout=60).json()["access_token"]}
res, probes, stop = {}, [], threading.Event()


def timed(name, fn):
    t = time.time()
    try:
        r = fn(); res[name] = (r.status_code, round(time.time() - t, 1), r.text[:160])
    except Exception as e:
        res[name] = ("ERR", round(time.time() - t, 1), repr(e)[:160])


def probe():
    while not stop.is_set():
        t = time.time()
        try:
            requests.get(f"{API}/subscription/tiers", timeout=60); probes.append(round(time.time() - t, 2))
        except Exception:
            probes.append(99)
        time.sleep(1)


doc = requests.post(f"{API}/lex/upload", headers=h, files={"file": ("notice.txt", b"Fictional. Riverside Lettings, Leeds. 2 November 2026. Notice seeking possession under Housing Act 1988 section 8, Ground 8. Pay arrears of 2,400 pounds by 16 November 2026.", "text/plain")}, timeout=60).json()["doc_id"]
jobs = {
    "ask_lex": lambda: requests.post(f"{API}/lex/chat", headers=h, json={"message": "My employer has not paid my final wages after I resigned. What can I do in England?", "language": "en-GB", "country": "GB"}, timeout=240),
    "letter_reader": lambda: requests.post(f"{API}/document/analyze", headers=h, data={"doc_id": doc, "country": "GB", "language": "en-GB"}, timeout=240),
    "outcome": lambda: requests.post(f"{API}/outcome/predict", headers=h, json={"case_summary": "Fictional. My landlord in Leeds kept £400 of my £1,000 deposit for cleaning although my check-out photos show the flat clean.", "category": "housing", "country": "GB", "language": "en-GB"}, timeout=240),
}
pt = threading.Thread(target=probe); pt.start()
ts = [threading.Thread(target=timed, args=(k, f)) for k, f in jobs.items()]
[t.start() for t in ts]; [t.join() for t in ts]
stop.set(); pt.join()
print(json.dumps(res, indent=1))
print("probe n", len(probes), "max", max(probes), "p50", sorted(probes)[len(probes) // 2], "over 2s", sum(1 for p in probes if p > 2))
