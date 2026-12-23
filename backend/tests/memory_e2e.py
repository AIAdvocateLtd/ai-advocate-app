import json, os, sys, time, requests
API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
EMAIL, PW = sys.argv[1], sys.argv[2]
T = requests.post(f"{API}/auth/login", json={"email": EMAIL, "password": PW}).json()["access_token"]
H = {"Authorization": f"Bearer {T}"}


def ask(msg, sid):
    t = time.time(); txt = ""; meta = None
    with requests.post(f"{API}/lex/chat/stream", headers=H, json={"message": msg, "session_id": sid, "auto_detect": False,
                       "language": "en-GB", "country": "GB"}, stream=True, timeout=400) as r:
        for line in r.iter_lines():
            if line.startswith(b"data: "):
                d = json.loads(line[6:])
                if d.get("type") == "done":
                    txt, meta = d.get("full_text", ""), d.get("memory")
    return {"msg": msg, "secs": round(time.time() - t), "memory": meta, "answer": txt[:900]}


out = []
for step in json.loads(sys.argv[3]):
    if step.get("sleep"):
        time.sleep(step["sleep"]); continue
    if step.get("get"):
        out.append({"get": step["get"], "res": requests.get(f"{API}{step['get']}", headers=H).json()}); continue
    out.append(ask(step["msg"], step["sid"]))
    print(json.dumps(out[-1])[:300], flush=True)
json.dump(out, open(sys.argv[4], "w"), indent=1)
print("DONE")
