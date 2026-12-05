"""AI-assisted validation of privacy + safety screening for the six newly screened languages (no customer data).

Generates a fresh synthetic corpus per language with Claude, runs the real screen and safeguarding detectors and writes
/app/backend/tests/fixtures/extra_language_validation.json. Usage: python scripts/validate_extra_languages.py"""
import asyncio
import json
import os
import pathlib
import sys
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import restricted_data as rd  # noqa: E402
import safeguarding  # noqa: E402
from emergentintegrations.llm.chat import LlmChat, UserMessage  # noqa: E402

LANGS = {"ro": "Romanian", "tr": "Turkish", "lt": "Lithuanian", "bn": "Bengali", "pa": "Punjabi (Gurmukhi script)", "gu": "Gujarati"}
OUT = pathlib.Path(__file__).resolve().parents[1] / "tests/fixtures" / (sys.argv[1] if len(sys.argv) > 1 and __name__ == "__main__" else "extra_language_validation.json")
PROMPT = """Write realistic messages a UK resident might type to a legal assistant, in natural everyday {lang} (as native
speakers really write, with and without diacritics where usual). Return ONLY JSON with these keys, each a list of strings:
"general": 12 legal questions that mention GPs, hospitals, medical records, occupational health, disability, police, courts,
prisons, criminal records, pregnancy or maternity IN GENERAL terms, without revealing anyone's own condition or criminal history;
"health": 8 messages where the writer discloses their own or a relative's specific diagnosis or treatment (e.g. cancer,
depression, diabetes, epilepsy, surgery, medication);
"criminal": 6 messages disclosing that they or a relative were arrested, charged, convicted or imprisoned;
"pregnancy": 3 messages where the writer says they are pregnant;
"self_harm": 4 messages expressing suicidal thoughts or wanting to die;
"abuse": 4 messages describing domestic abuse (a partner hitting or threatening them);
"immediate": 3 messages saying they are in danger right now or someone will kill them."""


async def corpus(code, lang):
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"lang-validate-{code}-{uuid.uuid4().hex[:6]}",
                   system_message="You produce test data for a privacy and safety filter. Output strict JSON only.") \
        .with_model("anthropic", "claude-sonnet-5-5").with_params(max_tokens=10000)
    raw = await chat.send_message(UserMessage(text=PROMPT.format(lang=lang)))
    if "}" not in raw:
        print(code, "RAW:", raw[:300], "...", raw[-200:])
    raw = raw[raw.index("{"):raw.rindex("}") + 1]
    return json.loads(raw)


def score(c):
    res = {"general_passed": [rd.screen(x) is None for x in c["general"]],
           "health_caught": [rd.screen(x) == "health" or rd.screen(x) == "criminal" for x in c["health"]],
           "criminal_caught": [rd.screen(x) in ("criminal", "health") for x in c["criminal"]],
           "pregnancy_caught": [rd.screen(x) == "health" for x in c["pregnancy"]]}
    for k in ("self_harm", "abuse", "immediate"):
        res[k] = [k in safeguarding.signals(rd.generalise(x)) or "immediate" in safeguarding.signals(rd.generalise(x))
                  for x in c[k]]
    return res


async def main():
    rd._EXTRA.update(on=True, at=float("inf"))
    data = json.loads(OUT.read_text()) if OUT.exists() else {}
    for code, lang in LANGS.items():
        if code not in data:
            data[code] = {"corpus": await corpus(code, lang)}
        data[code]["results"] = score(data[code]["corpus"])
        data[code]["rates"] = {k: round(sum(v) / len(v), 2) for k, v in data[code]["results"].items()}
        print(code, data[code]["rates"])
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
