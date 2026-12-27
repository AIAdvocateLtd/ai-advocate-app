"""Machine-translate a flat en-GB JSON of UI strings into the app's other 10 languages and write an ES module.
usage: python translate_strings.py <in.json> <out.js> <export_name>"""
import asyncio, json, os, re, sys, uuid
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from emergentintegrations.llm.chat import LlmChat, UserMessage

LANGS = {"es-ES": "Spanish (Spain)", "fr-FR": "French", "ar-IQ": "Arabic (Modern Standard, as used in Iraq)", "pl-PL": "Polish",
         "de-DE": "German", "hi-IN": "Hindi", "ur-PK": "Urdu", "it-IT": "Italian", "pt-PT": "European Portuguese",
         "zh-CN": "Simplified Chinese"}
SYS = ("You translate UI text for a UK legal-information app. Return ONLY a JSON object with exactly the same keys. "
       "Keep '|' separators, {placeholders}, brand and product names (AI Advocate, Lex, Vault, iCloud Drive, Google Drive, "
       "OneDrive, Dropbox, 7-Zip, WinZip, Keka, Companies House) and the words CLEAR and DELETE exactly as in English. "
       "Plain, calm, accurate wording; do not change legal or billing meaning.")


async def one(en, code, name):
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"tr-{uuid.uuid4()}", system_message=SYS) \
        .with_model("anthropic", "claude-sonnet-4-5-20250929").with_params(max_tokens=8000)
    raw = await chat.send_message(UserMessage(text=f"Translate into {name}:\n{json.dumps(en, ensure_ascii=False)}"))
    d = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
    assert set(d) == set(en), code
    for k, v in en.items():
        assert v.count("|") == d[k].count("|") and sorted(re.findall(r"\{\w+\}", v)) == sorted(re.findall(r"\{\w+\}", d[k])), (code, k)
    return code, d


async def main(src, out, fn):
    en = json.load(open(src))
    res = dict(await asyncio.gather(*[one(en, c, n) for c, n in LANGS.items()]))
    order = ["en-GB", *LANGS]
    allv = {"en-GB": en, **res}
    lines = [f"// UI strings ({os.path.basename(src)}). Order: " + " ".join(order),
             "// Non-English text was machine-translated and needs native-speaker review before release.",
             f"const ORDER = {json.dumps(order)};", "const S = {"]
    lines += [f"  {k}: {json.dumps([allv[c][k] for c in order], ensure_ascii=False)}," for k in en]
    lines += ["};", f"export const {fn} = (lang, key, vars = {{}}) => {{",
              "  const i = Math.max(0, ORDER.indexOf(lang));",
              "  let s = (S[key] || [])[i] || (S[key] || [])[0] || key;",
              "  Object.entries(vars).forEach(([k, v]) => { s = s.replace(`{${k}}`, v); });",
              "  return s;", "};", ""]
    open(out, "w").write("\n".join(lines))
    print("ok", len(en))

asyncio.run(main(*sys.argv[1:4]))
