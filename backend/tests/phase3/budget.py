"""Shared £18 Phase 3 budget ledger: every live call made by Phase 3 tests is summed from llm_usage since START."""
import os
from pymongo import MongoClient

START = "2026-11-27T14:20:00"
CAP_GBP = 18.0
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def spent() -> float:
    tot = 0.0
    for d in db.llm_usage.find({"ts": {"$gte": START}}, {"cost_gbp": 1, "model_actual": 1}):
        if (d.get("model_actual") or "") != "fake":
            tot += d.get("cost_gbp") or 0
    return round(tot, 4)


def guard(next_est: float, reserve: float = 0.0):
    s = spent()
    if s + next_est + reserve > CAP_GBP:
        raise SystemExit(f"BUDGET STOP: spent £{s:.3f}, next ≈ £{next_est:.3f}, reserve £{reserve:.2f}")
    return s
