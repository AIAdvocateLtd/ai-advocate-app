# Regression smoke: Lex answers one simple question for qa.pro.preview (hybrid UI, mobile viewport)
import asyncio, os, requests
from playwright.async_api import async_playwright
URL=[l.split("=",1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0]
tok=requests.post(URL+"/api/auth/login",json={"email":"qa.pro.preview@aiadvocate.co.uk","password":"QaPreview2026!pro"}).json()["access_token"]
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path=os.environ["CHROME_BIN"])
        ctx=await b.new_context(viewport={"width":390,"height":844})
        await ctx.add_init_script(f"localStorage.setItem('aa_token','{tok}');localStorage.setItem('aa_terms','1');localStorage.setItem('aa_welcome_seen','1');sessionStorage.setItem('aa_splash_seen','1');sessionStorage.setItem('aa_usage_later','1');localStorage.setItem('aa_cookie_consent','rejected');")
        pg=await ctx.new_page(); errs=[]
        pg.on("console", lambda m: m.type=="error" and errs.append(m.text[:160]))
        await pg.goto(URL+"/app"); await pg.wait_for_selector('[data-testid=hybrid-composer-input]',timeout=20000); await pg.wait_for_timeout(1500)
        if await pg.locator('[data-testid=non-uk-warning-continue]').count(): await pg.click('[data-testid=non-uk-warning-continue]')
        await pg.fill('[data-testid=hybrid-composer-input]',"In England, how much notice must an employer give for a statutory redundancy after 3 years? One short paragraph.")
        await pg.click('[data-testid=hybrid-send-btn]')
        await pg.wait_for_timeout(3000)
        if await pg.locator('[data-testid=lex-upl-accept]').count():
            await pg.click('[data-testid=lex-upl-accept]'); await pg.wait_for_timeout(2000)
            print("accepted UPL gate; chat-input present:", await pg.locator('[data-testid=chat-input]').count())
            msgs = await pg.inner_text("body")
            if "redundancy" not in msgs.lower() and await pg.locator('[data-testid=chat-input]').count():
                await pg.fill('[data-testid=chat-input]',"In England, how much notice must an employer give for a statutory redundancy after 3 years? One short paragraph.")
                await pg.click('[data-testid=send-btn]')
        await pg.wait_for_timeout(45000)
        body=await pg.inner_text("body")
        print("answer mentions week/notice:", "week" in body.lower(), "| len", len(body))
        await pg.screenshot(path="/app/.screenshots/lex_smoke.jpg",quality=40,type="jpeg")
        print("console errors:", errs[:5]); await b.close()
asyncio.run(main())
