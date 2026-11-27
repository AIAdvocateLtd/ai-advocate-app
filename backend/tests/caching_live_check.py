"""Owner-approved live check (max £0.03): does provider prompt caching work through the Emergent proxy?
Uses only public, reusable Lex instructions as the shared prefix. Run manually: python tests/caching_live_check.py"""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import litellm  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402
from emergentintegrations.llm.utils import get_integration_proxy_url  # noqa: E402

import ai_usage  # noqa: E402
import lex_phase1  # noqa: E402

BUDGET = 0.028
RATES = {("openai", "gpt-5.2"): (2.65, 13.20), ("anthropic", "claude-sonnet-5-5"): (1.75, 8.80)}
spent = 0.0


def _u(resp):
    u = resp.usage
    d = u.model_dump() if hasattr(u, "model_dump") else dict(u)
    return d


def call(provider, model, system, question, anthropic_cache):
    global spent
    pin, pout = RATES[(provider, model)]
    est = (len(system) / 3.5) * pin / 1e6 * 1.25 + 60 * pout / 1e6
    if spent + est > BUDGET:
        raise SystemExit(f"BUDGET STOP before call: spent £{spent:.4f}")
    sys_msg = ({"role": "system", "content": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]}
               if anthropic_cache else {"role": "system", "content": system})
    params = dict(model=model, messages=[sys_msg, {"role": "user", "content": question}],
                  api_key=os.environ["EMERGENT_LLM_KEY"], api_base=get_integration_proxy_url() + "/llm",
                  custom_llm_provider="openai", max_tokens=40 if provider == "anthropic" else 200)
    t0 = time.monotonic()
    resp = litellm.completion(**params)
    ms = int((time.monotonic() - t0) * 1000)
    u = _u(resp)
    tin, tout = u.get("prompt_tokens") or 0, u.get("completion_tokens") or 0
    cost = tin * pin / 1e6 + tout * pout / 1e6
    spent += cost
    ai_usage.record(provider=provider, model_requested=model, model_actual=getattr(resp, "model", None),
                    tokens_in=tin, tokens_out=tout, input_chars=len(system) + len(question), latency_ms=ms,
                    call_site="caching-live-check")
    return {"model": getattr(resp, "model", None), "ms": ms, "usage": u, "cost_gbp_upper": round(cost, 5)}


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    ai_usage.install(db, RATES)
    system = ("You are Lex, a UK legal information assistant. Reply in one short sentence.\n\n"
              + lex_phase1.core_body("English", "GB"))
    out = {"prefix_chars": len(system)}
    for provider, model, cache in (("openai", "gpt-5.2", False), ("anthropic", "claude-sonnet-5-5", True)):
        runs = []
        for q in ("What is a tenancy deposit?", "What is a small claim?"):
            try:
                runs.append(call(provider, model, system, q, cache))
            except SystemExit:
                raise
            except Exception as e:
                runs.append({"error": str(e)[:300]})
            await asyncio.sleep(2)
        out[model] = runs
    out["spent_gbp_upper"] = round(spent, 5)
    await asyncio.sleep(1)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    asyncio.run(main())
