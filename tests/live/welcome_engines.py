# Welcome/splash gating + splash video checks across Chromium, Firefox, WebKit (iPhone-sized viewport)
import asyncio, os, sys, time
from playwright.async_api import async_playwright

URL = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0]
PRO = ("qa.pro.preview@aiadvocate.co.uk", "QaPreview2026!pro")
ENGINES = sys.argv[1:] or ["chromium", "firefox", "webkit"]


async def ctx_with(browser, storage=None, block_play=False):
    ctx = await browser.new_context(viewport={"width": 390, "height": 844})
    js = ""
    if storage:
        js += "if(!sessionStorage.getItem('__seeded')){" + "".join(
            f"localStorage.setItem({k!r},{v!r});" for k, v in storage.items()) + "sessionStorage.setItem('__seeded','1');}"
    if block_play:
        js += "HTMLMediaElement.prototype.play=function(){return Promise.reject(new DOMException('NotAllowedError','NotAllowedError'))};"
    if js:
        await ctx.add_init_script(js)
    return ctx


async def wait_splash_gone(page, t0):
    await page.wait_for_selector('[data-testid="splash-screen"]', state="detached", timeout=15000)
    return round(time.time() - t0, 2)


async def scenario(browser, name, storage, expect_welcome, token=None):
    ctx = await ctx_with(browser, storage)
    if token:
        await ctx.add_init_script(f"localStorage.setItem('aa_token',{token!r});")
    page = await ctx.new_page()
    errs = []
    page.on("console", lambda m: m.type == "error" and "__cf_bm" not in m.text and errs.append(m.text[:160]))
    t0 = time.time()
    await page.goto(URL + "/app", wait_until="domcontentloaded")
    try:
        await page.wait_for_selector('[data-testid="splash-screen"]', timeout=8000)
        splash = True
    except Exception:
        splash = False
    dur = await wait_splash_gone(page, t0) if splash else None
    await page.wait_for_timeout(1500)
    welcome = await page.locator('[data-testid="hybrid-welcome"]').count() > 0
    lj = None
    if welcome:
        lj = await page.evaluate("()=>{const i=document.querySelector('[data-testid=hybrid-lady-justice]');return i?(i.naturalWidth||(i.tagName!=='IMG'?-1:0)):null}")
    tids = await page.evaluate("()=>Array.from(document.querySelectorAll('[data-testid]')).map(e=>e.dataset.testid).filter(t=>/auth|lang|signin|sign-in|login|hybrid-home|lex|composer|chat/i.test(t)).slice(0,8)")
    ok = welcome == expect_welcome and splash
    print(f"  [{name}] splash={splash} splash_dur={dur}s welcome={welcome} ladyJustice_w={lj} ok={ok} sample_testids={tids}")
    extra = None
    if name == "b_returning_terms" and welcome:
        cb = page.locator('[data-testid="cookie-consent"] button', has_text="Essential only")
        if await cb.count():
            await cb.first.click()
        await page.click('[data-testid="hybrid-sign-in-btn"]')
        await page.wait_for_timeout(1500)
        w2 = await page.locator('[data-testid="hybrid-welcome"]').count()
        pw = await page.locator('input[type="password"]').count()
        print(f"  [{name}] after sign-in tap: welcome={w2} password_inputs={pw}")
        await page.screenshot(path=f"/app/.screenshots/{browser.browser_type.name}_b_signin.jpg", quality=40, type="jpeg")
    if errs:
        print(f"  [{name}] console errors: {errs[:4]}")
    await page.screenshot(path=f"/app/.screenshots/{browser.browser_type.name}_{name}.jpg", quality=40, type="jpeg")
    await ctx.close()
    return ok


async def splash_video(browser):
    ctx = await ctx_with(browser)
    page = await ctx.new_page()
    await page.goto(URL + "/app", wait_until="domcontentloaded")
    await page.wait_for_selector(".aa-splash-video", timeout=8000)
    await page.wait_for_timeout(500)
    a = await page.evaluate("""()=>{const v=document.querySelector('.aa-splash-video');const cs=getComputedStyle(v);
      return {muted_attr:v.hasAttribute('muted'),muted:v.muted,playsinline:v.hasAttribute('playsinline'),controls:v.controls,
      controls_attr:v.hasAttribute('controls'),pe:cs.pointerEvents,src:v.getAttribute('src'),vis:cs.visibility,paused:v.paused}}""")
    print(f"  [video normal] {a}")
    await ctx.close()
    # autoplay refused
    ctx = await ctx_with(browser, block_play=True)
    page = await ctx.new_page()
    t0 = time.time()
    await page.goto(URL + "/app", wait_until="domcontentloaded")
    await page.wait_for_selector(".aa-splash-video", timeout=8000)
    await page.wait_for_timeout(600)
    b = await page.evaluate("""()=>{const v=document.querySelector('.aa-splash-video');const img=document.querySelector('[data-testid=splash-screen] img');
      return {vis:getComputedStyle(v).visibility,img_vis:img?getComputedStyle(img).visibility:null,img_w:img?img.naturalWidth:null,src:img&&img.getAttribute('src')}}""")
    await page.screenshot(path=f"/app/.screenshots/{browser.browser_type.name}_blocked_splash.jpg", quality=40, type="jpeg")
    d = await wait_splash_gone(page, t0)
    print(f"  [video blocked] {b} auto-dismissed after {d}s")
    await ctx.close()
    # tap dismiss
    ctx = await ctx_with(browser, block_play=True)
    page = await ctx.new_page()
    t0 = time.time()
    await page.goto(URL + "/app", wait_until="domcontentloaded")
    await page.wait_for_selector('[data-testid="splash-screen"]', timeout=8000)
    await page.wait_for_timeout(700)
    await page.mouse.click(195, 422)
    d = await wait_splash_gone(page, t0)
    print(f"  [video blocked + tap] dismissed after {d}s (tap at ~0.7s after visible)")
    await ctx.close()


async def get_token(p):
    import requests
    return requests.post(URL + "/api/auth/login", json={"email": PRO[0], "password": PRO[1]}).json()["access_token"]


async def main():
    os.makedirs("/app/.screenshots", exist_ok=True)
    async with async_playwright() as p:
        tok = await get_token(p)
        for eng in ENGINES:
            print(f"=== {eng} ===")
            try:
                browser = await getattr(p, eng).launch(**({"executable_path": os.environ["CHROME_BIN"]} if eng == "chromium" and os.environ.get("CHROME_BIN") else {}))
            except Exception as e:
                print("  launch failed", str(e)[:300]); continue
            try:
                await scenario(browser, "a_fresh", None, True)
                await scenario(browser, "b_returning_terms", {"aa_terms": "1", "aa_lang": "en-GB"}, True)
                await scenario(browser, "c_welcome_seen", {"aa_welcome_seen": "1", "aa_terms": "1", "aa_lang": "en-GB"}, False)
                await scenario(browser, "d_authenticated", {"aa_welcome_seen": "1", "aa_terms": "1", "aa_lang": "en-GB"}, False, token=tok)
                await scenario(browser, "d2_auth_no_welcome_flag", {"aa_terms": "1", "aa_lang": "en-GB"}, False, token=tok)
                await splash_video(browser)
            except Exception as e:
                print("  ERROR", str(e)[:300])
            await browser.close()

asyncio.run(main())
