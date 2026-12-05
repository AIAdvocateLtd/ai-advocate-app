# Iteration 88: voice OFF (phase2_device_voice disabled) — mic recording and audio upload must not send audio
import asyncio, sys
from playwright.async_api import async_playwright
from iter88_common import *
from iter88_mobile_upload import open_lex

ENGINE, DEVICE = sys.argv[1], sys.argv[2]


async def toasts(pg):
    return await pg.evaluate("[...document.querySelectorAll('[class*=toast],[data-testid*=toast]')].map(e=>e.innerText).join(' || ')")


async def main():
    async with async_playwright() as p:
        b, ctx = await new_ctx(p, ENGINE, DEVICE, token("appstore.reviewer@aiadvocate.co.uk", "Review2026!Lex"))
        if ENGINE == "chromium":
            await ctx.grant_permissions(["microphone"])
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: print("PAGEERR", str(e)[:200]))
        net = []
        pg.on("request", lambda r: net.append(r.url) if r.method == "POST" and "/api/" in r.url else None)
        await pg.goto(URL + "/app", wait_until="load", timeout=90000); await pg.wait_for_timeout(5000)
        print("guard:", await pg.evaluate(f"fetch('{URL}/api/privacy/guard').then(r=>r.json())"))
        await open_lex(pg)
        await pg.wait_for_timeout(2000)
        if await pg.get_by_test_id("pwa-dismiss").count():
            print("PWA install prompt overlaying Lex chat -> dismissing")
            await pg.get_by_test_id("pwa-dismiss").click(); await pg.wait_for_timeout(500)
        # 1) Lex mic button: record ~3s then stop
        await pg.get_by_test_id("mic-btn").click()
        await pg.wait_for_timeout(3000)
        rec = await pg.evaluate("document.querySelector('[data-testid=mic-btn]').className")
        print("mic-btn class after start:", repr(rec), "toast:", (await toasts(pg))[:250])
        if "recording" in rec:
            await pg.get_by_test_id("mic-btn").click()
            await pg.wait_for_timeout(3000)
        t = await toasts(pg)
        print(f"RESULT {ENGINE} mic: voice/transcribe POSTs={[u for u in net if 'voice' in u]} toast={t[:300]!r}")
        await pg.screenshot(path=f"/tmp/mic_{ENGINE}.jpg", quality=40, type="jpeg")
        # 2) Lex attach with an audio file (input accepts docs/images; set_input_files bypasses accept)
        net.clear()
        await pg.get_by_test_id("lex-doc-file-input").set_input_files("/tmp/aud/jfk.wav")
        await pg.wait_for_timeout(4000)
        print(f"RESULT {ENGINE} lex-attach audio: upload POSTs={[u for u in net if 'upload' in u]} toast={(await toasts(pg))[:300]!r}")
        await b.close()

asyncio.run(main())
