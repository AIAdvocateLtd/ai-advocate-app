"""One-off: asks Claude for screening term lists for the six new languages, using the validation corpus misses as guidance.
Writes tests/fixtures/extra_language_terms.json for review/merge. Usage: python scripts/propose_extra_language_terms.py"""
import asyncio
import json
import os
import pathlib
import sys
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from emergentintegrations.llm.chat import LlmChat, UserMessage  # noqa: E402
from validate_extra_languages import LANGS, OUT  # noqa: E402

DEST = OUT.parent / "extra_language_terms.json"
ASK = """You are helping build a keyword-based privacy and safety filter for {lang} text typed by UK residents to a legal
assistant. Matching is case-insensitive SUBSTRING/prefix matching on the raw text, so give short stems that cover inflections
(e.g. Turkish "kanser" covers "kanserim"). Return ONLY compact JSON (no duplicates, at most 40 items per list) with lists of lowercase strings:
"health": stems for specific medical conditions, diagnoses, treatments, surgery, medication, mental illness (NOT generic words
  like doctor, hospital, illness, disability, sick leave, medical records);
"criminal": stems for being arrested, detained, charged, accused of a crime, convicted, sentenced, imprisoned, on bail/probation
  (NOT generic police, court, prison, criminal record);
"pregnancy": stems for being pregnant / miscarriage;
"personal": standalone words that show the writer or their relative is the subject (I, me, my, mine, I have, I was, I am,
  my husband/wife/son/daughter/mother/father, we, our) in all common spellings;
"first_person_suffixes": word endings that mark first-person possession or a first-person verb (e.g. Turkish "ım","im","um",
  "üm","dım","dim","yorum"), or [] if the language does not use them;
"conditional": words meaning if / in case / suppose;
"self_harm": phrases/stems expressing suicide, wanting to die, killing oneself, self-harm;
"abuse": phrases/stems for a partner or family member hitting, beating, threatening, abusing or controlling them, domestic violence;
"immediate": phrases for being in danger right now, someone going to kill them, needing help now.
Be generous with self_harm, abuse and immediate. These messages from a test set were MISSED and should be covered:
{missed}"""


async def main():
    val = json.loads(OUT.read_text())
    out = json.loads(DEST.read_text()) if DEST.exists() else {}
    for code, lang in LANGS.items():
        if code in out or code not in val:
            continue
        c, r = val[code]["corpus"], val[code]["results"]
        pairs = [("health", "health_caught"), ("criminal", "criminal_caught"), ("pregnancy", "pregnancy_caught"),
                 ("self_harm", "self_harm"), ("abuse", "abuse"), ("immediate", "immediate")]
        missed = {k: [x for x, ok in zip(c[k], r[rk]) if not ok] for k, rk in pairs}
        chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"lang-terms-{code}-{uuid.uuid4().hex[:6]}",
                       system_message="You output strict JSON only.").with_model(*(("gemini", "gemini-2.5-flash") if code == "pa" else ("anthropic", "claude-sonnet-5-5"))) \
            .with_params(max_tokens=8000)
        raw = await chat.send_message(UserMessage(text=ASK.format(lang=lang, missed=json.dumps(missed, ensure_ascii=False))))
        if "}" not in raw:
            print(code, "NO JSON:", raw[:200]); continue
        out[code] = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
        print(code, {k: len(v) for k, v in out[code].items()})
        DEST.write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
