"""ET time limits after Employment Rights Act 2025 s.152 / Sch.12 (in force 1 Oct 2026, SI 2026/954 reg.4 transitional rule)."""
from datetime import date

import deadline_calc as D


def _dates(c):
    return [d for _, _, d in D._et(c) if d]


def test_bench_scenario_dismissal_10_oct_2026_england_has_six_months():
    out = D._et({"event_date": "2026-10-10", "jurisdiction": "england", "claim_type": "unfair_dismissal"})
    assert date(2027, 4, 9) in _dates({"event_date": "2026-10-10", "jurisdiction": "england", "claim_type": "unfair_dismissal"})
    assert "6 months less one day" in " ".join(t for t, _, _ in out)


def test_dismissal_before_1_oct_2026_keeps_three_months():
    assert date(2026, 12, 29) in _dates({"event_date": "2026-09-30", "jurisdiction": "england", "claim_type": "unfair_dismissal"})


def test_northern_ireland_is_not_extended():
    assert date(2027, 1, 9) in _dates({"event_date": "2026-10-10", "jurisdiction": "northern ireland", "claim_type": "unfair_dismissal"})


def test_no_blanket_six_months_for_equal_pay():
    out = D._et({"event_date": "2026-10-10", "jurisdiction": "england", "claim_type": "equal_pay"})
    assert not _dates({"event_date": "2026-10-10", "jurisdiction": "england", "claim_type": "equal_pay"}) and "Equal pay" in out[0][0]
