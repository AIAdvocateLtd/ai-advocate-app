"""Marketing consent, unsubscribe and suppression — against a throwaway Mongo DB."""
import asyncio
import os
import sys

import pytest
from dotenv import load_dotenv
from fastapi import FastAPI
import httpx
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
import email_helper as EH  # noqa: E402
import email_prefs as EP  # noqa: E402

USER = {"id": "u-ep-1", "email": "ep.tester@example.org", "full_name": "EP Tester", "account_class": "customer"}
ADMIN = {"id": "a-1", "email": "admin@aiadvocate.co.uk"}


@pytest.fixture()
def env():
    loop = asyncio.new_event_loop()
    db = AsyncIOMotorClient(os.environ["MONGO_URL"], io_loop=loop)["test_email_prefs"]
    run = loop.run_until_complete

    async def clean():
        for c in ("users", "email_prefs", "email_suppression", "email_consent_log", "unsubscribe_tokens"):
            await db[c].delete_many({})
        await db.users.insert_one(dict(USER))
    run(clean())
    app = FastAPI()
    app.include_router(EP.build_router(db, lambda: USER, lambda: ADMIN), prefix="/api")
    gate = EP.make_gate(db)
    EH.set_marketing_gate(gate)
    ac = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")

    class C:
        def __getattr__(self, m):
            return lambda *a, follow_redirects=False, **k: run(getattr(ac, m)(*a, follow_redirects=follow_redirects, **k))
    yield db, run, C(), gate
    run(clean())
    loop.close()


def test_no_documented_consent_means_no_marketing(env):
    db, run, c, gate = env
    assert run(gate(USER["email"], None)) is None
    p = c.get("/api/me/email-preferences").json()
    assert p["marketing"] is False and not any(p[k] for k in EP.CATEGORIES)


def test_signup_consent_recorded_with_wording_and_source(env):
    db, run, c, gate = env
    run(EP.record_signup_consent(db, USER, "google"))
    log = run(db.email_consent_log.find_one({"action": "consent"}))
    assert log["source"] == "signup_google" and log["wording"] == EP.CONSENT_WORDING and log["wording_version"] and log["at"]
    links = run(gate(USER["email"], "offers"))
    assert links["page"].startswith(os.environ["FRONTEND_URL"].rstrip("/") + "/unsubscribe?t=")
    assert "/api/email/one-click?t=" in links["one_click"]


def test_link_page_get_never_unsubscribes_and_confirm_does(env):
    db, run, c, gate = env
    run(EP.record_signup_consent(db, USER, "email"))
    tok = run(EP.token_for(db, USER["email"]))
    assert len(tok) >= 40 and USER["email"] not in tok
    assert c.get(f"/api/email/unsubscribe/status?t={tok}").json() == {"valid": True, "unsubscribed": False}
    r = c.get(f"/api/email/one-click?t={tok}", follow_redirects=False)
    assert r.status_code == 303 and run(gate(USER["email"], None)) is not None  # scanner GET: no change
    assert c.post("/api/email/unsubscribe", json={"token": "nope"}).status_code == 404
    assert c.post("/api/email/unsubscribe", json={"token": tok}).json()["unsubscribed"] is True
    assert run(gate(USER["email"], None)) is None
    assert c.get(f"/api/email/unsubscribe/status?t={tok}").json()["unsubscribed"] is True
    p = c.get("/api/me/email-preferences").json()
    assert p["suppressed"] and not p["marketing"] and p["unsubscribed_at"]
    assert run(db.email_consent_log.count_documents({"action": "withdraw", "source": "unsubscribe_link"})) == 1
    assert run(db.users.find_one({"id": USER["id"]}))  # account untouched


def test_one_click_post_requires_rfc8058_body(env):
    db, run, c, gate = env
    run(EP.record_signup_consent(db, USER, "email"))
    tok = run(EP.token_for(db, USER["email"]))
    assert c.post(f"/api/email/one-click?t={tok}", content=b"").status_code == 400
    assert run(gate(USER["email"], None)) is not None
    r = c.post(f"/api/email/one-click?t={tok}", content=b"List-Unsubscribe=One-Click",
               headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert r.status_code == 200 and run(gate(USER["email"], None)) is None


def test_settings_categories_and_owner_resubscribe(env):
    db, run, c, gate = env
    p = c.put("/api/me/email-preferences", json={"marketing": True, "newsletters": True, "offers": False,
                                                 "announcements": True, "tips": False}).json()
    assert p["marketing"] and p["newsletters"] and not p["offers"]
    assert run(gate(USER["email"], "offers")) is None and run(gate(USER["email"], "newsletters"))
    p = c.put("/api/me/email-preferences", json={"marketing": False, "newsletters": True}).json()
    assert p["suppressed"] and not p["newsletters"] and run(gate(USER["email"], "newsletters")) is None
    p = c.put("/api/me/email-preferences", json={"marketing": True, "tips": True}).json()
    assert not p["suppressed"] and p["tips"] and run(gate(USER["email"], "tips"))
    actions = [x["action"] for x in run(db.email_consent_log.find({}).sort("at", 1).to_list(10))]
    assert actions == ["consent", "withdraw", "consent"]


def test_admin_unsubscribe_stats_export(env):
    db, run, c, gate = env
    run(EP.record_signup_consent(db, USER, "email"))
    d = c.get("/api/admin/email-preferences").json()
    assert d["stats"]["subscribed"] == 1 and d["items"][0]["email"] == USER["email"]
    assert c.post("/api/admin/email-preferences/unsubscribe", json={"email": "EP.Tester@example.org"}).json()["already"] is False
    assert c.post("/api/admin/email-preferences/unsubscribe", json={"email": USER["email"]}).json()["already"] is True
    assert run(gate(USER["email"], None)) is None
    d = c.get("/api/admin/email-preferences").json()
    assert d["stats"]["unsubscribed_accounts"] == 1 and d["items"][0]["unsubscribe_source"] == "admin_request"
    log = run(db.email_consent_log.find_one({"action": "withdraw"}))
    assert log["actor"] == ADMIN["email"]
    csv = c.get("/api/admin/email-preferences.csv").text
    assert csv.splitlines()[0].startswith("email,marketing") and USER["email"] in csv
    # suppression keeps only a hash — no plain email
    s = run(db.email_suppression.find_one({}))
    assert USER["email"] not in str(s) and s["_id"] == EP.email_hash(USER["email"])


def test_send_marketing_gated_and_adds_one_click_headers(env, monkeypatch):
    db, run, c, gate = env
    sent = []

    async def fake_send(to, subject, html, attachments=None, reply_to_override=None, headers=None):
        sent.append((to, html, headers))
        return True
    monkeypatch.setattr(EH, "_send", fake_send)
    assert run(EH.send_review_request(USER["email"], "EP", "https://t.example")) is None
    assert run(EH.send_marketing(USER["email"], "News", "<p>x</p>", "newsletters")) is None and not sent
    run(EP.record_signup_consent(db, USER, "email"))
    assert run(EH.send_marketing(USER["email"], "News", "<p>x</p>", "newsletters")) is True
    to, html, headers = sent[-1]
    assert headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click" and headers["List-Unsubscribe"].startswith("<http")
    assert "/unsubscribe?t=" in html and "does not affect your account or subscription" in html
    run(EP.suppress(db, USER["email"], "test"))
    assert run(EH.send_review_request(USER["email"], "EP", "https://t.example")) is None and len(sent) == 1
    # essential emails are never gated
    assert run(EH.send_password_reset(USER["email"], "https://x/reset")) is True
    assert sent[-1][2] is None


def test_repeat_unsubscribe_keeps_original_date_and_mixed_case_lookup(env):
    db, run, c, gate = env
    run(EP.record_signup_consent(db, USER, "apple"))
    assert run(gate("EP.Tester@Example.org", None)) is not None
    assert run(EP.suppress(db, USER["email"], "first", USER["id"])) is True
    first = run(db.email_prefs.find_one({"user_id": USER["id"]}))["unsubscribed_at"]
    assert run(EP.suppress(db, USER["email"], "again", USER["id"])) is False
    assert run(db.email_prefs.find_one({"user_id": USER["id"]}))["unsubscribed_at"] == first
    assert run(db.email_consent_log.count_documents({"action": "withdraw"})) == 1


def test_non_customer_accounts_never_get_marketing(env):
    db, run, c, gate = env
    run(EP.record_signup_consent(db, USER, "email"))
    assert run(gate(USER["email"], None)) is not None
    for cls in ("test", "internal", "demo", "unverified"):
        run(db.users.update_one({"id": USER["id"]}, {"$set": {"account_class": cls}}))
        assert run(gate(USER["email"], None)) is None
