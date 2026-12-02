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
    _, changed, lang = rd.redact_json({"message": "Angajatorul meu nu mi-a plătit salariul luna trecută. Ce pot face?"})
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
