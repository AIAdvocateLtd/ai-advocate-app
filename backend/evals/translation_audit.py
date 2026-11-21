"""Preview: translate uploaded fictional legal documents via Ask Lex (existing /lex/upload + doc_ids). Writes /tmp/tr/out_*.txt"""
import json, sys, requests
API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0] + "/api"
JOBS = [("A", "A_de_tenancy.pdf", "application/pdf", "English", "en-GB"),
        ("B", "B_en_termination.txt", "text/plain", "Polish", "pl-PL"),
        ("C", "C_ar_letter.txt", "text/plain", "English", "en-GB"),
        ("D", "D_en_contract.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "Urdu", "ur-PK"),
        ("E", "E_es_document.pdf", "application/pdf", "French", "fr-FR"),
        ("F", "F_mixed_pl_en.txt", "text/plain", "English", "en-GB")]
acct = sys.argv[1]
only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
tok = requests.post(f"{API}/auth/login", json={"email": f"qa.{acct}.preview@aiadvocate.co.uk",
                                               "password": "QaPreview2026!" + acct.rstrip("0123456789")}).json()["access_token"]
h = {"Authorization": "Bearer " + tok}
for key, fn, ct, target, code in JOBS:
    if only and key not in only:
        continue
    up = requests.post(f"{API}/lex/upload", headers=h, files={"file": (fn, open(f"/tmp/tr/{fn}", "rb"), ct)}, timeout=120)
    did = up.json().get("doc_id") or up.json().get("id")
    msg = (f"Translate the attached document in full into {target}. Keep every clause and its numbering in the same order, "
           f"keep names, addresses, dates and amounts exactly, and do not summarise or add advice.")
    r = requests.post(f"{API}/lex/chat", headers=h, timeout=300, json={"message": msg, "language": code, "auto_detect": False,
                                                                     "doc_ids": [did], "country": "GB"})
    t = r.json().get("response", r.text) if r.ok else r.text
    open(f"/tmp/tr/out_{key}.txt", "w").write(t)
    print(key, "upload", up.status_code, "chat", r.status_code, "len", len(t), flush=True)
