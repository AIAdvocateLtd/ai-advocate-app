"""Phase C1 — Business mode foundations (preview; off in production until the owner enables the business_mode flag).
Personal and business information are kept apart by a `space` field on conversations and cases:
missing/"personal" = personal, "biz:<profile_id>" = that business. Users without access keep the original behaviour."""
import re
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

FLAG = "business_mode"
PREVIEW_AUDIENCE = {"internal", "test"}  # owner choice: only internal and QA accounts while C1 is built
LEGAL_FORMS = ("sole_trader", "partnership", "ltd", "llp", "cic_charity", "other")
NATIONS = ("england", "wales", "scotland", "northern_ireland")
SIZES = ("0", "1-9", "10-49", "50-249", "250+")

_cache = {"at": 0.0, "on": False}


async def flag_on(db) -> bool:
    import time
    if time.time() - _cache["at"] > 30:
        d = await db.app_flags.find_one({"_id": FLAG}, {"_id": 0, "enabled": 1}) or {}
        _cache.update(at=time.time(), on=d.get("enabled") is True)
    return _cache["on"]


def eligible(user: dict) -> bool:
    return bool(user.get("preview_qa")) or user.get("account_class") in PREVIEW_AUDIENCE


async def available(db, user: dict) -> bool:
    return eligible(user) and await flag_on(db)


async def space_for(db, user: dict) -> Optional[str]:
    """None = business mode not available (legacy behaviour, no filtering)."""
    if not await available(db, user):
        return None
    b = user.get("business") or {}
    if b.get("mode") == "business" and b.get("profile_id"):
        if await db.business_profiles.count_documents({"id": b["profile_id"], "user_id": user["id"]}, limit=1):
            return "biz:" + b["profile_id"]
    return "personal"


def space_q(space: Optional[str]) -> dict:
    if not space:
        return {}
    return {"space": {"$in": [None, "personal"]}} if space == "personal" else {"space": space}


def space_set(space: Optional[str]) -> dict:
    return {"space": space} if space else {}


# The signed-in customer's current space for this request (set by get_user), so every tool files and lists by it.
CURRENT: ContextVar = ContextVar("aa_space", default=None)


def stamp() -> dict:
    return space_set(CURRENT.get())


def listq() -> dict:
    return space_q(CURRENT.get())


CURRENT_UID: ContextVar = ContextVar("aa_space_uid", default=None)
SCOPED = ("conversations", "cases", "reminders", "legal_files", "vault_items", "contract_analyses")


def _scope(flt):
    """Adds the current workspace to the signed-in customer's own queries (server-side isolation for every endpoint)."""
    sp, uid = CURRENT.get(), CURRENT_UID.get()
    if sp and uid and isinstance(flt, dict) and "space" not in flt and flt.get("user_id") == uid:
        return {**flt, **space_q(sp)}
    return flt


def _tag(doc):
    sp, uid = CURRENT.get(), CURRENT_UID.get()
    if sp and uid and isinstance(doc, dict) and "space" not in doc and doc.get("user_id") == uid:
        return {**doc, "space": sp}
    return doc


class Scoped:
    """Collection wrapper: reads, updates and deletes of the customer's own records stay inside the current workspace;
    new records are filed in it. `.raw` is the unscoped collection (account-wide allowances, erasure, full archive)."""

    def __init__(self, col):
        self.raw = col

    def __getattr__(self, name):
        return getattr(self.raw, name)

    def find(self, filter=None, *a, **k):
        return self.raw.find(_scope(filter or {}), *a, **k)

    def aggregate(self, pipeline, *a, **k):
        p = list(pipeline)
        if p and "$match" in p[0]:
            p[0] = {"$match": _scope(p[0]["$match"])}
        return self.raw.aggregate(p, *a, **k)

    async def distinct(self, key, filter=None, *a, **k):
        return await self.raw.distinct(key, _scope(filter or {}), *a, **k)

    async def insert_one(self, doc, *a, **k):
        d = _tag(doc)
        r = await self.raw.insert_one(d, *a, **k)
        if d is not doc and isinstance(doc, dict) and "_id" in d:
            doc["_id"] = d["_id"]
        return r

    async def insert_many(self, docs, *a, **k):
        return await self.raw.insert_many([_tag(d) for d in docs], *a, **k)


def _scoped_method(name):
    async def m(self, filter, *a, **k):
        return await getattr(self.raw, name)(_scope(filter), *a, **k)
    m.__name__ = name
    return m


for _n in ("find_one", "count_documents", "update_one", "update_many", "replace_one", "delete_one", "delete_many",
           "find_one_and_update", "find_one_and_delete", "find_one_and_replace"):
    setattr(Scoped, _n, _scoped_method(_n))


class all_spaces:
    """Account-wide work (Clear My Data, account deletion, full archive/export) sees every workspace."""

    def __enter__(self):
        self._t = CURRENT.set(None)

    def __exit__(self, *exc):
        CURRENT.reset(self._t)


_FORM_LABEL = {"sole_trader": "sole trader", "partnership": "partnership", "ltd": "private limited company",
               "llp": "limited liability partnership", "cic_charity": "community interest company or charity", "other": "other"}


def prompt_block(profile: dict) -> str:
    """Business context for Lex. No new legal content: it reuses Lex's research, verification and safeguards."""
    p = profile or {}
    facts = [f"name: {p.get('name')}", f"legal form: {_FORM_LABEL.get(p.get('legal_form'), 'not stated')}",
             f"nation: {(p.get('nation') or 'not stated').replace('_', ' ').title()}",
             f"sector: {p.get('sector') or 'not stated'}", f"employees: {p.get('employees') or 'not stated'}",
             f"VAT registered: {'yes' if p.get('vat_registered') else 'no / not stated'}"]
    if p.get("company_number"):
        facts.append(f"company number: {p['company_number']}")
    return ("\n\nBUSINESS MODE — the customer is asking for their business, not as a private individual. Business profile ("
            "customer-provided, not verified): " + "; ".join(facts) + ".\n"
            "- Treat this profile as the customer's own business acting in the course of business (do not ask whether it "
            "is a business unless the facts suggest otherwise).\n"
            "- The profile's nation is the jurisdiction unless the facts point elsewhere: say 'as your business is based in "
            "<nation>' rather than that you assumed it, and mention when the other party or the work being elsewhere could change it.\n"
            "- Answer from the business's position under the law of its nation. Say which rules differ because the customer "
            "is a business: consumer protections (e.g. Consumer Rights Act 2015) generally do not protect a business buyer; "
            "business-to-business terms are tested under the Unfair Contract Terms Act 1977 and the contract itself; late "
            "payment between businesses may carry statutory interest and compensation (Late Payment of Commercial Debts "
            "(Interest) Act 1998); an employer has duties an individual does not.\n"
            "- A sole trader or partnership is personally liable for business debts; a company or LLP is a separate legal "
            "person — say when that changes the answer, and when directors' personal duties or guarantees matter.\n"
            "- Keep every existing safeguard, source rule and limit (including immigration and regulated-advice limits). "
            "Recommend a solicitor or accountant where the value, risk or regulation calls for one.\n"
            "- Use only this business's information. Never bring in the customer's personal conversations or another "
            "business's details.")


def contract_lens() -> str:
    """C2: in Business mode the existing contract analyser reads the contract from the business's side (B2B lens)."""
    if not (CURRENT.get() or "").startswith("biz:"):
        return ""
    return ("\n\nBUSINESS CONTRACT LENS — the customer is a business reviewing this for its business. Consumer protections "
            "(Consumer Rights Act 2015) generally do not apply between businesses; assess exclusion and limitation clauses "
            "against the Unfair Contract Terms Act 1977 reasonableness test (in Scotland, the equivalent UCTA Part II rules). "
            "Specifically flag: limitation and exclusion of liability (caps, carve-outs for death/personal injury and fraud), "
            "indemnities, auto-renewal and notice windows (state the renewal or notice date if the contract gives one), "
            "termination rights on both sides, payment terms and late-payment interest (note when no rate is set, so statutory "
            "interest under the Late Payment of Commercial Debts (Interest) Act 1998 may apply), IP ownership and licences, "
            "confidentiality, data protection (UK GDPR controller/processor terms), governing law and jurisdiction, and "
            "personal guarantees by directors. Put renewal, notice and termination dates in the clauses' plain_english text.")


class Profile(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    legal_form: str = "other"
    nation: str = "england"
    sector: Optional[str] = Field(None, max_length=80)
    employees: Optional[str] = None
    vat_registered: bool = False
    company_number: Optional[str] = Field(None, max_length=12)


class LatePayReq(BaseModel):
    amount: float = Field(..., gt=0, le=100_000_000)
    due_date: str
    contract_rate: bool = False


class ModeReq(BaseModel):
    mode: str
    profile_id: Optional[str] = None


def _clean(p: Profile) -> dict:
    if p.legal_form not in LEGAL_FORMS or p.nation not in NATIONS or (p.employees and p.employees not in SIZES):
        raise HTTPException(400, "Please choose a legal form, nation and size from the list.")
    cn = (p.company_number or "").strip().upper()
    if cn and not re.fullmatch(r"(?:[A-Z]{2}\d{6}|\d{8})", cn):
        raise HTTPException(400, "A Companies House number is 8 characters, for example 01234567 or SC123456.")
    return {"name": p.name.strip(), "legal_form": p.legal_form, "nation": p.nation, "sector": (p.sector or "").strip() or None,
            "employees": p.employees, "vat_registered": p.vat_registered, "company_number": cn or None}


def build_router(db, get_user, encrypt_text, decrypt_text):
    r = APIRouter()

    async def _need(user):
        if not await available(db, user):
            raise HTTPException(404, "Business mode is not available yet.")

    def _out(d):
        d = {k: v for k, v in d.items() if k != "_id"}
        d["name"] = decrypt_text(d.get("name_enc")) or ""
        d.pop("name_enc", None)
        return d

    @r.get("/business/status")
    async def status(user: dict = Depends(get_user)):
        if not await available(db, user):
            return {"available": False}
        profiles = [_out(d) async for d in db.business_profiles.find({"user_id": user["id"]}).sort("created_at", 1)]
        space = await space_for(db, user)
        return {"available": True, "mode": "business" if space and space.startswith("biz:") else "personal",
                "profile_id": space[4:] if space and space.startswith("biz:") else None, "profiles": profiles,
                "options": {"legal_forms": LEGAL_FORMS, "nations": NATIONS, "employees": SIZES}}

    @r.post("/business/profiles")
    async def create(data: Profile, user: dict = Depends(get_user)):
        await _need(user)
        if await db.business_profiles.count_documents({"user_id": user["id"]}) >= 5:
            raise HTTPException(400, "You can add up to 5 businesses.")
        c = _clean(data)
        now = datetime.now(timezone.utc).isoformat()
        doc = {"id": str(uuid.uuid4()), "user_id": user["id"], **c, "name_enc": encrypt_text(c.pop("name")),
               "created_at": now, "updated_at": now}
        doc.pop("name", None)
        await db.business_profiles.insert_one(dict(doc))
        return _out(doc)

    @r.put("/business/profiles/{pid}")
    async def update(pid: str, data: Profile, user: dict = Depends(get_user)):
        await _need(user)
        c = _clean(data)
        c["name_enc"] = encrypt_text(c.pop("name"))
        res = await db.business_profiles.update_one({"id": pid, "user_id": user["id"]},
                                                    {"$set": {**c, "updated_at": datetime.now(timezone.utc).isoformat()}})
        if not res.matched_count:
            raise HTTPException(404, "Business not found")
        return _out(await db.business_profiles.find_one({"id": pid}))

    @r.delete("/business/profiles/{pid}")
    async def remove(pid: str, user: dict = Depends(get_user)):
        """Removes the profile only if nothing is filed under it, so business records are never orphaned silently."""
        await _need(user)
        sp = "biz:" + pid
        if await db.conversations.count_documents({"user_id": user["id"], "space": sp}, limit=1) or \
                await db.cases.count_documents({"user_id": user["id"], "space": sp, "deleted_at": {"$in": [None, "", False]}}, limit=1):
            raise HTTPException(409, "This business still has conversations or cases. Delete those first.")
        res = await db.business_profiles.delete_one({"id": pid, "user_id": user["id"]})
        if (user.get("business") or {}).get("profile_id") == pid:
            await db.users.update_one({"id": user["id"]}, {"$set": {"business": {"mode": "personal"}}})
        return {"deleted": bool(res.deleted_count)}

    @r.post("/business/late-payment")
    async def late_payment_calc(data: LatePayReq, user: dict = Depends(get_user)):
        """C2: statutory interest + fixed compensation for an unpaid business invoice (deterministic, no AI)."""
        import late_payment
        await _need(user)
        if not (CURRENT.get() or "").startswith("biz:"):
            raise HTTPException(400, "Switch to one of your businesses to use this calculator.")
        try:
            due = datetime.fromisoformat(data.due_date).date()
            return late_payment.calculate(data.amount, due, datetime.now(timezone.utc).date(), data.contract_rate)
        except ValueError as e:
            raise HTTPException(400, str(e) if "Invalid isoformat" not in str(e) else "Enter the payment due date.")

    @r.post("/business/mode")
    async def set_mode(data: ModeReq, user: dict = Depends(get_user)):
        await _need(user)
        if data.mode == "business":
            if not data.profile_id or not await db.business_profiles.count_documents({"id": data.profile_id, "user_id": user["id"]}, limit=1):
                raise HTTPException(400, "Choose one of your businesses first.")
            val = {"mode": "business", "profile_id": data.profile_id}
        elif data.mode == "personal":
            val = {"mode": "personal"}
        else:
            raise HTTPException(400, "Mode must be personal or business.")
        await db.users.update_one({"id": user["id"]}, {"$set": {"business": val}})
        return val

    return r
