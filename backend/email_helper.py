"""
Resend transactional-email helper for AI Advocate.

Sends 4 email types:
  1. send_waitlist_ack(email)              — when someone joins the waitlist
  2. send_welcome(email, name)              — every new signup (no offers)
  4. send_launch_broadcast(email)           — manual blast when iOS goes live

Key design choices:
  • Async-safe (uses asyncio.to_thread so the FastAPI event loop never blocks)
  • Graceful degradation: if RESEND_API_KEY is empty or Resend fails, we log
    and return False — signup flow MUST never break because of email issues
  • Inline CSS only (every email client supports it). Gold accent #f7c948.
  • Reply-To set to support@aiadvocate.co.uk so user replies go to the real inbox
"""

import asyncio
import html as _html
import logging
import os
from typing import Optional

import resend
from dotenv import load_dotenv

# Ensure .env is loaded even if this module is imported before server.py
# completes its own load_dotenv() call (e.g. via uvicorn auto-reload).
load_dotenv()

logger = logging.getLogger(__name__)


def _api_key() -> Optional[str]:
    """Read RESEND_API_KEY on every call so a redeploy / .env update is picked
    up without restarting Python. Returns None for empty/missing values."""
    v = os.environ.get("RESEND_API_KEY") or ""
    return v.strip() or None


def _from_email() -> str:
    return (os.environ.get("RESEND_FROM_EMAIL") or "").strip() or "no-reply@aiadvocate.co.uk"


def _reply_to() -> str:
    return (os.environ.get("RESEND_REPLY_TO") or "").strip() or "support@aiadvocate.co.uk"


def _wrap(html_body: str, preview: str = "", kind: str = "user", unsubscribe_url: str = "") -> str:
    """Standard email shell: gold-accent header, dark card on white, footer.

    kind: "user" (default) → user-facing footer with support@ contact
          "firm"           → firm-facing footer with firms@ contact and no "reply"
                             nudge (since these come from no-reply@)
    """
    # Hero logo — includes brand text + tagline, so no need for separate text headings.
    # Hosted on production (.co.uk) so the same URL works whether the request came
    # via preview or prod.
    logo_url = "https://aiadvocate.co.uk/icons/email-logo.png"

    if kind == "firm":
        footer_html = (
            'AI Advocate Ltd. · Company No. 16612244 · ICO Registration ZC158457 · '
            '<a href="https://aiadvocate.co.uk" style="color:#b8860b; text-decoration:none;">aiadvocate.co.uk</a><br>'
            'Questions about your agreement or onboarding? Email '
            '<a href="mailto:firms@aiadvocate.co.uk" style="color:#b8860b; text-decoration:none;">firms@aiadvocate.co.uk</a>.'
        )
    else:
        footer_html = (
            'AI Advocate Ltd. · ICO Registration ZC158457 · '
            '<a href="https://aiadvocate.co.uk" style="color:#b8860b; text-decoration:none;">aiadvocate.co.uk</a><br>'
            "Questions? Email "
            '<a href="mailto:support@aiadvocate.co.uk" style="color:#b8860b; text-decoration:none;">support@aiadvocate.co.uk</a>.'
        )
    if unsubscribe_url:
        footer_html += (
            '<br>You are receiving this because you chose to get AI Advocate marketing emails. '
            f'<a href="{unsubscribe_url}" style="color:#b8860b;">Unsubscribe</a> · '
            '<a href="https://aiadvocate.co.uk/app" style="color:#b8860b;">Manage email preferences</a>. '
            'Unsubscribing does not affect your account or subscription.'
        )

    return f"""<!doctype html>
<html><head><meta charset="utf-8"></head>
<body style="margin:0; padding:0; background-color:#f5f5f5; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;">
  <span style="display:none; visibility:hidden; max-height:0; overflow:hidden;">{preview}</span>
  <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="background:#f5f5f5; padding:32px 0;">
    <tr><td align="center">
      <table role="presentation" cellpadding="0" cellspacing="0" border="0" width="560" style="background:#ffffff; border-radius:12px; overflow:hidden; box-shadow:0 4px 16px rgba(0,0,0,0.06);">
        <tr><td style="background:#0a0a0a; padding:28px 28px 24px; text-align:center;">
          <!-- Logo as image, with text fallback if blocked by mail client -->
          <a href="https://aiadvocate.co.uk" style="text-decoration:none; color:#f7c948;">
            <img src="{logo_url}" width="120" alt="AI Advocate — AI lawyer in your pocket"
                 style="display:block; margin:0 auto 8px; max-width:120px; height:auto; border:0; outline:none;" />
            <div style="color:#f7c948; font-family:'Cinzel', Georgia, serif; font-size:22px; font-weight:700; letter-spacing:0.06em; margin-top:4px;">AI ADVOCATE</div>
            <div style="color:#cfcfcf; font-size:10.5px; letter-spacing:0.10em; margin-top:4px;">AI LAWYER IN YOUR POCKET</div>
          </a>
        </td></tr>
        <tr><td style="padding:28px 28px 24px 28px; color:#1a1300; font-size:15px; line-height:1.6;">
          {html_body}
        </td></tr>
        <tr><td style="padding:14px 28px 22px 28px; border-top:1px solid #eaeaea; color:#888; font-size:11.5px; line-height:1.5;">
          {footer_html}
        </td></tr>
      </table>
    </td></tr>
  </table>
</body></html>"""


# Optional hooks set by server.py at startup: resolve a recipient's app language, and translate an email.
_lang_resolver = None
_translator = None


def set_email_translation(resolver, translator) -> None:
    global _lang_resolver, _translator
    _lang_resolver, _translator = resolver, translator


async def _localise(to_email: str, subject: str, html: str):
    if not (_lang_resolver and _translator):
        return subject, html
    try:
        lang = await _lang_resolver(to_email)
        if lang and not lang.startswith("en"):
            return await _translator(lang, subject, html)
    except Exception as e:
        logger.warning(f"[email-translate-fail] {to_email}: {e!r}")
    return subject, html


_UNDELIVERABLE_DOMAINS = {"example.com", "example.org", "example.net", "test.com", "advocate.app"}


_marketing_gate = None


def set_marketing_gate(gate) -> None:
    global _marketing_gate
    _marketing_gate = gate


async def send_marketing(to: str, subject: str, body_html: str, category: Optional[str] = None,
                         preview: str = "") -> Optional[bool]:
    """Marketing-only send. Returns None (skipped) unless the recipient has opted in and isn't suppressed."""
    links = await _marketing_gate(to, category) if _marketing_gate else None
    if not links:
        logger.info(f"[email-marketing-skip] {to} | {subject!r} (no consent or unsubscribed)")
        return None
    html = _wrap(body_html, preview=preview or subject[:80], unsubscribe_url=links["page"])
    headers = {"List-Unsubscribe": f"<{links['one_click']}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    return await _send(to, subject, html, headers=headers)


async def _send(to_email: str, subject: str, html: str, attachments: Optional[list] = None, reply_to_override: Optional[str] = None,
                headers: Optional[dict] = None) -> bool:
    """Low-level async send. Returns False (never raises) so callers can fire-and-forget safely.

    attachments: optional list of {filename, content} dicts. `content` must be a
    base64-encoded string of the file bytes. Resend handles the rest.
    reply_to_override: route replies to a non-default mailbox (e.g. firms@ for B2B)."""
    if os.environ.get("EMAIL_CAPTURE_FILE"):  # isolated Stripe sandbox runs only: record instead of sending
        import json as _j
        with open(os.environ["EMAIL_CAPTURE_FILE"], "a") as fh:
            fh.write(_j.dumps({"to": to_email, "subject": subject, "html": html}) + "\n")
        return True
    api_key = _api_key()
    if not api_key:
        logger.info(f"[email-skip] {to_email} | {subject!r} (no RESEND_API_KEY)")
        return False
    domain = (to_email or "").rsplit("@", 1)[-1].lower()
    if domain in _UNDELIVERABLE_DOMAINS or domain.endswith((".test", ".invalid", ".example", ".local")):
        logger.info(f"[email-skip] {to_email} | {subject!r} (reserved test domain)")
        return False
    subject, html = await _localise(to_email, subject, html)
    try:
        resend.api_key = api_key
        params = {
            "from": _from_email(),
            "to": [to_email],
            "subject": subject,
            "html": html,
            "reply_to": [reply_to_override or _reply_to()],
        }
        if attachments:
            params["attachments"] = attachments
        if headers:
            params["headers"] = headers
        result = await asyncio.to_thread(resend.Emails.send, params)
        eid = result.get("id") if isinstance(result, dict) else None
        logger.info(f"[email-sent] {to_email} | {subject!r} | id={eid}")
        return True
    except Exception as e:
        if type(e).__name__ == "ValidationError":
            # Bad recipient address (user input) — not an app fault, keep it out of Sentry.
            logger.warning(f"[email-rejected] {to_email} | {subject!r}: {e}")
            return False
        logger.exception(f"[email-fail] {to_email} | {subject!r}: {e}")
        return False


# ============================================================================
# Public helpers — call these from FastAPI route handlers.
# ============================================================================

async def send_waitlist_ack(email: str, full_name: str = "") -> bool:
    name = (full_name or "").strip().split(" ")[0] or "there"
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">You're on the list, {name} 🎉</h2>
      <p>Thanks for joining the AI Advocate waitlist. AI Advocate is live now. You don't need to wait.</p>
      <p style="background:#fff8e1; border-left:3px solid #f7c948; padding:12px 14px; border-radius:6px; font-size:14px; margin:18px 0;">
        <strong style="color:#b8860b;">Want to start now?</strong><br>
        The web app is already live — sign up at
        <a href="https://aiadvocate.co.uk/app" style="color:#b8860b; font-weight:600;">aiadvocate.co.uk/app</a>
        and start using Lex today.
      </p>
      <p style="font-size:13px; color:#666;">Until then — stay safe out there.</p>
      <p style="margin:18px 0 0 0;">— The AI Advocate team</p>
    """, preview="You're on the AI Advocate waitlist — here's what happens next.")
    return await _send(email, "You're on the AI Advocate waitlist 🎉", html)


async def send_welcome(email: str, full_name: str = "", plus_msgs: int = 300) -> bool:
    name = (full_name or "").strip().split(" ")[0] or "there"
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">Welcome, {name} 👋</h2>
      <p>Your AI Advocate account is ready. Whether you're dealing with a landlord, an employer, a parking fine or a contract you don't understand, Lex is here to help you understand where you stand, in plain English, any time.</p>
      <p style="background:#fff8e1; border-left:3px solid #f7c948; padding:12px 14px; border-radius:6px; font-size:14px; margin:18px 0;">
        <strong style="color:#b8860b;">Get started in 3 steps:</strong><br>
        1. <strong>Ask Lex anything.</strong> Describe your situation in your own words at <a href="https://aiadvocate.co.uk/app" style="color:#b8860b; font-weight:600;">aiadvocate.co.uk/app</a><br>
        2. <strong>Open a Case File.</strong> Keep your documents, evidence and timeline together in one place<br>
        3. <strong>Install the app.</strong> Add AI Advocate to your home screen for one-tap access (Android &amp; iPhone)
      </p>
      <p style="font-size:14px; line-height:1.6; margin-bottom:6px;"><strong>You're on the Free plan</strong>, which includes 30 usage units every month (renewing on the 1st) and our core tools. When you need more:</p>
      <p style="font-size:14px; line-height:1.7; margin-top:0;">
        &bull; <strong>Plus, £19.99/month</strong>: {plus_msgs} Lex messages a month, 20 letters, evidence analysis<br>
        &bull; <strong>Pro, £34.99/month</strong>: our most advanced AI, outcome prediction, Devil's Advocate &amp; more
      </p>
      <p style="text-align:center; margin:22px 0;">
        <a href="https://aiadvocate.co.uk/app" style="display:inline-block; background:#1a1300; color:#f7c948; text-decoration:none; padding:12px 28px; border-radius:8px; font-weight:700; font-size:14px; letter-spacing:0.04em;">View plans</a>
      </p>
      <p style="font-size:14px; line-height:1.6;">I built AI Advocate because legal help in the UK is too expensive and too hard to reach for most people. I hope it helps you feel more confident about whatever you're facing. If anything isn't working, or you have an idea, just email <a href="mailto:support@aiadvocate.co.uk" style="color:#b8860b;">support@aiadvocate.co.uk</a>. I read every message.</p>
      <p style="margin:18px 0 0 0;">Samuel Malick<br>Founder, AI Advocate Ltd.</p>
      <p style="font-size:11.5px; color:#888; line-height:1.5; margin-top:22px; font-style:italic;">AI Advocate provides legal information, not legal advice, and is not a law firm. For complex or urgent matters, please speak to a qualified solicitor.</p>
    """, preview="Your account is ready. Here's how to get the most out of Lex.")
    subject = "Welcome to AI Advocate" if name == "there" else f"Welcome to AI Advocate, {name}"
    return await _send(email, subject, html)


async def send_deadline_reminder(email: str, full_name: str, title: str, due_label: str,
                                 days_left: int, case_name: str = "") -> bool:
    name = (full_name or "").strip().split(" ")[0] or "there"
    when = "tomorrow" if days_left == 1 else f"in {days_left} days"
    title, case_name, name = _html.escape(title), _html.escape(case_name or ""), _html.escape(name)
    case_line = f'<br><span style="font-size:13px; color:#666;">Case: {case_name}</span>' if case_name else ""
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">Reminder: your deadline is {when}</h2>
      <p>Hi {name}, this is a friendly reminder about a date you saved in AI Advocate.</p>
      <p style="background:#fff8e1; border-left:3px solid #f7c948; padding:14px; border-radius:6px; margin:18px 0;">
        <strong style="font-size:16px; color:#1a1300;">{title}</strong><br>
        <span style="color:#b8860b; font-weight:700;">{due_label}</span>{case_line}
      </p>
      <p style="text-align:center; margin:22px 0;">
        <a href="https://aiadvocate.co.uk/app" style="display:inline-block; background:#1a1300; color:#f7c948; text-decoration:none; padding:12px 28px; border-radius:8px; font-weight:700; font-size:14px;">Open my case</a>
      </p>
      <p style="font-size:13px; color:#666; line-height:1.6;">Legal deadlines can be strict. If you're unsure whether this date is correct for your situation, please check with a qualified solicitor or adviser as soon as possible.</p>
      <p style="font-size:12px; color:#888; line-height:1.5;">You can turn these reminder emails off any time in Settings → Deadline reminder emails.</p>
      <p style="margin:18px 0 0 0;">— The AI Advocate team</p>
    """, preview=f"{title} is due {when}.")
    return await _send(email, f"⏰ Reminder: {title} is due {when}", html)


async def send_review_request(email: str, full_name: str, trustpilot_url: str) -> Optional[bool]:
    name = _html.escape((full_name or "").strip().split(" ")[0] or "there")
    return await send_marketing(email, "Did Lex help? A quick favour", f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">How's Lex been for you, {name}?</h2>
      <p>It's been about a week since you first asked Lex for help. I hope it made things a little clearer.</p>
      <p>AI Advocate is a small UK company, and most people find us through word of mouth. If Lex helped, a quick review on Trustpilot would mean a lot. It takes under a minute and helps other people find free legal help when they need it.</p>
      <p style="text-align:center; margin:24px 0;">
        <a href="{trustpilot_url}" style="display:inline-block; background:#1a1300; color:#f7c948; text-decoration:none; padding:12px 28px; border-radius:8px; font-weight:700; font-size:14px;">&#9733; Leave a review on Trustpilot</a>
      </p>
      <p style="font-size:14px; line-height:1.6;">If something didn't work the way you hoped, I'd really like to know. Just reply to this email or write to <a href="mailto:support@aiadvocate.co.uk" style="color:#b8860b;">support@aiadvocate.co.uk</a>. I read every message.</p>
      <p style="margin:18px 0 0 0;">Thank you,<br>Samuel Malick<br>Founder, AI Advocate Ltd.</p>
    """, preview="Did Lex help? A quick Trustpilot review would mean a lot.")


async def send_verify_email_link(email: str, full_name: str, verify_url: str) -> bool:
    """Sent immediately after signup. One-click link confirms the email is real.

    Without verification, users can't access Lex chat / paid features — so this
    is the literal critical-path email that gates the entire product. Keep it
    short, mobile-first, and unmistakable: a single black button, no marketing.
    """
    name = (full_name or "").strip().split(" ")[0] or "there"
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">Verify your email, {name}</h2>
      <p>Tap the button below to confirm this is your email. It takes one second and unlocks your AI Advocate account.</p>
      <p style="text-align:center; margin:28px 0;">
        <a href="{verify_url}" style="display:inline-block; background:#1a1300; color:#f7c948; text-decoration:none; padding:14px 32px; border-radius:8px; font-weight:700; font-size:15px; letter-spacing:0.04em;">
          ✓ Verify my email
        </a>
      </p>
      <p style="font-size:13px; color:#666; line-height:1.6;">
        Or copy &amp; paste this link into your browser:<br>
        <span style="font-family:monospace; word-break:break-all; color:#1a1300;">{verify_url}</span>
      </p>
      <p style="font-size:12px; color:#888; margin-top:24px; line-height:1.5;">
        This link is valid for 24 hours. If you didn't sign up to AI Advocate, you can safely ignore this email — no account will be created without confirmation.
      </p>
      <p style="margin:20px 0 0 0;">— The AI Advocate team</p>
    """, preview="Confirm your email to unlock your AI Advocate account.")
    return await _send(email, "Verify your email — AI Advocate", html)




async def send_founding_thank_you(email: str, full_name: str = "") -> bool:
    """Personal thank-you from the founder, fired when the founder taps 'Approve'
    on a Founding-100 queue row in the admin panel. Distinct from the auto
    welcome email — this one comes after manual review."""
    name = (full_name or "").strip().split(" ")[0] or "there"
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">A personal thank-you, {name} 🙏</h2>
      <p>I just wanted to drop you a quick note from the team — you're one of the very first 100 people to sign up for AI Advocate, and that means a lot.</p>
      <p style="background:#fff8e1; border-left:3px solid #f7c948; padding:12px 14px; border-radius:6px; font-size:14px; margin:18px 0;">
        <strong style="color:#b8860b;">If something's broken, weird, or could be better</strong> — hit reply to this email. It comes straight to me.
      </p>
      <p style="font-size:14px; line-height:1.6;">
        You're not just a user — you're a founding member. As a thank-you, you'll always get early access to new features before anyone else.
      </p>
      <p style="margin:18px 0 0 0;">— The AI Advocate founder</p>
    """, preview="A personal thank-you for being a founding-100 member of AI Advocate.")
    return await _send(email, "🌟 Thank you for being one of our first 100", html)





async def send_firm_onboarding(email: str, firm_name: str, tier: str, days: int, reset_link: str, portal_url: str) -> bool:
    """Fire when the founder comps a firm via /admin/firms/comp.
    Delivers the portal URL + a one-tap 'set password' link so the firm
    can log in without having to remember whatever the founder set."""
    tier_label = (tier or "Featured").title()
    duration = "Lifetime" if days >= 365 * 25 else f"{days} days"
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">Your AI Advocate firm portal is ready 🏛</h2>
      <p>{firm_name or 'Your firm'} has been activated on the <strong>{tier_label}</strong> tier for <strong>{duration}</strong>.</p>
      <p>Inside the portal you can:</p>
      <ul style="font-size:14px; line-height:1.7; padding-left:18px; margin:8px 0 14px 0;">
        <li>Set your firm <strong>logo + brand colours</strong> (Premium/Practice)</li>
        <li>Invite fee-earner team-mates as <strong>seats</strong> (up to 5 on Practice)</li>
        <li>Reply to <strong>encrypted client case threads</strong> end-to-end</li>
        <li>Track leads from your firm directory listing</li>
      </ul>
      <p style="text-align:center; margin:26px 0;">
        <a href="{reset_link}" style="background:#f7c948; color:#1a1300; padding:14px 28px; border-radius:10px; font-weight:700; text-decoration:none; display:inline-block; font-size:15px;">Set your password & sign in →</a>
      </p>
      <p style="font-size:12.5px; color:#666; line-height:1.5;">
        This one-time link expires in 60 minutes. Once you've set a password, log in any time at
        <a href="{portal_url}" style="color:#b8860b; font-weight:600;">{portal_url.replace('https://','').replace('http://','')}</a>.
      </p>
      <p style="font-size:13px; line-height:1.6; margin-top:18px;">
        Questions or onboarding help? Reply to this email — it lands in our founder's inbox.
      </p>
      <p style="margin:18px 0 0 0;">— The AI Advocate team</p>
    """, preview=f"Your AI Advocate firm portal is ready — {tier_label} for {duration}.")
    return await _send(email, "🏛 Your AI Advocate firm portal is ready", html)

async def send_password_reset(email: str, reset_link: str) -> bool:
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">Reset your AI Advocate password</h2>
      <p>You (or someone using your email) asked to reset the password on your AI Advocate account.</p>
      <p style="margin:18px 0;">
        <a href="{reset_link}" style="background:#f7c948; color:#1a1300; padding:12px 22px; border-radius:8px; font-weight:700; text-decoration:none; display:inline-block;">Reset password</a>
      </p>
      <p style="font-size:12px; color:#666;">This link expires in 60 minutes. If you didn't request this, ignore this email — your password is unchanged.</p>
    """, preview="Reset your AI Advocate password — link expires in 60 mins.")
    return await _send(email, "Reset your AI Advocate password", html)


PLAN_LABELS = {"plus": "Plus (£19.99/month)", "pro": "Pro (£34.99/month)", "yearly": "Pro Yearly (£319.99/year)"}


async def send_subscription_thanks(email: str, full_name: str, tier: str) -> bool:
    name = _html.escape((full_name or "").strip().split(" ")[0] or "there")
    plan = PLAN_LABELS.get(tier, "your new plan")
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">Thank you, {name}</h2>
      <p>Thank you for subscribing to <strong>AI Advocate {plan}</strong>. It genuinely means a lot. Your upgrade is active now, so everything in your plan is ready to use.</p>
      <p style="text-align:center; margin:22px 0;">
        <a href="https://aiadvocate.co.uk/app" style="display:inline-block; background:#1a1300; color:#f7c948; text-decoration:none; padding:12px 28px; border-radius:8px; font-weight:700; font-size:14px;">Open AI Advocate</a>
      </p>
      <p style="background:#fff8e1; border-left:3px solid #f7c948; padding:12px 14px; border-radius:6px; font-size:14px; line-height:1.6;">
        <strong style="color:#b8860b;">Need help?</strong> If anything isn't working, you have a question about your plan or billing, or there's any way we can help, just reply to this email or write to <a href="mailto:support@aiadvocate.co.uk" style="color:#b8860b;">support@aiadvocate.co.uk</a>. A real person reads every message.
      </p>
      <p style="font-size:13px; color:#555;">Your receipt comes separately from Stripe. You can manage or cancel your subscription any time in the app under Settings.</p>
      <p style="margin:18px 0 0 0;">Samuel Malick<br>Founder, AI Advocate Ltd.</p>
    """, preview="Your upgrade is active. Here's how to reach us if you need anything.")
    return await _send(email, f"Thank you for subscribing, {name}" if name != "there" else "Thank you for subscribing", html)


async def send_subscription_update(email: str, full_name: str, headline: str, body: str) -> bool:
    """Short confirmation when the owner changes a subscriber's plan or billing."""
    name = _html.escape((full_name or "").strip().split(" ")[0] or "there")
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">{_html.escape(headline)}</h2>
      <p>Hi {name},</p>
      <p>{body}</p>
      <p style="font-size:14px; line-height:1.6;">If you have any questions, or this doesn't look right, just reply to this email or write to <a href="mailto:support@aiadvocate.co.uk" style="color:#b8860b;">support@aiadvocate.co.uk</a> and we'll sort it.</p>
      <p style="margin:18px 0 0 0;">Samuel Malick<br>Founder, AI Advocate Ltd.</p>
    """, preview=headline)
    return await _send(email, headline, html)


async def send_cancellation_email(email: str, name: str = "", account_kind: str = "user",
                                  ended_on: str = "", reason: str = "") -> bool:
    """Send a branded confirmation when a subscription / trial is cancelled or revoked.
    Reassures the customer that they can come back any time, and gives them the right
    support channel for disputes (firms@ for firms, support@ for consumers)."""
    first = (name or "").split(" ")[0] or "there"
    is_firm = account_kind == "firm"
    support = "firms@aiadvocate.co.uk" if is_firm else "support@aiadvocate.co.uk"
    label = "Founding Firm trial" if is_firm else "AI Advocate subscription"
    resubscribe_url = "https://aiadvocate.co.uk/firm-portal" if is_firm else "https://aiadvocate.co.uk"
    when = f" on {ended_on}" if ended_on else ""

    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">Your {label} has ended</h2>
      <p>Hi {first},</p>
      <p>We're writing to confirm that your <strong>{label}</strong> has been cancelled{when}. You will not be charged further.</p>
      <p>You can still log in and access:</p>
      <ul style="color:#444; font-size:14px; line-height:1.6;">
        <li>Any case files, chats, or evidence you saved while subscribed</li>
        <li>Your Lex Vault (encrypted)</li>
        <li>Free-tier features any time you log in</li>
      </ul>
      <p>If you'd like to come back, your old data is still here — just resubscribe and you pick up where you left off.</p>
      <p style="margin:24px 0;">
        <a href="{resubscribe_url}" style="background:#f7c948; color:#1a1300; padding:12px 22px; border-radius:8px; font-weight:700; text-decoration:none; display:inline-block;">Resubscribe / Log in →</a>
      </p>
      <p style="font-size:12.5px; color:#555;">Think this was a mistake, or want to dispute the cancellation? Please reach out to <a href="mailto:{support}" style="color:#b8860b;">{support}</a> within 14 days and we'll sort it.</p>
      <p style="font-size:13px; color:#666;">Thank you for being part of AI Advocate.</p>
      <p style="font-size:13px;">Samuel Malick<br/>Founder, AI Advocate Ltd.</p>
    """, preview=f"Confirming your {label} has been cancelled.", kind="firm" if is_firm else "user")
    reply_override = "firms@aiadvocate.co.uk" if is_firm else None
    return await _send(email, f"Your {label} has been cancelled", html, reply_to_override=reply_override)


async def send_complimentary_ended_email(email: str, name: str = "", ended_on: str = "") -> bool:
    """Warm notice when an admin-granted (free) Pro trial ends — no reason shown, no billing language."""
    first = _html.escape((name or "").split(" ")[0] or "there")
    when = f" on {ended_on}" if ended_on else ""
    html = _wrap(f"""
      <h2 style="margin:0 0 12px 0; color:#1a1300; font-size:22px;">Your complimentary Pro access has ended</h2>
      <p>Hi {first},</p>
      <p>Thanks for trying AI Advocate Pro. Your complimentary access ended{when}, and your account is now on the <strong>Free plan</strong>. Nothing has been charged, and nothing will be.</p>
      <p>Everything you saved is still here:</p>
      <ul style="color:#444; font-size:14px; line-height:1.6;">
        <li>Your case files, chats and evidence</li>
        <li>Your Lex Vault (encrypted)</li>
        <li>Free-plan features, any time you log in</li>
      </ul>
      <p>If Pro was helpful, you can upgrade any time and pick up exactly where you left off.</p>
      <p style="margin:24px 0;">
        <a href="https://aiadvocate.co.uk/app" style="background:#f7c948; color:#1a1300; padding:12px 22px; border-radius:8px; font-weight:700; text-decoration:none; display:inline-block;">View plans →</a>
      </p>
      <p style="font-size:13px; color:#555;">Questions? Just reply or email <a href="mailto:support@aiadvocate.co.uk" style="color:#b8860b;">support@aiadvocate.co.uk</a>.</p>
      <p style="font-size:13px;">Samuel Malick<br/>Founder, AI Advocate Ltd.</p>
    """, preview="Your account is now on the Free plan. Everything you saved is still here.")
    return await _send(email, "Your complimentary Pro access has ended", html)


async def send_email(to: str, subject: str, body_html: str, attachments: Optional[list] = None, kind: str = "user") -> bool:
    """Generic email helper used by ad-hoc flows (gifts, firm agreements, etc.).
    Wraps the body_html in the standard AI Advocate template + supports attachments.

    kind: "user" (default)  → consumer footer + reply-to support@
          "firm"            → firm-facing footer + reply-to firms@aiadvocate.co.uk
    """
    html = _wrap(body_html, preview=subject[:80], kind=kind)
    reply_override = "firms@aiadvocate.co.uk" if kind == "firm" else None
    return await _send(to, subject, html, attachments=attachments, reply_to_override=reply_override)
