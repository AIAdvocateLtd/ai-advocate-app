# Iteration 88: shared helpers for mobile-engine UI checks (WebKit iPhone 13 / Chromium Pixel 7)
import os, requests
URL = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]


def token(email="test@advocate.app", pw="Test12345!"):
    return requests.post(f"{URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30).json()["access_token"]


async def new_ctx(p, engine, device, tok):
    b = await getattr(p, engine).launch(args=(["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"] if engine == "chromium" else []))
    ctx = await b.new_context(**p.devices[device])
    await ctx.add_init_script(f"localStorage.setItem('aa_token', '{tok}'); localStorage.setItem('aa_lex_upl_ack','2026-12-01');")
    return b, ctx
