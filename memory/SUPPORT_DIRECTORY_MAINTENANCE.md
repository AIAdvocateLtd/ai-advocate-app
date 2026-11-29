# Support directory — maintenance (manual, no new services)
File: `backend/support_directory.py`, the single source used by Help & Support, the Lex support cards and Emergency Rights.

**Every 3 months, and whenever a service announces a change:**
1. For each entry, open its `source` URL (an official page) and check:
   - the phone number;
   - opening hours;
   - who can use it (eligibility);
   - coverage (which nations);
   - text, chat or accessibility options;
   - that the website still works.
2. If something changed: update the entry and set `VERIFIED_ON` to the real date you checked it.
3. If it can't be confirmed, or the service has closed: set `status="unverified"`. It disappears from the app until it is confirmed again.
4. New services: add one only after checking it on an official page. Never copy from directories or AI output.
5. Run `pytest tests/test_family_support.py` and redeploy (with approval).

**Next due:** 2027-02-28.

**Not verified yet, so not shown:**
- Rape Crisis Scotland
- Women's Aid NI
- country services outside the UK, apart from the EU's 112

**Points to watch:**
- Galop's hours are reduced "temporarily".
- NSPCC's hours conflict between sources. The app shows what NSPCC's own page says.
