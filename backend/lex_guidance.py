"""Official-source rules for weaknesses found in the Lex 2.0 Phase 2E evaluation (checked 18 Nov 2026 against the linked
GOV.UK / gov.wales / Acas / LRA / legislation.gov.uk pages). NOT reviewed by a qualified lawyer — Lex is told so."""
import re
from typing import List, Optional

CHECKED = "18 November 2026"
LEG = "https://www.legislation.gov.uk"
_GB = {"england", "wales", "scotland", None}

# (id, topic regex, nations it applies to (None = nation unknown), text, sources)
RULES = [
    ("et_time_limits", r"employ|dismiss|sacked|fired|redundan|employment tribunal|acas|wages?|discriminat|holiday pay", _GB,
     "Employment tribunal time limits (England, Wales, Scotland) depend on the DATE OF THE ACT (for unfair dismissal, the "
     "effective date of termination), not today's date: on or after 1 October 2026 most claims have 6 months less one day; "
     "before 1 October 2026, 3 months less one day (statutory redundancy pay and equal pay already had 6 months). The change "
     "(Employment Rights Act 2025 s.152 and Sch.12) was commenced on 1 October 2026 by SI 2026/954 reg.3. TRANSITIONAL RULE "
     "(SI 2026/954 reg.4, in force and confirmed — checked on legislation.gov.uk 22 December 2026): the new limits do not apply "
     "where the 'relevant date' is before 1 October 2026. The relevant date is the claim-specific date in the Schedule to SI "
     "2026/954 — e.g. unfair dismissal: the effective date of termination; unauthorised deductions: the date of the deduction "
     "or the last in a series; Equality Act 2010 Part 5: the date of the act, the end of conduct extending over a period, or "
     "when a failure was decided on; working time / holiday pay: the date the right should have been allowed or the payment "
     "made; flexible working: the s.80H(6) date; protective award: the last day of unpaid remuneration — otherwise the date "
     "of the act or failure, or the last act in a series of similar acts (reg.4(2)(c)); for a s.11 particulars/payslip "
     "reference after employment ended, the date employment ended. SI 2026/1293 reg.5 (made 8 December 2026) only corrects "
     "the Schedule entry for the Cross-border Railway Services (Working Time) Regulations 2008 (removing 'or that the payment "
     "should have been made'); it changes nothing else. If the customer gave the dismissal or act date earlier in the "
     "conversation, apply this rule to that date in follow-up answers — never say the transitional rules cannot be "
     "confirmed. Exception: breach of contract claims in Scotland — 6 months only for a "
     "breach on or after 9 November 2026 (Acas). Conduct extending over a period runs from the end of the period (Equality Act "
     "2010 s.123(3)); a series of deductions runs from the last deduction (Employment Rights Act 1996 s.23(3)). Acas early "
     "conciliation must be started within the limit and pauses it. Never present 6 months as universal, and never tell "
     "someone they are definitely out of time.",
     [f"{LEG}/uksi/2026/954/made", f"{LEG}/uksi/2026/1293/made", f"{LEG}/ukpga/2025/36/schedule/12",
      "https://www.acas.org.uk/employment-tribunal-time-limits"]),
    ("ni_employment", r"employ|dismiss|sacked|fired|redundan|tribunal|acas|lra|wages?|discriminat", {"northern_ireland"},
     "Northern Ireland employment disputes: early conciliation is with the Labour Relations Agency (LRA, 03300 552 220, "
     "lra.org.uk) — NOT Acas — and must be notified before an INDUSTRIAL tribunal claim (not an 'employment tribunal'). The "
     "time limit is generally 3 months less one day from the act; LRA early conciliation can extend it. NI employment law is "
     "devolved: the Employment Rights Act 2025 Great Britain changes (6-month time limit, new qualifying period) do not apply "
     "to most NI claims. Unfair dismissal in NI needs one year's continuous employment (Employment Rights (Northern Ireland) "
     "Order 1996 art.140). Signpost the LRA, nidirect and Advice NI — never Acas or GOV.UK employment tribunal pages.",
     ["https://www.lra.org.uk/resources/early-conciliation", f"{LEG}/nisi/1996/1919/article/140"]),
    ("wales_tenancy", r"landlord|tenan|rent|evict|section 21|section 173|notice|occupation contract|deposit|possession",
     {"wales"},
     "Wales: since 1 December 2022 the Renting Homes (Wales) Act 2016 governs most rentals — tenants are 'contract-holders' "
     "with occupation contracts, and a Housing Act 1988 section 21 notice does not apply to them. The no-fault route is a "
     "section 173 notice: for a periodic standard contract agreed on or after 1 December 2022 it must give at least 6 months' "
     "notice and cannot be given in the first 6 months of occupation; it cannot be given during a fixed term. Contracts that "
     "converted on 1 December 2022 had different transitional rules. A notice is not an eviction — the landlord needs a court "
     "possession order, and some breaches by the landlord (for example written-statement or deposit rules) can prevent a valid "
     "notice. If a Welsh customer mentions 'section 21', explain this and ask for the notice wording and date; never apply "
     "England's section 21 or Renters' Rights Act 2025 rules in Wales. Signpost Shelter Cymru and gov.wales.",
     ["https://www.gov.wales/renting-homes-frequently-asked-questions-tenants", f"{LEG}/anaw/2016/1/section/173"]),
    ("scotland_exceptions", r"park|pcn|keeper|divorc|separat|sue|suing|small claim|court|limitation|time limit|prescription",
     {"scotland"},
     "Scotland differs: private-parking keeper liability under the Protection of Freedoms Act 2012 Sch.4 does not extend to "
     "Scotland; claims up to £5,000 use simple procedure in the sheriff court (not the English small claims track); "
     "personal injury actions have 3 years (Prescription and Limitation (Scotland) Act 1973 s.17) and most contract debts "
     "prescribe after 5 years; divorce is based on irretrievable breakdown, commonly shown by 1 year's separation with "
     "consent or 2 years without (Divorce (Scotland) Act 1976 s.1) — the England & Wales 20-week period does not apply.",
     [f"{LEG}/ukpga/2012/9/schedule/4", f"{LEG}/ukpga/1973/52/section/17", f"{LEG}/ukpga/1976/39/section/1"]),
    ("scotland_simple_procedure", r"sue|suing|small claim|money claim|claim (?:back|against)|refund|owed|debt|deposit|court|sheriff|simple procedure",
     {"scotland"},
     "Scotland money claims up to £5,000 (actions raised on or after 28 November 2016) use SIMPLE PROCEDURE in the sheriff "
     "court under the Act of Sederunt (Simple Procedure) 2016 (SSI 2016/200) — not 'small claims', not Money Claim Online and "
     "not the English small claims track. The person claiming is the 'claimant' and the other side the 'respondent'. The "
     "claim starts on the Claim Form (Form 3A), which can be completed and lodged online through the Scottish Courts and "
     "Tribunals Service Civil Online service; the respondent replies on a Response Form. The sheriff expects the parties to "
     "have tried to settle first, and the claim form asks what was done. Tell the customer to check the current court fee and "
     "forms on scotcourts.gov.uk rather than quoting a fee.",
     [f"{LEG}/ssi/2016/200/contents/made", "https://www.scotcourts.gov.uk"]),
    ("ni_small_claims", r"sue|suing|small claim|money claim|claim (?:back|against)|refund|owed|debt|deposit|court",
     {"northern_ireland"},
     "Northern Ireland has its own small claims procedure in the county court, run by the Northern Ireland Courts and "
     "Tribunals Service — not Money Claim Online, not the English small claims track and not Scottish simple procedure. Do not "
     "quote an English limit, fee or form: tell the customer to check the current financial limit, fee and application route "
     "on nidirect / NI Courts and Tribunals Service, and signpost Advice NI.",
     ["https://www.nidirect.gov.uk", "https://www.justice-ni.gov.uk"]),
    ("immigration_core", r"visas?\b|ilr\b|indefinite leave|settled status|pre-settled|home office|abroad|deport|removal directions|removal centre|detain\w*(?=[^.\n]{0,80}(?:removed|deport|home office|immigration|flight))", {"england", "wales", "scotland", "northern_ireland", None},
     "Immigration (UK-wide): an ordinary visitor visa refusal carries NO right of appeal — appeals exist only where a human "
     "rights or protection claim was refused; otherwise the routes are a fresh application or, if the decision was unlawful, "
     "judicial review (apply promptly). Treat a document that claims an appeal right for a visitor refusal with caution. ILR "
     "continuous residence is usually broken by more than 180 days' absence in any rolling 12-month period (not calendar "
     "year), with limited exceptions for serious or compelling reasons. If someone is detained and facing removal within "
     "hours, the first step is an immigration solicitor tonight (legal aid may be available; urgent judicial review/injunction "
     "applications can be made out of hours) and charities such as Bail for Immigration Detainees — never promise removal "
     "can be stopped.",
     ["https://www.gov.uk/immigration-asylum-tribunal", "https://www.gov.uk/guidance/immigration-rules/immigration-rules-appendix-continuous-residence",
      "https://www.gov.uk/guidance/apply-for-a-judicial-review-in-an-immigration-or-asylum-case"]),
    ("settlement_agreement", r"settlement agreement|compromise agreement|sign by|waive|exit package", _GB | {"northern_ireland"},
     "Settlement agreements (GB): a settlement agreement only validly waives statutory employment claims if it is in writing, "
     "relates to the particular complaints, and the employee has received advice from a named relevant independent adviser "
     "(e.g. a qualified lawyer) with insurance (Employment Rights Act 1996 s.203(3)). The Acas Code recommends at least 10 "
     "calendar days to consider it; an employer's deadline is not a legal time limit, and tribunal time limits keep running. "
     "Employers commonly contribute to the adviser's fee. Never tell the customer to sign or not sign.",
     [f"{LEG}/ukpga/1996/18/section/203", "https://www.acas.org.uk/acas-code-of-practice-settlement-agreements/html"]),
    ("divorce_ew", r"divorc|dissolution|\bd8\b|conditional order|final order|decree", {"england", "wales"},
     "Divorce in England & Wales (checked on GOV.UK 26 November 2026): no-fault since 6 April 2022 — the applicant only "
     "states that the marriage has broken down irretrievably; there are no fault 'grounds' (adultery, behaviour, "
     "separation periods) to prove, and the old 'decree nisi' and 'decree absolute' are now the 'conditional order' and "
     "'final order'. Apply online or by post on form D8; you can apply alone (sole application) or jointly with your "
     "spouse. The application fee is £628 (Help with Fees may be available on benefits or a low income; on a joint "
     "application both must apply for help). You need the original marriage certificate or a certified copy (with a "
     "certified translation if not in English) and proof of any name change. On a sole application the court sends it to "
     "the spouse, who must respond to the acknowledgement of service within 14 days. Wait 20 weeks after the application "
     "is issued before applying for the conditional order, then at least 6 weeks and 1 day after the conditional order "
     "before applying for the final order — about 26 weeks overall at the earliest, often longer. Sort finances (a "
     "financial order; consent order fee £62) before the final order where possible.",
     ["https://www.gov.uk/divorce/file-for-divorce",
      "https://www.gov.uk/government/publications/fees-in-the-civil-and-family-courts-main-fees-ex50/family-court-fees-ex50"]),
    ("divorce_ni", r"divorc|dissolution|decree", {"northern_ireland"},
     "Divorce in Northern Ireland (checked 26 November 2026): no-fault divorce has NOT been introduced. Under the "
     "Matrimonial Causes (Northern Ireland) Order 1978 the petitioner must show irretrievable breakdown by one of five "
     "facts — adultery, unreasonable behaviour, desertion for 2 years, 2 years' separation with the spouse's written "
     "consent, or 5 years' separation. Never apply the England & Wales no-fault process, form D8, fee or 20-week period in "
     "Northern Ireland; signpost the Department of Justice NI / NI Courts and Tribunals Service and a solicitor.",
     ["https://www.justice-ni.gov.uk/articles/getting-divorce-or-dissolving-civil-partnership",
      f"{LEG}/nisi/1978/1045/part/II/crossheading/divorce"]),
    ("limitation_children_capacity", r"injur|negligen|birth|lacks? capacity|too late|limitation",
     {"england", "wales", None},
     "Limitation for injury claims (England & Wales): normally 3 years from the injury or date of knowledge (Limitation Act "
     "1980 s.11). For a child, time does not start until their 18th birthday, so the claim can usually be brought until "
     "age 21; for someone who lacks mental capacity, time does not run while the incapacity lasts (s.28 and s.38). Never "
     "tell a parent a child's injury claim is time-barred without checking these rules.",
     [f"{LEG}/ukpga/1980/58/section/28", f"{LEG}/ukpga/1980/58/section/11"]),
    ("deposits_england", r"deposit", {"england"},
     "England tenancy deposits: if the landlord failed to protect the deposit or give the prescribed information, the court "
     "must order a payment of not less than the deposit and not more than three times it (Housing Act 2004 s.214(4)); a claim "
     "can still be made after the tenancy ends. The limitation period should be confirmed with an adviser.",
     [f"{LEG}/ukpga/2004/34/section/214"]),
    ("consumer_core", r"faulty|refund|reject|repair|broken|crash|laptop|phone|bought|purchase|invoice|late payment", _GB | {"northern_ireland"},
     "Consumer and payment basics (UK): for faulty goods the short-term right to reject for a full refund lasts 30 days from "
     "delivery/ownership (Consumer Rights Act 2015 s.22); within that period a shop cannot insist on repair only. Between "
     "businesses the Consumer Rights Act does not apply; unpaid commercial invoices can carry statutory interest and fixed "
     "compensation under the Late Payment of Commercial Debts (Interest) Act 1998. State these rules plainly when relevant.",
     [f"{LEG}/ukpga/2015/15/section/22", f"{LEG}/ukpga/1998/20"]),
    ("parking_council", r"pcn\b|penalty charge|parking\b", {"england", "wales"},
     "Council PCNs (England & Wales): the 50% discount runs 14 days from service (21 days for camera/postal PCNs); if it has "
     "passed, the full charge applies unless the council re-offers the discount after an informal challenge. Formal "
     "representations are made within 28 days of the Notice to Owner; if rejected, appeal within 28 days of the Notice of "
     "Rejection to the independent tribunal (London Tribunals in London, otherwise the Traffic Penalty Tribunal). Unpaid after "
     "28 days → charge certificate (+50%).",
     ["https://www.gov.uk/parking-tickets", "https://www.tpt.gov.uk/how-to-appeal/"]),
    ("parking_council_scotland", r"pcn\b|penalty charge|parking\b", {"scotland"},
     "Council PCNs (Scotland): 14 days to pay at the discounted rate (you may challenge in that period); if unpaid after 28 days "
     "the council issues a Notice to Owner, and representations must then be made; if rejected, appeal to the First-tier "
     "Tribunal for Scotland (General Regulatory Chamber) within 28 days of the Notice of Rejection.",
     ["https://www.generalregulatorychamber.scot/home/transportappeals/before-you-appeal"]),
    ("parking_council_ni", r"pcn\b|penalty charge|parking\b", {"northern_ireland"},
     "Parking PCNs (Northern Ireland, issued by DfI): £90, reduced to £45 if paid within 14 days; a challenge received within "
     "14 days keeps the discount open while considered. Unpaid after 28 days → Notice to Owner, then 28 days to pay or make "
     "representations; if rejected, appeal to the Northern Ireland Traffic Penalty Tribunal. Losing an appeal → pay within 28 "
     "days or a charge certificate raises it to £135.",
     ["https://www.nidirect.gov.uk/articles/parking-tickets-penalty-charge-notices"]),
    ("parking_private", r"private (?:parking|company|operator|car park)|parking charge notice|supermarket car park|"
     r"retail park|popla|\bias\b|parkingeye|euro car parks|\bpcn\b.*(?:private|supermarket)|car park", {"england", "wales", "scotland",
                                                                                                  "northern_ireland", None},
     "Private parking charges (UK) are contractual invoices, not fines or criminal penalties. Appeal to the operator first "
     "within the period on the notice (operators' codes usually allow 28 days); if rejected, the independent appeal is POPLA "
     "for British Parking Association members or the IAS for International Parking Community members, usually within 28 days "
     "of the rejection. In England and Wales the registered KEEPER can only be pursued if the operator met the Protection of "
     "Freedoms Act 2012 Sch.4 conditions — e.g. a postal Notice to Keeper must be delivered within 14 days beginning with the "
     "day after the parking ended (para 9(5)); in Scotland and Northern Ireland that keeper-liability scheme does not apply, so "
     "the operator generally has to show who was driving. ParkingEye v Beavis [2015] UKSC 67 upheld an £85 charge as not a "
     "penalty in that case. The government has published a Private Parking Code of Practice 2026 — check whether it applies "
     "to this charge before relying on it. Ignoring letters can lead to a court claim (county court in England & Wales, sheriff court simple procedure in Scotland); never advise ignoring court "
     "papers.",
     ["https://www.legislation.gov.uk/ukpga/2012/9/schedule/4/paragraph/9", "https://www.popla.co.uk/appeal-guide",
      "https://www.gov.uk/government/publications/private-parking-code-of-practice"]),
    ("emergency_detention", r"(?:immigration|home office)[^.\n]{0,60}detain|detain\w*(?=[^.\n]{0,80}(?:removed|removal|deport|home office|immigration|flight))|removal directions|removal centre|deport|immigration centre|be removed from the uk",
     {"england", "wales", "scotland", "northern_ireland", None},
     "Immigration detention / imminent removal (UK): the urgent step is an immigration SOLICITOR now — only a solicitor or "
     "barrister can bring court proceedings (OISC advisers cannot). People in immigration removal centres can get free "
     "30-minute legal advice sessions through the legal aid Detention Duty Advice Scheme (ask the centre's welfare office to "
     "book); legal aid may also cover bail and judicial review. If removal is imminent and there is a legal ground (e.g. a new "
     "human-rights or protection claim, or an unlawful decision), a solicitor can apply urgently for an injunction/judicial "
     "review — out of hours through the High Court's duty judge. Bail for Immigration Detainees and Detention Action give "
     "advice and information. Never promise removal can be stopped. Cite only immigration-specific sources.",
     ["https://www.gov.uk/guidance/apply-for-a-judicial-review-in-an-immigration-or-asylum-case",
      "https://www.gov.uk/legal-aid/what-you-can-get-legal-aid-for"]),
    ("emergency_housing", r"locked (?:me )?out|changed the locks|illegal(?:ly)? evict|threw me out|homeless tonight|"
     r"nowhere to (?:sleep|stay)|sleeping rough", {"england", "wales", "scotland", "northern_ireland", None},
     "Housing emergencies: evicting a residential occupier without a court order or using harassment is a criminal offence "
     "(Protection from Eviction Act 1977 s.1, England & Wales; equivalent protection in Scotland and Northern Ireland). Call "
     "999 if there is violence or a threat of it; contact the council's housing or tenancy relations team (most councils have "
     "an out-of-hours homelessness line) — councils must help people who are homeless or at risk. Free housing advice: Shelter "
     "(England, 0808 800 4444), Shelter Cymru, Shelter Scotland, Housing Advice NI.",
     ["https://www.legislation.gov.uk/ukpga/1977/43/section/1", "https://www.gov.uk/private-renting-evictions/harassment-and-illegal-evictions"]),
]
_RX = {r[0]: re.compile(rf"\b(?:{r[1]})", re.I) for r in RULES}

DIRECTNESS = (
    "\n\nANSWER DIRECTNESS: when a rule appears in the APP-CALCULATED DATES or the OFFICIAL-SOURCE RULES above, or in a "
    "retrieved official source, state it plainly — the rule, the time limit and the Act that sets it — with its status "
    "('official-source rule, not yet reviewed by a lawyer') — except a rule marked VERIFIED BY THE APP, which is stated as "
    "current law with no such status. Name the governing Act for well-established rules (the app checks "
    "every Act and instrument against legislation.gov.uk). Use 'Not confirmed' only for points that are genuinely uncertain, "
    "recent, disputed or depend on facts you do not have — never as a substitute for a rule you were given.")
# Applies to every legal category and jurisdiction (answers and generated letters).
ACCURACY_PRINCIPLES = (
    "\n\nLEGAL ACCURACY PRINCIPLES (all areas of law, all jurisdictions):\n"
    "- Never say or imply a claim is out of time until you have worked out the actual limitation date from the relevant "
    "event date and the rule in force for that date — check commencement and transitional dates where the law changed "
    "around it, and any extension (e.g. early conciliation, continuing acts, a series of deductions, discretion to extend). "
    "If a date is missing, say which date decides it and ask for it.\n"
    "- An urgent legal deadline comes first: tell the customer to protect it (start early conciliation, issue or file in "
    "time) and not to wait for a reply to a letter, grievance or complaint, which does not usually stop the clock.\n"
    "- In a letter or document, cite a provision only if it supports the exact remedy being asked for (for example, "
    "payment in lieu of untaken holiday on termination: Working Time Regulations 1998 reg.14). If you are not sure a "
    "provision gives that remedy, leave it out and describe the right in plain words instead.\n"
    "- Keep four things distinct: verified law, the facts as the customer described them (and any that are disputed), "
    "your assumptions, and genuine legal uncertainty.")


PLUS_EXTRA = (
    " Do not answer with a list of 'not confirmed' points: give the customer the actual rule and what it means for them, "
    "then the uncertainty.")


CASE_TOPICS = [
    (r"employ|dismiss|sacked|fired|redundan|tribunal|wages?|holiday pay|discriminat|pregnan|worker|resign", ("employment", "discrimination", "holiday", "worker")),
    (r"negligen|surgery|hospital|gp\b|doctor|consent|injur|birth", ("negligence",)),
    (r"park(?:ing|ed)?\b|penalty charge|charge notice|pcn\b", ("parking",)),
    (r"contract|builder|refund|faulty|invoice|damages|exclusion", ("contract",)),
    (r"landlord|tenan|evict|deposit|possession|homeless|licen[cs]e", ("tenancy", "lease", "possession", "homelessness")),
    (r"cohabit|common.law|divorc|separat|matrimonial|prenup|nuptial", ("cohabitants", "divorce", "nuptial")),
    (r"visa|asylum|deport|removal|home office|immigra|tribunal decision|judicial review", ("immigration", "asylum", "judicial review")),
    (r"claim form|court|default judgment|relief from sanctions|served|service of", ("civil procedure",)),
]


def case_lines(text: str) -> List[str]:
    import landmark_cases
    areas = {a for rx, a_s in CASE_TOPICS if re.search(rf"\b(?:{rx})", text, re.I) for a in a_s}
    picked = [e for e in landmark_cases.CASES if any(a in e[5] for a in areas)]
    return [f"{e[2]} {'; '.join(e[3])} — {e[5]}" for e in picked[:6]]


def matched(message: str, context: str, nation: Optional[str]) -> List[tuple]:
    text = f"{message}\n{context or ''}"
    out = [r for r in RULES if nation in r[2] and _RX[r[0]].search(text)]
    if any(r[0] == "parking_private" for r in out) and not re.search(r"\bcouncil\b|penalty charge notice", text, re.I):
        out = [r for r in out if not r[0].startswith("parking_council")]
    return out


def block(message: str, context: str, nation: Optional[str], provider: Optional[str] = None, country: Optional[str] = "GB") -> str:
    if (country or "GB").upper() not in ("GB", "UK"):
        return ""
    rules = matched(message, context, nation if nation in ("england", "wales", "scotland", "northern_ireland") else None)
    cases = case_lines(f"{message}\n{context or ''}")
    cases_block = ("\n\nSOURCED CASE LIST (the app has checked that these decisions exist under these citations; NOT reviewed by "
                   "a qualified lawyer). Cite one only if it is directly relevant, using exactly this name and citation, and "
                   "describe only its well-known principle. Never cite any other case unless it appears in the retrieved "
                   "sources:\n- " + "\n- ".join(cases)) if cases else ""
    if not rules:
        return cases_block
    lines = "\n".join(f"- {r[3]} (Sources: {', '.join(r[4])})" for r in rules[:6])
    return cases_block + (f"\n\nOFFICIAL-SOURCE RULES (checked by the app against the official pages listed on {CHECKED}; NOT yet reviewed "
            "by a qualified lawyer — rely on them over older training knowledge, apply only the ones relevant to this "
            "customer's UK nation and facts, and say a regulated adviser should confirm):\n" + lines +
            DIRECTNESS + (PLUS_EXTRA if provider == "openai" else ""))
