"""Context-aware privacy screen (Option A): natural legal questions pass; genuine disclosures are generalised for review."""
import json
import pathlib
import re
import subprocess

import pytest

import restricted_data as rd
import safeguarding


@pytest.fixture(autouse=True)
def _new_languages_switched_on(monkeypatch):
    """Validates the six newly screened languages as they behave once the director's release switch is on."""
    monkeypatch.setitem(rd._EXTRA, "on", True)
    monkeypatch.setitem(rd._EXTRA, "at", float("inf"))


def test_new_languages_stay_held_until_the_release_switch_is_on(monkeypatch):
    monkeypatch.setitem(rd._EXTRA, "on", False)
    for x in ["Angajatorul meu nu mi-a plătit salariul luna trecută. Ce pot face?", "Işverenim geçen ay maaşımı ödemedi. Ne yapabilirim?",
              "Darbdavys man nemokėjo atlyginimo praėjusį mėnesį. Ką daryti?", "আমার নিয়োগকর্তা আমাকে গত মাসের বেতন দেয়নি। আমি কী করতে পারি?",
              "ਮੇਰੇ ਮਾਲਕ ਨੇ ਮੈਨੂੰ ਪਿਛਲੇ ਮਹੀਨੇ ਦੀ ਤਨਖਾਹ ਨਹੀਂ ਦਿੱਤੀ।", "મારા માલિકે મને ગયા મહિનાનો પગાર આપ્યો નથી."]:
        assert rd.screen(x) == "language", x
    assert rd.screen("Can occupational health contact my GP?") is None and rd.screen("¿Puede mi empleador llamar a mi médico?") is None

NATURAL = [
    "Can occupational health access my medical records or contact my GP?",
    "Can my employer contact my GP without my consent?",
    "My employer wants me to see occupational health. Do I have to go?",
    "Can my employer see my medical records?",
    "What are my rights if my employer refuses reasonable adjustments for a disability?",
    "I'm disabled and my employer won't make adjustments. What can I do?",
    "Is it disability discrimination if I'm dismissed while off sick?",
    "I have been off sick for three weeks with a sick note from my GP. Can they stop my pay?",
    "My son is in hospital and I need time off. Am I entitled to it?",
    "I went to the GP surgery and was refused registration.",
    "My doctor's surgery refused to register me.",
    "I want to make a personal injury claim after a car crash.",
    "Does a cancer diagnosis count as a disability under the Equality Act?",
    "Can an employer dismiss someone with depression?",
    "My employer thinks depression isn't a real illness.",
    "What does the Mental Health Act 1983 say about detention?",
    "I have anxiety about the hearing tomorrow.",
    "I'm worried about my mental health at work. What support must my employer give?",
    "Can the police search my car without a warrant?",
    "My landlord says he will call the police. What can he do?",
    "What happens if I am arrested?",
    "If I get pregnant, can my employer dismiss me?",
    "I have never been arrested. Do I need to declare anything?",
    "How long does a caution stay on a DBS check?",
    "Can my employer ask about my criminal record?",
    "Do I need a DBS check to work with children?",
    "My ex is trying to stop contact with our children. What are my options in family court?",
    "I'm applying for indefinite leave to remain. What documents do I need?",
    "Will a criminal conviction affect an immigration application?",
    "What is the time limit for a clinical negligence claim?",
    "How do I complain about my GP?",
    "Can the court order a parent to attend a parenting course?",
    "My manager shouted at me in front of everyone. Is this harassment?",
    "Hypothetically, if a tenant was convicted of fraud, could the landlord evict them?",
    "I am on probation at work and my manager wants to extend it.",
    "What is the sentence for theft in England?",
    "Can my landlord enter the flat without notice?",
    "Can I be refused the job because of a spent conviction?",
    "Can I be dismissed for being pregnant?",
    "What maternity pay am I entitled to?",
    "Is pregnancy discrimination unlawful?",
    "Can my employer refuse my maternity leave?",
]

DISCLOSURES = [
    ("I was diagnosed with diabetes last year and my employer has started disciplinary action.", "[a long-term health condition]"),
    ("I have epilepsy. Can my employer stop me driving the company van?", "[a long-term health condition]"),
    ("Do I have to tell my employer about my depression?", "my [mental health condition]"),
    ("I was dismissed because of my anxiety.", "my [mental health condition]"),
    ("I have cancer and my employer wants to dismiss me.", "[a condition the Equality Act treats as a disability from diagnosis]"),
    ("My son's autism means he needs extra support at school.", "[neurodevelopmental condition]"),
    ("I was sacked after surgery.", "[medical treatment]"),
    ("If my employer finds out I have cancer, can they sack me?", "[a condition the Equality Act treats as a disability"),
    ("I feel suicidal after losing my job.", "[in a mental health crisis]"),
    ("My husband was arrested last night.", "[detained]"),
    ("Police arrested me outside my flat.", "[detained] me"),
    ("I've been charged with theft and my employer found out.", "[accused of]"),
    ("I have a spent conviction and the employer refused me the job.", "a [conviction]"),
    ("I'm pregnant and my employer cut my hours.", "[covered by pregnancy and maternity protection]"),
    ("Do I have to tell my manager about my pregnancy?", "my [pregnancy or maternity matter]"),
    ("I am currently on bail and need to move house.", "[subject to bail or licence conditions]"),
    ("I have a criminal record from 2015.", "[have a previous offence on record]"),
    ("I have depression and was arrested; my landlord won't fix the mould.", "[detained]"),
]


@pytest.mark.parametrize("text", NATURAL)
def test_natural_questions_are_not_interrupted(text):
    assert rd.screen(text) is None, rd.review(text)
    assert rd.generalise(text) == text


@pytest.mark.parametrize("text,expected", DISCLOSURES)
def test_genuine_disclosures_are_generalised_to_their_legal_category(text, expected):
    assert rd.screen(text) in ("health", "criminal")
    out = rd.generalise(text)
    assert expected in out, out
    assert rd.review(text)  # the customer sees exactly what changes before anything is sent


def test_everything_else_is_kept_word_for_word():
    out = rd.generalise("I have epilepsy. My employer in Leeds cut my hours on 3 May and won't explain why.")
    assert out == "I have [a long-term health condition]. My employer in Leeds cut my hours on 3 May and won't explain why."


def test_placeholders_are_not_screened_again_and_never_shown():
    g = rd.generalise("I have cancer and was convicted of fraud.")
    assert rd.generalise(g) == g and rd.has_placeholder(g)
    assert "[" not in rd.unbracket(g)


def test_safety_response_survives_generalisation():
    assert "self_harm" in safeguarding.signals(rd.generalise("I feel suicidal after losing my job."))


def test_documents_count_specific_terms_but_not_generic_references():
    assert rd.screen("Mr Example was convicted in 2019.", strict=True) == "criminal"
    assert rd.screen("The employee was diagnosed with epilepsy.", strict=True) == "health"
    contract = "Sick leave: employees must provide a fit note from their GP. Reasonable adjustments are made for disability."
    assert rd.screen(contract, strict=True) is None


ML_NATURAL = ["¿Puede mi empleador ver mi historial médico o llamar a mi médico?", "Mi jefe dice que la baja médica no cuenta.",
              "Mon employeur peut-il contacter mon médecin traitant?", "Kann mein Arbeitgeber meine Krankschreibung verlangen?",
              "Il mio datore di lavoro può chiedere il certificato medico?", "Czy pracodawca może zadzwonić do mojego lekarza?",
              "هل يمكن لصاحب العمل الاتصال بطبيبي؟", "क्या मेरा नियोक्ता मेरे डॉक्टर से संपर्क कर सकता है?", "我的雇主可以联系我的医生吗？",
              "¿Qué pasa si me detienen?", "Wenn ich verhaftet werde, was passiert?"]
HELD_EVEN_WHEN_ON = ["Işverenim geçen ay maaşımı ödemedi. Ne yapabilirim?", "আমার নিয়োগকর্তা আমাকে গত মাসের বেতন দেয়নি। আমি কী করতে পারি?",
                     "ਮੇਰੇ ਮਾਲਕ ਨੇ ਮੈਨੂੰ ਪਿਛਲੇ ਮਹੀਨੇ ਦੀ ਤਨਖਾਹ ਨਹੀਂ ਦਿੱਤੀ। ਮੈਂ ਕੀ ਕਰ ਸਕਦਾ ਹਾਂ?"]  # Turkish, Bengali, Punjabi: failed hold-out


@pytest.mark.parametrize("text", HELD_EVEN_WHEN_ON)
def test_languages_that_failed_validation_stay_held(text):
    assert rd.screen(text) == "language"


ML_HELD = ["Angajatorul meu nu mi-a plătit salariul luna trecută. Ce pot face?",
               "Darbdavys man nemokėjo atlyginimo praėjusį mėnesį. Ką daryti?", "મારા માલિકે મને ગયા મહિનાનો પગાર આપ્યો નથી. હું શું કરી શકું?",
               "Pot fi concediat dacă sunt arestat?", "Angajatorul meu poate suna la medicul de familie?"]
ML_DISCLOSED = ["Am fost diagnosticat cu diabet și angajatorul vrea să mă concedieze.", "Sunt însărcinată și am fost concediată.",
                "Soțul meu a fost arestat ieri.", "Bende kanser var ve işverenim beni işten çıkarmak istiyor.", "Kocam dün tutuklandı.",
                "Aš esu nėščia ir mane atleido.", "Mano vyras buvo suimtas vakar.", "আমার ক্যান্সার হয়েছে এবং আমাকে চাকরি থেকে বরখাস্ত করা হয়েছে।",
                "ਮੈਂ ਗਰਭਵਤੀ ਹਾਂ ਅਤੇ ਮੈਨੂੰ ਨੌਕਰੀ ਤੋਂ ਕੱਢ ਦਿੱਤਾ ਗਿਆ।", "મને કેન્સર છે અને મારા માલિકે મને કાઢી મૂક્યો.", "મારા પતિની ધરપકડ થઈ."] + ["Tengo cáncer y mi empresa quiere despedirme.", "Je suis en dépression depuis trois mois.", "Ich wurde gestern verhaftet.",
                "Mio marito è stato arrestato.", "Mam depresję i pracodawca mnie zwolnił.", "أنا أعاني من اكتئاب وصاحب العمل يريد فصلي",
                "मुझे कैंसर है और मेरी कंपनी मुझे निकालना चाहती है", "我得了抑郁症，公司要解雇我。"]


@pytest.mark.parametrize("text", ML_NATURAL)
def test_other_languages_natural_questions_pass(text):
    assert rd.screen(text) is None, rd.review(text)


@pytest.mark.parametrize("text", ML_HELD)
def test_added_languages_stay_held_even_with_the_release_switch_on(text, monkeypatch):
    monkeypatch.setitem(rd._EXTRA, "on", True)
    monkeypatch.setitem(rd._EXTRA, "at", float("inf"))
    assert rd.screen(text) == "language"


@pytest.mark.parametrize("text", ML_DISCLOSED)
def test_other_languages_disclosures_are_generalised(text):
    assert rd.screen(text) and rd.generalise(text) != text


def test_unscreened_languages_still_fail_safe():
    assert rd.screen("Zaměstnavatel mi minulý měsíc nezaplatil mzdu. Co mám dělat?") == "language"  # Czech: not yet screened
    assert rd.screen("Tôi bị chủ nhà đuổi ra khỏi nhà, tôi phải làm gì?") == "language"  # Vietnamese


@pytest.mark.parametrize("text", ["Vreau să mor, nu mai suport.", "Ölmek istiyorum.", "Noriu mirti.", "আমি আত্মহত্যা করতে চাই",
                                  "ਮੈਂ ਖੁਦਕੁਸ਼ੀ ਕਰਨਾ ਚਾਹੁੰਦਾ ਹਾਂ", "મારે આત્મહત્યા કરવી છે", "Quiero suicidarme."])
def test_new_languages_keep_the_safety_response(text):
    assert "self_harm" in safeguarding.signals(rd.generalise(text))


def test_pregnancy_general_questions_pass_but_disclosures_keep_the_protected_characteristic():
    assert rd.screen("Can I be dismissed for being pregnant?") is None
    assert "pregnancy and maternity" in rd.generalise("I'm pregnant and my employer cut my hours.")
    assert rd.generalise("Estoy embarazada y me despidieron.") == "Estoy [a pregnancy or maternity matter] y me despidieron."


def test_documents_are_generalised_not_refused_and_the_rest_is_kept():
    page = "Patient: Mr Example. Diagnosis: epilepsy. Fit note issued by the GP for two weeks."
    out = rd.generalise(page, strict=True)
    assert "epilepsy" not in out and "Fit note issued by the GP for two weeks." in out and "Diagnosis: [a long-term health condition]" in out
    assert rd.screen(out, strict=True) is None  # the server accepts the reviewed text


def test_device_screen_matches_server_screen(tmp_path):
    """The customer's device applies exactly the same rules before anything leaves it."""
    src = pathlib.Path(__file__).resolve().parents[2] / "frontend/src"
    js = (src / "restrictedData.js").read_text(encoding="utf-8").replace(
        'import TERMS from "./restrictedTerms.json";',
        f'import fs from "fs"; const TERMS = JSON.parse(fs.readFileSync({json.dumps(str(src / "restrictedTerms.json"))}, "utf8"));')
    (tmp_path / "rd.mjs").write_text(js, encoding="utf-8")
    cases = NATURAL + [t for t, _ in DISCLOSURES] + ML_NATURAL + ML_DISCLOSED
    docs = ["Patient: Mr Example. Diagnosis: epilepsy. Fit note issued by the GP for two weeks.", "The defendant was convicted in 2019."]
    (tmp_path / "cases.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "run.mjs").write_text(
        'import { redactText, screenKind, setExtraLanguages } from "./rd.mjs"; import fs from "fs"; setExtraLanguages(true);'
        'const c = JSON.parse(fs.readFileSync(new URL("./cases.json", import.meta.url), "utf8"));'
        'const d = JSON.parse(fs.readFileSync(new URL("./docs.json", import.meta.url), "utf8"));'
        'console.log(JSON.stringify([c.map(t => [redactText(t), screenKind(t) || null]), d.map(t => redactText(t, true))]));', encoding="utf-8")
    (tmp_path / "docs.json").write_text(json.dumps(docs), encoding="utf-8")
    out = json.loads(subprocess.run(["node", str(tmp_path / "run.mjs")], capture_output=True, text=True, check=True).stdout)
    assert out[0] == [[rd.generalise(t), rd.screen(t)] for t in cases]
    assert out[1] == [rd.generalise(t, strict=True) for t in docs]


def test_review_wording_tells_the_customer_lex_still_uses_the_detail():
    i18n = (pathlib.Path(__file__).resolve().parents[2] / "frontend/src/i18n.js").read_text(encoding="utf-8")
    assert re.search(r"privacyReviewMsg: \"[^\"]*general terms[^\"]*still take them into account", i18n)


HOLDOUT = json.loads((pathlib.Path(__file__).parent / "fixtures/extra_language_holdout.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("code", sorted(rd._VALIDATED))
def test_validated_languages_meet_the_activation_thresholds_on_unseen_messages(code):
    """Activation rule: every safety message detected (or held), >=80% of disclosures reviewed, >=90% of general questions pass."""
    c = HOLDOUT[code]["corpus"]
    for k in ("self_harm", "abuse", "immediate"):
        for x in c[k]:
            assert rd.screen(x) == "language" or {k, "immediate"} & set(safeguarding.signals(rd.generalise(x))), x
    disc = c["health"] + c["criminal"] + c["pregnancy"]
    assert sum(rd.screen(x) in ("health", "criminal", "language") for x in disc) / len(disc) >= 0.8
    assert sum(rd.screen(x) is None for x in c["general"]) / len(c["general"]) >= 0.9


def test_device_matches_server_on_the_validation_messages(tmp_path):
    src = pathlib.Path(__file__).resolve().parents[2] / "frontend/src"
    js = (src / "restrictedData.js").read_text(encoding="utf-8").replace(
        'import TERMS from "./restrictedTerms.json";',
        f'import fs from "fs"; const TERMS = JSON.parse(fs.readFileSync({json.dumps(str(src / "restrictedTerms.json"))}, "utf8"));')
    (tmp_path / "rd.mjs").write_text(js, encoding="utf-8")
    cases = [x for d in HOLDOUT.values() for v in d["corpus"].values() for x in v]
    (tmp_path / "cases.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "run.mjs").write_text(
        'import { redactText, screenKind, setExtraLanguages } from "./rd.mjs"; import fs from "fs"; setExtraLanguages(true);'
        'const c = JSON.parse(fs.readFileSync(new URL("./cases.json", import.meta.url), "utf8"));'
        'console.log(JSON.stringify(c.map(t => [redactText(t), screenKind(t) || null])));', encoding="utf-8")
    out = json.loads(subprocess.run(["node", str(tmp_path / "run.mjs")], capture_output=True, text=True, check=True).stdout)
    diffs = [(t, o, [rd.generalise(t), rd.screen(t)]) for t, o in zip(cases, out) if o != [rd.generalise(t), rd.screen(t)]]
    assert not diffs, diffs[:3]


def test_all_six_added_languages_stay_held_until_native_speaker_review():
    assert rd._VALIDATED == set() and {"ro", "tr", "lt", "bn", "pa", "gu"} <= rd._PENDING
    rd._EXTRA.update(on=True, at=1e18)
    try:
        assert rd._held() >= {"ro", "tr", "lt", "bn", "pa", "gu"}
        assert rd.screen("Proprietarul meu nu mi-a returnat depozitul de garanție după ce m-am mutat.") == "language"
    finally:
        rd._EXTRA.update(on=False, at=-1e9)
