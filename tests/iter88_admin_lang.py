# Iteration 88: Control Centre Feature status (read-only) + Lex language hold in UI
import asyncio, sys
from playwright.async_api import async_playwright
from iter88_common import *
from iter88_mobile_upload import open_lex


async def admin_check(p):
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 1920, "height": 1080})
    tok = token("admin@aiadvocate.co.uk", "AdminLex2026!")
    await ctx.add_init_script(f"localStorage.setItem('aa_token', '{tok}');")
    pg = await ctx.new_page()
    await pg.goto(URL + "/app", wait_until="load", timeout=90000); await pg.wait_for_timeout(5000)
    for tid in ("cookie-reject", "non-uk-warning-continue"):
        el = pg.get_by_test_id(tid)
        if await el.count() and await el.first.is_visible():
            await el.first.click(); await pg.wait_for_timeout(400)
    await pg.get_by_test_id("settings-btn").click(); await pg.wait_for_timeout(1500)
    await pg.get_by_test_id("open-control-centre-btn").click(); await pg.wait_for_timeout(3000)
    await pg.get_by_test_id("cc-nav-advanced").click(); await pg.wait_for_timeout(1000)
    await pg.locator('[data-testid="cc-adv-releases"] > summary').click(); await pg.wait_for_timeout(2500)
    card = pg.get_by_test_id("admin-release-flags-card")
    txt = await card.inner_text()
    btns = await card.locator("button").all_inner_texts()
    print("buttons:", sorted(set(btns)))
    print("Activate present:", any("activat" in x.lower() for x in btns), "| 'Activate all' text:", "activate all" in txt.lower())
    for f in ("phase2_device_media", "lex_phase1", "multilingual_lex"):
        r = pg.get_by_test_id(f"release-row-{f}")
        print(f"row {f}:", (await r.inner_text()).replace("\n", " | ") if await r.count() else "MISSING")
    for k in await pg.locator('[data-testid^="phase2-status-"]').all():
        print("phase2:", await k.get_attribute("data-testid"), "=>", (await k.inner_text()).replace("\n", " | "))
    for f in ("phase2_device_voice", "held-languages", "privacy_extra_languages"):
        r = pg.get_by_test_id(f"release-restricted-{f}")
        print(f"restricted {f}:", (await r.inner_text()).replace("\n", " | ") if await r.count() else "MISSING")
    await card.scroll_into_view_if_needed()
    await pg.screenshot(path="/tmp/cc_releases.jpg", quality=40, type="jpeg")
    await b.close()


async def lang_check(p, engine, device):
    b, ctx = await new_ctx(p, engine, device, token())
    pg = await ctx.new_page()
    posts = []
    pg.on("request", lambda r: posts.append(r.url) if r.method == "POST" and "/api/lex/chat" in r.url else None)
    await pg.goto(URL + "/app", wait_until="load", timeout=90000); await pg.wait_for_timeout(5000)
    await open_lex(pg)
    msgs = {"ro": "Bună ziua, proprietarul meu nu vrea să-mi returneze garanția. Ce drepturi am conform legii?",
            "lt": "Laba diena, mano nuomotojas nenori grąžinti užstato. Kokias teises aš turiu pagal įstatymą?",
            "gu": "નમસ્તે, મારા મકાનમાલિક મારી ડિપોઝિટ પાછી આપતા નથી. મારા કાયદાકીય અધિકારો શું છે?"}
    for k, m in msgs.items():
        posts.clear()
        await pg.get_by_test_id("chat-input").fill(m)
        await pg.get_by_test_id("chat-input").press("Enter")
        await pg.wait_for_timeout(5000)
        body = await pg.get_by_test_id("lex-chat-modal").inner_text()
        held = "can't yet check messages in this language" in body
        print(f"RESULT {engine} lang {k}: held={held} lex/chat POSTs={posts}")
    await pg.screenshot(path=f"/tmp/lang_{engine}.jpg", quality=40, type="jpeg")
    await b.close()


async def main():
    async with async_playwright() as p:
        if "admin" in sys.argv: await admin_check(p)
        if "lang" in sys.argv: await lang_check(p, "webkit", "iPhone 13")

asyncio.run(main())
