"""Owner-authorised static UI translation (Nov 2026). App strings only — no customer content.
Translates /tmp/src.json into the 10 non-English interface languages, validates and writes frontend/src/i18nLex2.json."""
import asyncio
import json
import os
import re
import sys
import uuid

sys.path.insert(0, "/app/backend")
import server  # noqa: E402  (installs AI metering: every call is recorded in llm_usage)
from emergentintegrations.llm.chat import LlmChat, UserMessage  # noqa: E402

OUT = "/app/frontend/src/i18nLex2.json"
LANGS = {"es-ES": "Spanish (Spain)", "fr-FR": "French (France)", "ar-IQ": "Arabic (Modern Standard Arabic, readable for Iraqi users)",
         "pl-PL": "Polish", "de-DE": "German", "hi-IN": "Hindi (Devanagari)", "ur-PK": "Urdu (Nastaliq script)",
         "it-IT": "Italian", "pt-PT": "European Portuguese (Portugal)", "zh-CN": "Simplified Chinese"}
SAFETY = ["supportSilent", "supportDangerTitle", "supportLocalEmergency", "supportLocalEmergencyOther", "famAbuseSafety",
          "srvRestrictedHold", "srvUploadHold", "srvLanguageHold", "supportSafeBody", "supportNoLocal", "supportDisclaimer",
          "srvSgNoLocation", "srvSgNoLocal", "srvSgUnassessed"]
KEEP = ["Lex", "AI Advocate", "aiadvocate.co.uk", "support@aiadvocate.co.uk", "Google", "999", "112", "55", "300"]
SYSTEM = """You are a professional UI translator for AI Advocate, a UK legal-information app. Translate app interface strings
from British English into {lang}. Rules:
- Natural, professional, culturally appropriate wording a native speaker would use in a modern app; not literal.
- Do NOT change legal, privacy, money or safety meaning. Do not add or remove information.
- Keep every {{placeholder}} exactly as written (same name, same braces). Keep every number, phone number (999, 112, 55),
  email address, web address, brand name (Lex, AI Advocate, Google) and organisation name unchanged.
- Keep line breaks: if the English has \\n or \\n\\n, keep exactly the same number in the same places.
- UK-specific terms (MIAM, Child Maintenance Service, consent order, England, Wales, Scotland, Northern Ireland):
  translate the meaning, and keep the original English official name in brackets where translation could be ambiguous.
- Short labels stay short (buttons, tabs).
Return ONLY a JSON object mapping each key to its translation. No commentary."""


def problems(en: str, tr: str) -> list:
    out = []
    if sorted(re.findall(r"\{\w+\}", en)) != sorted(re.findall(r"\{\w+\}", tr)):
        out.append("placeholders")
    if en.count("\n") != tr.count("\n"):
        out.append("line breaks")
    for n in re.findall(r"\d+", re.sub(r"\{\w+\}", "", en)):
        if n not in tr:
            out.append(f"number {n}")
    for k in KEEP[:4]:
        if k in en and k not in tr:
            out.append(f"kept term {k}")
    return out


async def translate(code: str, src: dict) -> dict:
    chat = LlmChat(api_key=server.EMERGENT_LLM_KEY, session_id=f"i18n-translate-{uuid.uuid4().hex}",
                   system_message=SYSTEM.format(lang=LANGS[code])).with_model("anthropic", "claude-sonnet-5-5")
    raw = await chat.send_message(UserMessage(text=json.dumps(src, ensure_ascii=False, indent=1)))
    m = re.search(r"\{.*\}", raw, re.S)
    return json.loads(m.group(0))


async def main():
    src = json.load(open("/tmp/src.json"))
    data = json.load(open(OUT)) if os.path.exists(OUT) else {"strings": {}}
    report = {}
    for code in LANGS:
        have = data["strings"].get(code, {})
        todo = {k: v for k, v in src.items() if k not in have}
        for attempt in range(2):
            if not todo:
                break
            got = await translate(code, todo)
            for k, v in got.items():
                if k in todo and isinstance(v, str) and not problems(src[k], v):
                    have[k] = v
            todo = {k: v for k, v in src.items() if k not in have}
        data["strings"][code] = have
        report[code] = {"done": len(have), "failed_validation": sorted(todo)}
        print(code, report[code], flush=True)
    data["safety_review_pending"] = SAFETY
    data["_meta"] = {"source": "en-GB", "method": "AI-drafted (claude-sonnet-5-5), validated for placeholders, numbers, "
                     "line breaks and kept names", "date": "2026-11", "professional_review_required": SAFETY}
    json.dump(data, open(OUT, "w"), ensure_ascii=False, indent=1)
    await asyncio.sleep(2)  # let the metering records land
    docs = await server.db.llm_usage.find({"call_site": "i18n-translate"}, {"_id": 0, "cost_gbp": 1}).to_list(1000)
    print("report", json.dumps(report))
    print("calls", len(docs), "estimated_gbp", round(sum(d.get("cost_gbp") or 0 for d in docs), 4))


if __name__ == "__main__":
    asyncio.run(main())
