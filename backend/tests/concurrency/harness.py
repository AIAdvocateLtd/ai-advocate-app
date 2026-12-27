"""Preview-only load harness: the real server app on its own port and database, with AI providers replaced by
controlled test responses (no credits used). Run: DB_NAME=aa_concurrency_test python harness.py"""
import asyncio
import json
import os
import sys
import types
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))
os.environ["DB_NAME"] = os.environ.get("HARNESS_DB", "aa_concurrency_test")

import litellm  # noqa: E402
from emergentintegrations.llm import chat as _eic  # noqa: E402

ANSWER = ("Under the Employment Rights Act 1996 s.111 you normally have 3 months less one day to start Acas early "
          "conciliation. [SOURCES: ERA 1996 s.111]")


def _delay(messages):
    txt = str(messages[-1].get("content", "")) if messages else ""
    return 25.0 if "SLOWQ" in txt else 4.0


async def fake_acompletion(**kw):
    d = _delay(kw.get("messages") or [])
    with open(os.environ.get("HARNESS_PROMPT_LOG", "/tmp/harness_prompt.txt"), "w") as f:  # lets tests check the context Lex received
        f.write(json.dumps(kw.get("messages") or [], default=str))

    async def gen():
        await asyncio.sleep(d)
        for part in (ANSWER[:60], ANSWER[60:]):
            yield types.SimpleNamespace(model="fake-model", usage=None, choices=[types.SimpleNamespace(
                finish_reason=None, delta=types.SimpleNamespace(content=part))])
        yield types.SimpleNamespace(model="fake-model", usage=types.SimpleNamespace(
            prompt_tokens=10, completion_tokens=20, completion_tokens_details=None),
            choices=[types.SimpleNamespace(finish_reason="stop", delta=types.SimpleNamespace(content=None))])
    return gen()


async def fake_send(self, msg, *a, **k):
    await asyncio.sleep(0.3)
    return "{}"


litellm.acompletion = fake_acompletion
_eic.LlmChat.send_message = fake_send

import server  # noqa: E402


async def fake_research(*a, **k):
    await asyncio.sleep(1.0)
    return {"status": "ok", "sources": [], "block": "",
            "citations": [{"title": "Employment Rights Act 1996 s.111", "url": "https://www.legislation.gov.uk/ukpga/1996/18/section/111"}]}


async def fake_deadlines(message, *a, **k):
    if "dismissed" not in (message or ""):
        return "", []
    return "", [{"title": "Acas early conciliation deadline", "due": date.today() + timedelta(days=80),
                 "note": "3 months less one day from the dismissal date"}]


async def fake_release(draft, *a, **k):
    await asyncio.sleep(1.5)
    return draft, {"pipeline": {}}


async def fake_auto_dt(*a, **k):
    return False

server.rag_research = fake_research
server.build_deadlines = fake_deadlines
server._lex_release = fake_release
server.should_auto_deep_think = fake_auto_dt

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(server.app, host="127.0.0.1", port=int(os.environ.get("HARNESS_PORT", "8011")), workers=1, log_level="warning")
