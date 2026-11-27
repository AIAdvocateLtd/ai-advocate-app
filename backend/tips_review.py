"""Accuracy control for the curated daily tips (audit 26 November 2026).
Rule: a tip containing a date-sensitive figure (money, %, time period, year) is distributed ONLY if it has a current
verification record here; records expire on `recheck` and the tip is withheld automatically until re-verified.
Corrected tips replace the original text. Withheld tips are never distributed."""
import re
from datetime import date

CHECKED = "2026-11-26"
DATE_SENSITIVE = re.compile(r"£\s?\d|\d+(?:\.\d+)?\s?%|\b\d+\s*(?:-|–|to)?\s*\d*\s*(?:hours?|days?|weeks?|months?|years?)\b|"
                            r"\b(?:19|20)\d{2}\b|\b\d+[×x]\b", re.I)

# old-text prefix -> (new text, jurisdiction, official source, effective date, transitional / note, recheck by)
CORRECTED = {
    "Statutory redundancy pay: 0.5 weeks": (
        "Statutory redundancy pay (Great Britain): half a week's pay per full year of service under age 22, one week aged "
        "22-40 and one and a half weeks aged 41+, for up to 20 years. From 6 April 2026 a week's pay is capped at £751 "
        "(maximum £22,530). You need 2 years' service. Your contract may give more.", "Great Britain",
        "https://www.gov.uk/redundancy-your-rights/redundancy-pay ; https://www.legislation.gov.uk/uksi/2026/310/made",
        "2026-04-06", "Redundancies dated before 6 April 2026 use the previous £719 cap. Northern Ireland has its own "
        "limits (£783 from 6 April 2026, SR 2026/57).", "2027-04-05"),
    "You don't need 2 years' service to claim 'automatic unfair dismissal'": (
        "Some dismissals are 'automatically unfair' with no minimum service — for example for whistleblowing, pregnancy "
        "or maternity, raising genuine health and safety concerns, or asserting a statutory right such as the minimum "
        "wage. Ordinary unfair dismissal currently needs 2 years' service.", "Great Britain",
        "https://www.gov.uk/dismissal/unfair-and-constructive-dismissal ; https://www.legislation.gov.uk/ukpga/2025/36/section/25",
        "", "The Employment Rights Act 2025 cuts the ordinary qualifying period to 6 months for dismissals from 1 January "
        "2027 (government-announced date); re-check when that change is commenced.", "2026-12-31"),
    "A Section 21 'no-fault' eviction notice": (
        "In England, Section 21 'no-fault' evictions were abolished for private tenancies from 1 May 2026 (Renters' Rights "
        "Act 2025). A landlord now needs a Section 8 ground and must follow the new notice rules. Wales, Scotland and "
        "Northern Ireland have their own rules.", "England",
        "https://www.gov.uk/government/publications/renters-rights-act-2025-implementation-roadmap", "2026-05-01",
        "Section 21 notices served before 1 May 2026 had to be followed by a court claim by 31 July 2026.", "2027-05-01"),
    "Council tenants: 'Right to Buy' discounts": (
        "Council tenants in England: Right to Buy discounts were cut on 21 November 2024 to regional maximums between "
        "£16,000 (London) and £38,000 (South East). Check your area's cap and the qualifying rules on GOV.UK.", "England",
        "https://www.gov.uk/right-to-buy-buying-your-council-home/discounts", "2024-11-21",
        "Applications received before 21 November 2024 kept the old caps (£102,400 / £136,400 London).", "2027-04-01"),
    "Unfair dismissal claims must be filed": (
        "Employment Tribunal time limits: if the dismissal or act happened on or after 1 October 2026, most claims (including "
        "unfair dismissal) must be started within 6 months; before that date the old 3-months-less-one-day limit applies. "
        "You must contact Acas for Early Conciliation first.", "Great Britain",
        "https://www.legislation.gov.uk/ukpga/2025/36/section/152 ; https://www.legislation.gov.uk/uksi/2026/954",
        "2026-10-01", "Relevant date (act/omission or effective date of termination) before 1 Oct 2026 = 3 months.",
        "2027-10-01"),
    "Statutory Maternity Pay: 90% of weekly": (
        "Statutory Maternity Pay (from 5 April 2026): 90% of average weekly earnings for 6 weeks, then £194.32 a week (or 90% "
        "if lower) for 33 weeks. You need 26 weeks' service by the 15th week before the due date.", "Great Britain",
        "https://www.gov.uk/guidance/rates-and-thresholds-for-employers-2026-to-2027", "2026-04-05",
        "Rates change every April.", "2027-04-05"),
    "Zero-hours contracts can't have": (
        "Zero-hours contracts can't stop you working for other employers: exclusivity clauses are unenforceable under "
        "section 27A Employment Rights Act 1996 (added by the Small Business, Enterprise and Employment Act 2015).",
        "Great Britain", "https://www.legislation.gov.uk/ukpga/1996/18/section/27A", "2015-05-26", "", "2027-11-26"),
    "Booked a holiday and the company collapses": (
        "Holiday company collapsed? ATOL-protected flights and protected package holidays are refundable, and Section 75 "
        "covers credit card payments over £100 (up to £30,000).", "UK",
        "https://www.legislation.gov.uk/ukpga/1974/39/section/75", "", "", "2027-11-26"),
    "Debt Relief Order (DRO)": (
        "Debt Relief Order (England & Wales): for debts up to £50,000, assets up to £2,000 and spare income up to £75 a "
        "month. There is no application fee (abolished April 2024). Apply through an approved debt adviser.",
        "England & Wales", "https://www.gov.uk/options-for-paying-off-your-debts/debt-relief-orders", "2024-04-06",
        "Debt limit rose from £30,000 to £50,000 on 28 June 2024.", "2027-04-06"),
    "Council tax arrears can lead to imprisonment": (
        "In England, prison for council tax arrears is possible only for 'wilful refusal or culpable neglect' — inability to "
        "pay is a defence. In Wales imprisonment for council tax debt was abolished in 2019. Engage with the council early.",
        "England & Wales", "https://www.legislation.gov.uk/wsi/2019/154", "2019-04-01", "", "2027-11-26"),
    "Child maintenance: use the CMS calculator": (
        "Child maintenance: use the CMS calculator on GOV.UK. The basic rate is 12% of the paying parent's GROSS weekly "
        "income for 1 child, 16% for 2 and 19% for 3+, reduced for overnight stays.", "Great Britain",
        "https://www.gov.uk/calculate-child-maintenance", "", "Different rates apply above £800 or below £200 a week.",
        "2027-11-26"),
    "Revenge porn / intimate image abuse": (
        "Sharing — or threatening to share — an intimate image without consent is a criminal offence (Sexual Offences Act "
        "2003 s.66B, in force since 31 January 2024). Report to police or the Revenge Porn Helpline.", "England & Wales",
        "https://www.legislation.gov.uk/ukpga/2003/42/section/66B", "2024-01-31", "", "2027-11-26"),
    "Liquidated damages clauses": (
        "A fixed-sum damages clause is enforceable unless it is out of all proportion to the innocent party's legitimate "
        "interest in performance (Cavendish Square v Makdessi [2015] UKSC 67) — not just whether it was a 'pre-estimate'.",
        "England & Wales", "https://www.supremecourt.uk/cases/uksc-2013-0280", "2015-11-04", "", "2027-11-26"),
    "Statutory interest on debts": (
        "Business-to-business late payment: statutory interest is 8% above the Bank of England base rate, plus fixed "
        "compensation, under the Late Payment of Commercial Debts (Interest) Act 1998.", "UK",
        "https://www.gov.uk/late-commercial-payments-interest-debt-recovery", "", "", "2027-11-26"),
}

# old-text prefix -> reason (never distributed until rewritten and verified)
WITHHELD = {
    "You have the right to a written tenancy": "Inaccurate; written-statement rules changed under the Renters' Rights Act 2025.",
    "Section 21 notices need at least 2 months": "Outdated: Section 21 abolished in England 1 May 2026; Section 8 notice periods now vary by ground.",
    "Your right to repair: if the landlord": "Inaccurate description of repair remedies.",
    "Police can detain you for up to 24 hours": "'Time stops' statement inaccurate.",
    "Roadside breathalyser refusal": "Inaccurate: refusing a roadside preliminary test is not an obligatory 12-month ban.",
    "Wrongful arrest claim": "Unverified damages figures.",
    "Subscription that auto-renewed": "DMCC Act 2024 subscription regime not yet commenced.",
    "Credit file errors?": "Mis-cited statutory duty.",
    "Non-Molestation Orders are free": "Legal-aid statement unverified.",
    "Surrogacy in the UK": "Unverified expense figures.",
    "Adoption: birth parents have 6 weeks": "Inaccurate statement of consent rules.",
}
IMMIGRATION_WITHHELD = "UK immigration tips are withheld: immigration advice is regulated and these figures change often (e.g. citizenship fee now £1,709 + £130 ceremony from 8 October 2026)."

# date-sensitive tips verified as accurate in this audit: prefix -> (jurisdiction, source, recheck by)
VERIFIED = {
    "Your landlord MUST protect your deposit": ("England & Wales", "https://www.gov.uk/tenancy-deposit-protection", "2027-11-26"),
    "Your landlord must give you at least 24": ("England", "https://www.gov.uk/private-renting/your-landlords-safety-responsibilities", "2027-11-26"),
    "Service charge demands must be issued": ("England & Wales", "https://www.legislation.gov.uk/ukpga/1985/70/section/20B", "2027-11-26"),
    "Squatting in a residential property": ("England & Wales", "https://www.legislation.gov.uk/ukpga/2012/10/section/144", "2027-11-26"),
    "Your employer can ONLY deduct": ("Great Britain", "https://www.legislation.gov.uk/ukpga/1996/18/section/13", "2027-11-26"),
    "Working over 48 hours per week": ("Great Britain", "https://www.gov.uk/maximum-weekly-working-hours", "2027-11-26"),
    "Spent convictions": ("England & Wales", "https://www.gov.uk/government/publications/new-guidance-on-the-rehabilitation-of-offenders-act-1974", "2027-11-26"),
    "Faulty goods bought in the last 30 days": ("UK", "https://www.legislation.gov.uk/ukpga/2015/15/part/1/chapter/2", "2027-11-26"),
    "Section 75 of the Consumer Credit Act": ("UK", "https://www.legislation.gov.uk/ukpga/1974/39/section/75", "2027-11-26"),
    "Online purchases: 14-day cooling-off": ("UK", "https://www.legislation.gov.uk/uksi/2013/3134", "2027-11-26"),
    "Pre-paid gym memberships": ("UK", "https://www.legislation.gov.uk/uksi/2013/3134", "2027-11-26"),
    "Mis-sold financial product?": ("UK", "https://www.financial-ombudsman.org.uk/consumers/how-to-complain", "2027-11-26"),
    "Statute-barred debt": ("England & Wales", "https://www.legislation.gov.uk/ukpga/1980/58/section/5", "2027-11-26"),
    "County Court Judgments (CCJs)": ("England & Wales", "https://www.gov.uk/county-court-judgments-ccj-for-debt", "2027-11-26"),
    "An IVA (Individual Voluntary Arrangement)": ("England & Wales", "https://www.gov.uk/options-for-paying-off-your-debts/individual-voluntary-arrangements", "2027-11-26"),
    "Bankruptcy in England & Wales lasts 1 year": ("England & Wales", "https://www.gov.uk/bankruptcy", "2027-11-26"),
    "Payday lenders are capped": ("UK", "https://www.fca.org.uk/consumers/payday-loans", "2027-11-26"),
    "Divorce in England & Wales is now": ("England & Wales", "https://www.gov.uk/divorce", "2027-11-26"),
    "Pre-nuptial agreements": ("England & Wales", "https://www.supremecourt.uk/cases/uksc-2009-0031", "2027-11-26"),
    "Cohabiting couples have NO automatic": ("England & Wales", "https://www.gov.uk/living-together-marriage-civil-partnership", "2027-11-26"),
    "Children Act 1989": ("England & Wales", "https://www.legislation.gov.uk/ukpga/1989/41/section/1", "2027-11-26"),
    "Inheritance Act 1975": ("England & Wales", "https://www.legislation.gov.uk/ukpga/1975/63/section/4", "2027-11-26"),
    "Civil partnerships are open": ("England & Wales", "https://www.gov.uk/marriages-civil-partnerships", "2027-11-26"),
    "Subject Access Request (SAR)": ("UK", "https://ico.org.uk/for-the-public/getting-copies-of-your-information-subject-access-request/", "2027-11-26"),
    "Online harassment / stalking": ("England & Wales", "https://www.legislation.gov.uk/ukpga/1997/40", "2027-11-26"),
    "GDPR fines for UK organisations": ("UK", "https://ico.org.uk/about-the-ico/our-information/our-strategies-and-plans/regulatory-action-policy/", "2027-11-26"),
    "If a data breach affects you": ("UK", "https://ico.org.uk/for-organisations/report-a-breach/", "2027-11-26"),
    "Online platforms must remove illegal": ("UK", "https://www.legislation.gov.uk/ukpga/2023/50", "2027-11-26"),
    "Small claims track: claims under £10,000": ("England & Wales", "https://www.gov.uk/make-court-claim-for-money", "2027-11-26"),
    "Limitation periods: 6 years": ("England & Wales", "https://www.legislation.gov.uk/ukpga/1980/58", "2027-11-26"),
    "Pre-Action Protocol: before suing": ("England & Wales", "https://www.justice.gov.uk/courts/procedure-rules/civil/rules/pd_pre-action_conduct", "2027-11-26"),
    "Mediation before court": ("England & Wales", "https://www.gov.uk/guidance/small-claims-mediation-service", "2027-11-26"),
    "Default judgment: if the defendant": ("England & Wales", "https://www.justice.gov.uk/courts/procedure-rules/civil/rules/part12", "2027-11-26"),
}


def _match(tip: str, table: dict):
    return next((v for k, v in table.items() if tip.startswith(k)), None)


def review(tip: str, category: str, today: date = None) -> dict:
    today = today or date.today()
    if category == "immigration":
        return {"status": "withheld", "reason": IMMIGRATION_WITHHELD}
    w = _match(tip, WITHHELD)
    if w:
        return {"status": "withheld", "reason": w}
    c = _match(tip, CORRECTED)
    if c:
        live = date.fromisoformat(c[5]) > today
        return {"status": "corrected" if live else "recheck_due", "text": c[0], "jurisdiction": c[1], "source": c[2],
                "effective": c[3], "transitional": c[4], "verified": CHECKED, "recheck": c[5]}
    v = _match(tip, VERIFIED)
    if v:
        live = date.fromisoformat(v[2]) > today
        return {"status": "verified" if live else "recheck_due", "text": tip, "jurisdiction": v[0], "source": v[1],
                "verified": CHECKED, "recheck": v[2]}
    if DATE_SENSITIVE.search(tip):
        return {"status": "unverified", "reason": "Contains a date-sensitive figure without a current verification record."}
    return {"status": "general", "text": tip}


GENERAL_JURISDICTION = {"privacy": "UK", "consumer": "UK", "employment": "Great Britain"}
COVERS = {
    "england": {"England", "England & Wales", "Great Britain", "UK"},
    "wales": {"Wales", "England & Wales", "Great Britain", "UK"},
    "scotland": {"Scotland", "Great Britain", "UK"},
    "northern_ireland": {"Northern Ireland", "UK"},
}


def jurisdiction(r: dict, category: str) -> str:
    """Recorded jurisdiction; unrecorded general tips default to the law they were written for (England & Wales)."""
    return r.get("jurisdiction") or GENERAL_JURISDICTION.get(category, "England & Wales")


def distributable(text_by_cat: list, today: date = None, nation: str = "england") -> list:
    allowed = COVERS.get(nation or "england", set())
    out = []
    for cat, tip in text_by_cat:
        r = review(tip, cat, today)
        if r["status"] in ("corrected", "verified", "general") and jurisdiction(r, cat) in allowed:
            out.append(r["text"])
    return out
