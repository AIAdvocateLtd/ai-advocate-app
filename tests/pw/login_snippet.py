async def cl(sel, t=2500):
    try:
        await page.locator(sel).first.click(timeout=t, force=True); return True
    except Exception: return False
async def login(email, pw):
    await page.wait_for_timeout(2500)
    for i in range(8):
        if await page.locator('[data-testid="email-input"]').count() and await page.locator('[data-testid="email-input"]').first.is_visible():
            break
        await cl('[data-testid="cookie-reject"]',1000)
        await cl('[data-testid="lang-ok-btn"]',1000)
        if await page.locator('[data-testid="terms-modal"]').count():
            await page.evaluate("()=>{const b=document.querySelector('[data-testid=terms-body]'); if(b) b.scrollTop=b.scrollHeight}")
            await page.wait_for_timeout(400)
            await cl('[data-testid="agree-checkbox"]',1000); await cl('[data-testid="age-gate-checkbox"]',1000); await cl('[data-testid="accept-terms-btn"]',1000)
        await cl('text=Sign in',1000)
        await page.wait_for_timeout(800)
    await page.fill('[data-testid="email-input"]', email)
    await page.fill('[data-testid="password-input"]', pw)
    await cl('[data-testid="auth-submit-btn"]')
    await page.wait_for_timeout(4500)
    for i in range(3):
        await cl('[data-testid="non-uk-warning-continue"]',1500)
        await cl('[data-testid="cookie-reject"]',800)
        await cl('[data-testid="lang-ok-btn"]',800)
