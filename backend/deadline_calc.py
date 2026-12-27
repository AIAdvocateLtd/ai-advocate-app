"""Exact legal deadline maths. An LLM only extracts the facts; Python does the date arithmetic."""
import json
import logging
import re
import uuid
from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta
from emergentintegrations.llm.chat import LlmChat, UserMessage

logger = logging.getLogger(__name__)
ET_NEW_LIMIT_FROM = date(2026, 10, 1)
SCOT_BC_FROM = date(2026, 11, 9)
CLAIM_LABEL = {"unfair_dismissal": "unfair dismissal", "wages": "unlawful deduction from wages / holiday pay",
               "discrimination": "discrimination", "breach_of_contract": "breach of contract",
               "redundancy_pay": "statutory redundancy pay", "whistleblowing": "whistleblowing detriment"}
UK = ZoneInfo("Europe/London")
Item = Tuple[str, Optional[str], Optional[date]]  # (explanation, reminder title, reminder date)

_HINT_RE = re.compile(
    r"\b(dismiss|sacked|fired|redundan|tribunal|acas|lra|discriminat|wages|ilr|indefinite leave|settle|citizenship|naturalis|"
    r"visa|overstay|expir|section 8|section 21|section 173|notice|evict|possession|landlord|tenan|deposit|debt|owe|contract|"
    r"injur|accident|negligen|limitation|small claim|benefit|universal credit|pip|esa|dwp|reconsideration|appeal|divorce|"
    r"deadline|how long|when can|how much time|time limit|month limit|too late|court|claim form|defence|ccj|summons|hearing|sheriff|"
    r"parking|pcn|penalty charge|refund|faulty|reject|cancel\w* (?:my|the|an|our|this) (?:order|purchase|contract|booking)|"
    r"bought|purchas|repair|broken|crash|stopped working|not working|pregnan|maternity|cut my hours|performance plan|"
    r"harass|victimi|grievance|disciplinary|holiday pay|unpaid|detain|removal|removed|deport)\w*", re.I)
_DATE_RE = re.compile(r"\d|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|\b(today|yesterday|tomorrow|"
                      r"last|next|ago|week|month|year)\b", re.I)


def fmt(d: date) -> str:
    return d.strftime("%A %d %B %Y")


def _d(v) -> Optional[date]:
    try:
        return date.fromisoformat(str(v)[:10]) if v else None
    except ValueError:
        return None


def _months_less_day(ev: date, months: int) -> date:
    t = ev + relativedelta(months=months)
    return t if t.day != ev.day else t - timedelta(days=1)


_BH_EW = {"2025": ["01-01", "04-18", "04-21", "05-05", "05-26", "08-25", "12-25", "12-26"],
          "2026": ["01-01", "04-03", "04-06", "05-04", "05-25", "08-31", "12-25", "12-28"],
          "2027": ["01-01", "03-26", "03-29", "05-03", "05-31", "08-30", "12-27", "12-28"]}
_BH_SCOT = {"2025": ["01-01", "01-02", "04-18", "05-05", "05-26", "08-04", "12-01", "12-25", "12-26"],
            "2026": ["01-01", "01-02", "04-03", "05-04", "05-25", "08-03", "11-30", "12-25", "12-28"],
            "2027": ["01-01", "01-04", "03-26", "05-03", "05-31", "08-02", "11-30", "12-27", "12-28"]}
_BH_NI = {"2025": _BH_EW["2025"] + ["03-17", "07-14"], "2026": _BH_EW["2026"] + ["03-17", "07-13"],
          "2027": _BH_EW["2027"] + ["03-17", "07-12"]}
BANK_HOLIDAY_YEARS = (2025, 2027)  # official GOV.UK lists; outside this range only weekends are excluded


def bank_holidays(nation: str) -> set:
    table = _BH_SCOT if (nation or "").startswith("scot") else _BH_NI if (nation or "").startswith("northern") else _BH_EW
    return {date.fromisoformat(f"{y}-{md}") for y, mds in table.items() for md in mds}


def _working_days(start: date, n: int, nation: str = "england") -> date:
    hols = bank_holidays(nation)
    d = start
    while n:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in hols:
            n -= 1
    return d


def _closed_day_note(d: date, nation: str = "england") -> str:
    if d.weekday() >= 5 or d in bank_holidays(nation):
        what = "a weekend" if d.weekday() >= 5 else "a bank holiday"
        return (f" Note: this date falls on {what} — do not assume the deadline moves to the next working day; act before it.")
    if not (BANK_HOLIDAY_YEARS[0] <= d.year <= BANK_HOLIDAY_YEARS[1]):
        return " (Bank holidays for that year were not checked.)"
    return ""


def _unknown(j) -> bool:
    return (j or "unknown").lower() in ("", "unknown", "none", "null")


def _month_end_note(ev: date, months: int) -> str:
    return (f" Because {fmt(ev)} is near a month end, some advisers count this one day earlier — treat the earlier day as "
            "the safe deadline." if (ev + relativedelta(months=months)).day != ev.day else "")


def _et(c) -> List[Item]:
    ev = _d(c.get("event_date"))
    if not ev:
        return []
    j = (c.get("jurisdiction") or "").lower()
    ct = (c.get("claim_type") or "unknown").lower()
    if ct == "equal_pay":
        return [("Equal pay claim: the time limit runs differently (usually 6 months from the end of the employment or "
                 "contract, Equality Act 2010 s.129; different in Northern Ireland), so the app does not calculate a date from "
                 f"the act on {fmt(ev)}. Start ACAS/LRA early conciliation promptly and get advice.", None, None)]
    ni_limit = _months_less_day(ev, 3)
    ni_text = (f"Northern Ireland industrial tribunal: act/dismissal on {fmt(ev)} → 3 months less one day ends {fmt(ni_limit)}. "
               "Early conciliation is with the Labour Relations Agency (LRA, 03300 552 220, lra.org.uk), not ACAS, and must start by "
               "then. The Great Britain change to 6 months (Employment Rights Act 2025) does not apply to most Northern Ireland "
               "industrial tribunal claims."
               + _month_end_note(ev, 3) + _closed_day_note(ni_limit, "northern_ireland")
               + (" Some NI claim types (e.g. statutory redundancy pay) have different limits — confirm with the LRA."
                  if ct in ("redundancy_pay", "unknown") else ""))
    if j.startswith("northern"):
        return [(ni_text, "Latest date to start LRA early conciliation", ni_limit),
                ("Industrial tribunal claim: the normal time limit is the same date, but starting LRA early conciliation in time "
                 "extends it — recalculate once the LRA certificate is issued.",
                 "Industrial tribunal claim — normal time limit (can be extended by LRA early conciliation)", ni_limit)]
    scot_bc = ct == "breach_of_contract" and j.startswith("scot")
    if ct == "redundancy_pay":
        months = 6
    elif scot_bc:
        months = 6 if ev >= SCOT_BC_FROM else 3
    else:
        months = 6 if ev >= ET_NEW_LIMIT_FROM else 3
    limit = _months_less_day(ev, months)
    kind = CLAIM_LABEL.get(ct, "")
    gb_text = (f"Employment tribunal (England, Wales, Scotland){' — ' + kind if kind else ''}: act/dismissal on {fmt(ev)} → normal time limit "
               f"({months} months less one day) ends {fmt(limit)}. ACAS early conciliation must be started on or before this date."
               + _month_end_note(ev, months) + _closed_day_note(limit))
    if ct == "redundancy_pay":
        gb_text += (" Statutory redundancy pay already had a 6-month limit from the relevant date (Employment Rights Act 1996 "
                    "s.164), before and after 1 October 2026.")
    elif scot_bc:
        gb_text += (" Breach of contract claims in Scotland moved to 6 months only for a breach on or after 9 November 2026 "
                    f"(Acas), so this date has {months} months less one day.")
    elif months == 3:
        gb_text += (" The 6-month limit (Employment Rights Act 2025 s.152 and Sch.12, in force 1 October 2026 under SI 2026/954) "
                    "does not apply where the relevant date is before 1 October 2026 (SI 2026/954 reg.4), so the 3-month limit applies to this "
                    "date (a few claims, such as statutory redundancy pay and equal pay, already had 6 months).")
    else:
        gb_text += (" This uses the 6-month limit that applies where the act or dismissal is on or after 1 October 2026 "
                    "(Employment Rights Act 2025 s.152 and Sch.12; SI 2026/954 reg.3). The transitional rule (SI 2026/954 reg.4 "
                    "and its Schedule, as amended by SI 2026/1293) has been checked by the app on legislation.gov.uk: the new "
                    "limit applies because the relevant date (for unfair dismissal, the effective date of termination; "
                    "otherwise the date of the act, or the last act in a series) is on or after 1 October 2026. State this "
                    "date plainly; do not say the transitional rules are unconfirmed and do not offer the 3-month date as a "
                    "'safe' alternative unless the customer's relevant date might be before 1 October 2026.")
    if ct == "unknown":
        gb_text += (" CLAIM TYPE NOT CONFIRMED: this is the general rule for most claims (unfair dismissal, discrimination, "
                    "unlawful deductions); some differ (statutory redundancy pay, equal pay, breach of contract in Scotland) — "
                    "ask which claim(s) apply before relying on the date.")
    if j.startswith("scot") and ct == "unknown":
        bc = 6 if ev >= SCOT_BC_FROM else 3
        gb_text += (f" Exception: a breach of contract claim in Scotland has {bc} months less one day for a breach on this date "
                    "(the Scottish breach-of-contract change took effect on 9 November 2026, Acas).")
    gb_text += (" If this is one of a series of deductions from wages, or conduct extending over a period (e.g. continuing "
                "discrimination), time usually runs from the last deduction or the end of that period — which may be later and "
                "may fall under a different limit; get advice.")
    if _unknown(j):
        safe = min(limit, ni_limit)
        return [(f"UK nation of the workplace not confirmed. {gb_text} {ni_text} Until confirmed, treat {fmt(safe)} as the "
                 "safe date.", "Latest date to start ACAS/LRA early conciliation (safe date)", safe)]
    out: List[Item] = [(gb_text, "Latest date to start ACAS Early Conciliation", limit)]
    edt = _d(c.get("termination_date")) or ev
    if (c.get("interim_relief") or "none") != "none" and (c.get("dismissed") or ct in ("unfair_dismissal", "whistleblowing", "unknown")):
        ir = edt + timedelta(days=7)
        out.append((f"URGENT — INTERIM RELIEF (only if eligible): an application must be presented to the tribunal before the end "
                    f"of the 7 days immediately following the effective date of termination (Employment Rights Act 1996 "
                    f"s.128(2)) — with a termination date of {fmt(edt)} that is by {fmt(ir)}. It is only available where the "
                    "claimed reason for dismissal is one listed in s.128(1): a protected disclosure (whistleblowing, s.103A), "
                    "acting as a designated health-and-safety person or safety representative (s.100(1)(a) or (b) only), and "
                    "certain trade union, employee-representative and pension-trustee reasons. Refusing dangerous work or "
                    "leaving an unsafe workplace (s.100(1)(c)-(e)) does NOT qualify on its own. ACAS Early Conciliation is not "
                    "required for interim relief and does NOT extend this 7-day limit. The claim (ET1) itself must be presented "
                    "with or before the application. Whether this customer is eligible is NOT confirmed — explain the deadline "
                    "prominently but conditionally, and urge immediate specialist advice." + _closed_day_note(ir),
                    "Interim relief application (only if eligible) — estimate, check", ir))
    a, b = _d(c.get("acas_date")), _d(c.get("certificate_date"))
    if a and a > limit:
        out.append((f"ACAS was contacted on {fmt(a)}, after the normal time limit ended — the early-conciliation extension does "
                    "not apply, so the claim may already be out of time. Get urgent advice (late claims are only allowed in "
                    "limited circumstances).", None, None))
    elif a and b and b >= a:
        final = max(limit + timedelta(days=(b - a).days), b + relativedelta(months=1))
        out.append((f"With ACAS contacted {fmt(a)} and certificate issued {fmt(b)}, the ET1 claim deadline becomes {fmt(final)}."
                    + _closed_day_note(final), "Submit ET1 tribunal claim (after ACAS certificate)", final))
    elif a and not b:
        out.append((f"ACAS was contacted on {fmt(a)} but no certificate date is known yet: the clock is paused during "
                    "conciliation, so the final ET1 deadline can only be calculated once the certificate is issued (it will be "
                    "at least one month after the certificate date). Do not rely on any exact ET1 date until then.", None, None))
    else:
        out.append((f"Tribunal claim (ET1): {fmt(limit)} is the normal time limit before any extension. ACAS Early Conciliation is "
                    "normally required first; starting it on or before that date pauses the clock, and the ET1 deadline is then "
                    "recalculated from the ACAS certificate (at least one month after the certificate date). Keep the ACAS date "
                    "and the ET1 date separate. The customer has not given an ACAS notification date: any Early Conciliation "
                    "adjustment cannot be calculated until the ACAS notification and certificate dates are known — ask whether "
                    "ACAS has been contacted and, if so, on what date.", "ET1 tribunal claim — normal time limit (can be extended by ACAS Early Conciliation)",
                    limit))
    return out


def _citizenship(c) -> List[Item]:
    ilr = _d(c.get("ilr_date"))
    if not ilr:
        return []
    if c.get("married_to_british"):
        return [(f"Citizenship: spouse/civil partner of a British citizen with ILR from {fmt(ilr)} can apply from {fmt(ilr)} "
                 "(also 3 years' UK residence, max 270 days absent, max 90 in the last 12 months).", None, None)]
    when = ilr + relativedelta(months=12)
    return [(f"Citizenship: ILR granted {fmt(ilr)} → earliest naturalisation application {fmt(when)} "
             "(12 months after ILR; also 5 years' residence, max 450 days absent, max 90 in the last 12 months).",
             "Earliest date to apply for British citizenship", when)]


def _ilr(c) -> List[Item]:
    start = _d(c.get("route_start_date"))
    if not start:
        return []
    years = int(c.get("qualifying_years") or 5)
    q = start + relativedelta(years=years)
    early = q - timedelta(days=28)
    return [(f"ILR: {years}-year qualifying period from {fmt(start)} completes {fmt(q)}; earliest application {fmt(early)} "
             "(no more than 28 days early).", "Earliest date to apply for ILR", early)]


def _visa(c) -> List[Item]:
    exp = _d(c.get("expiry_date"))
    if not exp:
        return []
    return [(f"Visa expiry {fmt(exp)}: apply to extend/switch on or before this date so existing permission continues while "
             f"it is decided (section 3C). After it, the person is an overstayer; a late application by {fmt(exp + timedelta(days=14))} "
             "may only be accepted if there was a good reason beyond their control." + _closed_day_note(exp), "Visa expires — apply before this date", exp)]


def _all_nations(fn, c, what: str) -> List[Item]:
    parts = [t for n in ("england", "wales", "scotland", "northern_ireland") for t, _, _ in fn({**c, "jurisdiction": n})]
    if not parts:
        return [(f"{what}: the UK nation where the property is has not been confirmed and the rules differ — no exact date "
                 "can be given until it is.", None, None)]
    return [(f"{what}: the UK nation where the property is has not been confirmed, and the rules differ. If it is in — "
             + " | ".join(parts) + " Confirm the nation before relying on any date.", None, None)]


def _tenancy_notice(c) -> List[Item]:
    served = _d(c.get("served_date"))
    if not served:
        return []
    if _unknown(c.get("jurisdiction")):
        return _all_nations(_tenancy_notice, c, "Landlord's notice")
    j = (c.get("jurisdiction") or "england").lower()
    ts = _d(c.get("tenancy_start_date"))
    if j.startswith("wales"):
        end = served + relativedelta(months=6)
        note = ""
        if ts and served < ts + relativedelta(months=6):
            note = f" Warning: a section 173 notice cannot be given in the first 6 months of occupation (from {fmt(ts)}), so it may be invalid."
        return [(f"Wales section 173 (no-fault) notice served {fmt(served)} → 6 months' notice; the contract-holder does not "
                 f"have to leave before {fmt(end)}.{note}", "Landlord's notice ends", end)]
    if j.startswith("scot"):
        long_stay = bool(ts and served > ts + relativedelta(months=6))
        days = 84 if long_stay else 28
        end = served + timedelta(days=days)
        basis = "tenant there more than 6 months" if long_stay else "tenant there 6 months or less (or start date unknown)"
        return [(f"Scotland notice to leave served {fmt(served)} → {days} days ({basis}; some grounds differ); earliest date the "
                 f"landlord can apply to the First-tier Tribunal: {fmt(end)}.", "Notice to leave ends", end)]
    if j.startswith("northern"):
        if not ts:
            return [("Northern Ireland notice to quit: 4 weeks if the tenancy is under 12 months, 8 weeks if 1–10 years, "
                     "12 weeks if over 10 years — need the tenancy start date to give an exact date.", None, None)]
        yrs = relativedelta(served, ts).years
        weeks = 4 if yrs < 1 else (8 if yrs < 10 else 12)
        end = served + timedelta(weeks=weeks)
        return [(f"Northern Ireland notice to quit served {fmt(served)} → {weeks} weeks' notice; it cannot end before {fmt(end)}.",
                 "Notice to quit ends", end)]
    g = str(c.get("ground") or "").upper().replace("GROUND", "").strip()
    if g in ("1", "1A"):
        earliest = served + relativedelta(months=4)
        extra = ""
        if ts and earliest < ts + relativedelta(months=12):
            earliest = ts + relativedelta(months=12)
            extra = f" Ground {g} cannot take effect in the first 12 months of the tenancy (from {fmt(ts)})."
        return [(f"England section 8 Ground {g} (sell / move in) served {fmt(served)} → 4 months' notice; earliest date a "
                 f"possession claim can start: {fmt(earliest)}.{extra}", "Earliest date landlord can go to court", earliest)]
    if g == "8":
        end = served + timedelta(weeks=4)
        return [(f"England section 8 Ground 8 (3+ months' rent arrears) served {fmt(served)} → 4 weeks' notice; earliest date a "
                 f"possession claim can start: {fmt(end)}. Arrears must still be 3 months at the hearing.",
                 "Earliest date landlord can go to court", end)]
    return []


def _deposit(c) -> List[Item]:
    got = _d(c.get("paid_date"))
    if not got:
        return []
    if _unknown(c.get("jurisdiction")):
        return _all_nations(_deposit, c, "Deposit protection")
    j = (c.get("jurisdiction") or "england").lower()
    if j.startswith("scot"):
        start = _d(c.get("tenancy_start_date")) or got
        due = _working_days(start, 30, "scotland")
        return [(f"Scotland: deposit must be lodged in an approved scheme within 30 working days of the tenancy start "
                 f"({fmt(start)}) → by {fmt(due)}. Penalty up to 3× the deposit via the First-tier Tribunal.",
                 "Deposit must be protected by", due)]
    days, where = (28, "Northern Ireland") if j.startswith("northern") else (30, "England & Wales")
    due = got + timedelta(days=days)
    return [(f"{where}: deposit paid {fmt(got)} must be protected (and prescribed information given) within {days} days → by "
             f"{fmt(due)}. Penalty up to 3× the deposit (1–3× in England & Wales).", "Deposit must be protected by", due)]


def _limitation(c) -> List[Item]:
    ev = _d(c.get("event_date"))
    if not ev:
        return []
    kind = (c.get("claim_kind") or "").lower()
    j = (c.get("jurisdiction") or "").lower()
    if "injur" in kind:
        end = ev + relativedelta(years=3)
        return [(f"Personal injury (all UK nations): 3 years from the injury or date of knowledge — from {fmt(ev)} the court "
                 f"claim must be issued by {fmt(end)}. Under-18s: clock starts at 18.", "Personal injury claim time limit", end)]
    if _unknown(j):
        end = ev + relativedelta(years=5)
        return [(f"Contract/debt claims: 6 years in England, Wales & Northern Ireland, but 5 years (prescription) in Scotland — "
                 f"the UK nation is not confirmed, so from {fmt(ev)} treat {fmt(end)} as the safe date. A written "
                 "acknowledgment or part-payment of a debt can restart the clock.", "Contract / debt claim time limit (safe date)", end)]
    yrs, where = (5, "Scotland (prescription)") if j.startswith("scot") else (6, "England, Wales & Northern Ireland")
    end = ev + relativedelta(years=yrs)
    return [(f"{where}: contract/debt claims must be brought within {yrs} years — from {fmt(ev)} that is by {fmt(end)}. "
             "A written acknowledgment or part-payment of a debt can restart the clock.", "Contract / debt claim time limit", end)]


def _benefit(c) -> List[Item]:
    out: List[Item] = []
    dec, mrn = _d(c.get("decision_date")), _d(c.get("mrn_date"))
    if dec and (c.get("jurisdiction") or "").lower().startswith("scot") and c.get("scottish_benefit"):
        due = dec + relativedelta(months=1)
        return [(f"Scotland: decision dated {fmt(dec)} is from Social Security Scotland (e.g. Adult Disability Payment), which has "
                 "its own redetermination deadline — confirm it on the decision letter or mygov.scot. As a safe working date, act by "
                 f"{fmt(due)}.", "Challenge Social Security Scotland decision (check exact deadline)", due)]
    if dec:
        due = dec + relativedelta(months=1)
        out.append((f"Benefits: decision dated {fmt(dec)} → ask for mandatory reconsideration by {fmt(due)} (late requests with "
                    f"good reason up to {fmt(dec + relativedelta(months=13))}).", "Ask for mandatory reconsideration", due))
    if mrn:
        due = mrn + relativedelta(months=1)
        out.append((f"Benefits appeal: Mandatory Reconsideration Notice dated {fmt(mrn)} → appeal must reach the tribunal by "
                    f"{fmt(due)} (late appeals with reasons up to {fmt(mrn + relativedelta(months=13))}).",
                    "Benefit appeal (SSCS1) deadline", due))
    return out


def _divorce(c) -> List[Item]:
    app = _d(c.get("application_date"))
    if not app:
        return []
    j = (c.get("jurisdiction") or "").lower()
    if j.startswith("scot") or j.startswith("northern"):
        return [("Divorce timings in Scotland and Northern Ireland follow different rules from England & Wales — the app does "
                 "not calculate them; check with the court or a family solicitor.", None, None)]
    co = app + timedelta(weeks=20)
    fo = co + timedelta(weeks=6, days=1)
    reminder = "Earliest date to apply for divorce conditional order" if j in ("england", "wales") else None
    return [(f"Divorce (England & Wales): application issued {fmt(app)} → earliest conditional order application "
             f"{fmt(co)} (20 weeks); earliest final order about {fmt(fo)} (6 weeks and 1 day after the conditional order is made, "
             "so later if the conditional order takes longer).", reminder, co if reminder else None)]


def _cpr_due(d: date) -> date:
    """CPR 2.8(5): if the period ends on a day the court office is closed, filing on the next open day is in time."""
    hols = bank_holidays("england")
    while d.weekday() >= 5 or d in hols:
        d += timedelta(days=1)
    return d


def _court_claim(c) -> List[Item]:
    """England & Wales Part 7 claim: deemed service CPR 6.14 (claim form: 2nd business day after posting/leaving/sending)
    and 6.26 (particulars served separately by first-class post: 2nd day after posting, or next business day).
    Acknowledgment of service or defence within 14 days after service of the particulars (CPR 9.2, 10.3(1));
    defence within 28 days after service of the particulars if an acknowledgment is filed (CPR 15.4(1)); parties may agree
    up to 28 more days (CPR 15.5). Exact dates only when the service facts are known."""
    j = (c.get("jurisdiction") or "").lower()
    if j.startswith("scot"):
        return [("Scotland (simple procedure / sheriff court): the court sets the response deadline in the timetable sent with "
                 "the claim — the app does not calculate it. Act on the 'last date for response' on the papers, today if possible.",
                 None, None)]
    if j.startswith("northern"):
        return [("Northern Ireland: county court and small claims response times follow NI court rules and the papers — the app "
                 "does not calculate them. Check the date on the civil bill or claim notice and get advice promptly.", None, None)]
    if _unknown(j):
        return [("Court claim: the UK nation is not confirmed and court rules differ (England & Wales, Scotland and Northern "
                 "Ireland each have their own) — no exact response date can be given until it is.", None, None)]
    rule = ("Rule (CPR 9–15): file an acknowledgment of service or a defence within 14 days after service of the particulars "
            "of claim; if you acknowledge service in time, the defence is due 28 days after service of the particulars (the "
            "claimant can agree up to 28 days more, CPR 15.5). If nothing is filed, the claimant can ask for judgment in default.")
    if str(c.get("outside_uk")).lower() == "true" or str(c.get("claim_part")) == "8" or \
            str(c.get("particulars_to_follow")).lower() == "true":
        why = ("the claim was served outside the UK" if str(c.get("outside_uk")).lower() == "true" else
               "it is a Part 8 claim (different response rules)" if str(c.get("claim_part")) == "8" else
               "the particulars of claim are to follow — time runs from when they are served")
        return [(f"England & Wales court claim: the app cannot confirm a date because {why}. {rule}", None, None)]
    served = _d(c.get("service_date"))
    posted = _d(c.get("posted_date"))
    sep = str(c.get("particulars_separate")).lower() == "true"
    if not served and posted and not sep:
        served = _working_days(posted, 2)  # CPR 6.14: second business day after the step
    elif not served and posted and sep:
        served = _cpr_due(posted + timedelta(days=2))  # CPR 6.26 first-class post
    if served:
        aos, dfc = _cpr_due(served + timedelta(days=14)), _cpr_due(served + timedelta(days=28))
        basis = "date of service stated on the court papers" if c.get("service_date") else f"posted/sent {fmt(posted)}"
        out = [(f"England & Wales court claim — deemed served {fmt(served)} ({basis}). Acknowledgment of service (or defence/"
                f"admission) by {fmt(aos)}. If you acknowledge service in time, defence by {fmt(dfc)}. Dates move to the next "
                "court working day only when the last day is a weekend or bank holiday (CPR 2.8). Check the response pack.",
                "Court claim: acknowledge or defend by", aos)]
        if str(c.get("aos_filed")).lower() == "true":
            out.append((f"Acknowledgment filed: defence due {fmt(dfc)}.", "Court claim: defence due", dfc))
        return out
    issued, got = _d(c.get("issue_date")), _d(c.get("received_date"))
    seen = f"issued {fmt(issued)}" if issued else f"received {fmt(got)}" if got else "received"
    return [(f"England & Wales court claim {seen}: the response deadline runs from the date of SERVICE, which the rules "
             "deem from the date the claim was posted or sent (not the issue date, and not necessarily the day it arrived). "
             "The app cannot confirm an exact date until you give the date of service shown on the court's notice of issue, "
             f"or the date it was posted and how. {rule} Treat this as urgent and respond as early as you can.", None, None)]


def _parking(c) -> List[Item]:
    """Council PCNs (England & Wales TMA 2004 regs; Scotland): reduced rate within 14 days of service (21 days for postal/camera
    PCNs in England & Wales); formal representations within 28 days of a Notice to Owner. Private 'parking charges' are contractual."""
    nd = _d(c.get("notice_date"))
    if not nd:
        return []
    issuer, served = (c.get("issuer") or "unknown").lower(), (c.get("served") or "unknown").lower()
    j = (c.get("jurisdiction") or "").lower()
    if issuer != "council":
        what = "a private parking charge" if issuer == "private" else ("it is not clear whether this is a council PCN or a "
                                                                      "private parking charge — check who issued it")
        keeper = (" Keeper liability: in England and Wales the registered keeper can only be pursued if the operator met the "
                  "Protection of Freedoms Act 2012 Sch.4 conditions — for a postal Notice to Keeper, it must be delivered within "
                  "14 days beginning with the day after the parking ended (para 9(5); presumed delivered on the second working day "
                  "after posting)." if not (j.startswith("scot") or j.startswith("northern")) else
                  " Keeper liability under the Protection of Freedoms Act 2012 does not apply in "
                  f"{'Scotland' if j.startswith('scot') else 'Northern Ireland'}, so the operator generally has to show who was "
                  "driving.")
        return [(f"Parking notice dated {fmt(nd)}: {what}. A private charge is not a fine: appeal to the operator first within "
                 "the period printed on the notice (operators' codes usually allow 28 days); if rejected, the independent appeal "
                 "is POPLA (BPA members) or the IAS (IPC members), usually within 28 days of the rejection. Any early-payment "
                 "discount is set by the operator — the app will not calculate a date; use the dates printed on the notice."
                 + keeper, None, None)]
    if _unknown(j):
        return [(f"Council penalty charge notice dated {fmt(nd)}: the discount and challenge periods depend on the UK nation and "
                 "how it was served — confirm these; the dates on the notice apply.", None, None)]
    if j.startswith("northern"):
        last = nd + timedelta(days=13)
        return [(f"Northern Ireland PCN dated {fmt(nd)}: the 50% discount applies if paid within 14 days (nidirect) — SAFE "
                 f"WORKING DATE {fmt(last)} (check the date on the PCN). A challenge received within 14 days keeps the discount "
                 "open while it is considered. If unpaid after 28 days a Notice to Owner is issued; if representations are "
                 "rejected, appeal to the Northern Ireland Traffic Penalty Tribunal within 28 days.",
                 "Parking PCN discount ends (safe date)", last)]
    appeal = (" If representations are rejected, appeal to the First-tier Tribunal for Scotland (General Regulatory Chamber) "
              "within 28 days of the Notice of Rejection." if j.startswith("scot") else
              " If representations are rejected, appeal to the independent tribunal (London Tribunals in London, otherwise the "
              "Traffic Penalty Tribunal) within 28 days of the Notice of Rejection.")
    if j.startswith("scot"):
        last = nd + timedelta(days=13)
        return [(f"Council PCN (Scotland) dated {fmt(nd)}: 14 days to pay at the discounted rate — SAFE WORKING DATE "
                 f"{fmt(last)} (check the date on the PCN; challenging in that period does not stop you contesting it). If unpaid "
                 "after 28 days the council issues a Notice to Owner, and representations must then be made." + appeal,
                 "Parking PCN discount ends (safe date)", last)]
    if served == "windscreen":
        last = nd + timedelta(days=13)
        return [(f"Council PCN fixed to the vehicle on {fmt(nd)}: the reduced (50%) rate is available for 14 days beginning with "
                 f"that date — SAFE WORKING DATE {fmt(last)}. An informal challenge made in that period usually keeps the "
                 "discount open; formal representations are made within 28 days of any Notice to Owner." + appeal,
                 "Parking PCN discount ends (safe date)", last)]
    if served == "post" and not j.startswith("scot"):
        last = nd + timedelta(days=20)
        return [(f"Council PCN sent by post, dated {fmt(nd)}: the reduced rate is available for 21 days beginning with the date of "
                 f"service, which is after the date on the notice — SAFE WORKING DATE {fmt(last)}. Representations: within 28 days "
                 "of service." + appeal, "Parking PCN discount ends (safe date)", last)]
    win, post = nd + timedelta(days=13), nd + timedelta(days=20)
    return [(f"Council PCN dated {fmt(nd)}, service method not given: if it was fixed to the vehicle or handed over, the "
             f"reduced (50%) rate ran for 14 days beginning with that date — SAFE WORKING DATE {fmt(win)}; if it was sent by post "
             "(camera/CCTV), the 21 days run from the date of service, which is later than the date on the notice"
             f" — at least until {fmt(post)}. Check how it arrived. Formal "
             "representations are made within 28 days of a Notice to Owner (or of service of a postal PCN)." + appeal
             + (f" ALREADY PASSED on the 'fixed to the vehicle' timing (today is {fmt(datetime.now(UK).date())}) — say so plainly; "
                "the discount may also have ended if it was posted." if datetime.now(UK).date() > win else ""), None, None)]


def _consumer(c) -> List[Item]:
    """Consumer Rights Act 2015 s.22 (30-day short-term right to reject) and Consumer Contracts Regulations 2013 reg 30-31
    (14-day cancellation for online/distance contracts) — UK-wide."""
    kind = (c.get("kind") or "").lower()
    got, made = _d(c.get("delivery_date")), _d(c.get("contract_date"))
    if kind == "faulty_goods" and got:
        end = got + timedelta(days=30)
        return [(f"Faulty goods delivered {fmt(got)}: short-term right to reject for a full refund within 30 days → by {fmt(end)} "
                 "(shorter for perishable goods). After that you can still ask for a repair or replacement.",
                 "Last day to reject faulty goods", end)]
    if kind == "online_cancel" and got:
        end = got + timedelta(days=14)
        return [(f"Online/distance purchase delivered {fmt(got)}: 14-day cancellation period starting the day after delivery → "
                 f"tell the seller by {fmt(end)}. Some items are excluded (e.g. personalised or sealed hygiene goods once opened); "
                 "if the seller did not give cancellation information, the period can be extended.", "Last day to cancel online order", end)]
    if kind == "service_cancel" and made:
        end = made + timedelta(days=14)
        return [(f"Service agreed online/at a distance on {fmt(made)}: 14-day cancellation period starting the day after → by "
                 f"{fmt(end)}. If you asked for the service to start sooner you may have to pay for what was provided.",
                 "Last day to cancel service", end)]
    return [("Consumer deadline: the app needs the type of problem (faulty goods, cancelling an online order or a service) and "
             "the delivery or contract date to calculate it.", None, None)]


CALCS = {"employment_tribunal": _et, "citizenship_after_ilr": _citizenship, "ilr_eligibility": _ilr,
         "visa_expiry": _visa, "tenancy_notice": _tenancy_notice, "section8_notice": _tenancy_notice,
         "deposit_protection": _deposit, "limitation": _limitation, "benefit_challenge": _benefit, "divorce": _divorce,
         "court_claim": _court_claim, "parking_notice": _parking, "consumer_purchase": _consumer}

EXTRACT_SYSTEM = """Extract dated legal events from the user's message (and recent context) so software can calculate deadlines.
Resolve relative dates ("last Friday", "next week", "3 weeks ago") using TODAY. Only include items where a date is stated or clearly implied.
Follow-up questions: if the MESSAGE asks about a deadline, time limit or date for a matter whose date the customer gave in RECENT CONTEXT (e.g. "what is my ACAS deadline?" after giving a dismissal date), include that item using the date from RECENT CONTEXT.
jurisdiction is one of england|wales|scotland|northern_ireland|unknown — the nation where the matter is (property / workplace /
court). Use APP JURISDICTION if it is not "unknown"; otherwise use only what the user clearly states; if unclear use "unknown".
Never guess a date that is not stated or clearly implied — leave the item out instead.
Add "approx": true to an item when its trigger date was worked out from a relative or vague phrase ("3 weeks ago", "last month",
"in August") rather than stated as a calendar date; otherwise "approx": false.
Each date field must come from the customer's words about THAT event: acas_date only if they say they contacted/notified
ACAS (or the LRA) and when; certificate_date only if they mention the certificate and its date; mrn_date only for a mandatory
reconsideration notice. Never copy the dismissal/decision/notice date into another field — use null.
Reply ONLY with JSON: {"calcs": [ ... ]} — empty list if none. Allowed items:
{"type":"employment_tribunal","event_date":"YYYY-MM-DD","acas_date":"YYYY-MM-DD|null","certificate_date":"YYYY-MM-DD|null","claim_type":"unfair_dismissal|wages|discrimination|breach_of_contract|redundancy_pay|equal_pay|whistleblowing|unknown","jurisdiction":"...","dismissed":true|false,"termination_date":"YYYY-MM-DD|null","interim_relief":"whistleblowing|health_safety_rep|trade_union|possible|none"}
(One item per dismissal: do NOT add a second employment_tribunal item for the same dismissal date just because several claims are possible — use claim_type "unknown". interim_relief: "whistleblowing" if the customer links the dismissal to reporting wrongdoing/safety/accidents; "health_safety_rep" only if they say they were a designated safety person or representative; "possible" if unclear; "none" if unrelated. termination_date = the effective date their employment ended, if stated.)
(claim_type only if the customer's facts clearly point to one claim; several possible claims or unclear → "unknown". Add one item per clearly different claim type if they have different trigger dates)
{"type":"citizenship_after_ilr","ilr_date":"YYYY-MM-DD","married_to_british":true|false}
{"type":"ilr_eligibility","route_start_date":"YYYY-MM-DD","qualifying_years":5|10}
{"type":"visa_expiry","expiry_date":"YYYY-MM-DD"}
{"type":"tenancy_notice","served_date":"YYYY-MM-DD","ground":"1|1A|8|null","tenancy_start_date":"YYYY-MM-DD|null","jurisdiction":"..."}
(tenancy_notice only for a formal written notice the customer says was actually served. A threat to evict, a verbal or text demand to leave, "without notice", or a notice the customer says is invalid or disputed is NOT a served notice — leave it out.)
{"type":"deposit_protection","paid_date":"YYYY-MM-DD","tenancy_start_date":"YYYY-MM-DD|null","jurisdiction":"..."}
{"type":"limitation","event_date":"YYYY-MM-DD","claim_kind":"contract|debt|personal_injury","jurisdiction":"..."}
{"type":"benefit_challenge","decision_date":"YYYY-MM-DD|null","mrn_date":"YYYY-MM-DD|null","jurisdiction":"...","scottish_benefit":true|false}
(scottish_benefit = true only for Social Security Scotland benefits such as Adult Disability Payment, Child Disability Payment, Scottish Child Payment, or a "PIP-style" disability benefit for someone living in Scotland)
{"type":"divorce","application_date":"YYYY-MM-DD"}
{"type":"court_claim","issue_date":"YYYY-MM-DD|null","received_date":"YYYY-MM-DD|null","service_date":"YYYY-MM-DD|null","posted_date":"YYYY-MM-DD|null","particulars_separate":true|false|null,"particulars_to_follow":true|false|null,"aos_filed":true|false|null,"claim_part":"7|8|null","outside_uk":true|false|null,"jurisdiction":"..."}
(service_date only if the customer quotes a date of service / "deemed served" date from the court papers; posted_date = date the claim was posted or sent; received_date = when it arrived)
{"type":"parking_notice","notice_date":"YYYY-MM-DD","issuer":"council|private|unknown","served":"windscreen|post|unknown","jurisdiction":"..."}
{"type":"consumer_purchase","kind":"faulty_goods|online_cancel|service_cancel","delivery_date":"YYYY-MM-DD|null","contract_date":"YYYY-MM-DD|null"}"""


REVIEW_KINDS = {"court_claim": "court procedural deadline", "employment_tribunal": "tribunal limitation date"}
_REL = re.compile(r"\b(?:(a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d{1,3})\s+(day|week|month|year)s?"
                  r"\s+ago|yesterday|last (week|month))\b", re.I)
_NUM = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
        "ten": 10, "eleven": 11, "twelve": 12}


_NON_UK = re.compile(r"\b(jersey|guernsey|alderney|sark|isle of man|manx|gibraltar|channel islands)\b", re.I)
_IR_Q = re.compile(r"whistle-?blow|protected disclosure|reported (?:a |the |an )?(?:safety|accident|fraud|wrongdoing|breach|hazard|"
                   r"injur)|safety rep|raised (?:a |my )?(?:safety )?concern|health (?:and|&) safety", re.I)
_DISMISS_Q = re.compile(r"dismiss|sacked|fired\b|terminat|let go|lost my job", re.I)


def relative_dates(text: str, today: date) -> List[str]:
    """Deterministic reading of 'N weeks ago' style phrases (approximate — the customer should confirm the exact date)."""
    out = []
    for m in _REL.finditer(text or ""):
        w = m.group(0).lower()
        if w == "yesterday":
            out.append(f"'yesterday' = {fmt(today - timedelta(days=1))}")
            continue
        if m.group(3):
            span = {"week": (timedelta(days=13), timedelta(days=7)), "month": None}[m.group(3).lower()]
            if span:
                out.append(f"'{w}' ≈ between {fmt(today - span[0])} and {fmt(today - span[1])}")
            else:
                last = today.replace(day=1) - timedelta(days=1)
                out.append(f"'{w}' ≈ between {fmt(last.replace(day=1))} and {fmt(last)}")
            continue
        n, unit = _NUM.get(m.group(1).lower()) or int(m.group(1)), m.group(2).lower()
        exact = today - {"day": relativedelta(days=n), "week": relativedelta(weeks=n), "month": relativedelta(months=n),
                         "year": relativedelta(years=n)}[unit]
        slack = {"day": 0, "week": 3, "month": 7, "year": 30}[unit]
        out.append(f"'{w}' ≈ {fmt(exact)}" + (f" (could be a few days either side, {fmt(exact - timedelta(days=slack))} to "
                                             f"{fmt(exact + timedelta(days=slack))})" if slack else ""))
    return list(dict.fromkeys(out))[:4]


def annotate(kind: str, items: List[Item], today: date, approx: bool) -> List[Item]:
    out = []
    for text, title, d in items:
        if d and d < today:
            text += (f" ALREADY PASSED: this date was {(today - d).days} day(s) ago (today is {fmt(today)}). Say so plainly — "
                     "do not present it as a future deadline — and explain what may still be possible"
                     + (" (a tribunal can sometimes accept a late claim — 'not reasonably practicable' for unfair dismissal, "
                        "'just and equitable' for discrimination — never say the claim is definitely out of time; contact "
                        "ACAS/LRA and get advice urgently)" if kind == "employment_tribunal" else
                        " (the full charge now applies unless the council re-offers the discount; challenge rights may remain)"
                        if kind == "parking_notice" else "") + ".")
        elif d and (d - today).days <= 7:
            text += f" URGENT: only {(d - today).days} day(s) left (today is {fmt(today)}) — say this prominently."
        if approx and d:
            text += (" PROVISIONAL: this is based on an APPROXIMATE date worked out from the customer's wording. Say "
                     "prominently that the date is provisional, ask for the exact date, and do not present it as a confirmed deadline.")
        if d and title and (approx or "nation of the workplace not confirmed" in text) and "estimate" not in title:
            title += " — estimate, check"
        if kind in REVIEW_KINDS and d:
            text += (f" INDEPENDENT CHECK: this is a high-risk {REVIEW_KINDS[kind]} worked out by the app — tell the customer to "
                     "have it confirmed by the court/tribunal, Acas/LRA, or a solicitor or adviser before relying on it.")
        out.append((text, title, d))
    return out


# Notices the customer disputes or that may not be valid: the period is explained but never offered as a firm deadline.
_DISPUTED = re.compile(r"without (?:any |proper |a |giving )?notice|verbal(?:ly)?|told me to (?:leave|get out)|text(?:ed)? me|"
                       r"text message|whatsapp|invalid|not valid|isn'?t valid|disput\w*|no proper notice|threat\w* to evict|"
                       r"(?:illegal|unlawful)(?:ly)? evict|change (?:the )?locks", re.I)
_NOTICE_TYPES = {"tenancy_notice", "section8_notice"}
_DISPUTED_NOTE = (" DISPUTED OR POSSIBLY INVALID NOTICE: the customer's facts suggest this notice may not have been validly "
                  "served or is disputed. Explain what a valid notice would require and that this date only applies if the notice "
                  "is valid; do not present it as a deadline the customer must meet.")


def compute_annotated(calcs: list, today: date, disputed: bool = False) -> List[Item]:
    items: List[Item] = []
    for c in calcs[:6]:
        fn = CALCS.get((c or {}).get("type"))
        if fn:
            try:
                got = annotate(c["type"], fn(c), today, str(c.get("approx")).lower() == "true")
                if disputed and c["type"] in _NOTICE_TYPES:
                    got = [(text + _DISPUTED_NOTE, None, None) for text, _, _ in got]  # no reminder card for a disputed notice
                items += got
            except Exception as e:
                logger.warning(f"deadline calc failed for {c}: {e!r}")
    return items


def compute(calcs: list) -> List[Item]:
    items: List[Item] = []
    for c in calcs[:6]:
        fn = CALCS.get((c or {}).get("type"))
        if fn:
            try:
                items += fn(c)
            except Exception as e:
                logger.warning(f"deadline calc failed for {c}: {e!r}")
    return items


async def build_deadlines(message: str, context: str, api_key: str, jurisdiction: Optional[str] = None):
    """Returns (prompt_block, [(title, date)] future reminder dates)."""
    if not _HINT_RE.search(message or ""):
        return "", []
    if not _DATE_RE.search(f"{context or ''}\n{message or ''}"):  # follow-ups may rely on a date the customer gave earlier
        return NO_CALC_BLOCK, []
    today = datetime.now(UK).date()
    import date_guard
    prompt = (f"TODAY: {today.isoformat()} ({fmt(today)})\nAPP JURISDICTION: {jurisdiction or 'unknown'}\n\n"
              f"RECENT CONTEXT:\n{(context or '')[-1500:]}\n\nMESSAGE:\n{message[:3000]}")
    try:
        for attempt in range(2):  # one corrective retry when every extracted date was rejected (e.g. TODAY copied in)
            chat = LlmChat(api_key=api_key, session_id=f"deadline-{uuid.uuid4()}", system_message=EXTRACT_SYSTEM) \
                .with_model("anthropic", "claude-haiku-4-5-20251001").with_params(max_tokens=500)
            raw = await chat.send_message(UserMessage(text=prompt if attempt == 0 else prompt + (
                "\n\nYour previous answer used a date the customer never gave. Use only dates written in the customer's "
                "words above (never TODAY unless they say it happened today).")))
            m = re.search(r"\{.*\}", raw or "", re.S)
            raw_calcs = json.loads(m.group(0)).get("calcs", []) if m else []
            for c in raw_calcs:  # dismissal: the relevant date is the effective date of termination (SI 2026/954 Sch.)
                if (c or {}).get("type") == "employment_tribunal" and c.get("termination_date") and (
                        not c.get("event_date") or
                        not date_guard.validate([dict(c)], f"{context or ''}\n{message}")[0]):
                    c["event_date"] = c["termination_date"]
            calcs, guard_notes = date_guard.validate(raw_calcs, f"{context or ''}\n{message}")
            if calcs or not raw_calcs:
                break
    except Exception as e:
        logger.warning(f"deadline extraction failed: {e!r}")
        return "", []
    facts = ("\nDATE SAFEGUARD (the app checked which dates the customer actually gave):\n- " + "\n- ".join(guard_notes) +
             "\n") if guard_notes else ""
    facts += ("Each date belongs only to the event it is stated for. Never say the customer contacted ACAS, received a "
              "certificate, appealed, asked for reconsideration or submitted a claim — or give a date for it — unless they "
              "said so. If an important date is missing or unclear, ask for it.\n")
    try:
        rel = relative_dates(message, today)
    except Exception as e:
        logger.warning(f"relative date reading failed: {e!r}")
        rel = []
    if rel:
        facts += ("RELATIVE DATES (approximate, worked out by the app from today's date): " + "; ".join(rel) +
                  ". Use these only as approximate dates and ask the customer for the exact date before relying on a deadline.\n")
    if _NON_UK.search(f"{context or ''}\n{message}"):  # UK rules only: Crown Dependencies etc. have their own law
        return NO_CALC_BLOCK + facts + ("OUTSIDE THE UK: the matter appears to be in a place with its own laws (for example "
                                        "Jersey, Guernsey, the Isle of Man or Gibraltar). The app has NOT calculated any date — "
                                        "UK time limits do not apply there; do not state any UK date as their deadline.\n"), []
    for c in calcs:  # backstop: a safety/wrongdoing report linked to a dismissal flags possible interim relief
        if (c or {}).get("type") == "employment_tribunal" and (c.get("interim_relief") in (None, "", "none")) and \
                _IR_Q.search(f"{context or ''}\n{message}") and _DISMISS_Q.search(message or ""):
            c["interim_relief"], c["dismissed"] = "possible", True
    disputed = bool(_DISPUTED.search(f"{context or ''}\n{message}"))
    items, seen = [], set()
    for it in compute_annotated(calcs, today, disputed):  # the same dismissal extracted twice must not produce duplicate cards
        key = (it[1], it[2]) if it[1] else it[0]
        if key not in seen:
            seen.add(key)
            items.append(it)
    if not items:
        return NO_CALC_BLOCK + facts, []
    block = ("\n\nEXACT DATES CALCULATED BY THE APP — use these dates exactly, do not recalculate or round them. "
             "Say they are based on the dates the user gave and that a regulated adviser should confirm. "
             "Nothing has been saved: the app will OFFER to add future dates to Reminders only after the customer confirms "
             "this is their real situation — do NOT say any reminder was saved or that emails will be sent. Keep the ACAS/LRA "
             "early-conciliation date separate from the tribunal claim deadline; for a dismissal, ask the customer to confirm "
             "the effective date of termination. Never reassure about time (e.g. 'you have plenty of time', 'no rush') — state "
             "the date and urge prompt action. Great Britain employment time limits end at 11:59pm UK time on the last day (Acas); "
             "never give 9am or any other time as a legal cut-off, and for other deadlines do not state a cut-off time:\n- " + "\n- ".join(i[0] for i in items) +
             "\nOnly the dates above are app-calculated. Any other deadline: explain the rule and what to check, "
             "but do not state a precise calendar date.\n" + facts)
    return block, [{"title": t, "due": d, "note": reminder_note(t)} for _, t, d in items if t and d and d >= today]


_PASSED_WORDS = re.compile(r"\b(?:deadline|time limit|date|period|discount|window|limit)\b[^.\n]{0,40}\b(?:has|have|had|already)?\s*"
                           r"(?:passed|expired|been missed|missed|ended|run out)\b|\bout of time\b|\btoo late\b|\blate claim\b|"
                           r"\balready passed\b", re.I)


def _date_in(answer: str, d: date) -> bool:
    a = re.sub(r"\s+", " ", answer or "")
    mon = d.strftime("%B")
    return bool(re.search(rf"\b0?{d.day}(?:st|nd|rd|th)?(?: of)? {mon},? {d.year}\b|\b{mon} 0?{d.day}(?:st|nd|rd|th)?,? {d.year}\b",
                          a, re.I)) or d.strftime("%d/%m/%Y") in a or f"{d.day}/{d.month}/{d.year}" in a


def ensure_dates(answer: str, items: list, block: str) -> Tuple[str, dict]:
    """App-calculated dates that the final answer dropped (or replaced) are restored in a short, clearly labelled section;
    an already-passed date the answer does not mention is flagged. Never adds a date the app did not calculate."""
    rep = {"restored": 0, "passed_flagged": False}
    if not block or "EXACT DATES CALCULATED BY THE APP" not in block:
        return answer, rep
    import lex_safety
    missing = [i for i in items or [] if i.get("due") and i.get("title") and not _date_in(answer, i["due"])]
    lines = [f"- {i['title']}: **{fmt(i['due'])}**" for i in missing[:4]]
    if "ALREADY PASSED" in block and not _PASSED_WORDS.search(answer or ""):
        lines.append("- One of the dates worked out from what you said has **already passed** — that does not always mean it "
                     "is too late; get advice urgently about what can still be done.")
        rep["passed_flagged"] = True
    if not lines:
        return answer, rep
    rep["restored"] = len(missing[:4])
    return lex_safety.insert_before_tail(answer, "**Dates worked out by the app** (from the dates you gave — not legally "
                                                 "confirmed; check them on your papers or with the court/tribunal, Acas/LRA or "
                                                 "an adviser before relying on them):\n" + "\n".join(lines)), rep


_FULL_DATE = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?(?: of)? (January|February|March|April|May|June|July|August|September|October|"
                        r"November|December),? (20\d\d)\b", re.I)
# A date presented as THE time limit: a deadline word shortly before it, and not a rule or commencement date
_LIMIT_BEFORE = re.compile(r"(deadline|time limit|limit|latest date|ends?|expires?|no later than|protective date|safe date|"
                           r"\bby|must (?:be )?(?:start|started|issue|issued|file|filed|lodge|lodged|submit|submitted)(?: \w+){0,4} (?:by|on))"
                           r"[^.\n]{0,45}$", re.I)
_RULE_BEFORE = re.compile(r"(on or after|on or before the|before|after|from|since|in force|commenc\w*|introduced|changed? on|"
                          r"applies? (?:to|where|from)|effective)\s*(?:the\s+)?$", re.I)


def flag_conflicts(answer: str, items: list, customer_text: str = "") -> Tuple[str, dict]:
    """Any area of law: a date the answer presents as a time limit that differs from the app's own calculation is shown
    side by side, so the customer never meets two silently conflicting deadlines."""
    rep = {"conflicts": 0}
    calc = [i for i in items or [] if i.get("due") and i.get("title")]
    if not calc:
        return answer, rep
    known = {_d(i["due"]) for i in calc}
    for m in _FULL_DATE.finditer(customer_text or ""):
        try:
            known.add(datetime.strptime(" ".join(m.groups()), "%d %B %Y").date())
        except ValueError:
            pass
    odd, today = [], date.today()
    for sent in re.split(r"(?<=[.!?\n])\s+", answer or ""):
        for m in _FULL_DATE.finditer(sent):
            pre = re.sub(r"\*+", "", sent[:m.start()])
            pre = re.sub(r"\b(mon|tues|wednes|thurs|fri|satur|sun)day,?\s*$", "", pre, flags=re.I)
            if _RULE_BEFORE.search(pre) or not _LIMIT_BEFORE.search(pre):
                continue
            try:
                d = datetime.strptime(" ".join(m.groups()), "%d %B %Y").date()
            except ValueError:
                continue
            if d >= today and d not in known and d not in odd:
                odd.append(d)
    if not odd:
        return answer, rep
    rep["conflicts"] = len(odd)
    import lex_safety
    calc_txt = "; ".join(f"{i['title']}: **{fmt(_d(i['due']))}**" for i in calc[:3])
    note = (f"**Date check — please read before relying on any date:** the answer above also mentions "
            f"{', '.join(fmt(d) for d in odd[:3])} in connection with a time limit, which differs from the app's own "
            f"calculation ({calc_txt}). The app's date follows the rule and commencement date stated in the deadline card. "
            "Until it is confirmed, act by whichever date is earlier and check with Acas/LRA, the court or tribunal, or an "
            "adviser — especially if any date you gave me might be different.")
    return lex_safety.insert_before_tail(answer, note), rep


_ET_Q = re.compile(r"\b(employ\w*|dismiss\w*|sacked|fired|redundan\w*|tribunal|acas|wages?|holiday pay|discriminat\w*|"
                   r"pregnan\w*|maternity|harass\w*|victimis\w*)\b", re.I)
_EMP_CTX = re.compile(r"\b(employ\w*|job|work(?:place|ing|ed)?|boss|manager|colleague|dismiss\w*|sacked|fired|redundan\w*|"
                      r"acas|employment tribunal|wages?|salary|holiday pay|payslip|contract of employment|HR|my (?:hours|shifts|rota))\b", re.I)
_SERIES_Q = re.compile(r"\b(wages?|holiday pay|deduct\w*|not paid|hasn'?t paid|unpaid|underpaid)\b", re.I)
_CONT_Q = re.compile(r"\b(discriminat\w*|pregnan\w*|maternity|harass\w*|victimis\w*|treated|bullied)\b", re.I)


ET_RULE_NOTE = ("\n\n[VERIFIED BY THE APP on legislation.gov.uk — Great Britain employment tribunal time limits: for most claims "
                "(including unfair dismissal, discrimination and unlawful deductions) the limit is 6 months less one day where "
                "the relevant date is on or after 1 October 2026 (Employment Rights Act 2025 s.152 and Sch.12, in force under "
                "SI 2026/954; transitional rule SI 2026/954 reg.4), and 3 months less one day where it is before 1 October 2026. "
                "For unfair dismissal the relevant date is the effective date of termination. Acas guidance gives 3 months less one "
                "day for problems before 1 October 2026 and 6 months less one day on or after it — a page, snippet or earlier note "
                "showing only '3 months' describes the earlier rule. Acas early conciliation must start "
                "within the limit and can extend it. Northern Ireland is unchanged (3 months, LRA). State this as established law; "
                "do not say the change, its commencement or its transitional rule is unverified, and do not add caveats such as "
                "'not reviewed by a lawyer', 'interpretation not independently verified' or 'I worked out the date myself' to "
                "this rule or to a date the app calculated from it. Keep caveats only for what genuinely remains open: facts the "
                "customer must confirm (e.g. the effective date of termination), the claim type, and claim-specific exceptions "
                "(a series of deductions, conduct over a period, a different claim with its own limit). If the customer has not "
                "given the relevant date, ask for it instead of giving a date.]")

# Rules the app itself has verified (legislation.gov.uk + Acas); claims resting only on them are not treated as unverified.
VERIFIED_RULES = {
    "gb_et_time_limits": {
        "acts": {("employment rights act", "2025")}, "sis": ("2026/954", "2026/1293"), "months": {3, 6},
        "topic": re.compile(r"time limit|months? less one day|tribunal|\bacas\b|early conciliation|transitional|commencement|"
                            r"deadline|SI 2026/954|Employment Rights Act 2025", re.I)},
}


def et_rule_note(message: str, nation: Optional[str]) -> str:
    """Same verified rule the deadline calculator uses, given to Lex for any GB employment-tribunal question."""
    if nation == "northern_ireland" or _NON_UK.search(message or "") or not _ET_Q.search(message or "") \
            or not _EMP_CTX.search(message or ""):
        return ""
    return ET_RULE_NOTE


def verified_rule_ids(message: str, nation: Optional[str]) -> List[str]:
    return ["gb_et_time_limits"] if et_rule_note(message, nation) else []


def verified_context(rule_ids: List[str], items: list) -> str:
    """For the reviewing/editing passes: the verified rules and app-calculated dates the draft was written from."""
    out = ""
    if "gb_et_time_limits" in (rule_ids or []):
        out += ("RULES VERIFIED BY THE APP (confirmed current law — do not flag, question or caveat them as unverified; "
                "findings may still concern facts, claim type or claim-specific exceptions):" + ET_RULE_NOTE + "\n")
    calc = [i for i in items or [] if i.get("due") and i.get("title")]
    if calc:
        out += ("APP-CALCULATED DATES (from the verified rule and the customer's own dates — do not replace them with "
                "another date): " + "; ".join(f"{i['title']}: {fmt(_d(i['due']))}" for i in calc[:4]) + "\n")
    return out + ("\n" if out else "")


_MONTHS_N = re.compile(r"\b(\d{1,2}|one|two|three|four|five|six|nine|twelve)[- ]months?\b", re.I)
_WORD_N = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "nine": 9, "twelve": 12}


def _rule_refs(text: str, rule: dict) -> Tuple[bool, bool]:
    """(mentions the rule's own instruments, names any other Act)."""
    import legal_sources
    refs = legal_sources.extract_refs(text)
    own = any(((r.get("act") or "").lower(), str(r.get("year") or "")) in rule["acts"] for r in refs) or \
        any(si in text for si in rule["sis"])
    other = any(((r.get("act") or "").lower(), str(r.get("year") or "")) not in rule["acts"] for r in refs)
    return own, other


def claim_rests_on_verified(unit: str, rule_ids: List[str]) -> bool:
    """A labelled claim citing a verified rule's own instruments, stating only that rule's periods."""
    months = {int(m) if m.isdigit() else _WORD_N[m.lower()] for m in _MONTHS_N.findall(unit or "")}
    for rid in rule_ids or []:
        rule = VERIFIED_RULES.get(rid)
        if rule and _rule_refs(unit, rule)[0] and months <= rule["months"]:
            return True
    return False


_HEDGE = re.compile(
    r"not (?:yet )?(?:been )?reviewed by a lawyer|(?:have|has) not (?:yet )?(?:been )?independently verified|"
    r"haven'?t independently verified|interpretation (?:has )?not (?:been )?(?:independently )?verified|"
    r"I worked out (?:the|this) date myself|"
    r"(?:transitional|commencement) (?:rules?|provisions?|arrangements?) (?:are|is|remain) (?:still )?(?:unconfirmed|uncertain|"
    r"unclear|unverified|not (?:yet )?(?:confirmed|verified|clear))|"
    r"(?:transitional|commencement) (?:rules?|provisions?|arrangements?) (?:have|has) not (?:yet )?been (?:confirmed|verified|checked)|"
    r"(?:transitional|commencement) (?:rules?|provisions?|arrangements?) (?:could|can)(?:not|n't| not) be (?:confirmed|verified|checked)|"
    r"(?:could not|couldn'?t|cannot|can'?t|was unable to|(?:have|has) not been able to|haven'?t been able to) (?:fully )?"
    r"(?:verify|confirm|check) (?:the |how the |whether the )?(?:transitional|commencement)", re.I)


def drop_verified_hedges(answer: str, rule_ids: List[str]) -> Tuple[str, int]:
    """Removes sentences casting doubt on a rule the app has verified. Kept: any sentence naming another Act, and lines
    not about that rule — so genuine uncertainty (facts, other provisions, exceptions) is untouched."""
    rules = [VERIFIED_RULES[r] for r in rule_ids or [] if r in VERIFIED_RULES]
    if not rules or not answer:
        return answer, 0
    out, n = [], 0
    for line in answer.split("\n"):
        if not _HEDGE.search(line) or not any(r["topic"].search(line) for r in rules):
            out.append(line)
            continue
        pre = re.match(r"\s*(?:(?:[-*•]|\d+\.)\s+)?(?:\*\*[^*\n]+\*\*:?\s*)?", line).group(0)
        kept = []
        for sent in re.split(r"(?<=[.!?])\s+", line[len(pre):]):
            if _HEDGE.search(sent) and not any(_rule_refs(sent, r)[1] for r in rules):
                n += 1
                continue
            kept.append(sent)
        if kept:
            out.append(pre + " ".join(kept))
    return "\n".join(out), n


def ensure_et_points(answer: str, message: str, nation: Optional[str], calculated: bool = False) -> Tuple[str, dict]:
    """Deterministic completeness check for GB employment-tribunal time limits: adds only the official-source points the
    answer left out (date-of-act rule, series of deductions, continuing conduct). Never adds a calendar date."""
    rep = {"added": []}
    if nation == "northern_ireland" or _NON_UK.search(message or "") or not _ET_Q.search(message or "") or \
            not _EMP_CTX.search(message or "") or \
            not re.search(r"\btribunal\b|time limit", answer or "", re.I):
        return answer, rep
    a, pts = answer or "", []
    six, three = re.search(r"\b(6|six) months\b", a, re.I), re.search(r"\b(3|three) months\b", a, re.I)
    if not ((six and three) or (calculated and (six or three))):  # an app-calculated date already applies the right limit
        pts.append(("date_of_act", "The limit depends on the date of the act: on or after 1 October 2026 most claims have 6 months "
                    "less one day; before that, 3 months less one day (Employment Rights Act 2025 Sch.12; SI 2026/954)."))
    if _SERIES_Q.search(message) and not re.search(r"last (?:deduction|payment|underpayment)|series of deductions", a, re.I):
        pts.append(("series", "For unpaid wages or holiday pay that form a series of deductions, time usually runs from the LAST "
                    "deduction in the series (Employment Rights Act 1996 s.23(3))."))
    if _CONT_Q.search(message) and not re.search(r"end of (?:the|that) period|continuing (?:act|conduct|discrimination)|"
                                                 r"extending over a period", a, re.I):
        pts.append(("continuing", "If the treatment continued over a period, time usually runs from the END of that period "
                    "(Equality Act 2010 s.123(3)) — so earlier incidents may still be in time."))
    if not pts:
        return answer, rep
    import lex_safety
    rep["added"] = [k for k, _ in pts]
    return lex_safety.insert_before_tail(answer, "**Time-limit points that may apply to your claim** (official sources — "
                                                 "check with Acas or an adviser whether they apply to you):\n" +
                                         "\n".join(f"- {t}" for _, t in pts)), rep


ET_NOTE = ("Based on the dismissal date you gave — confirm your effective date of termination (on your dismissal letter or "
           "payslip). Starting ACAS Early Conciliation (LRA in Northern Ireland) in time extends the tribunal claim deadline; "
           "recalculate once you have the certificate. Check with a regulated adviser.")


def reminder_note(title: str) -> str:
    if re.search(r"ACAS|LRA|ET1|tribunal", title or ""):
        return ET_NOTE
    return "Worked out by Lex from the dates you gave. Check with a regulated adviser."


NO_CALC_BLOCK = (
    "\n\nDEADLINES — NO APP-CALCULATED DATE THIS TURN: the app could not calculate an exact deadline (the triggering date, "
    "the UK nation or the type of deadline is missing or not supported). Do NOT state a precise calendar deadline. "
    "Explain the rule in general terms (e.g. '3 months less one day from the dismissal'), say exactly which facts are needed "
    "(e.g. the date the notice or claim form was received, how it was served, the date on the decision letter, the UK nation), "
    "and tell the customer to check the date on their papers or with the court/tribunal/adviser. Court papers usually state "
    "the response deadline — tell them to act on that. You MUST still state the applicable time-limit rule for each "
    "likely claim or step (the period, what it runs from, and the main exceptions for their UK nation — e.g. employment "
    "tribunal limits depend on the date of the act and the claim type, continuing conduct runs from its end, a series of "
    "deductions from the last one) using any official-source rules provided above. Leaving out the time limit is an error.\n")


def reminder_due_iso(d: date) -> str:
    return datetime(d.year, d.month, d.day, 9, 0, tzinfo=UK).isoformat()


def deadline_iso(d: date) -> str:
    """Legal deadline = end of the last day, UK local time (GMT or BST as applicable)."""
    return datetime(d.year, d.month, d.day, 23, 59, tzinfo=UK).isoformat()


ACAS_TL_URL = "https://www.acas.org.uk/employment-tribunal-time-limits"


def deadline_label(d: date, title: str) -> dict:
    """What the customer is shown about the cut-off time. Only GB employment limits have an authoritative 11:59pm
    (Acas: the time limit 'ends at 11:59pm' on the last day); everything else is labelled as needing confirmation."""
    day = datetime(d.year, d.month, d.day, 23, 59, tzinfo=UK)
    when = f"{fmt(d)}"
    gb_et = bool(re.search(r"ACAS|ET1", title or "")) and not re.search(r"LRA|Industrial", title or "")
    if gb_et and "ACAS" in title and "ET1" not in title:
        basis = ("Legal deadline: the time limit ends at 11:59pm UK time on this day (Acas guidance). Notifying Acas online "
                 "can be done at any time; the Acas phone line is only open during its opening hours, so do not leave it "
                 "to the last day.")
    elif gb_et:
        basis = ("Legal deadline: the time limit ends at 11:59pm UK time on this day (Acas guidance), unless Early "
                 "Conciliation has extended it. Submit the ET1 online well before then.")
    else:
        basis = ("Legal deadline date only — the exact cut-off time has not been confirmed. Check the time on your papers or "
                 "with the court, tribunal or office, and act well before the day.")
    return {"deadline_label": f"{when}, 11:59pm UK time ({day.tzname()})" if gb_et else f"{when} — cut-off time to be confirmed",
            "deadline_time_confirmed": gb_et, "deadline_basis": basis,
            "deadline_source": ACAS_TL_URL if gb_et else "",
            "reminder_schedule": "Reminder emails at 8am UK time, 7, 3 and 1 days before"}
