"""Director change (Dec 2026): health/criminal specifics are generalised, not blocked; fewer false positives."""
import restricted_data as rd
import safeguarding as sg


def test_redaction_keeps_conversation():
    body, changed, lang = rd.redact_json({"message": "I have depression and was arrested; my landlord won't fix the mould",
                                          "language": "en-GB", "sha256": "a" * 64})
    assert changed and not lang
    assert "depression" not in body["message"] and "arrested" not in body["message"]
    assert "landlord won't fix the mould" in body["message"] and body["sha256"] == "a" * 64


def test_uncovered_language_still_held():
    _, changed, lang = rd.redact_json({"message": "Zaměstnavatel mi minulý měsíc nezaplatil mzdu. Co mám dělat?"})  # Czech: not yet screened
    assert lang and not changed


def test_property_false_positives_removed():
    for t in ["Is it an offence for my landlord to keep my deposit?", "Our relationship breakdown means my ex wants the house",
              "There is chronic damp and mould in my flat"]:
        assert rd.screen(t) is None, t


def test_safeguarding_not_triggered_by_landlord_harassment_or_disrepair():
    for t in ["My landlord keeps harassing me to leave, please help me now",
              "The electrics are not safe at home and my kids are scared of the damp", "Social services said the flat is unsuitable"]:
        assert not [k for k, r in sg._R.items() if r.search(t)], t
    assert sg._R["stalking"].search("My ex keeps harassing me with texts")
    assert sg._R["immediate"].search("I am not safe at home, he is going to hurt me")


def test_ordinary_legal_wording_is_not_modified():
    for t in ["Is it a criminal offence for my landlord to evict me without a court order?",
              "Does the Mental Health Act 1983 affect my tenancy?", "What are my rights under disability discrimination law?",
              "My landlord stole my deposit and assaulted me", "Can a landlord refuse a tenant with a criminal record?",
              "I am on maternity leave and my employer cut my pay", "I reported my landlord to the police station",
              "Hypothetical scenario: a tenant was arrested and has depression; can the landlord evict without notice?",
              "¿Es delito que mi casero me eche sin aviso?"]:
        assert rd.screen(t) is None and rd.generalise(t) == t, t


def test_only_the_personal_detail_is_generalised_whole_word():
    assert rd.generalise("I was arrested years ago and my landlord wants me out") == \
        "I was [detained] years ago and my landlord wants me out"
    assert rd.generalise("Tengo cáncer y me despidieron") == "Tengo [health matter] y me despidieron"


def test_documents_stay_strict():
    assert rd.screen("Mr Example was convicted in 2019.", strict=True) == "criminal"
    assert rd.screen("Mr Example was convicted in 2019.") is None


def test_property_answer_gets_no_employment_points_and_disputed_notice_gets_no_reminder():
    import deadline_calc as dc
    from datetime import date
    assert dc.ensure_et_points("Apply to the First-tier Tribunal; a time limit applies.",
                               "My landlord keeps harassing me and won't fix the damp", "england")[1] == {"added": []}
    items = dc.compute_annotated([{"type": "tenancy_notice", "served_date": "2026-11-20", "ground": "8",
                                   "jurisdiction": "england"}], date(2026, 12, 2), True)
    assert items and all(t is None and d is None for _, t, d in items) and "DISPUTED" in items[0][0]


def test_claim_and_place_names_are_not_health_details():
    for t in ["I want to make a personal injury claim after a car crash", "My doctor's surgery refused to register me",
              "I'm sick of my landlord ignoring me", "I feel stressed about the eviction"]:
        assert rd.generalise(t) == t, t
    assert rd.generalise("I had surgery last year") == "I had [medical treatment] last year"


def test_no_privacy_paragraph_is_attached_to_answers():
    import server, pathlib
    src = pathlib.Path(server.__file__).read_text()
    assert "privacy_note" not in src and not hasattr(rd, "REDACT_NOTE")
    app = (pathlib.Path(server.__file__).parent.parent / "frontend/src/App.js").read_text()
    assert "lex-privacy-note" not in app and "privacyReviewMsg" in app
