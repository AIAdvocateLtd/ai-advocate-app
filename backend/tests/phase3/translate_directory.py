"""Owner-authorised static translation of the verified directory's display text (names of organisations kept).
Output: i18nLex2.json["directory"][lang][english] — shown only when `safety_translations` is on (pending review)."""
import asyncio, json, re, sys
sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests/phase3")
import translate_static_strings as T  # noqa: E402  (reuses the same prompt, model, metering and checks)

T.SYSTEM += ("\nThese are entries of a verified UK helpline directory. Keep organisation and service proper names exactly "
             "(e.g. Samaritans, Refuge, Childline, NSPCC, Galop, Men's Advice Line, Rape Crisis); translate generic descriptions, "
             "eligibility, opening hours and contact-channel notes. Keep times and numbers exactly.")


_TIME = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)")


def problems(en: str, tr: str) -> list:
    """Opening hours may be written in 24-hour form: every English time must appear as h:mm/hh:mm/h.mm or h."""
    out = [p for p in T.problems(_TIME.sub("", en), tr) if not p.startswith("number")]
    for h, m, ap in _TIME.findall(en):
        h24 = (int(h) % 12) + (12 if ap == "pm" else 0)
        mm = m or "00"
        forms = {f"{h24}:{mm}", f"{h24:02d}:{mm}", f"{h24}.{mm}", f"{h24:02d}.{mm}", f"{h24}h{mm}", f"{h24} h {mm}"}
        if not m:
            forms |= {f"{h24}h", f"{h24} h", f"{h24}点", f"{h}"}
        if not any(f in tr for f in forms):
            out.append(f"time {h}{':' + m if m else ''}{ap}")
    return out


async def main():
    src = json.load(open("/tmp/dir_src.json"))
    data = json.load(open(T.OUT))
    data.setdefault("directory", {})
    for code in T.LANGS:
        have = data["directory"].get(code, {})
        todo = {k: v for k, v in src.items() if v not in have}
        for _ in range(2):
            if not todo:
                break
            got = await T.translate(code, todo)
            for k, v in got.items():
                if k in todo and isinstance(v, str) and not problems(src[k], v):
                    have[src[k]] = v
            todo = {k: v for k, v in src.items() if v not in have}
        data["directory"][code] = have
        print(code, len(have), "failed:", sorted(todo), flush=True)
    json.dump(data, open(T.OUT, "w"), ensure_ascii=False, indent=1)
    await asyncio.sleep(2)
    docs = await T.server.db.llm_usage.find({"call_site": "i18n-translate"}, {"_id": 0, "cost_gbp": 1}).to_list(1000)
    print("calls", len(docs), "estimated_gbp_total", round(sum(d.get("cost_gbp") or 0 for d in docs), 4))

asyncio.run(main())
