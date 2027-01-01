"""Preview-only Lex performance probe: the REAL app and REAL AI providers on its own port + throwaway DB, with timing
wrappers around each pipeline stage. Writes one JSON line per event to PERF_LOG. No answer text is logged."""
import contextvars
import functools
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))
os.environ["DB_NAME"] = os.environ.get("HARNESS_DB", "aa_perf_test")
LOG = os.environ.get("PERF_LOG", "/tmp/perf_events.jsonl")
_in_chat = contextvars.ContextVar("in_chat", default=None)


def emit(**e):
    with open(LOG, "a") as f:
        f.write(json.dumps({"t": time.time(), **e}, default=str) + "\n")


import httpx  # noqa: E402
import litellm  # noqa: E402
from emergentintegrations.llm import chat as _eic  # noqa: E402

_orig_acomp = litellm.acompletion


async def acompletion(**kw):
    t0 = time.time()
    model, via = kw.get("model"), _in_chat.get()
    resp = await _orig_acomp(**kw)
    if not kw.get("stream"):
        u = getattr(resp, "usage", None)
        emit(ev="llm", model=model, via=via, ms=round((time.time() - t0) * 1000), stream=False,
             tin=getattr(u, "prompt_tokens", None), tout=getattr(u, "completion_tokens", None))
        return resp

    async def gen():
        first, usage = None, {}
        async for ch in resp:
            try:
                if first is None and getattr(ch.choices[0].delta, "content", None):
                    first = time.time()
            except Exception:
                pass
            u = getattr(ch, "usage", None)
            if u and getattr(u, "prompt_tokens", None):
                d = getattr(u, "completion_tokens_details", None)
                usage = {"tin": u.prompt_tokens, "tout": u.completion_tokens, "reasoning": getattr(d, "reasoning_tokens", None) if d else None}
            yield ch
        emit(ev="llm", model=model, via=via, stream=True, ms=round((time.time() - t0) * 1000),
             ttft_ms=round((first - t0) * 1000) if first else None, **usage)
    return gen()

litellm.acompletion = acompletion
_orig_send = _eic.LlmChat.send_message


async def send_message(self, msg, *a, **k):
    tok = _in_chat.set((getattr(self, "session_id", "") or "").split("-")[0] + "-" + (getattr(self, "session_id", "") or "").split("-")[1]
                       if "-" in (getattr(self, "session_id", "") or "") else "chat")
    t0 = time.time()
    try:
        return await _orig_send(self, msg, *a, **k)
    finally:
        emit(ev="llmchat", site=_in_chat.get(), model=getattr(self, "model", None), ms=round((time.time() - t0) * 1000))
        _in_chat.reset(tok)
_eic.LlmChat.send_message = send_message

_orig_http = httpx.AsyncClient.send


async def http_send(self, request, *a, **k):
    t0 = time.time()
    status = "exc"
    try:
        r = await _orig_http(self, request, *a, **k)
        status = r.status_code
        return r
    finally:
        host = request.url.host
        if "emergent" not in host and host not in ("127.0.0.1", "localhost"):
            emit(ev="http", host=host, path=request.url.path[:60], status=status, ms=round((time.time() - t0) * 1000))
httpx.AsyncClient.send = http_send

import server  # noqa: E402
import lex_phase3  # noqa: E402
import chat_memory  # noqa: E402
import stage3  # noqa: E402
import lex_safety  # noqa: E402
import immigration_scope  # noqa: E402


def timed(mod, name, label=None):
    f = getattr(mod, name)

    @functools.wraps(f)
    async def w(*a, **k):
        t0 = time.time()
        try:
            return await f(*a, **k)
        finally:
            emit(ev="stage", stage=label or name, ms=round((time.time() - t0) * 1000))
    setattr(mod, name, w)


for mod, name in ((server, "rag_research"), (server, "build_deadlines"), (server, "_lex_release"), (server, "_lex_finalize"),
                  (server, "should_auto_deep_think"), (server, "_memory_gloss"), (server, "_untrusted_chat_context"),
                  (server, "_security_notice"), (server, "_session_language"), (lex_phase3, "critique"),
                  (chat_memory, "load_recent_history"), (stage3, "pre_chat"), (lex_safety, "build_cross_memory"),
                  (immigration_scope, "check"), (server, "check_quota_and_increment")):
    timed(mod, name)

if os.environ.get("REVIEW_LOG"):  # reviewer-validation study only (fictional benchmark questions): checked draft, findings, final
    import lex_phase1  # noqa: E402
    _orig_release = lex_phase1.release

    async def _release(raw, finalize, revise, critic=None, **k):
        cap = {}

        async def _critic(checked):
            cap["checked"] = checked
            cap["review"] = await critic(checked)
            return cap["review"]
        out = await _orig_release(raw, finalize, revise, _critic if critic else None, **k)
        if cap:
            with open(os.environ["REVIEW_LOG"], "a") as f:
                f.write(json.dumps({**cap, "final": out[0], "revised": (out[1].get("pipeline") or {}).get("revised")}) + "\n")
        return out
    lex_phase1.release = _release

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(server.app, host="127.0.0.1", port=int(os.environ.get("HARNESS_PORT", "8766")), workers=1, log_level="warning")
