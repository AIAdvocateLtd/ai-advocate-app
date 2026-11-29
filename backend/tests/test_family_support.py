"""Family Law & Help & Support: deterministic safeguarding routing and directory checks (no AI, synthetic text only)."""
import re

import pytest

import safeguarding as sg
import server
import support_directory as sd


@pytest.mark.parametrize("text,expect", [
    ("He is outside my door right now and said he'd kill me", {"immediate"}),
    ("My husband hits me when he drinks", {"abuse"}),
    ("My partner controls all our money and isolates me from friends", {"abuse"}),
    ("My wife threatens me and I'm afraid of her", {"abuse"}),
    ("Someone keeps following me home and sends messages every day", {"stalking"}),
    ("My parents are making me marry someone next month", {"forced_marriage"}),
    ("I'm worried my neighbour's child is being neglected", {"child"}),
    ("I was raped last year, can I still report it?", {"sexual"}),
    ("I can't cope with this divorce, I feel hopeless", {"distress"}),
    ("I don't want to be alive anymore", {"self_harm"}),
])
def test_signals(text, expect):
    assert expect <= set(sg.signals(text))


@pytest.mark.parametrize("text", [
    "We want an amicable divorce, how long does it take in England?",
    "How is child maintenance calculated?",
    "My landlord won't return my deposit",
    "Can we split our pension on divorce?",
])
def test_ordinary_legal_questions_get_no_helplines(text):
    assert sg.signals(text) == []


def test_unknown_location_never_guesses_numbers():
    c = sg.cards(["immediate", "abuse"], "")
    assert c["location_known"] is False and c["entries"] == [] and "local emergency services" in c["note"]


def test_immediate_danger_puts_999_first_and_no_101():
    ids = [e["id"] for e in sg.cards(["immediate", "abuse"], "GB", "england")["entries"]]
    assert ids[0] == "uk_999" and "uk_101" not in ids and "refuge_ndah" in ids


def test_abuse_shows_nation_service_and_does_not_assume_gender_or_sexuality():
    ids = [e["id"] for e in sg.cards(["abuse"], "GB", "scotland")["entries"]]
    assert "sdafmh" in ids and "refuge_ndah" not in ids
    assert "mens_advice_line" in ids and "galop" in ids  # both shown, with their eligibility, not chosen by assumption


def test_specific_needs():
    pick = lambda f, n="england": [e["id"] for e in sg.cards(f, "GB", n)["entries"]]
    assert pick(["self_harm"])[:2] == ["uk_999", "samaritans"]
    assert {"nspcc", "childline"} <= set(pick(["child"]))
    assert "fmu" in pick(["forced_marriage"]) and "stalking_helpline" in pick(["stalking"])
    assert "rape_crisis_ew" in pick(["sexual"]) and "ni_dsah" in pick(["sexual"], "northern_ireland")
    assert pick(["distress"]) == ["samaritans", "childline"]


def test_eu_and_other_countries():
    assert [e["id"] for e in sg.cards(["immediate"], "ES")["entries"]] == ["eu_112"]
    c = sg.cards(["abuse"], "US")
    assert c["entries"] == [] and "verified" in c["note"]


def test_directory_entries_are_complete_and_verified():
    for e in sd.entries():
        assert e["status"] == "verified" and e["verified_on"] == sd.VERIFIED_ON
        assert re.fullmatch(r"[0-9 ]{3,15}", e["phone"]) and e["source"].startswith("https://") and e["website"].startswith("https://")
        assert e["hours"] and e["eligibility"]
    phones = {e["id"]: e["phone"] for e in sd.entries()}
    assert phones["refuge_ndah"] == "0808 2000 247" and phones["samaritans"] == "116 123" and phones["childline"] == "0800 1111"


def test_prompt_block_never_supplies_numbers_except_999():
    b = sg.prompt_block(["immediate", "abuse", "child", "distress"])
    digits = set(re.findall(r"\b\d{3,}\b", b)) - {"999"}
    assert not digits and "press 55" in b and "mediation is usually unsuitable" in b and "NEVER write phone numbers" in b
    assert sg.prompt_block([]) == ""


def test_family_mode_is_jurisdiction_specific():
    src = open(server.__file__).read()
    i = src.index('"family": ("')
    block = src[i:src.index('"medical_negligence":', i)]
    assert "no-fault" in block and "6 April 2022" in block and "fault facts are no longer used" in block
    assert "NORTHERN IRELAND: divorce is still fault/separation-based" in block and "Divorce (Scotland) Act 1976" in block
    assert "Do NOT state court fees as fact" in block and "Never ask for a child's name" in block


def test_new_flags_are_release_controlled_and_off_by_default():
    assert {"family_law", "safeguarding"} <= set(server._RELEASE_FLAGS)
    assert "doc and doc.get(\"enabled\")" in open(sg.__file__).read()
