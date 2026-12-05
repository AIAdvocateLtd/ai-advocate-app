# Iteration 88: on-device transcription retest — calls the bundled transcribeLocal() in-page (no flag change needed)
import asyncio, base64, os, sys
from playwright.async_api import async_playwright

URL = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
FILES = sys.argv[1:] or ["silence.wav", "beep.wav", "beep440.wav", "pulsebeep.wav", "noise.wav", "jfk.wav"]
ENGINE = os.environ.get("ENGINE", "chromium")

JS = """async ([b64, name]) => {
  const key = 'webpackChunkfrontend';
  let req; self[key].push([[Symbol()], {}, r => { req = r; }]);
  const id = Object.keys(req.m).find(k => /localMedia\\.js$/.test(k));
  if (!id) return {err: 'module not found', ids: Object.keys(req.m).filter(k=>/src\\//.test(k)).slice(0,5)};
  const M = req(id);
  const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
  const blob = new Blob([bin], {type: 'audio/wav'});
  const t0 = performance.now();
  try { const text = await M.transcribeLocal(blob, 'en-GB', s => console.log('STATUS', s)); return {text, ms: Math.round(performance.now()-t0)}; }
  catch (e) { return {err: String(e && e.message || e)}; }
}"""


async def main():
    async with async_playwright() as p:
        b = await getattr(p, ENGINE).launch()
        ctx = await b.new_context(**(p.devices[os.environ["DEVICE"]] if os.environ.get("DEVICE") else {}))
        page = await ctx.new_page()
        page.on("console", lambda m: print("CONSOLE:", m.text[:200]) if "STATUS" in m.text or "rror" in m.text else None)
        sent = []
        page.on("request", lambda r: sent.append(r.url) if r.method == "POST" else None)
        await page.goto(URL + "/app", wait_until="load", timeout=90000)
        await page.wait_for_timeout(3000)
        for f in FILES:
            b64 = base64.b64encode(open(f"/tmp/aud/{f}", "rb").read()).decode()
            res = await page.evaluate(JS, [b64, f])
            print(f"RESULT {ENGINE} {f}: {res!r}")
        print("POSTs during test:", [u for u in sent if "/api/" in u])
        await b.close()

asyncio.run(main())
