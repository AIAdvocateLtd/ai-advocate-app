import asyncio, sys
from playwright.async_api import async_playwright
from iter88_common import *
async def main():
    async with async_playwright() as p:
        b, ctx = await new_ctx(p, sys.argv[1], sys.argv[2], token())
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: print("PAGEERR", str(e)[:200]))
        await pg.goto(URL + "/app", wait_until="load", timeout=90000); await pg.wait_for_timeout(6000)
        print(await pg.evaluate("[typeof MediaRecorder, !!(navigator.mediaDevices&&navigator.mediaDevices.getUserMedia), typeof WebAssembly, !!(window.AudioContext||window.webkitAudioContext), typeof SpeechRecognition, typeof webkitSpeechRecognition]"))
        await pg.screenshot(path=f"/tmp/home_{sys.argv[1]}.jpg", quality=40, type="jpeg")
        ids = await pg.evaluate("[...document.querySelectorAll('[data-testid]')].filter(e=>e.offsetParent).map(e=>e.dataset.testid).slice(0,80).join(' ')")
        print(ids)
        await b.close()
asyncio.run(main())
