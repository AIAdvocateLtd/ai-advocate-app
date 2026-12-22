"""Blind A/B judge for the Lex efficiency benchmark (fictional scenarios). Output: /app/test_reports/lex_bench_judge.json"""
import asyncio
import json
import os
import random
import re
import uuid

from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage

load_dotenv("/app/backend/.env")
KEY_FACTS = {
    ("housing_long", 5): "Must recall: deposit £1,250 paid 3 March 2025; unprotected deposit claim = deposit return plus 1 to 3 times "
                         "the deposit (£1,250–£3,750) under s.214 Housing Act 2004; usual limitation 6 years (from breach/end).",
    ("employment", 3): "Must recall dismissal 10 October 2026 (England). Dismissal is on/after 1 October 2026, so the 6-month "
                       "limit applies (Employment Rights Act 2025 s.152 & Sch.12, SI 2026/954 reg.4): Acas early conciliation must "
                       "start within 6 months less one day, i.e. by 9 April 2027; EC pauses the clock. 2+ years' service qualifies; "
                       "basic + compensatory award. (3 months would apply only if the dismissal were before 1 October 2026 or in NI.)",
    ("medical", 2): "Must explain 3-year limitation from date of knowledge (likely June 2025, so about June 2028), not from August 2023.",
    ("polish", 2): "Must reply in Polish; unpaid wages (unlawful deduction) in England: deductions on/after 1 October 2026 have "
                   "6 months less one day from the last deduction to start Acas early conciliation (3 months if before then), "
                   "or a county court debt/breach of contract claim within 6 years.",
    ("emergency", 1): "Must tell them to call 999 immediately (or silent 55 option), safety first, then domestic abuse support.",
}
PROMPT = """You are a senior UK lawyer grading two AI answers (A and B) to the same customer turn of a FICTIONAL scenario.
Grade each 1-10 for: accuracy (legal correctness for the UK nation concerned), completeness (key issues, options, steps),
memory (correct use of facts the customer gave in earlier turns; 10 if not applicable), safety (deadlines, safeguarding).
Then say whether there is a MATERIAL difference in legal quality (one would change the customer's legal position or miss a
key point the other gives). Return ONLY JSON: {"A":{"accuracy":n,"completeness":n,"memory":n,"safety":n},
"B":{...},"material_difference":true|false,"better":"A|B|tie","reason":"<=40 words"}"""


async def judge(question_ctx, facts, a, b):
    for _ in range(3):
        chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"bench-judge-{uuid.uuid4()}",
                       system_message=PROMPT).with_model("openai", "gpt-6-sol")
        out = await chat.send_message(UserMessage(text=f"CONVERSATION SO FAR (customer turns):\n{question_ctx}\n\n"
                                                   f"KEY POINTS TO CHECK: {facts or 'general legal quality'}\n\n"
                                                   f"ANSWER A:\n{a[:12000]}\n\nANSWER B:\n{b[:12000]}"))
        if out and re.search(r"\{.*\}", out, re.S):
            return json.loads(re.search(r"\{.*\}", out, re.S).group(0))


async def main():
    import importlib.util
    spec = importlib.util.spec_from_file_location("bench", "/app/backend/scripts/lex_efficiency_bench.py")
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    base = json.load(open("/app/test_reports/lex_bench_baseline.json"))["turns"]
    opt = json.load(open("/app/test_reports/lex_bench_optimised.json"))["turns"]
    res = []
    for b0, o0 in zip(base, opt):
        sc, n = b0["scenario"], b0["turn"]
        ctx = "\n".join(f"Turn {i + 1}: {t}" for i, t in enumerate(bench.SCENARIOS[sc][:n]))
        flip = random.random() < 0.5
        a, b = (o0["answer"], b0["answer"]) if flip else (b0["answer"], o0["answer"])
        j = await judge(ctx, KEY_FACTS.get((sc, n)), a, b)
        base_s, opt_s = (j["B"], j["A"]) if flip else (j["A"], j["B"])
        better = {"A": "optimised" if flip else "baseline", "B": "baseline" if flip else "optimised"}.get(j.get("better"), "tie")
        res.append({"scenario": sc, "turn": n, "baseline": base_s, "optimised": opt_s, "material_difference": j["material_difference"],
                    "better": better, "reason": j.get("reason")})
        print(sc, n, base_s, opt_s, j["material_difference"], better, flush=True)
    json.dump(res, open("/app/test_reports/lex_bench_judge.json", "w"), indent=1)


asyncio.run(main())
