"""Owner-approved model availability checks (part of the £18 Phase 3 budget)."""
import asyncio, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import litellm
from motor.motor_asyncio import AsyncIOMotorClient
from emergentintegrations.llm.utils import get_integration_proxy_url
import ai_usage
from budget import guard

Q = ("In England, within how many days must a landlord protect an assured shorthold tenancy deposit? "
     "Answer in one sentence and name the Act.")
MODELS = [("anthropic", "claude-opus-5-5", {}), ("anthropic", "claude-sonnet-5-5", {}),
          ("anthropic", "claude-haiku-5-5", {}), ("gemini", "gemini-4-argon", {}), ("gemini", "gemini-3.1-pro-preview", {}),
          ("gemini", "gemini-3.8-flash", {}),
          ("openai", "gpt-6-sol", {"reasoning_effort": "high"}),
          ("anthropic", "claude-opus-5-5", {"extra_body": {"output_config": {"effort": "high"}}}),
          ("anthropic", "claude-sonnet-5-5", {"extra_body": {"thinking": {"type": "enabled", "budget_tokens": 8000}}}),
          ("gemini", "gemini-4-argon", {"extra_body": {"reasoning_effort": "low"}})]


def call(provider, model, extra):
    params = dict(model=f"gemini/{model}" if provider == "gemini" else model, messages=[{"role": "user", "content": Q}],
                  api_key=os.environ["EMERGENT_LLM_KEY"], api_base=get_integration_proxy_url() + "/llm",
                  custom_llm_provider="openai", max_tokens=12000 if extra else 3000, **extra)
    t0 = time.monotonic()
    r = litellm.completion(**params)
    ms = int((time.monotonic() - t0) * 1000)
    u = r.usage.model_dump() if hasattr(r.usage, "model_dump") else dict(r.usage)
    return r, u, ms


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    from server import LLM_RATES_GBP_PER_1M
    ai_usage.install(db, LLM_RATES_GBP_PER_1M)
    out = []
    for provider, model, extra in MODELS:
        guard(0.08)
        rec = {"provider": provider, "requested": model, "config": extra}
        try:
            r, u, ms = call(provider, model, extra)
            det = u.get("completion_tokens_details") or {}
            rec.update(returned=getattr(r, "model", None), ms=ms, tokens_in=u.get("prompt_tokens"),
                       tokens_out=u.get("completion_tokens"), reasoning_tokens=(det or {}).get("reasoning_tokens"),
                       answer=(r.choices[0].message.content or "")[:220])
            ai_usage.record(provider=provider, model_requested=model, model_actual=rec["returned"],
                            tokens_in=rec["tokens_in"] or 0, tokens_out=rec["tokens_out"] or 0, input_chars=len(Q),
                            latency_ms=ms, call_site="phase3-probe")
        except Exception as e:
            rec["error"] = str(e)[:300]
        out.append(rec)
        print(json.dumps(rec, default=str), flush=True)
        await asyncio.sleep(0.5)
    json.dump(out, open("/app/test_reports/phase3_model_probes_2.json", "w"), indent=1, default=str)


asyncio.run(main())
