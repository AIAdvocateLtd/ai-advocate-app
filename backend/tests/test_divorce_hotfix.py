"""Urgent divorce accuracy corrections (verified on GOV.UK / NI sources, 26 November 2026). Deterministic, no AI calls."""
import inspect

import lex_guidance


def test_england_wales_divorce_rule_is_current():
    b = lex_guidance.block("I want a divorce", "", "england")
    for must in ("£628", "no-fault", "D8", "sole application", "jointly", "conditional order", "final order",
                 "20 weeks", "6 weeks and 1 day", "14 days", "marriage certificate", "Help with Fees",
                 "https://www.gov.uk/divorce/file-for-divorce"):
        assert must in b, must
    assert "£612" not in b and "£593" not in b
    assert lex_guidance.block("we want a divorce", "", "wales").count("£628") == 1


def test_northern_ireland_is_fault_based_and_never_gets_england_rules():
    b = lex_guidance.block("I want a divorce", "", "northern_ireland")
    assert "NOT been introduced" in b and "five" in b and "£628" not in b and "20 weeks" not in b.split("Never apply")[0]


def test_scotland_unchanged_and_separate():
    b = lex_guidance.block("I want a divorce", "", "scotland")
    assert "Divorce (Scotland) Act 1976" in b and "£628" not in b


def test_d8_form_and_checklist_prompt():
    import server
    assert "grounds" not in server._KNOWN_FORMS["DR1"]["fields"]
    assert "application_type_sole_or_joint" in server._KNOWN_FORMS["DR1"]["fields"]
    src = inspect.getsource(server.generate_reminder_checklist)
    assert "OFFICIAL-SOURCE RULES" in src and "lex_guidance.block(" in src and "decree nisi" in src
