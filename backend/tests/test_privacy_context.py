"""Context-aware privacy screen (Option A): natural legal questions pass; genuine disclosures are generalised for review."""
import json
import pathlib
import re
import subprocess

import pytest

import restricted_data as rd
import safeguarding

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
    ("Can I be refused the job because of a spent conviction?", "a [conviction]"),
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
ML_DISCLOSED = ["Tengo cáncer y mi empresa quiere despedirme.", "Je suis en dépression depuis trois mois.", "Ich wurde gestern verhaftet.",
                "Mio marito è stato arrestato.", "Mam depresję i pracodawca mnie zwolnił.", "أنا أعاني من اكتئاب وصاحب العمل يريد فصلي",
                "मुझे कैंसर है और मेरी कंपनी मुझे निकालना चाहती है", "我得了抑郁症，公司要解雇我。"]


@pytest.mark.parametrize("text", ML_NATURAL)
def test_other_languages_natural_questions_pass(text):
    assert rd.screen(text) is None, rd.review(text)


@pytest.mark.parametrize("text", ML_DISCLOSED)
def test_other_languages_disclosures_are_generalised(text):
    assert rd.screen(text) and rd.generalise(text) != text


def test_unscreened_languages_still_fail_safe():
    assert rd.screen("Angajatorul meu nu mi-a plătit salariul luna trecută. Ce pot face?") == "language"


def test_device_screen_matches_server_screen(tmp_path):
    """The customer's device applies exactly the same rules before anything leaves it."""
    src = pathlib.Path(__file__).resolve().parents[2] / "frontend/src"
    js = (src / "restrictedData.js").read_text(encoding="utf-8").replace(
        'import TERMS from "./restrictedTerms.json";',
        f'import fs from "fs"; const TERMS = JSON.parse(fs.readFileSync({json.dumps(str(src / "restrictedTerms.json"))}, "utf8"));')
    (tmp_path / "rd.mjs").write_text(js, encoding="utf-8")
    cases = NATURAL + [t for t, _ in DISCLOSURES] + ML_NATURAL + ML_DISCLOSED
    (tmp_path / "cases.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "run.mjs").write_text(
        'import { redactText, screenKind } from "./rd.mjs"; import fs from "fs";'
        'const c = JSON.parse(fs.readFileSync(new URL("./cases.json", import.meta.url), "utf8"));'
        'console.log(JSON.stringify(c.map(t => [redactText(t), screenKind(t) || null])));', encoding="utf-8")
    out = json.loads(subprocess.run(["node", str(tmp_path / "run.mjs")], capture_output=True, text=True, check=True).stdout)
    assert out == [[rd.generalise(t), rd.screen(t)] for t in cases]


def test_review_wording_tells_the_customer_lex_still_uses_the_detail():
    i18n = (pathlib.Path(__file__).resolve().parents[2] / "frontend/src/i18n.js").read_text(encoding="utf-8")
    assert re.search(r"privacyReviewMsg: \"[^\"]*general terms[^\"]*still take them into account", i18n)
