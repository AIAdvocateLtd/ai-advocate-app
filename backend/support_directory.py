"""Central verified support-service directory (one source for Help & Support, Emergency Rights and Lex support cards).
Only entries with status "verified" are ever shown. Numbers and hours were checked against the official source URLs
on VERIFIED_ON. Re-check every 3 months (see /app/memory/SUPPORT_DIRECTORY_MAINTENANCE.md)."""

VERIFIED_ON = "2026-11-29"
NEXT_REVIEW_DUE = "2027-02-28"  # every 3 months: memory/SUPPORT_DIRECTORY_MAINTENANCE.md
UK = ["england", "wales", "scotland", "northern_ireland"]

_E = [
    dict(id="uk_999", name="Emergency services (police, ambulance, fire)", kind="emergency", phone="999",
         website="https://www.police.uk/pu/contact-us/", source="https://www.police.uk/contact/how-to-make-a-silent-999-call/",
         countries=["GB"], nations=UK, topics=["emergency", "abuse", "child", "self_harm", "sexual", "stalking", "forced_marriage"],
         hours="24 hours", free=True, eligibility="Anyone in immediate danger or needing urgent help.",
         extra="Can't speak? On a mobile, call 999, listen to the operator and press 55 when prompted. Pressing 55 does not track your location. From a landline, stay on the line."),
    dict(id="uk_101", name="Police non-emergency", kind="police", phone="101", website="https://www.police.uk/pu/contact-us/",
         source="https://www.police.uk/pu/contact-us/", countries=["GB"], nations=UK,
         topics=["abuse", "stalking", "forced_marriage"], hours="24 hours", free=None,
         eligibility="Reporting crimes that are not an emergency."),
    dict(id="eu_112", name="European emergency number", kind="emergency", phone="112",
         website="https://digital-strategy.ec.europa.eu/en/policies/112", source="https://digital-strategy.ec.europa.eu/en/policies/112",
         countries=["ES", "FR", "DE", "IT", "PT", "PL", "IE", "NL", "BE", "AT"], nations=[], topics=["emergency"],
         hours="24 hours", free=True, eligibility="Anyone in the EU needing emergency help."),
    dict(id="refuge_ndah", name="National Domestic Abuse Helpline (run by Refuge)", kind="charity", phone="0808 2000 247",
         website="https://www.nationaldahelpline.org.uk/", source="https://www.gov.uk/guidance/domestic-abuse-how-to-get-help",
         countries=["GB"], nations=["england"], topics=["abuse"], hours="24 hours", free=True,
         eligibility="Anyone in England experiencing domestic abuse, or worried about someone.", chat="Live chat on the website"),
    dict(id="live_fear_free", name="Live Fear Free helpline (Welsh Government)", kind="government", phone="0808 80 10 800",
         website="https://www.gov.wales/live-fear-free", source="https://www.gov.uk/guidance/domestic-abuse-how-to-get-help",
         countries=["GB"], nations=["wales"], topics=["abuse", "sexual", "forced_marriage"], hours="24 hours", free=True,
         eligibility="Anyone in Wales affected by domestic abuse, sexual violence or violence against women."),
    dict(id="sdafmh", name="Scotland's Domestic Abuse and Forced Marriage Helpline", kind="charity", phone="0800 027 1234",
         website="https://www.sdafmh.org.uk/en/", source="https://www.sdafmh.org.uk/en/contact-us/",
         countries=["GB"], nations=["scotland"], topics=["abuse", "forced_marriage"], hours="24 hours", free=True,
         eligibility="Anyone in Scotland affected by domestic abuse or forced marriage, and people supporting them.",
         text="Text or WhatsApp 07401 288 595", chat="Webchat on the website"),
    dict(id="ni_dsah", name="Domestic and Sexual Abuse Helpline (Northern Ireland)", kind="charity", phone="0808 802 1414",
         website="https://www.nidirect.gov.uk/articles/domestic-and-sexual-abuse-helpline", source="https://www.nidirect.gov.uk/articles/domestic-and-sexual-abuse-helpline",
         countries=["GB"], nations=["northern_ireland"], topics=["abuse", "sexual"], hours="24 hours", free=True,
         eligibility="Anyone in Northern Ireland affected by domestic or sexual abuse."),
    dict(id="mens_advice_line", name="Men's Advice Line (Respect)", kind="charity", phone="0808 801 0327",
         website="https://mensadviceline.org.uk/", source="https://mensadviceline.org.uk/contact-us/",
         countries=["GB"], nations=UK, topics=["abuse"], hours="Monday to Friday, 10am to 5pm", free=True,
         eligibility="Men experiencing domestic abuse, and people supporting them.", chat="Webchat (see website for times)"),
    dict(id="galop", name="National LGBT+ Domestic Abuse Helpline (Galop)", kind="charity", phone="0800 999 5428",
         website="https://www.galop.org.uk/domestic-abuse", source="https://www.galop.org.uk/domestic-abuse",
         countries=["GB"], nations=UK, topics=["abuse", "sexual"],
         hours="Monday to Friday, 9:15am to 4:30pm (temporarily reduced hours, per Galop)", free=True,
         eligibility="LGBT+ people experiencing domestic abuse."),
    dict(id="samaritans", name="Samaritans", kind="charity", phone="116 123", website="https://www.samaritans.org/",
         source="https://www.samaritans.org/how-we-can-help/contact-samaritan/", countries=["GB"], nations=UK,
         topics=["distress", "self_harm"], hours="24 hours, every day", free=True,
         eligibility="Anyone who needs to talk, whatever you're going through."),
    dict(id="childline", name="Childline", kind="charity", phone="0800 1111", website="https://www.childline.org.uk/",
         source="https://www.childline.org.uk/get-support/contacting-childline/update-from-childline/",
         countries=["GB"], nations=UK, topics=["child"], hours="24 hours", free=True,
         eligibility="Children and young people under 19.", chat="1-2-1 chat on the website"),
    dict(id="nspcc", name="NSPCC Helpline", kind="charity", phone="0808 800 5000",
         website="https://www.nspcc.org.uk/keeping-children-safe/reporting-abuse/nspcc-helpline/",
         source="https://www.nspcc.org.uk/about-us/our-services/nspcc-helpline/", countries=["GB"], nations=UK,
         topics=["child"], hours="Monday to Friday, 10am to 4pm (email 11am to 4pm, every day)", free=True,
         eligibility="Adults worried about a child."),
    dict(id="frg", name="Family Rights Group advice line", kind="charity", phone="0808 801 0366",
         website="https://frg.org.uk/get-help-and-advice/", source="https://frg.org.uk/about-us/contact-us/",
         countries=["GB"], nations=["england", "wales"], topics=["child", "family"],
         hours="Monday to Friday, 9:30am to 3pm (not bank holidays)", free=True,
         eligibility="Parents and family members involved with children's services."),
    dict(id="rape_crisis_ew", name="Rape Crisis 24/7 Support Line", kind="charity", phone="0808 500 2222",
         website="https://rapecrisis.org.uk/", source="https://www.nidirect.gov.uk/articles/getting-help-after-sexual-violence",
         countries=["GB"], nations=["england", "wales"], topics=["sexual"], hours="24 hours", free=True,
         eligibility="Anyone aged 16 or over in England and Wales affected by sexual violence."),
    dict(id="stalking_helpline", name="National Stalking Helpline (Suzy Lamplugh Trust)", kind="charity", phone="0808 802 0300",
         website="https://www.suzylamplugh.org/get-help-lsss", source="https://www.suzylamplugh.org/get-help-lsss",
         countries=["GB"], nations=UK, topics=["stalking"],
         hours="Mon and Wed 9:30am to 8pm; Tue, Thu and Fri 9:30am to 4pm; closed weekends and bank holidays", free=True,
         eligibility="Anyone affected by stalking. Check the website for coverage."),
    dict(id="fmu", name="Forced Marriage Unit (UK Government)", kind="government", phone="020 7008 0151",
         website="https://www.gov.uk/stop-forced-marriage", source="https://www.gov.uk/stop-forced-marriage",
         countries=["GB"], nations=UK, topics=["forced_marriage"], hours="Monday to Friday, 9am to 5pm", free=False,
         eligibility="Anyone worried about forced marriage, including British nationals abroad.",
         extra="Out of hours: 020 7008 5000 (GOV.UK)."),
]
for e in _E:
    e.setdefault("status", "verified")
    e["verified_on"] = VERIFIED_ON

TOPICS = ["emergency", "abuse", "distress", "self_harm", "child", "family", "sexual", "stalking", "forced_marriage"]


def entries(country: str = "", nation: str = "", topics=None) -> list:
    """Verified entries for the place the person is now (country) and optional nation/topic filters."""
    out = []
    for e in _E:
        if e["status"] != "verified":
            continue
        if country and country.upper() not in e["countries"]:
            continue
        if nation and e["nations"] and nation not in e["nations"]:
            continue
        if topics and not set(topics) & set(e["topics"]):
            continue
        out.append({k: v for k, v in e.items()})
    return out


def public_view(country: str = "", nation: str = "", topic: str = "") -> dict:
    return {"verified_on": VERIFIED_ON, "country": (country or "").upper() or None,
            "entries": entries(country, nation, [topic] if topic else None), "topics": TOPICS,
            "local_note": None if (country or "").upper() in ("GB", "") or entries(country) else
            "We don't yet have verified specialist services for this country. In an emergency, contact your local emergency services."}
