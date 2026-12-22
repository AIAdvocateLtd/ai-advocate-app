# Hybrid tools menu Account icons + each item opens its function; real UI login then new-session reload (scenario d)
import asyncio, os, sys
from playwright.async_api import async_playwright

URL = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0]
EXPECT = {"settings": "settings_gold.png", "plan": "plan_gold.png", "language": "language_gold.png", "timeline": "files.png",
          "help": "support.png", "usage": "usage_gold.png", "suggest": "suggest_gold.png", "logout": "logout_gold.png"}
ENG = sys.argv[1] if len(sys.argv) > 1 else "chromium"


async def open_menu(page):
    await page.wait_for_selector('[data-testid="hybrid-menu-btn"]', timeout=20000)
    await page.wait_for_timeout(600)
    if await page.locator('[data-testid="non-uk-warning-continue"]').count():
        await page.click('[data-testid="non-uk-warning-continue"]')
        await page.wait_for_timeout(400)
    if await page.locator('[data-testid="hybrid-usage-sheet"]').count():
        print("  (auto usage sheet present -> closing via backdrop)")
        await page.mouse.click(195, 30)
        await page.wait_for_timeout(400)
    if not await page.locator('[data-testid="hybrid-tools-menu"]').count():
        await page.click('[data-testid="hybrid-menu-btn"]')
    await page.wait_for_selector('[data-testid="hybrid-tools-menu"]', timeout=5000)


async def testids(page):
    return set(await page.evaluate("()=>Array.from(document.querySelectorAll('[data-testid]')).map(e=>e.dataset.testid)"))


async def main():
    async with async_playwright() as p:
        kw = {"executable_path": os.environ["CHROME_BIN"]} if ENG == "chromium" and os.environ.get("CHROME_BIN") else {}
        b = await getattr(p, ENG).launch(**kw)
        ctx = await b.new_context(viewport={"width": 390, "height": 844})
        await ctx.add_init_script("if(!localStorage.getItem('aa_terms')){localStorage.setItem('aa_terms','1');localStorage.setItem('aa_lang','en-GB');}")
        page = await ctx.new_page()
        errs = []
        page.on("console", lambda m: m.type == "error" and "__cf_bm" not in m.text and errs.append(m.text[:200]))
        page.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)[:200]))
        await page.goto(URL + "/app")
        await page.wait_for_selector('[data-testid="hybrid-welcome"]', timeout=20000)
        cb = page.locator('[data-testid="cookie-consent"] button', has_text="Essential only")
        if await cb.count():
            await cb.first.click()
        await page.click('[data-testid="hybrid-sign-in-btn"]')
        await page.wait_for_selector('[data-testid="auth-screen"]', timeout=8000)
        await page.fill('[data-testid="auth-screen"] input[type="email"]', "qa.pro.preview@aiadvocate.co.uk")
        await page.fill('[data-testid="auth-screen"] input[type="password"]', "QaPreview2026!pro")
        await page.click('[data-testid="auth-submit-btn"]')
        await page.wait_for_selector('[data-testid="hybrid-home"]', timeout=20000)
        print("UI login OK -> hybrid-home")
        # scenario d: new session (new page/tab shares localStorage, fresh sessionStorage)
        st = await ctx.storage_state()
        ctx2 = await b.new_context(viewport={"width": 390, "height": 844}, storage_state=st)
        p2 = await ctx2.new_page()
        await p2.goto(URL + "/app")
        await p2.wait_for_selector('[data-testid="splash-screen"]', timeout=8000)
        await p2.wait_for_selector('[data-testid="splash-screen"]', state="detached", timeout=10000)
        await p2.wait_for_timeout(1200)
        print("new session: welcome=", await p2.locator('[data-testid="hybrid-welcome"]').count(),
              "home=", await p2.locator('[data-testid="hybrid-home"]').count())
        await ctx2.close()

        await open_menu(page)
        await page.wait_for_timeout(1500)
        await page.screenshot(path=f"/app/.screenshots/{ENG}_menu_top.jpg", quality=40, type="jpeg")
        acc = page.locator('[data-testid="hybrid-account-settings"]')
        await acc.scroll_into_view_if_needed()
        await page.wait_for_timeout(800)
        await page.screenshot(path=f"/app/.screenshots/{ENG}_menu_account.jpg", quality=40, type="jpeg")
        info = await page.evaluate("""(ids)=>ids.map(id=>{const b=document.querySelector(`[data-testid=hybrid-account-${id}]`);
          if(!b) return {id, missing:true}; const i=b.querySelector('img'); return {id, svg:!!b.querySelector('svg'),
          src:i&&i.getAttribute('src'), w:i&&i.width, h:i&&i.height, nw:i&&i.naturalWidth, label:b.innerText.trim()}})""", list(EXPECT))
        allok = True
        for r in info:
            ok = not r.get("missing") and not r["svg"] and r["src"] and r["src"].endswith(EXPECT[r["id"]]) and r["w"] == 40 and r["h"] == 40 and r["nw"] > 0
            allok &= bool(ok)
            print("ICON", "OK " if ok else "BAD", r)
        print("ALL ICONS OK:", allok)
        tiles = await page.evaluate("()=>Array.from(document.querySelectorAll('[data-testid=hybrid-tools-menu] .hx-tool')).map(b=>b.dataset.testid+(b.querySelector('[class*=lock],[data-testid*=lock]')?'[LOCK]':''))")
        print("tiles:", len(tiles), tiles)

        for id in ["settings", "plan", "language", "timeline", "help", "usage", "suggest"]:
            await open_menu(page)
            before = await testids(page)
            await page.click(f'[data-testid="hybrid-account-{id}"]')
            await page.wait_for_timeout(1800)
            after = await testids(page)
            new = sorted(after - before)[:8]
            print(f"CLICK {id}: menu_closed={await page.locator('[data-testid=hybrid-tools-menu]').count()==0} new={new} url={page.url[-30:]}")
            await page.screenshot(path=f"/app/.screenshots/{ENG}_acct_{id}.jpg", quality=40, type="jpeg")
            await page.goto(URL + "/app")
            await page.wait_for_timeout(2000)
        # logout last
        await open_menu(page)
        await page.click('[data-testid="hybrid-account-logout"]')
        await page.wait_for_timeout(2500)
        ids = await testids(page)
        print("LOGOUT:", [t for t in ids if t in ("aa-confirm", "hybrid-welcome", "auth-screen", "hybrid-home")] or sorted(ids)[:10])
        print("console errors:", errs[:8])
        await b.close()

asyncio.run(main())
