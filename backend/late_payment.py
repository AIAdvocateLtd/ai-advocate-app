"""Phase C2: statutory interest and fixed compensation under the Late Payment of Commercial Debts (Interest) Act 1998.
Deterministic: no AI call. Business-to-business debts only, where the contract sets no substantial remedy for late payment."""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

# Bank of England Bank Rate changes (source: bankofengland.co.uk/boeapps/database/bank-rate.asp, checked 27 Dec 2026)
BANK_RATE = [(date(2022, 12, 15), "3.50"), (date(2023, 2, 2), "4.00"), (date(2023, 3, 23), "4.25"), (date(2023, 5, 11), "4.50"),
             (date(2023, 6, 22), "5.00"), (date(2023, 8, 3), "5.25"), (date(2024, 8, 1), "5.00"), (date(2024, 11, 7), "4.75"),
             (date(2025, 2, 6), "4.50"), (date(2025, 5, 8), "4.25"), (date(2025, 8, 7), "4.00"), (date(2025, 12, 18), "3.75"),
             (date(2026, 11, 5), "4.00")]
TABLE_CHECKED = date(2026, 12, 27)
EARLIEST = date(2023, 1, 1)
SOURCES = [
    {"title": "Late Payment of Commercial Debts (Interest) Act 1998, ss.1, 4, 5A", "url": "https://www.legislation.gov.uk/ukpga/1998/20"},
    {"title": "Late Payment of Commercial Debts (Rate of Interest) (No. 3) Order 2002", "url": "https://www.legislation.gov.uk/uksi/2002/1675"},
    {"title": "GOV.UK: Late commercial payments — charging interest and debt recovery", "url": "https://www.gov.uk/late-commercial-payments-interest-debt-recovery"},
    {"title": "Bank of England: Bank Rate history", "url": "https://www.bankofengland.co.uk/boeapps/database/bank-rate.asp"},
]


def _rate_on(d: date) -> Decimal:
    r = None
    for since, v in BANK_RATE:
        if since <= d:
            r = Decimal(v)
    return r


def reference_date(overdue_from: date) -> date:
    """31 December for debts overdue 1 Jan–30 Jun; 30 June for debts overdue 1 Jul–31 Dec."""
    return date(overdue_from.year - 1, 12, 31) if overdue_from.month <= 6 else date(overdue_from.year, 6, 30)


def compensation(amount: Decimal) -> int:
    return 40 if amount < 1000 else 70 if amount < 10000 else 100


def calculate(amount: float, due: date, today: date, contract_rate: bool = False) -> dict:
    amt = Decimal(str(amount)).quantize(Decimal("0.01"))
    if amt <= 0:
        raise ValueError("Enter the unpaid amount.")
    if due < EARLIEST:
        raise ValueError("For debts that became due before 2023, ask Lex: older base rates are not in this calculator.")
    if due >= today:
        return {"overdue": False, "amount": float(amt), "due": due.isoformat(), "sources": SOURCES,
                "notes": ["This invoice is not overdue yet. Statutory interest starts the day after the payment date passes."]}
    start = date.fromordinal(due.toordinal() + 1)
    ref = reference_date(start)
    notes = []
    if ref > TABLE_CHECKED:
        raise ValueError("The reference base rate for this period is not yet in the calculator. Ask Lex to check the current rate.")
    base = _rate_on(ref)
    rate = base + Decimal("8")
    days = (today - due).days
    daily = (amt * rate / Decimal(100) / Decimal(365))
    interest = (daily * days).quantize(Decimal("0.01"), ROUND_HALF_UP)
    comp = compensation(amt)
    if contract_rate:
        notes.append("Your contract sets its own late-payment interest. Statutory interest cannot be claimed if that remedy is "
                     "substantial; use the contract rate instead. The figures below are for comparison only.")
    notes += ["Statutory interest is simple interest from the day after the payment date until payment. The rate stays fixed "
              "for this debt at 8% above the Bank of England base rate on the reference date.",
              "It applies to business-to-business debts only (not consumers), across England, Wales, Scotland and Northern Ireland.",
              "Where no payment date was agreed, the debt is normally due 30 days after the later of the invoice and delivery.",
              "Fixed compensation is per invoice. You may also claim reasonable extra recovery costs, less the fixed sum.",
              "This is a calculation, not legal advice. Check the payment terms in your contract before sending a demand."]
    return {"overdue": True, "amount": float(amt), "due": due.isoformat(), "interest_from": start.isoformat(),
            "reference_date": ref.isoformat(), "base_rate": float(base), "statutory_rate": float(rate), "days": days,
            "daily_interest": float(daily.quantize(Decimal("0.01"), ROUND_HALF_UP)), "interest": float(interest),
            "compensation": comp, "total": float(amt + interest + comp), "contract_rate": contract_rate,
            "as_of": today.isoformat(), "notes": notes, "sources": SOURCES}
