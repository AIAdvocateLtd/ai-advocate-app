# Admin Control Centre: allowances card, manual search/compare/link (prompt+confirm)/audit/unlink, Advanced internal dups
import asyncio, os, requests
from playwright.async_api import async_playwright
URL = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0]
tok = requests.post(URL + "/api/auth/login", json={"email": "admin@aiadvocate.co.uk", "password": "AdminLex2026!"}).json()["access_token"]
H = {"Authorization": f"Bearer {tok}"}
QA = ["qa.free5.preview@aiadvocate.co.uk", "qa.free6.preview@aiadvocate.co.uk"]


def qa_ids():
    out = []
    for e in QA:
        a = requests.get(URL + "/api/admin/phase4/accounts/search", params={"q": e.split("@")[0]}, headers=H).json()["accounts"]
        out.append([x for x in a if x["email"] == e][0])
    return out


async def main():
    ids = qa_ids()
    print("pre state linked:", [a["linked_group"] for a in ids])
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ["CHROME_BIN"])
        ctx = await b.new_context(viewport={"width": 768, "height": 1024})
        await ctx.add_init_script(f"localStorage.setItem('aa_token','{tok}');localStorage.setItem('aa_terms','1');localStorage.setItem('aa_welcome_seen','1');sessionStorage.setItem('aa_splash_seen','1');sessionStorage.setItem('aa_usage_later','1');localStorage.setItem('aa_cookie_consent','rejected');")
        pg = await ctx.new_page()
        errs = []
        pg.on("console", lambda m: m.type == "error" and errs.append(m.text[:200]))
        await pg.goto(URL + "/app")
        await pg.wait_for_selector('[data-testid=hybrid-menu-btn]', timeout=20000)
        await pg.wait_for_timeout(1500)
        if await pg.locator('[data-testid=non-uk-warning-continue]').count():
            await pg.click('[data-testid=non-uk-warning-continue]')
        await pg.click('[data-testid=hybrid-menu-btn]')
        await pg.click('[data-testid=hybrid-account-settings]')
        await pg.click('[data-testid=open-control-centre-btn]')
        await pg.wait_for_selector('[data-testid=cc-section-title]', timeout=10000)
        navs = await pg.evaluate("()=>Array.from(document.querySelectorAll('[data-testid^=cc-nav-]')).map(e=>e.dataset.testid)")
        print("navs", navs)
        await pg.click('[data-testid=cc-nav-customers]')
        await pg.wait_for_selector('[data-testid=admin-allowances-card]', timeout=15000)
        card = pg.locator('[data-testid=admin-allowances-card]')
        txt = await card.inner_text()
        dtxt = " ".join([await pg.locator(f'[data-testid=dup-group-{i}]').inner_text() for i in range(await pg.locator('[data-testid^=dup-group-]').count())])
        print("dup group text:", dtxt[:300])
        print("dup groups shown:", await pg.locator('[data-testid^=dup-group-]').count(),
              "| contains preview@ :", "preview@aiadvocate" in txt, "| contains @advocate.app:", "@advocate.app" in txt)
        # manual search
        await pg.fill('[data-testid=manual-link-search]', "qa.free5")
        await pg.click('[data-testid=manual-link-search-btn]')
        await pg.wait_for_selector(f'[data-testid=manual-link-pick-{ids[0]["id"]}]', timeout=8000)
        print("free5 result:", await pg.locator(f'[data-testid=manual-link-result-{ids[0]["id"]}]').inner_text())
        await pg.check(f'[data-testid=manual-link-pick-{ids[0]["id"]}]')
        await pg.fill('[data-testid=manual-link-search]', "qa.free6")
        await pg.click('[data-testid=manual-link-search-btn]')
        await pg.wait_for_selector(f'[data-testid=manual-link-pick-{ids[1]["id"]}]', timeout=8000)
        await pg.check(f'[data-testid=manual-link-pick-{ids[1]["id"]}]')
        await pg.wait_for_selector('[data-testid=manual-link-compare]', timeout=4000)
        print("compare label:", await pg.locator('[data-testid=manual-link-compare]').inner_text())
        await pg.click('[data-testid=manual-link-compare]')
        await pg.wait_for_selector('[data-testid=manual-link-signals]', timeout=8000)
        print("signals:", (await pg.locator('[data-testid=manual-link-signals]').inner_text())[:300])
        await pg.locator('[data-testid=manual-link]').scroll_into_view_if_needed()
        await pg.screenshot(path="/app/.screenshots/admin_compare.jpg", quality=40, type="jpeg")
        # link: cancel at prompt first
        await pg.click('[data-testid=manual-link-link]')
        await pg.wait_for_selector('[data-testid=aa-prompt]', timeout=5000)
        print("prompt:", (await pg.locator('[data-testid=aa-prompt]').inner_text())[:250])
        await pg.click('[data-testid=aa-prompt-cancel]')
        await pg.wait_for_timeout(800)
        print("after cancel linked:", [a["linked_group"] for a in qa_ids()])
        print("compare panel still visible after cancel:", await pg.locator('[data-testid=manual-link-signals]').count())
        async def recmp():
            if not await pg.locator('[data-testid=manual-link-link]').count():
                await pg.click('[data-testid=manual-link-compare]')
                await pg.wait_for_selector('[data-testid=manual-link-signals]', timeout=8000)
        await recmp()
        # link: short reason -> confirm -> expect backend 400 toast
        await pg.click('[data-testid=manual-link-link]')
        await pg.fill('[data-testid=aa-prompt-input]', "short")
        await pg.click('[data-testid=aa-prompt-ok]')
        await pg.wait_for_selector('[data-testid=aa-confirm]', timeout=5000)
        await pg.click('[data-testid=aa-confirm-ok]')
        await pg.wait_for_timeout(1500)
        body = await pg.inner_text("body")
        print("short reason toast shown:", "at least 10 characters" in body, "| linked:", [a["linked_group"] for a in qa_ids()])
        # real link
        await pg.wait_for_timeout(2500)
        await recmp()
        await pg.click('[data-testid=manual-link-link]')
        await pg.fill('[data-testid=aa-prompt-input]', "TEST_ QA preview accounts, same tester device - UI test")
        await pg.click('[data-testid=aa-prompt-ok]')
        await pg.wait_for_selector('[data-testid=aa-confirm]', timeout=5000)
        print("confirm:", (await pg.locator('[data-testid=aa-confirm]').inner_text())[:500])
        await pg.screenshot(path="/app/.screenshots/admin_confirm.jpg", quality=40, type="jpeg")
        await pg.click('[data-testid=aa-confirm-ok]')
        await pg.wait_for_timeout(600)
        a1 = await pg.locator('[data-testid=manual-link-audit]').inner_text()
        print("audit immediately (no reload) has new entry:", "UI test" in a1)
        await pg.wait_for_timeout(2500)
        a2 = await pg.locator('[data-testid=manual-link-audit]').inner_text()
        print("audit after 3s has new entry:", "UI test" in a2, "| top:", a2.split("\n")[0][:200])
        print("linked now:", [a["linked_group"] for a in qa_ids()])
        print("search results show linked:", "already linked" in await pg.locator('[data-testid=manual-link]').inner_text(),
              "| signals panel visible:", await pg.locator('[data-testid=manual-link-signals]').count())
        # unlink
        if not await pg.locator('[data-testid=manual-link-unlink]').count():
            await pg.click('[data-testid=manual-link-compare]')
            await pg.wait_for_selector('[data-testid=manual-link-signals]', timeout=8000)
        await pg.click('[data-testid=manual-link-unlink]')
        await pg.wait_for_selector('[data-testid=aa-prompt]', timeout=5000)
        await pg.fill('[data-testid=aa-prompt-input]', "TEST_ restore UI test")
        await pg.click('[data-testid=aa-prompt-ok]')
        await pg.wait_for_timeout(3000)
        a3 = await pg.locator('[data-testid=manual-link-audit]').inner_text()
        print("audit shows unlink:", "unlinked" in a3.split("\n")[0], "| top:", a3.split("\n")[0][:200])
        print("linked after unlink:", [a["linked_group"] for a in qa_ids()])
        # advanced
        await pg.click('[data-testid=cc-nav-advanced]')
        await pg.click('[data-testid=cc-adv-internal-dups] summary')
        await pg.wait_for_selector('[data-testid=cc-internal-duplicates]', timeout=8000)
        rows = await pg.locator('[data-testid=cc-internal-duplicates] > div').count()
        print("advanced internal dups rows:", rows, (await pg.locator('[data-testid=cc-internal-duplicates]').inner_text())[:200])
        await pg.screenshot(path="/app/.screenshots/admin_advanced.jpg", quality=40, type="jpeg")
        print("console errors:", errs[:6])
        await b.close()
    # safety net
    requests.post(URL + "/api/admin/phase4/unlink", json={"user_ids": [a["id"] for a in ids], "reason": "TEST_ final cleanup"}, headers=H) if any(a["linked_group"] for a in qa_ids()) else None
    print("final linked:", [a["linked_group"] for a in qa_ids()])

asyncio.run(main())
