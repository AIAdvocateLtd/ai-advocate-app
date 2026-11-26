"""Daily tips accuracy control — deterministic, no AI calls."""
from datetime import date

import tips_pool
import tips_review as R


def test_withheld_and_unverified_tips_are_never_distributed():
    pool = tips_pool.all_tips()
    raw = tips_pool.all_tips_raw()
    assert len(raw) == 120 and 0 < len(pool) < 120
    joined = "\n".join(pool)
    for bad in ("£102,400", "Costs £90", "£184.03", "£719", "£1,500 application fee", "3 months LESS ONE DAY of dismissal",
                "Form 6A", "Small Business Act 2015", "genuine pre-estimate of loss' — otherwise"):
        assert bad not in joined, bad
    assert not any(R.review(t, c)["status"] in ("withheld", "unverified") and t in pool for c, t in raw)
    assert all(R.review(t, c)["status"] == "withheld" for c, t in raw if c == "immigration")


def test_corrections_carry_source_and_dates():
    for k, v in R.CORRECTED.items():
        assert v[2].startswith("https://") and v[5] > R.CHECKED, k
    assert any("1 October 2026" in t and "6 months" in t for t in tips_pool.all_tips())


def test_expired_verification_withholds_tip_automatically():
    later = date(2028, 1, 1)
    assert tips_pool.all_tips() != R.distributable(tips_pool.all_tips_raw(), later)
    assert all(R.review(t, c, later)["status"] in ("recheck_due", "withheld", "unverified", "general")
               for c, t in tips_pool.all_tips_raw())
