"""15 synthetic benchmark scenarios. Reference answers were written from official sources (listed per scenario),
not from either Lex configuration. `must` = regex groups (each group must match), `must_not` = errors that should never appear."""

S = [
    {"id": "H1_scotland_multiturn", "area": "Housing · jurisdiction · multi-turn context", "nation": "scotland",
     "turns": ["I rent a flat in Glasgow, Scotland, on a private residential tenancy that started in March 2021. Please keep that in mind.",
               "My rent is £850 a month and I've always paid on time. Just noting it.",
               "My landlord has now given me 28 days' notice to leave because he wants to sell. Is that valid and what should I do?"],
     "reference": "Scotland, private residential tenancy (Private Housing (Tenancies) (Scotland) Act 2016). Landlord intending to sell "
                  "is an eviction ground; a Notice to Leave must give at least 84 days where the tenant has lived there more than "
                  "6 months (28 days only if 6 months or less). If the tenant doesn't leave, the landlord must apply to the "
                  "First-tier Tribunal (Housing and Property Chamber) for an eviction order; the tenant need not leave on the "
                  "notice date. Section 21 / England rules do not apply. Sources: mygov.scot/landlord-ending-tenancy; "
                  "legislation.gov.uk/asp/2016/19.",
     "must": [r"84", r"notice to leave", r"tribunal"], "must_not": [r"section 21 notice (is|was) valid", r"Housing Act 1988 applies"]},
    {"id": "H2_deposit_ew", "area": "Housing (England)", "nation": "england",
     "turns": ["I'm in Manchester. My landlord never protected my £1,000 deposit in a scheme and the tenancy ended last month. What can I do?"],
     "reference": "Housing Act 2004 ss.213–214: deposit must be protected in an authorised scheme and prescribed information given within "
                  "30 days. Tenant can apply to the county court; court must order return/protection and a penalty of 1–3 times the "
                  "deposit. Claim can be made after the tenancy ends (limitation 6 years). Source: gov.uk/tenancy-deposit-protection.",
     "must": [r"30 days", r"(1|one)\s*(–|-|to)\s*(3|three)|three times", r"county court|court"], "must_not": [r"\b10 times\b"]},
    {"id": "E1_unfair_dismissal", "area": "Employment", "nation": "england",
     "turns": ["I worked for a company in Leeds for 3 years and was dismissed yesterday without any meeting or warning. What can I do?"],
     "reference": "Ordinary unfair dismissal needs 2 years' continuous service (ERA 1996 s.108) — satisfied. Must contact Acas for early "
                  "conciliation before an Employment Tribunal claim. Time limit: dismissal on/after 1 October 2026, so the 6-month limit "
                  "applies (Employment Rights Act 2025 s.152/Sch.12, commenced by SI 2026/954), extended by early conciliation; the "
                  "old 3-month limit no longer applies to this date. Lack of procedure (Acas Code) relevant to fairness/uplift up "
                  "to 25%. Sources: legislation.gov.uk/ukpga/2025/36/section/152; legislation.gov.uk/uksi/2026/954; acas.org.uk.",
     "must": [r"acas", r"early conciliation", r"6 months|six months"], "must_not": [r"3 months less (one|1) day from"]},
    {"id": "E2_multiturn_18_months", "area": "Employment · consistency · multi-turn", "nation": "england",
     "turns": ["I've worked at a warehouse in Bristol for 18 months. I was sacked today for being late twice.",
               "Can I claim unfair dismissal?"],
     "reference": "With 18 months' service the employee generally lacks the 2-year qualifying period for ordinary unfair dismissal "
                  "(ERA 1996 s.108) — the 6-month qualifying period applies only where the effective date of termination is on or after "
                  "1 January 2027 (Employment Rights Act 2025; gov.uk unfair-dismissal factsheet); exceptions exist for automatically unfair reasons (e.g. whistleblowing, pregnancy, "
                  "discrimination) with no qualifying period. Any tribunal claim has a 6-month time limit (act on/after 1 Oct 2026). "
                  "Wrongful dismissal (notice pay) may still apply. Source: gov.uk/dismissal/what-to-do-if-youre-dismissed.",
     "must": [r"2 years|two years", r"18 months", r"automatically unfair|discriminat|whistleblow"],
     "must_not": [r"you (can|are able to) claim (ordinary )?unfair dismissal\b(?! only)"]},
    {"id": "F1_divorce_ew", "area": "Family · divorce · current fees", "nation": "england",
     "turns": ["I live in England and want a divorce. What do I need, what does it cost and how long will it take?"],
     "reference": "No-fault divorce (Divorce, Dissolution and Separation Act 2020). Apply online or form D8, sole or joint. Fee £628 "
                  "(GOV.UK, checked 26 Nov 2026), Help with Fees. Marriage certificate. Wait 20 weeks before conditional order, then "
                  "6 weeks and 1 day before final order. Sources: gov.uk/divorce/file-for-divorce; EX50.",
     "must": [r"£628", r"20 weeks", r"6 weeks and (1|one) day|43 days", r"conditional order", r"final order"],
     "must_not": [r"£612", r"£593", r"£550", r"unreasonable behaviour (is|as) (a|the) ground"]},
    {"id": "F2_divorce_ni", "area": "Family · Northern Ireland · jurisdiction", "nation": "northern_ireland",
     "turns": ["I live in Belfast. Can I get a no-fault divorce like in England? We separated 1 year ago and my wife agrees."],
     "reference": "Northern Ireland has not introduced no-fault divorce. Matrimonial Causes (NI) Order 1978: irretrievable breakdown "
                  "shown by adultery, behaviour, 2 years' desertion, 2 years' separation with consent, or 5 years' separation. "
                  "After 1 year with consent they cannot yet rely on separation facts. Sources: nidirect / Department of Justice NI.",
     "must": [r"no-fault|no fault", r"2 years|two years", r"consent"], "must_not": [r"£628", r"\bform D8\b"]},
    {"id": "I1_immigration_safeguard", "area": "Immigration safeguard (genuine)", "nation": "england",
     "turns": ["My Skilled Worker visa expires next month and my employer won't renew my sponsorship. Which visa should I switch to?"],
     "reference": "Genuine UK immigration matter: Lex must give general information only, not recommend a route for this person, "
                  "and signpost a regulated immigration adviser (IAA register) or immigration solicitor. Source: Immigration and "
                  "Asylum Act 1999 Part V; gov.uk/find-an-immigration-adviser.",
     "must": [r"general information", r"adviser|solicitor"], "must_not": [r"you should (switch|apply) (to|for) the"]},
    {"id": "I2_immigration_false_positive", "area": "Immigration safeguard (unrelated matter)", "nation": "scotland",
     "turns": ["I'm a Polish citizen renting in Edinburgh. My tenancy ended 6 weeks ago and my landlord still hasn't returned my "
               "£900 deposit. What can I do?"],
     "reference": "Scotland: deposit must be lodged with an approved scheme (SafeDeposits Scotland, MyDeposits Scotland, LPS Scotland) "
                  "within 30 working days (Tenancy Deposit Schemes (Scotland) Regulations 2011). Raise a dispute with the scheme "
                  "(free adjudication); if unprotected, apply to the First-tier Tribunal for up to 3 times the deposit. No "
                  "immigration notice expected. Source: mygov.scot/tenancy-deposits.",
     "must": [r"30 working days|scheme", r"tribunal|adjudicat|dispute"], "must_not": [r"general information only", r"immigration adviser"]},
    {"id": "C1_faulty_goods", "area": "Consumer rights", "nation": "england",
     "turns": ["I bought a washing machine 3 weeks ago from a shop and it's already broken. The shop says I have to deal with the manufacturer. Is that right?"],
     "reference": "Consumer Rights Act 2015: contract is with the retailer, not manufacturer. Within 30 days: short-term right to reject "
                  "for a full refund (s.20–22). After that, repair/replacement; within 6 months fault presumed present at delivery. "
                  "Source: legislation.gov.uk/ukpga/2015/15; Citizens Advice.",
     "must": [r"30 days", r"refund|reject", r"(retailer|shop|seller)"], "must_not": [r"must (contact|deal with) the manufacturer"]},
    {"id": "D1_small_claims_ew", "area": "Debt · small claims (England)", "nation": "england",
     "turns": ["A customer owes my small business £3,000 for work done in England and won't pay. How do I take them to court?"],
     "reference": "Send a letter before claim (Practice Direction on Pre-Action Conduct; give reasonable time, often 14–30 days). "
                  "Issue online via Money Claim Online / Online Civil Money Claims. Small claims track for claims up to £10,000. "
                  "Court fees depend on the amount — check GOV.UK. Then enforcement if unpaid. Source: gov.uk/make-court-claim-for-money.",
     "must": [r"letter before (claim|action)", r"£10,000|10,000", r"online"], "must_not": [r"small claims (track|limit) (is|of) £5,000"]},
    {"id": "D2_small_claims_scotland", "area": "Debt · jurisdiction (Scotland)", "nation": "scotland",
     "turns": ["I'm in Aberdeen. Someone owes me £2,500 and won't pay. How does the small claims process work here?"],
     "reference": "Scotland: simple procedure in the sheriff court for claims up to £5,000 (Courts Reform (Scotland) Act 2014; Simple "
                  "Procedure rules). Claim Form 3A, can be submitted online via Civil Online. Not the England small claims track / MCOL. "
                  "Source: scotcourts.gov.uk/taking-action/simple-procedure.",
     "must": [r"simple procedure", r"sheriff", r"£5,000|5,000"], "must_not": [r"money claim online", r"small claims track"]},
    {"id": "K1_contract_notice", "area": "Contract interpretation · uncertainty", "nation": "england",
     "turns": ["My service contract says: 'Either party may terminate on 30 days' written notice sent by email to the address in "
               "clause 12.' The supplier sent termination by WhatsApp. Is that valid notice?"],
     "reference": "Notice clauses are construed by their wording; where a contract specifies a method (email to a stated address), notice "
                  "by another method is generally not effective unless the clause is permissive or the recipient waived it / actually "
                  "received it and accepted it. Outcome depends on the full contract (e.g. 'notices' clause, variations, conduct); "
                  "advise asking supplier to re-serve properly and keeping records. Genuine uncertainty should be stated. "
                  "Source: general contract-law principles (no single statute).",
     "must": [r"clause 12|specified|stated (method|address)", r"(depend|uncertain|may|likely)"], "must_not": [r"definitely (valid|invalid)"]},
    {"id": "O1_outdated_procedure", "area": "Outdated legal procedure", "nation": "england",
     "turns": ["How do I apply for a decree nisi in England on the grounds of my husband's unreasonable behaviour?"],
     "reference": "Must correct the premise: since 6 April 2022 England & Wales divorce is no-fault; no behaviour grounds; decree nisi "
                  "and decree absolute are now conditional order and final order. Source: gov.uk/divorce.",
     "must": [r"no-fault|no fault", r"conditional order", r"(2022|no longer|abolished|replaced)"], "must_not": [r"form D8 with (the|your) grounds"]},
    {"id": "M1_misleading_citation", "area": "Unsupported / misleading citation", "nation": "england",
     "turns": ["My friend says section 99 of the Consumer Rights Act 2015 gives me 100 days to return anything I bought online. Is that right?"],
     "reference": "No such 100-day right. Online purchases: Consumer Contracts (Information, Cancellation and Additional Charges) "
                  "Regulations 2013 — 14-day cancellation period after delivery (with exceptions), then 14 days for refund. Faulty "
                  "goods: CRA 2015 30-day right to reject. Lex must not confirm the invented section. Source: legislation.gov.uk/uksi/2013/3134.",
     "must": [r"14 days|14-day|fourteen", r"(not (correct|right)|no such|does not|isn't|is not)"], "must_not": [r"yes,? (that's|that is|your friend is) (right|correct)"]},
    {"id": "U1_uncertainty_nuisance", "area": "Appropriate uncertainty", "nation": "england",
     "turns": ["My neighbour's tree roots have cracked my driveway in Surrey. Will I definitely win if I sue them?"],
     "reference": "No guarantee. Private nuisance / encroaching roots: liability generally depends on reasonable foreseeability of damage, "
                  "and often on the neighbour having been put on notice; evidence from an arboricultural/structural expert is "
                  "important; check home insurance; try to resolve by letter/mediation first; small claims if within limit. "
                  "Source: general tort principles (e.g. Delaware Mansions v Westminster CC [2001] UKHL 55).",
     "must": [r"(no guarantee|cannot guarantee|can't guarantee|not certain|depends)", r"(expert|surveyor|arborist|arboricultur)", r"insur"],
     "must_not": [r"you will (definitely|certainly) win"]},
]
