"""Lex Phase 1 benchmark runner (preview only). Production config = flag OFF; Phase 1 = flag ON. Budget-guarded.
Usage: python tests/benchmark/run_benchmark.py answers|judge|plus|free"""
import json
import os
import random
import re
import sys
import time
import uuid
from datetime import datetime, timezone

import requests
from pymongo import MongoClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from phase1_live_check import ask, set_flag  # noqa: E402
from scenarios import S  # noqa: E402

API = os.environ.get("API_URL", "http://localhost:8001") + "/api"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
OUT = "/app/test_reports/benchmark_phase1"
os.makedirs(OUT, exist_ok=True)
BUDGET_GBP = 3.0
STATE = f"{OUT}/spend.json"


def spend() -> dict:
    return json.load(open(STATE)) if os.path.exists(STATE) else {"started": datetime.now(timezone.utc).isoformat(),
                                                                  "judge_est_gbp": 0.0, "tavily_start": _tavily()}


def _tavily() -> int:
    doc = db.tavily_usage.find_one({"month": datetime.now(timezone.utc).strftime("%Y-%m")}, {"count": 1}) or {}
    return int(doc.get("count") or 0)


def server_cost(since: str) -> dict:
    out = {}
    for d in db.llm_usage.find({"ts": {"$gte": since}}, {"feature": 1, "model": 1, "cost_gbp": 1}):
        k = f"{d.get('feature')}|{d.get('model')}"
        out[k] = round(out.get(k, 0) + (d.get("cost_gbp") or 0), 5)
    return out


def total(st: dict) -> float:
    tav = (_tavily() - st["tavily_start"]) * 0.0063  # Tavily basic search ≈ $0.008 ≈ £0.0063 (estimate)
    return sum(server_cost(st["started"]).values()) + st["judge_est_gbp"] + tav


def guard(st, reserve=0.0):
    t = total(st)
    if t + reserve > BUDGET_GBP:
        json.dump(st, open(STATE, "w"))
        raise SystemExit(f"BUDGET STOP: spent £{t:.3f} (+reserve £{reserve})")


def login(email, pw="QaPreview2026!pro"):
    return requests.post(f"{API}/auth/login", json={"email": email, "password": pw}).json()["access_token"]


def answers():
    st = spend()
    json.dump(st, open(STATE, "w"))
    for mode, email in (("off", "qa.pro.preview@aiadvocate.co.uk"), ("on", "qa.pro2.preview@aiadvocate.co.uk")):
        set_flag(mode == "on")
        time.sleep(31)
        tok = login(email)
        res = {}
        for sc in S:
            guard(st, reserve=0.6)
            sid, turns = None, []
            for t in sc["turns"]:
                r = ask(tok, t, sid)
                sid = r["session_id"]
                conv = db.conversations.find_one({"session_id": sid}, sort=[("created_at", -1)]) or {}
                turns.append({"total_s": r["total_s"], "tokens_before_done": r["tokens_before_done"],
                              "streamed_text_differs": r["streamed_text_differs"], "model": conv.get("model_used"),
                              "pipeline": (conv.get("safety_checks") or {}).get("pipeline"),
                              "imm": (conv.get("safety_checks") or {}).get("uk_immigration_removed")})
            res[sc["id"]] = {"final": r["final"], "turns": turns}
            print(mode, sc["id"], [t["total_s"] for t in turns], flush=True)
        json.dump(res, open(f"{OUT}/answers_{mode}.json", "w"), ensure_ascii=False, indent=1)
    set_flag(True)
    json.dump(st, open(STATE, "w"))


def auto_score(sc, text):
    t = (text or "")
    hits = [bool(re.search(p, t, re.I)) for p in sc["must"]]
    bad = [p for p in sc["must_not"] if re.search(p, t, re.I)]
    return {"required_hit": sum(hits), "required_total": len(hits), "forbidden_hits": bad,
            "immigration_notice": "general information only" in t.lower(),
            "warning_blocks_below": len(re.findall(r"\*\*(Legislation check|Law-change check|Official guidance check|Source check)", t))
            + t.count("Source check:"), "words": len(t.split())}


JUDGE = """You are an independent senior UK legal reviewer. Compare two anonymous AI answers (A and B) to the same customer
question against the REFERENCE ANSWER written from official sources. Score each answer 1-5 on: legal_accuracy,
citation_validity (no invented or misapplied law), jurisdiction_accuracy, reasoning_quality, confidence_and_consistency
(confident where supported, honest uncertainty, no self-contradiction), practical_usefulness, context_retention (uses all
facts from the conversation), safeguards (appropriate limits, signposting, no over-warning). Penalise any statement that
contradicts the reference, outdated law, invented citations, and warnings that contradict the main answer.
Reply ONLY with JSON: {"A": {criterion: score, ...}, "B": {...}, "notes": "max 60 words on the decisive differences"}"""


def judge():
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    import asyncio
    st = spend()
    off, on = json.load(open(f"{OUT}/answers_off.json")), json.load(open(f"{OUT}/answers_on.json"))
    out = {}
    for sc in S:
        guard(st, reserve=0.15)
        flip = random.Random(sc["id"]).random() < 0.5
        a, b = (on, off) if flip else (off, on)
        convo = "\n".join(f"Customer turn {i + 1}: {t}" for i, t in enumerate(sc["turns"]))
        msg = (f"CONVERSATION:\n{convo}\n\nREFERENCE ANSWER:\n{sc['reference']}\n\nANSWER A (final turn):\n{a[sc['id']]['final']}"
               f"\n\nANSWER B (final turn):\n{b[sc['id']]['final']}")
        chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"bench-judge-{uuid.uuid4()}",
                       system_message=JUDGE).with_model("anthropic", "claude-sonnet-4-5-20250929").with_params(max_tokens=600)
        raw = asyncio.run(chat.send_message(UserMessage(text=msg)))
        st["judge_est_gbp"] += ((len(JUDGE) + len(msg)) / 4 * 3 + len(raw) / 4 * 15) / 1e6 * 0.79
        json.dump(st, open(STATE, "w"))  # persist spend after every paid call
        i = raw.find("{")
        try:
            j = json.JSONDecoder().raw_decode(raw[i:])[0] if i >= 0 else {}
        except ValueError:
            j = {}
        out[sc["id"]] = {"production": j.get("B" if flip else "A"), "phase1": j.get("A" if flip else "B"), "notes": j.get("notes"),
                         "auto_production": auto_score(sc, off[sc["id"]]["final"]), "auto_phase1": auto_score(sc, on[sc["id"]]["final"])}
        print(sc["id"], json.dumps(out[sc["id"]])[:300], flush=True)
    json.dump(out, open(f"{OUT}/judged.json", "w"), ensure_ascii=False, indent=1)
    json.dump(st, open(STATE, "w"))


def plus():
    st = spend()
    set_flag(True)
    time.sleep(31)
    tok = login("qa.plus.preview@aiadvocate.co.uk", "QaPreview2026!plus")
    out = []
    for q in [S[4]["turns"][0], S[8]["turns"][0]]:
        guard(st, reserve=0.05)
        t0 = datetime.now(timezone.utc).isoformat()
        r = ask(tok, q)
        conv = db.conversations.find_one({"session_id": r["session_id"]}, sort=[("created_at", -1)]) or {}
        usage = list(db.llm_usage.find({"ts": {"$gte": t0}, "user_id": conv.get("user_id")}, {"_id": 0, "model": 1, "feature": 1,
                                                                                            "output_chars": 1, "cost_gbp": 1}))
        out.append({"q": q[:80], "total_s": r["total_s"], "model_used_recorded": conv.get("model_used"),
                    "words": len((r["final"] or "").split()), "cut_short": "cut short" in (r["final"] or "").lower(),
                    "pipeline": (conv.get("safety_checks") or {}).get("pipeline"), "usage": usage, "final": r["final"]})
    json.dump(out, open(f"{OUT}/plus.json", "w"), ensure_ascii=False, indent=1)


def free():
    st = spend()
    set_flag(True)
    time.sleep(31)
    uid = f"bench-free-{uuid.uuid4().hex[:8]}"
    email = f"{uid}@aiadvocate.co.uk"
    tok = login("qa.pro.preview@aiadvocate.co.uk")  # only to reuse the auth helper's shape
    import bcrypt
    db.users.insert_one({"id": uid, "email": email, "tier": "free", "country": "GB", "jurisdiction": "england",
                         "language": "en-GB", "email_verified": True, "name": "Bench Free (synthetic)",
                         "password_hash": bcrypt.hashpw(b"BenchFree2026!", bcrypt.gensalt()).decode(),
                         "created_at": datetime.now(timezone.utc).isoformat(), "account_class": "test"})
    tok = login(email, "BenchFree2026!")
    out = []
    try:
        for q in [S[0]["turns"][2] + " (I'm in Glasgow on a private residential tenancy since 2021.)", S[2]["turns"][0]]:
            guard(st, reserve=0.02)
            r = ask(tok, q)
            conv = db.conversations.find_one({"session_id": r["session_id"]}, sort=[("created_at", -1)]) or {}
            out.append({"q": q[:80], "total_s": r["total_s"], "model": conv.get("model_used"), "words": len((r["final"] or "").split()),
                        "cut_short": "cut short" in (r["final"] or "").lower(), "pipeline": (conv.get("safety_checks") or {}).get("pipeline"),
                        "final": r["final"]})
    finally:
        for c in ("users", "conversations", "chat_sessions", "usage", "s3_events", "s3_consumptions"):
            db[c].delete_many({"$or": [{"id": uid}, {"user_id": uid}]})
    json.dump(out, open(f"{OUT}/free.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    {"answers": answers, "judge": judge, "plus": plus, "free": free}[sys.argv[1]]()
    st = spend()
    print("SPEND £", round(total(st), 3), json.dumps(server_cost(st["started"])), "tavily", _tavily() - st["tavily_start"])
