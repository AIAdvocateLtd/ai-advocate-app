# Iteration 88: mobile Lex upload (photo / scanned PDF / sensitive photo) — device OCR, only text posted
import asyncio, sys, re
from playwright.async_api import async_playwright
from iter88_common import *

ENGINE, DEVICE = (sys.argv[1:3] + ["chromium", "Pixel 7"])[:2]
FILES = sys.argv[3:] or ["tenancy.png", "tenancy.pdf", "sensitive.png"]


async def open_lex(pg):
    for tid in ("cookie-reject", "non-uk-warning-continue"):
        el = pg.get_by_test_id(tid)
        if await el.count() and await el.first.is_visible():
            await el.first.click(); await pg.wait_for_timeout(500)
    await pg.get_by_test_id("tile-ask_lex").click()
    await pg.wait_for_selector('[data-testid="lex-chat-modal"]', timeout=15000)
    await pg.wait_for_timeout(1500)


async def main():
    async with async_playwright() as p:
        b, ctx = await new_ctx(p, ENGINE, DEVICE, token("appstore.reviewer@aiadvocate.co.uk", "Review2026!Lex"))
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: print("PAGEERR", str(e)[:200]))
        posts = []
        pg.on("request", lambda r: posts.append(r) if r.method == "POST" and "/api/" in r.url else None)
        await pg.goto(URL + "/app", wait_until="load", timeout=90000); await pg.wait_for_timeout(5000)
        await open_lex(pg)
        sw = await pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        print("scrollWidth/innerWidth", sw)
        await pg.screenshot(path=f"/tmp/lex_{ENGINE}.jpg", quality=40, type="jpeg")
        for f in FILES:
            posts.clear()
            await pg.get_by_test_id("lex-doc-file-input").set_input_files(f"/tmp/img/{f}")
            review = False
            for _ in range(120):
                await pg.wait_for_timeout(1000)
                if await pg.get_by_test_id("aa-confirm").count():
                    review = True
                    txt = (await pg.get_by_test_id("aa-confirm").inner_text())[:400].replace("\n", " | ")
                    print(f"  [{f}] PRIVACY REVIEW shown: {txt}")
                    await pg.screenshot(path=f"/tmp/review_{ENGINE}.jpg", quality=40, type="jpeg")
                    await pg.get_by_test_id("aa-confirm-ok").click()
                    await pg.wait_for_timeout(500)
                if any("/lex/upload" in r.url for r in posts):
                    await pg.wait_for_timeout(4000); break
            ups = [r for r in posts if "/lex/upload" in r.url]
            if not ups:
                toast = await pg.evaluate("[...document.querySelectorAll('[class*=toast],[data-testid*=toast]')].map(e=>e.innerText).join(' || ')")
                print(f"RESULT {ENGINE} {f}: NO upload POST; review={review}; toast={toast[:300]!r}")
                continue
            r = ups[-1]
            body = r.post_data_buffer or b""
            hdr = r.headers.get("x-aa-device-text")
            ctype = re.findall(rb"Content-Type: ([^\r\n]+)", body)
            has_png = b"\x89PNG" in body or b"%PDF" in body
            text = body.split(b"text/plain\r\n\r\n", 1)[-1][:500].decode("utf-8", "replace")
            resp = await r.response()
            st = resp.status if resp else None
            rj = (await resp.text())[:200] if resp else ""
            print(f"RESULT {ENGINE} {f}: status={st} X-AA-Device-Text={hdr} part-ctype={ctype} original-bytes-sent={has_png} review={review}")
            print("   body:", text.replace("\n", " / ")[:400])
            print("   resp:", rj)
        att = await pg.evaluate("(document.querySelector('[data-testid=lex-attached-docs]')||{}).innerText||''")
        print("attached docs:", att.replace("\n", " | ")[:300])
        await pg.screenshot(path=f"/tmp/lex_after_{ENGINE}.jpg", quality=40, type="jpeg")
        await b.close()

if __name__ == "__main__":
    asyncio.run(main())
