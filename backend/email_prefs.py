"""Marketing email consent, suppression and one-click unsubscribe (UK/EU GDPR + PECR).

Only marketing is governed here; account, security, billing and user-requested reminders are never gated.
"""
import csv
import hashlib
import io
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from pydantic import BaseModel, EmailStr

CATEGORIES = ["newsletters", "offers", "announcements", "tips"]
CONSENT_WORDING = ("Yes, send me occasional AI Advocate emails about news, offers, new features and legal tips. "
                   "I can unsubscribe at any time.")
CONSENT_VERSION = "2026-11-v1"
SOURCES = {"email": "signup_email", "google": "signup_google", "apple": "signup_apple"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def email_hash(email: str) -> str:
    return hashlib.sha256((email or "").strip().lower().encode()).hexdigest()


def _origin() -> str:
    return (os.environ.get("FRONTEND_URL") or "https://aiadvocate.co.uk").rstrip("/")


def _default_prefs() -> dict:
    return {"marketing": False, **{c: False for c in CATEGORIES}}


def _shape(doc: Optional[dict], suppressed: bool) -> dict:
    p = _default_prefs()
    for k in p:
        if doc and isinstance(doc.get(k), bool):
            p[k] = doc[k]
    if suppressed:
        p = _default_prefs()
    return {**p, "consented_at": (doc or {}).get("consented_at"), "unsubscribed_at": (doc or {}).get("unsubscribed_at"),
            "suppressed": suppressed}


async def _log(db, action: str, ehash: str, source: str, user_id: Optional[str] = None,
               prefs: Optional[dict] = None, actor: Optional[str] = None):
    await db.email_consent_log.insert_one({
        "id": str(uuid.uuid4()), "user_id": user_id, "email_hash": ehash, "action": action, "source": source,
        "prefs": prefs, "wording": CONSENT_WORDING if action == "consent" else None,
        "wording_version": CONSENT_VERSION if action == "consent" else None, "actor": actor, "at": _now(),
    })


async def is_suppressed(db, email: str) -> bool:
    return bool(await db.email_suppression.find_one({"_id": email_hash(email)}, {"_id": 1}))


async def suppress(db, email: str, source: str, user_id: Optional[str] = None, actor: Optional[str] = None) -> bool:
    """Withdraw all marketing consent. Idempotent; returns True if newly suppressed."""
    h, now = email_hash(email), _now()
    res = await db.email_suppression.update_one({"_id": h}, {"$setOnInsert": {"at": now, "source": source}}, upsert=True)
    q = {"user_id": user_id} if user_id else {"email_hash": h}
    if res.upserted_id is not None:
        await db.email_prefs.update_many(q, {"$set": {**_default_prefs(), "unsubscribed_at": now, "updated_at": now}})
        await _log(db, "withdraw", h, source, user_id, _default_prefs(), actor)
    return res.upserted_id is not None


async def record_signup_consent(db, user: dict, provider: str):
    """Fresh, explicit opt-in from the unticked registration checkbox."""
    h, now = email_hash(user["email"]), _now()
    prefs = {"marketing": True, **{c: True for c in CATEGORIES}}
    await db.email_suppression.delete_one({"_id": h})
    await db.email_prefs.update_one({"user_id": user["id"]}, {"$set": {
        **prefs, "user_id": user["id"], "email_hash": h, "consented_at": now, "unsubscribed_at": None,
        "consent_source": SOURCES.get(provider, provider), "updated_at": now}}, upsert=True)
    await _log(db, "consent", h, SOURCES.get(provider, provider), user["id"], prefs)


async def token_for(db, email: str) -> str:
    h = email_hash(email)
    row = await db.unsubscribe_tokens.find_one({"email_hash": h}, {"_id": 1})
    if row:
        return row["_id"]
    tok = secrets.token_urlsafe(32)
    await db.unsubscribe_tokens.update_one({"email_hash": h}, {"$setOnInsert": {"_id": tok, "created_at": _now()}}, upsert=True)
    return (await db.unsubscribe_tokens.find_one({"email_hash": h}, {"_id": 1}))["_id"]


def make_gate(db):
    """Returns gate(email, category) -> unsubscribe links dict when marketing may be sent, else None."""
    async def gate(email: str, category: Optional[str]):
        if await is_suppressed(db, email):
            return None
        user = await db.users.find_one({"email": email, "deleted": {"$ne": True}}, {"_id": 0, "id": 1, "account_class": 1}) or \
            await db.users.find_one({"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}, "deleted": {"$ne": True}},
                                    {"_id": 0, "id": 1, "account_class": 1})
        if not user or user.get("account_class") != "customer":  # test, internal and unverified accounts never get marketing
            return None
        doc = await db.email_prefs.find_one({"user_id": user["id"]}, {"_id": 0})
        if not doc or not doc.get("marketing") or (category and not doc.get(category)):
            return None
        tok = await token_for(db, email)
        return {"page": f"{_origin()}/unsubscribe?t={tok}", "one_click": f"{_origin()}/api/email/one-click?t={tok}"}
    return gate


class PrefsIn(BaseModel):
    marketing: bool
    newsletters: bool = False
    offers: bool = False
    announcements: bool = False
    tips: bool = False


class TokenIn(BaseModel):
    token: str


class AdminUnsub(BaseModel):
    email: EmailStr


def build_router(db, get_user, require_admin) -> APIRouter:
    r = APIRouter()

    async def _token_hash(tok: str) -> str:
        row = await db.unsubscribe_tokens.find_one({"_id": (tok or "")[:100]}, {"email_hash": 1}) if tok else None
        if not row:
            raise HTTPException(404, "This unsubscribe link is not valid.")
        return row["email_hash"]

    async def _unsub_by_hash(h: str, source: str):
        now = _now()
        res = await db.email_suppression.update_one({"_id": h}, {"$setOnInsert": {"at": now, "source": source}}, upsert=True)
        if res.upserted_id is not None:
            await db.email_prefs.update_many({"email_hash": h}, {"$set": {**_default_prefs(), "unsubscribed_at": now, "updated_at": now}})
            row = await db.email_prefs.find_one({"email_hash": h}, {"user_id": 1})
            await _log(db, "withdraw", h, source, (row or {}).get("user_id"), _default_prefs())

    @r.get("/email/unsubscribe/status")
    async def unsub_status(t: str):
        h = await _token_hash(t)
        return {"valid": True, "unsubscribed": bool(await db.email_suppression.find_one({"_id": h}, {"_id": 1}))}

    @r.post("/email/unsubscribe")
    async def unsub_confirm(data: TokenIn):
        await _unsub_by_hash(await _token_hash(data.token), "unsubscribe_link")
        return {"ok": True, "unsubscribed": True}

    @r.get("/email/one-click")
    async def one_click_get(t: str = ""):
        # Link scanners prefetch GET: never unsubscribe here, send people to the confirmation page.
        return RedirectResponse(f"{_origin()}/unsubscribe?t={t[:100]}", status_code=303)

    @r.post("/email/one-click")
    async def one_click_post(request: Request, t: str = ""):
        body = (await request.body()).decode(errors="ignore")
        if "List-Unsubscribe=One-Click" not in body:
            raise HTTPException(400, "One-click unsubscribe requires List-Unsubscribe=One-Click.")
        await _unsub_by_hash(await _token_hash(t), "one_click_header")
        return {"ok": True}

    @r.get("/me/email-preferences")
    async def my_prefs(user: dict = Depends(get_user)):
        doc = await db.email_prefs.find_one({"user_id": user["id"]}, {"_id": 0})
        return {**_shape(doc, await is_suppressed(db, user["email"])), "categories": CATEGORIES,
                "consent_wording": CONSENT_WORDING}

    @r.put("/me/email-preferences")
    async def set_prefs(data: PrefsIn, user: dict = Depends(get_user)):
        h, now = email_hash(user["email"]), _now()
        prefs = data.model_dump()
        if not prefs["marketing"]:
            prefs = _default_prefs()
        before = await db.email_prefs.find_one({"user_id": user["id"]}, {"_id": 0}) or {}
        was_on = bool(before.get("marketing")) and not await is_suppressed(db, user["email"])
        upd = {**prefs, "user_id": user["id"], "email_hash": h, "updated_at": now}
        if prefs["marketing"] and not was_on:
            await db.email_suppression.delete_one({"_id": h})  # explicit opt-in by the signed-in owner
            upd.update(consented_at=now, unsubscribed_at=None, consent_source="account_settings")
            await db.email_prefs.update_one({"user_id": user["id"]}, {"$set": upd}, upsert=True)
            await _log(db, "consent", h, "account_settings", user["id"], prefs)
        elif not prefs["marketing"]:
            await db.email_prefs.update_one({"user_id": user["id"]}, {"$set": upd}, upsert=True)
            await suppress(db, user["email"], "account_settings", user["id"])
        else:
            await db.email_prefs.update_one({"user_id": user["id"]}, {"$set": upd}, upsert=True)
            await _log(db, "update", h, "account_settings", user["id"], prefs)
        return await my_prefs(user)

    async def _rows(all_classes: bool = False):
        f = {"deleted": {"$ne": True}} if all_classes else {"deleted": {"$ne": True}, "account_class": "customer"}
        users = await db.users.find(f, {"_id": 0, "id": 1, "email": 1, "full_name": 1, "account_class": 1}).to_list(20000)
        prefs = {p["user_id"]: p async for p in db.email_prefs.find({}, {"_id": 0})}
        supp = {s["_id"]: s async for s in db.email_suppression.find({})}
        out = []
        for u in users:
            s = supp.get(email_hash(u.get("email", "")))
            shaped = _shape(prefs.get(u["id"]), bool(s))
            out.append({"user_id": u["id"], "email": u.get("email"), "name": u.get("full_name") or "",
                        "account_class": u.get("account_class") or "unverified",
                        **shaped, "unsubscribed_at": (s or {}).get("at") or shaped["unsubscribed_at"],
                        "unsubscribe_source": (s or {}).get("source")})
        return out

    @r.get("/admin/email-preferences")
    async def admin_list(q: str = "", _: dict = Depends(require_admin)):
        rows = await _rows()
        found = await _rows(all_classes=True) if q.strip() else rows  # support lookups reach every account
        since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        stats = {
            "accounts": len(rows), "subscribed": sum(1 for x in rows if x["marketing"]),
            "unsubscribed_accounts": sum(1 for x in rows if x["suppressed"]),
            "suppression_list": await db.email_suppression.count_documents({}),
            "no_consent": sum(1 for x in rows if not x["marketing"] and not x["suppressed"]),
            "by_category": {c: sum(1 for x in rows if x[c]) for c in CATEGORIES},
            "consents_30d": await db.email_consent_log.count_documents({"action": "consent", "at": {"$gte": since}, "user_id": {"$in": [x["user_id"] for x in rows]}}),
            "unsubscribes_30d": await db.email_consent_log.count_documents({"action": "withdraw", "at": {"$gte": since}, "user_id": {"$in": [x["user_id"] for x in rows]}}),
        }
        ql = q.strip().lower()
        items = [x for x in found if not ql or ql in (x["email"] or "").lower() or ql in x["name"].lower()]
        items.sort(key=lambda x: (x["unsubscribed_at"] or x["consented_at"] or ""), reverse=True)
        return {"stats": stats, "items": items[:200], "total": len(items)}

    @r.post("/admin/email-preferences/unsubscribe")
    async def admin_unsub(data: AdminUnsub, admin: dict = Depends(require_admin)):
        u = await db.users.find_one({"email": data.email, "deleted": {"$ne": True}}, {"_id": 0, "id": 1})
        if not u:
            u = await db.users.find_one({"email": {"$regex": f"^{re.escape(data.email)}$", "$options": "i"}}, {"_id": 0, "id": 1})
        new = await suppress(db, data.email, "admin_request", (u or {}).get("id"), actor=admin.get("email"))
        return {"ok": True, "already": not new, "has_account": bool(u)}

    @r.get("/admin/email-preferences.csv")
    async def admin_csv(_: dict = Depends(require_admin)):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["email", "marketing", *CATEGORIES, "consented_at", "unsubscribed_at", "unsubscribe_source"])
        for x in await _rows():
            w.writerow([x["email"], x["marketing"], *[x[c] for c in CATEGORIES], x["consented_at"] or "",
                        x["unsubscribed_at"] or "", x["unsubscribe_source"] or ""])
        return Response(content=buf.getvalue(), media_type="text/csv",
                        headers={"Content-Disposition": 'attachment; filename="aiadvocate-email-preferences.csv"'})

    return r
