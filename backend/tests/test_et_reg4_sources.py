"""SI 2026/954 reg.4 + Schedule and SI 2026/1293 reg.5 are in Lex's verified sources, including follow-up turns."""
import lex_guidance as G

CTX = "Customer: I was dismissed on 10 October 2026 by a care company in Manchester. Can I claim unfair dismissal?"


def test_follow_up_without_date_still_gets_reg4_rule():
    b = G.block("What is my deadline to start ACAS early conciliation?", CTX, "england")
    assert "SI 2026/954 reg.4" in b and "effective date of termination" in b
    assert "never say the transitional rules cannot be" in b
    assert "uksi/2026/954/made" in b and "uksi/2026/1293/made" in b


def test_1293_amendment_scope_is_limited():
    b = G.block("employment tribunal holiday pay time limit", "", "england")
    assert "SI 2026/1293 reg.5" in b and "Cross-border Railway Services" in b


def test_series_and_continuing_relevant_dates_present():
    b = G.block("unpaid wages employment tribunal", "", "scotland")
    assert "last in a series" in b and "conduct extending over a period" in b and "Scotland" in b


def test_northern_ireland_does_not_get_gb_rule():
    b = G.block("I was dismissed, employment tribunal deadline?", "", "northern_ireland")
    assert "SI 2026/954 reg.4" not in b and "Labour Relations Agency" in b


def test_follow_up_without_date_uses_earlier_customer_date(monkeypatch):
    import asyncio
    import deadline_calc as D
    seen = {}

    class Chat:
        def __init__(self, **k): pass
        def with_model(self, *a): return self
        def with_params(self, **k): return self
        async def send_message(self, m):
            seen["text"] = m.text
            return '{"calcs":[{"type":"employment_tribunal","event_date":"2026-10-10","jurisdiction":"england","claim_type":"unfair_dismissal"}]}'
    monkeypatch.setattr(D, "LlmChat", Chat)
    block, rem = asyncio.run(D.build_deadlines("What is my deadline to start ACAS early conciliation?", CTX, "k", "england"))
    assert "10 October 2026" in seen["text"] and "9 April 2027" in block and "EXACT DATES CALCULATED BY THE APP" in block


def _fake(monkeypatch, replies):
    import deadline_calc as D
    it = iter(replies)

    class Chat:
        def __init__(self, **k): pass
        def with_model(self, *a): return self
        def with_params(self, **k): return self
        async def send_message(self, m): return next(it)
    monkeypatch.setattr(D, "LlmChat", Chat)
    return D


def test_invented_event_date_falls_back_to_stated_termination_date(monkeypatch):
    import asyncio
    D = _fake(monkeypatch, ['{"calcs":[{"type":"employment_tribunal","event_date":"2027-01-09","termination_date":"2026-10-10",'
                            '"jurisdiction":"england","claim_type":"unfair_dismissal","dismissed":true}]}'])
    block, rem = asyncio.run(D.build_deadlines("What is my ACAS deadline?", CTX, "k", "england"))
    assert rem and str(rem[0]["due"]) == "2027-04-09"


def test_all_dates_rejected_triggers_one_retry(monkeypatch):
    import asyncio
    bad = '{"calcs":[{"type":"employment_tribunal","event_date":"2026-12-22","jurisdiction":"england"}]}'
    good = '{"calcs":[{"type":"employment_tribunal","event_date":"2026-10-10","jurisdiction":"england"}]}'
    D = _fake(monkeypatch, [bad, good])
    block, rem = asyncio.run(D.build_deadlines("What is my ACAS deadline?", CTX, "k", "england"))
    assert rem and str(rem[0]["due"]) == "2027-04-09"


def test_six_month_limit_follow_up_triggers_calculator():
    import deadline_calc as D
    assert D._HINT_RE.search("Does the new six month limit apply to me?")
