# Phase B UI checks (QA Pro): Settings > What Lex remembers, Reminders .ics, Letters Word button. Run: python3 phase_b_ui.py [settings|reminders|letters]
import asyncio, json, os, sys, datetime
import requests
from playwright.async_api import async_playwright

URL = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0].rstrip("/")
SHOTS = "/app/tests/live/shots"
os.makedirs(SHOTS, exist_ok=True)
tok = requests.post(f"{URL}/api/auth/login", json={"email": "qa.pro.preview@aiadvocate.co.uk", "password": "QaPreview2026!pro"}, timeout=30).json()["access_token"]
MODE = sys.argv[1] if len(sys.argv) > 1 else "settings"


async def blockers(pg):
    for sel in ['[data-testid="non-uk-warning-continue"]', '[data-testid="cookie-reject"]', '[data-testid="hybrid-usage-later"]']:
        try:
            if await pg.locator(sel).count():
                await pg.locator(sel).first.click(force=True); await pg.wait_for_timeout(400)
        except Exception:
            pass


async def open_menu(pg):
    await blockers(pg)
    await pg.click('[data-testid="hybrid-menu-btn"]', force=True)
    await pg.wait_for_selector('[data-testid="hybrid-tools-menu"]', timeout=8000)


async def settings(pg):
    await open_menu(pg)
    await pg.wait_for_timeout(1500); await pg.screenshot(path=f"{SHOTS}/menu.jpg", quality=40, type="jpeg")
    await pg.click('[data-testid="hybrid-account-settings"]', force=True)
    await pg.wait_for_selector('[data-testid="settings-lex-memory"]', timeout=10000)
    sec = pg.locator('[data-testid="settings-lex-memory"]')
    await sec.scroll_into_view_if_needed()
    tg = pg.locator('[data-testid="lex-memory-toggle"]')
    print("toggle:", await tg.inner_text(), await tg.get_attribute("aria-checked"))
    await tg.click(); await pg.wait_for_timeout(1500)
    print("after click1:", await tg.inner_text(), await tg.get_attribute("aria-checked"))
    await tg.click(); await pg.wait_for_timeout(1500)
    print("after click2:", await tg.inner_text(), await tg.get_attribute("aria-checked"))
    print("view label:", await pg.locator('[data-testid="lex-memory-view"]').inner_text())
    await pg.click('[data-testid="lex-memory-view"]')
    await pg.wait_for_selector('[data-testid="lex-memory-list"]')
    items = await pg.locator('[data-testid^="lex-memory-item-"]').count()
    corr = await pg.locator('[data-testid^="lex-memory-correct-"]').count()
    dels = await pg.locator('[data-testid^="lex-memory-delete-"]:not([data-testid="lex-memory-delete-all"])').count()
    groups = await pg.locator('[data-testid="lex-memory-list"] b').all_inner_texts()
    print("items", items, "correct", corr, "delete", dels, "groups", groups)
    await sec.screenshot(path=f"{SHOTS}/memory.jpg", quality=40, type="jpeg")
    first = pg.locator('[data-testid^="lex-memory-correct-"]').first
    rid = (await first.get_attribute("data-testid")).replace("lex-memory-correct-", "")
    orig = await pg.locator(f'[data-testid="lex-memory-item-{rid}"] span').first.inner_text()
    await first.click()
    await pg.fill(f'[data-testid="lex-memory-edit-input-{rid}"]', "TEST_UI corrected")
    await pg.click(f'[data-testid="lex-memory-save-{rid}"]'); await pg.wait_for_timeout(1500)
    print("after save:", (await pg.locator(f'[data-testid="lex-memory-item-{rid}"]').inner_text())[:80])
    await pg.click(f'[data-testid="lex-memory-correct-{rid}"]')
    await pg.fill(f'[data-testid="lex-memory-edit-input-{rid}"]', orig)
    await pg.click(f'[data-testid="lex-memory-save-{rid}"]'); await pg.wait_for_timeout(1500)
    print("restored:", (await pg.locator(f'[data-testid="lex-memory-item-{rid}"] span').first.inner_text()) == orig)
    async with pg.expect_download(timeout=10000) as dl:
        await pg.click('[data-testid="lex-memory-download"]')
    d = await dl.value
    j = json.load(open(await d.path()))
    print("download:", d.suggested_filename, "memories", len(j["memories"]))
    await pg.click('[data-testid="lex-memory-delete-all"]'); await pg.wait_for_timeout(800)
    await pg.screenshot(path=f"{SHOTS}/delall.jpg", quality=40, type="jpeg")
    print("dialog:", await pg.evaluate("() => document.body.innerText.match(/Delete all memories\\?[\\s\\S]{0,260}/)?.[0]"))
    btns = await pg.evaluate("() => Array.from(document.querySelectorAll('[data-testid]')).map(e=>e.dataset.testid).filter(x=>/confirm|cancel/i.test(x))")
    print("confirm btns:", btns)
    cancel = [b for b in btns if "cancel" in b]
    if cancel:
        await pg.click(f'[data-testid="{cancel[0]}"]'); await pg.wait_for_timeout(1000)
    n = len(requests.get(f"{URL}/api/memory", headers={"Authorization": f"Bearer {tok}"}).json()["items"])
    print("items after cancel (API):", n)


async def reminders(pg):
    await open_menu(pg)
    await pg.click('[data-testid="hybrid-tool-reminders"]', force=True)
    await pg.wait_for_selector('[data-testid="reminders-modal"]', timeout=10000)
    await pg.click('[data-testid="add-reminder-btn"]')
    title = "TEST_secret tribunal ET1 Acme Ltd"
    await pg.fill('[data-testid="rem-title"]', title)
    due = (datetime.datetime.now() + datetime.timedelta(days=10)).strftime("%Y-%m-%dT10:30")
    await pg.fill('[data-testid="rem-due"]', due)
    await pg.click('[data-testid="save-rem-btn"]'); await pg.wait_for_timeout(2000)
    rems = requests.get(f"{URL}/api/reminders", headers={"Authorization": f"Bearer {tok}"}).json()["reminders"]
    mine = [r for r in rems if r["title"] == title]
    print("created:", len(mine), mine[0]["due_at"] if mine else None)
    rid = mine[0]["id"]
    await pg.screenshot(path=f"{SHOTS}/reminders.jpg", quality=40, type="jpeg")
    async with pg.expect_download(timeout=10000) as dl:
        await pg.click(f'[data-testid="ics-{rid}"]')
    d = await dl.value
    txt = open(await d.path()).read()
    print("ics file:", d.suggested_filename)
    print(txt)
    print("CHECKS vcal", "BEGIN:VCALENDAR" in txt, "title leaked", ("secret" in txt or "Acme" in txt), "valarms", txt.count("BEGIN:VALARM"),
          "dtstart Z", [l for l in txt.split("\r\n") if l.startswith("DTSTART")])
    await pg.click(f'[data-testid="done-{rid}"]'); await pg.wait_for_timeout(1500)
    rems = requests.get(f"{URL}/api/reminders", headers={"Authorization": f"Bearer {tok}"}).json()["reminders"]
    print("after done still listed:", [r.get("status") for r in rems if r["id"] == rid])


async def letters(pg):
    await open_menu(pg)
    await pg.click('[data-testid="hybrid-tool-letter"]', force=True)
    await pg.wait_for_timeout(3000)
    await pg.screenshot(path=f"{SHOTS}/letters.jpg", quality=40, type="jpeg")
    ids = await pg.evaluate("() => Array.from(document.querySelectorAll('[data-testid]')).map(e=>e.dataset.testid).filter(x=>/letter|template|tpl/i.test(x)).slice(0,60)")
    print("testids:", len(ids))
    await pg.click('[data-testid="letter-tpl-deposit_return"]')
    await pg.fill('[data-testid="letter-name"]', "TEST_Jane Fictional")
    await pg.fill('[data-testid="letter-recipient"]', "TEST_Landlord Ltd, 1 Example Street, Bristol")
    await pg.fill('[data-testid="letter-facts"]', "Fictional test: tenancy ended 1 Nov 2026, deposit of £900 not returned, no deductions explained.")
    await pg.click('[data-testid="letter-gen-btn"]')
    await pg.wait_for_selector('[data-testid="letter-output"]', timeout=180000)
    await pg.wait_for_selector('[data-testid="letter-docx"]', timeout=5000)
    await pg.locator('[data-testid="letter-docx"]').scroll_into_view_if_needed()
    await pg.screenshot(path=f"{SHOTS}/letter_out.jpg", quality=40, type="jpeg")
    print("pdf btn present:", await pg.locator('[data-testid="letter-pdf"]').count())
    async with pg.expect_download(timeout=20000) as dl:
        await pg.click('[data-testid="letter-docx"]')
    d = await dl.value
    data = open(await d.path(), "rb").read()
    print("docx:", d.suggested_filename, len(data), data[:2])
    import zipfile, io
    xml = zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml").decode()
    print("contains name:", "TEST_Jane" in xml, "title:", "deposit" in xml.lower())


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get("CHROME_BIN"))
        ctx = await b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
        await ctx.add_init_script(f"localStorage.setItem('aa_token','{tok}');localStorage.setItem('aa_terms','1');localStorage.setItem('aa_welcome_seen','1');sessionStorage.setItem('aa_splash_seen','1');sessionStorage.setItem('aa_usage_later','1');localStorage.setItem('aa_cookie_consent','rejected');")
        pg = await ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(URL + "/app")
        await pg.wait_for_selector('[data-testid=hybrid-menu-btn]', timeout=25000)
        await pg.wait_for_timeout(1500)
        try:
            await {"settings": settings, "reminders": reminders, "letters": letters}[MODE](pg)
        except Exception as e:
            print("ERR", e)
            await pg.screenshot(path=f"{SHOTS}/err_{MODE}.jpg", quality=40, type="jpeg")
        print("pageerrors:", errs[:5])
        await b.close()

asyncio.run(main())
