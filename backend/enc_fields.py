"""Transparent at-rest encryption of chosen text fields on one Mongo collection.

Writes (insert, $set/$setOnInsert) encrypt the fields; reads (find, find_one) decrypt them. Legacy plaintext still
reads correctly, and migrate() encrypts it in place, verifying each value round-trips before it is written."""
import logging

from app_crypto import PREFIX, decrypt_text, encrypt_text

logger = logging.getLogger(__name__)


class _Cursor:
    def __init__(self, cur, dec):
        self._cur, self._dec, self._it = cur, dec, None

    def __getattr__(self, name):
        attr = getattr(self._cur, name)
        if not callable(attr):
            return attr

        def call(*a, **k):
            r = attr(*a, **k)
            return self if r is self._cur else r  # sort/limit/skip chain
        return call

    def __aiter__(self):
        self._it = self._cur.__aiter__()
        return self

    async def __anext__(self):
        return self._dec(await self._it.__anext__())

    async def to_list(self, *a, **k):
        return [self._dec(d) for d in await self._cur.to_list(*a, **k)]


class EncryptedFields:
    def __init__(self, col, fields):
        self._col, self._fields = col, frozenset(fields)

    def __getattr__(self, name):
        return getattr(self._col, name)

    def _enc(self, doc: dict) -> dict:
        return {k: (encrypt_text(v) if k in self._fields and isinstance(v, str) else v) for k, v in doc.items()}

    def _dec(self, doc):
        if isinstance(doc, dict):
            for k in self._fields & doc.keys():
                if isinstance(doc[k], str):
                    doc[k] = decrypt_text(doc[k])
        return doc

    def _enc_update(self, update):
        if not isinstance(update, dict):
            return update
        return {op: (self._enc(v) if op in ("$set", "$setOnInsert") and isinstance(v, dict) else v) for op, v in update.items()}

    async def insert_one(self, doc, *a, **k):
        return await self._col.insert_one(self._enc(doc), *a, **k)

    async def insert_many(self, docs, *a, **k):
        return await self._col.insert_many([self._enc(d) for d in docs], *a, **k)

    async def update_one(self, flt, update, *a, **k):
        return await self._col.update_one(flt, self._enc_update(update), *a, **k)

    async def update_many(self, flt, update, *a, **k):
        return await self._col.update_many(flt, self._enc_update(update), *a, **k)

    async def find_one_and_update(self, flt, update, *a, **k):
        return self._dec(await self._col.find_one_and_update(flt, self._enc_update(update), *a, **k))

    async def find_one(self, *a, **k):
        return self._dec(await self._col.find_one(*a, **k))

    def find(self, *a, **k):
        return _Cursor(self._col.find(*a, **k), self._dec)

    async def migrate(self) -> dict:
        """Encrypt legacy plaintext in place. Idempotent; a value is replaced only if it decrypts back exactly."""
        done = skipped = 0
        q = {"$or": [{f: {"$type": "string", "$ne": "", "$not": {"$regex": f"^{PREFIX}"}}} for f in self._fields]}
        async for doc in self._col.find(q, {f: 1 for f in self._fields}):
            sets, guard = {}, {"_id": doc["_id"]}
            for f in self._fields:
                v = doc.get(f)
                if isinstance(v, str) and v and not v.startswith(PREFIX):
                    e = encrypt_text(v)
                    if e.startswith(PREFIX) and decrypt_text(e) == v:
                        sets[f], guard[f] = e, v  # guard: only if unchanged since it was read
            if not sets:
                skipped += 1
                continue
            r = await self._col.update_one(guard, {"$set": sets})
            done += r.modified_count
        logger.info("at-rest encryption migration %s: %d encrypted, %d skipped", self._col.name, done, skipped)
        return {"encrypted": done, "skipped": skipped}
