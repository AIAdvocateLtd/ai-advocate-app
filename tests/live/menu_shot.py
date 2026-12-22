# Screenshot of account section of tools menu (Pro QA account)
import asyncio, os, requests
from playwright.async_api import async_playwright
URL=[l.split("=",1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0]
tok=requests.post(URL+"/api/auth/login",json={"email":"qa.pro.preview@aiadvocate.co.uk","password":"QaPreview2026!pro"}).json()["access_token"]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ["CHROME_BIN"])
        ctx=await b.new_context(viewport={"width":390,"height":844},device_scale_factor=2)
        await ctx.add_init_script(f"localStorage.setItem('aa_token','{tok}');localStorage.setItem('aa_terms','1');localStorage.setItem('aa_welcome_seen','1');sessionStorage.setItem('aa_splash_seen','1');sessionStorage.setItem('aa_usage_later','1');localStorage.setItem('aa_cookie_consent','rejected');")
        pg=await ctx.new_page(); await pg.goto(URL+"/app"); await pg.wait_for_selector('[data-testid=hybrid-menu-btn]',timeout=20000)
        await pg.wait_for_timeout(1500)
        for t in ["non-uk-warning-continue"]:
            if await pg.locator(f'[data-testid={t}]').count(): await pg.click(f'[data-testid={t}]')
        try: await pg.wait_for_selector('[data-testid=cookie-consent]',timeout=6000)
        except Exception: pass
        cb=pg.locator('[data-testid="cookie-consent"] button',has_text="Essential only")
        if await cb.count(): await cb.first.click()
        await pg.click('[data-testid=hybrid-menu-btn]'); await pg.wait_for_timeout(800)
        await pg.locator('[data-testid=hybrid-account-logout]').scroll_into_view_if_needed(); await pg.wait_for_timeout(1000)
        await pg.screenshot(path="/app/.screenshots/menu_account_hi.jpg",quality=40,type="jpeg")
        await pg.locator('[data-testid=hybrid-tool-lawyers]').scroll_into_view_if_needed(); await pg.wait_for_timeout(500)
        await pg.screenshot(path="/app/.screenshots/menu_advisers_hi.jpg",quality=40,type="jpeg")
        await b.close()
asyncio.run(main())
