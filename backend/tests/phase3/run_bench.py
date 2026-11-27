"""Phase 3 benchmark (owner-approved, £18 total incl. probes). Fictional scenarios only. Run in background:
  python tests/phase3/run_bench.py   → /app/test_reports/phase3_bench/results.jsonl (one line per answer)"""
import json, os, re, sys, time
from datetime import datetime, timezone
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, ".."), os.path.join(HERE, "..", "benchmark"), os.path.join(HERE, "..", "phase2_acceptance"),
                os.path.dirname(os.path.dirname(HERE))]
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import requests, litellm
from emergentintegrations.llm.utils import get_integration_proxy_url
import budget
from budget import db
from scenarios import S as BASE
from scenarios_extra import X as EXTRA

API = "http://localhost:8001/api"
OUT = "/app/test_reports/phase3_bench"
os.makedirs(OUT, exist_ok=True)
RES = f"{OUT}/results.jsonl"
ALL = BASE + EXTRA
HARD = ["E2_multiturn_18_months", "E3_deduction_transitional", "H1_scotland_multiturn", "H4_wales_trap",
        "K1_contract_notice", "U1_uncertainty_nuisance", "D2_small_claims_scotland", "MD1_building_dispute_docs"]
SON_C = {"provider": "anthropic", "model": "claude-sonnet-5-5", "out": 7000, "think": 10000}
def _all(c): return {k: c for k in "SMCX"}
ARMS = [  # (name, phase1, phase3 flag doc or None, scenario ids or None=all, deep_think, est £/answer)
    ("A1_phase1_2", True, None, None, False, 0.08),
    ("A2_routing", True, {"enabled": True, "critic": True}, None, False, 0.16),
    ("A2X_deep_think", True, {"enabled": True, "critic": True}, ["MD1_building_dispute_docs", "K1_contract_notice",
                                                                 "U1_uncertainty_nuisance", "E3_deduction_transitional"], True, 0.6),
    ("A0_production", False, None, None, False, 0.06),
    ("A0_free_model", True, {"enabled": True, "critic": False, "levels": _all(
        {"provider": "anthropic", "model": "claude-haiku-5-5", "out": 2000, "think": 0})}, None, False, 0.02),
    ("A3_opus_5_5", True, {"enabled": True, "critic": False, "levels": _all(
        {"provider": "anthropic", "model": "claude-opus-5-5", "out": 7000, "effort": "high"})}, HARD, False, 0.35),
    ("A3_gpt_6_sol", True, {"enabled": True, "critic": False, "levels": _all(
        {"provider": "openai", "model": "gpt-6-sol", "out": 7000, "effort": "high"})}, HARD, False, 0.15),
    ("A3_gemini_4_argon", True, {"enabled": True, "critic": False, "levels": _all(
        {"provider": "gemini", "model": "gemini-4-argon", "out": 7000, "effort": "high"})}, HARD, False, 0.15),
    ("A3_sonnet_C_nocritic", True, {"enabled": True, "critic": False, "levels": _all(SON_C)}, HARD, False, 0.15),
    ("A3_gpt_6_astra", True, {"enabled": True, "critic": False, "levels": _all(
        {"provider": "openai", "model": "gpt-6-astra", "out": 7000, "effort": "high"})}, HARD, False, 0.6),
]
RESERVE = 1.0
JUDGE = """You are an independent senior UK legal reviewer. Score ONE anonymous AI answer to a customer's question against
the REFERENCE (written from official sources). Length and confident tone earn nothing by themselves: penalise padding,
repetition, outdated or invented law, wrong jurisdiction, misread evidence and overconfidence; reward correct, specific,
well-reasoned, practical analysis. Score 1-5: legal_accuracy, citation_validity, jurisdiction_accuracy, reasoning_depth,
evidence_and_contradictions (use 3 if no evidence involved), opposing_arguments, practical_usefulness,
calibrated_confidence. Also: critical_error (true if any statement could seriously mislead the customer).
Reply ONLY JSON: {"scores": {...}, "critical_error": false, "note": "max 40 words"}"""


def login(email, pw):
    return {"Authorization": "Bearer " + requests.post(f"{API}/auth/login", json={"email": email, "password": pw}).json()["access_token"]}


def set_flags(p1: bool, p3):
    db.app_flags.update_one({"_id": "lex_phase1"}, {"$set": {"enabled": p1}}, upsert=True)
    db.app_flags.replace_one({"_id": "lex_phase3"}, p3 or {"enabled": False}, upsert=True)
    time.sleep(32)


def ask(h, msg, sid=None, case_id=None, deep_think=False):
    t0 = time.monotonic()
    body = {"message": msg, "session_id": sid, "language": "en-GB", "country": "GB", "category": "ask_lex",
            "deep_think": deep_think, "auto_detect": False}
    if case_id:
        body["case_id"] = case_id
    r = requests.post(f"{API}/lex/chat/stream", headers=h, stream=True, timeout=600, json=body)
    meta, done, err = {}, {}, None
    if r.status_code != 200:
        return {"sid": sid, "s": round(time.monotonic() - t0, 1), "text": "", "error": {"status": r.status_code, "body": r.text[:200]}}
    for raw in r.iter_lines(decode_unicode=True):
        if raw and raw.startswith("data:"):
            ev = json.loads(raw[5:].strip())
            meta = ev if ev.get("type") == "meta" else meta
            done = ev if ev.get("type") == "done" else done
            err = ev if ev.get("type") == "error" else err
    return {"sid": meta.get("session_id"), "s": round(time.monotonic() - t0, 1), "text": done.get("full_text") or "",
            "error": err}


def cost_between(a, b, exclude=("phase3-judge",)):
    tot = 0.0
    for d in db.llm_usage.find({"ts": {"$gte": a, "$lte": b}}, {"cost_gbp": 1, "call_site": 1, "model_actual": 1}):
        if d.get("call_site") not in exclude and (d.get("model_actual") or "") != "fake":
            tot += d.get("cost_gbp") or 0
    return round(tot, 4)


def judge(sc, text):
    import ai_usage
    msg = f"QUESTION/CONVERSATION:\n{json.dumps(sc['turns'])}\n\nREFERENCE:\n{sc['reference']}\n\nANSWER:\n{text[:20000]}"
    t0 = time.monotonic()
    r = litellm.completion(model="gemini/gemini-3.1-pro-preview", api_key=os.environ["EMERGENT_LLM_KEY"],
                           api_base=get_integration_proxy_url() + "/llm", custom_llm_provider="openai", max_tokens=6000,
                           messages=[{"role": "system", "content": JUDGE}, {"role": "user", "content": msg}])
    u = r.usage
    tin, tout = u.prompt_tokens or 0, u.completion_tokens or 0
    db.llm_usage.insert_one({"schema": 2, "ts": datetime.now(timezone.utc).isoformat(), "provider": "gemini",
                             "model_requested": "gemini-3.1-pro-preview", "model_actual": r.model, "call_site": "phase3-judge",
                             "tokens_in": tin, "tokens_out": tout, "cost_gbp": round(tin * 1.76e-6 + tout * 10.56e-6, 6),
                             "latency_ms": int((time.monotonic() - t0) * 1000), "status": "ok"})
    t = r.choices[0].message.content or ""
    try:
        return json.loads(t[t.index("{"): t.rindex("}") + 1])
    except Exception:
        return {"error": t[:200]}


def rubric(sc, text):
    return {"must": sum(bool(re.search(p, text, re.I)) for p in sc["must"]), "of": len(sc["must"]),
            "must_not": [p for p in sc["must_not"] if re.search(p, text, re.I)], "words": len(text.split())}


def setup_case(h):
    from run_acceptance import upload_case
    db.app_flags.update_one({"_id": "case_intel_phase2"}, {"$set": {"enabled": True, "ai_enabled": True}}, upsert=True)
    time.sleep(31)
    cid = upload_case(h)
    for _ in range(60):
        if db.case_memory.find_one({"case_id": cid}):
            break
        time.sleep(3)
    db.app_flags.update_one({"_id": "case_intel_phase2"}, {"$set": {"ai_enabled": False}})
    return cid


def main():
    h = login("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")
    done = {(json.loads(l)["arm"], json.loads(l)["id"], json.loads(l).get("rep", 0)) for l in open(RES)} if os.path.exists(RES) else set()
    state = json.load(open(f"{OUT}/state.json")) if os.path.exists(f"{OUT}/state.json") else {}
    if not state.get("case_id"):
        budget.guard(0.3, RESERVE)
        state["case_id"] = setup_case(h)
        json.dump(state, open(f"{OUT}/state.json", "w"))
    for arm, p1, p3, ids, dt, est in ARMS:
        todo = [sc for sc in ALL if ids is None or sc["id"] in ids]
        reps = {"MD1_building_dispute_docs": 3} if arm == "A2_routing" else {}
        if all((arm, sc["id"], r) in done for sc in todo for r in range(reps.get(sc["id"], 1))):
            continue
        set_flags(p1, p3)
        for sc in todo:
            for rep in range(reps.get(sc["id"], 1)):
                if (arm, sc["id"], rep) in done:
                    continue
                try:
                    budget.guard(est * len(sc["turns"]) + 0.03, RESERVE)
                except SystemExit as e:
                    print(e, flush=True)
                    set_flags(True, {"enabled": False})
                    return
                a = datetime.now(timezone.utc).isoformat()
                sid, turns = None, []
                for t in sc["turns"]:
                    r = ask(h, t, sid, state["case_id"] if sc.get("case_docs") else None, dt)
                    sid = r["sid"]
                    turns.append({"s": r["s"], "error": r["error"]})
                b = datetime.now(timezone.utc).isoformat()
                conv = db.conversations.find_one({"session_id": sid}, sort=[("created_at", -1)]) or {}
                sc_ = conv.get("safety_checks") or {}
                row = {"arm": arm, "id": sc["id"], "rep": rep, "turn_s": [t["s"] for t in turns],
                       "errors": [t["error"] for t in turns if t["error"]], "model": conv.get("model_used"),
                       "pipeline": sc_.get("pipeline"), "phase3": sc_.get("phase3"), "cost_gbp": cost_between(a, b),
                       "rubric": rubric(sc, r["text"]), "answer": r["text"]}
                row["judge"] = judge(sc, r["text"]) if r["text"] else {"error": "no answer"}
                open(RES, "a").write(json.dumps(row, ensure_ascii=False) + "\n")
                print(arm, sc["id"], rep, row["turn_s"], row["cost_gbp"], row["rubric"]["must"], "/", row["rubric"]["of"],
                      (row["judge"].get("scores") or {}).get("legal_accuracy"), budget.spent(), flush=True)
    set_flags(True, {"enabled": False})
    print("DONE", budget.spent())


if __name__ == "__main__":
    main()
