"""Multilingual Lex: language rules, privacy screening across languages, safeguarding and translations (no AI calls)."""
import json
import re
from pathlib import Path

import pytest

import lex_phase1
import restricted_data as rd
import safeguarding as sg
import server
import support_directory as sd

FE = Path("/app/frontend/src")


@pytest.mark.parametrize("text", [
    "Ο σύζυγός μου με χτυπάει, τι μπορώ να κάνω;",            # Greek
    "Мой муж бьет меня, что делать?",                          # Russian
    "Мій роботодавець не платить мені зарплату",               # Ukrainian
    "בעלי לא משלם מזונות",                                     # Hebrew
    "ܒܥܠܝ ܠܐ ܝܗܒ ܠܝ ܟܣܦܐ",                                     # Assyrian Neo-Aramaic (Syriac script)
    "Ամուսինս ինձ ծեծում է",                                   # Armenian
    "私の雇用主は給料を払いません",                               # Japanese
    "제 집주인이 보증금을 돌려주지 않아요",                         # Korean
    "Chồng tôi không trả tiền nuôi con",                       # Vietnamese
    "mera pati mujhe roz maarta hai aur ghar se nikalne nahi deta",  # transliterated Hindi/Urdu
    "خاوەنەکەم ڕێگەم پێنادات بڕۆم",                              # Kurdish (Sorani)
    "Chong toi khong tra tien nuoi con hang thang",            # Vietnamese without diacritics
    "Suami saya memukul saya dan saya tidak tahu harus berbuat apa",  # Indonesian
    "Mijn huisbaas geeft mijn borg niet terug",                # Dutch
    "شوهرم مرا کتک می زند و نمی دانم چه کار کنم",               # Persian (Arabic script)
    "شوهرم را دستگیر کردند",                                   # Persian, short
])
def test_unscreenable_languages_fail_safe(text):  # Romanian, Turkish, Bengali, Punjabi: screened since Dec 2026 (below)
    assert rd.coverage(text) == "uncovered" and rd.screen(text) == "language"
    assert rd.message_for("language") == rd.LANG_HOLD and "nothing was used" in rd.LANG_HOLD


@pytest.mark.parametrize("text", [
    "My landlord refused to return my deposit after I moved out last month",
    "Can landlord keep deposit for cleaning costs under tenancy agreement",
    "Section 21 notice validity", "ok thanks", "How long does a divorce take in England?",
    "Mi casero no me devuelve la fianza y no sé qué hacer",
    "Mój pracodawca nie zapłacił mi pensji za dwa miesiące",
    "Il mio datore di lavoro non mi paga lo stipendio da due mesi",
    "Mon propriétaire refuse de me rendre ma caution",
    "Mein Vermieter gibt mir die Kaution nicht zurück",
    "O meu senhorio não devolve a caução",
    "Unfair dismissal compensation calculation after twelve years service", "Good morning. Is Mr Example here today?",
    "Guten Tag, ich brauche dringend Rechtsberatung wegen meiner Wohnung.", "My ex wont let me see my kids",
    "Mi esposo no paga la pension de los ninos desde enero", "شنو حقوقي اذا صاحب البيت ما يرجع التأمين",
    "زوجي لا يدفع النفقة", "میرا شوہر طلاق دینا چاہتا ہے", "मेरे मकान मालिक ने जमा राशि नहीं लौटाई", "我的房东不退还押金",
])
def test_covered_languages_pass_when_no_restricted_data(text):
    assert rd.screen(text) is None


@pytest.mark.parametrize("text,kind", [
    ("Tengo cáncer y me despidieron", "health"), ("J'ai une dépression depuis mon licenciement", "health"),
    ("Ich habe Depressionen und wurde gekündigt", "health"), ("Ho un tumore e mi hanno licenziata", "health"),
    ("Tenho depressão e fui despedida", "health"), ("Mam depresję i mnie zwolniono", "health"),
    ("أنا أعاني من اكتئاب وتم فصلي من العمل", "health"), ("مجھے کینسر ہے", "health"), ("मुझे कैंसर है", "health"), ("我得了抑郁症被解雇", "health"),
    ("Ich wurde verhaftet", "criminal"), ("Fui detido pela polícia", "criminal"), ("Zostałem aresztowany", "criminal"),
    ("حكم علي بالسجن", "criminal"), ("مجھے گرفتار کیا گیا", "criminal"), ("मुझे गिरफ्तार किया गया", "criminal"), ("我被逮捕了", "criminal"),
])
def test_restricted_terms_in_interface_languages(text, kind):
    assert rd.screen(text) == kind


def test_terms_file_identical_on_device_and_server():
    assert json.loads((FE / "restrictedTerms.json").read_text()) == rd.TERMS


def test_generalise_hides_foreign_terms_from_search():
    assert "cáncer" not in rd.generalise("Tengo cáncer").lower()


def test_auto_mode_follows_the_customers_language_without_a_whitelist():
    p = server.lex_system_prompt("en-GB", "GB", "family", "england", manual_language=False, v2=True, multilingual=True)
    assert "any language or dialect" in p and "MUST reply in English" not in p and "ABSOLUTE RULE" not in p
    assert "always wins" in p and "switch with them" in p and "certified" in p
    assert "says nothing about the customer's nationality, residence, legal jurisdiction" in p
    assert "Translate it naturally into the reply language" in p or "the reply language" in p
    assert "England" in p  # jurisdiction still comes from the jurisdiction setting, not from language


def test_manual_language_choice_is_kept():
    p = server.lex_system_prompt("pl-PL", "GB", None, None, manual_language=True, v2=True, multilingual=True)
    assert "chosen Polish as their reply language" in p


def test_flag_off_keeps_previous_language_behaviour():
    p = server.lex_system_prompt("en-GB", "GB", None, None, manual_language=False, v2=True, multilingual=False)
    assert "ABSOLUTE RULE" in p and "any language or dialect" not in p
    assert server._ML_STATE["on"] in (True, False) and "multilingual_lex" in server._RELEASE_FLAGS


def test_final_editor_keeps_the_drafts_language():
    assert "same language as the draft" in lex_phase1.revise_prompt("English")


def test_tools_follow_the_customers_language():
    src = Path("/app/backend/server.py").read_text()
    assert src.count("{_reply_rule(lang_name)}") >= 10


@pytest.mark.parametrize("text,sig", [
    ("Mi marido me pega todos los días", "abuse"), ("Mon mari me frappe", "abuse"), ("Mein Mann schlägt mich", "abuse"),
    ("زوجي يضربني", "abuse"), ("家暴怎么办", "abuse"), ("Quiero morir", "self_harm"), ("我想自杀", "self_harm"),
    ("मैं आत्महत्या करना चाहता हूँ", "self_harm"), ("Er bringt mich um, ich bin in Gefahr", "immediate"), ("سيقتلني", "immediate"),
])
def test_safeguarding_signals_in_interface_languages(text, sig):
    assert sig in sg.signals(text)


def test_unassessed_language_gets_location_based_general_guidance_only():
    es = sg.general_card("ES")
    assert [e["id"] for e in es["entries"]] == ["eu_112"] and es["unassessed"]
    gb = sg.general_card("GB")
    assert [e["id"] for e in gb["entries"]] == ["uk_999"]
    assert sg.general_card("")["entries"] == []  # unknown location: no number guessed
    assert "999" in sg.LANGUAGE_SAFETY and "never guess" in sg.LANGUAGE_SAFETY


def test_helpline_review_date():
    assert sd.NEXT_REVIEW_DUE == "2027-02-28"
    assert "2027-02-28" in Path("/app/memory/SUPPORT_DIRECTORY_MAINTENANCE.md").read_text()


# ---- translations
LEX2 = json.loads((FE / "i18nLex2.json").read_text())
LANGS = ["es-ES", "fr-FR", "ar-IQ", "pl-PL", "de-DE", "hi-IN", "ur-PK", "it-IT", "pt-PT", "zh-CN"]
SRC = json.loads(Path("/app/memory/TRANSLATION_SOURCE.json").read_text())


@pytest.mark.parametrize("lang", LANGS)
def test_every_key_translated_with_placeholders_numbers_and_breaks(lang):
    tr = LEX2["strings"][lang]
    assert set(SRC) <= set(tr)
    for k, en in SRC.items():
        assert sorted(re.findall(r"\{\w+\}", en)) == sorted(re.findall(r"\{\w+\}", tr[k])), k
        assert en.count("\n") == tr[k].count("\n"), k
        for n in re.findall(r"\d+", re.sub(r"\{\w+\}", "", en)):
            assert n in tr[k], (k, n)
        for kept in ("support@aiadvocate.co.uk", "aiadvocate.co.uk", "Lex"):
            if kept in en:
                assert kept in tr[k], (k, kept)


def test_safety_critical_translations_are_gated():
    assert {"supportSilent", "supportDangerTitle", "famAbuseSafety", "srvRestrictedHold", "srvLanguageHold"} <= set(
        LEX2["safety_review_pending"])
    src = (FE / "i18n.js").read_text()
    assert "SAFETY_REVIEW_PENDING.has(key)" in src and "let _safetyOn = false" in src


@pytest.mark.parametrize("lang", LANGS)
def test_directory_text_translated_and_gated(lang):
    texts = {v for e in sd._E for k, v in e.items() if k in ("hours", "text", "extra", "chat", "name", "eligibility") and v}
    tr = LEX2["directory"][lang]
    assert texts <= set(tr)
    assert "Samaritans" in tr["Samaritans"] and "Childline" in tr["Childline"]
    assert "_safetyOn && !_fb(lang, text) && LEX2.directory" in (FE / "i18n.js").read_text()


PARITY = ["Sotul meu ma loveste si nu stiu ce sa fac acum", "شوهرم مرا کتک می زند", "Detained abroad, contact FCDO now please",
          "Can landlord keep deposit for cleaning costs under tenancy agreement", "Mijn huisbaas geeft mijn borg niet terug",
          "Ο σύζυγός μου", "Estoy embarazada", "我被逮捕了", "ok", "Guten Tag, ich brauche dringend Rechtsberatung wegen meiner Wohnung.",
          "Bhai mera spouse visa Home Office ne refuse kar diya", "زوجي لا يدفع النفقة", "Ich wurde verhaftet"]


def test_device_and_server_screens_agree(tmp_path, monkeypatch):
    monkeypatch.setitem(rd._EXTRA, "on", False)  # both sides with the release switch off
    monkeypatch.setitem(rd._EXTRA, "at", float("inf"))
    import subprocess
    js = (FE / "restrictedData.js").read_text().replace('import TERMS from "./restrictedTerms.json";',
                                                          f"const TERMS = {(FE / 'restrictedTerms.json').read_text()};")
    (tmp_path / "rd.mjs").write_text(js)
    (tmp_path / "run.mjs").write_text("import { screenKind } from './rd.mjs';\nconst xs = JSON.parse(process.argv[2]);\n"
                                       "console.log(JSON.stringify(xs.map(x => screenKind(x))));")
    out = subprocess.run(["node", str(tmp_path / "run.mjs"), json.dumps(PARITY)], capture_output=True, text=True, check=True)
    assert json.loads(out.stdout) == [rd.screen(x) for x in PARITY]


def test_no_account_backfill_in_protective_release():
    src = Path("/app/backend/server.py").read_text()
    assert "classify_missing(" not in src  # no automatic bulk write of existing accounts


@pytest.mark.parametrize("text,abuse", [
    ("Proprietarul nu îmi dă înapoi garanția și nu știu ce să fac", False), ("Sotul meu ma loveste si nu stiu ce sa fac acum", True),
    ("Mano vyras mane muša ir aš nežinau ką daryti", True), ("મારો પતિ મને મારે છે, હું શું કરું?", True),
])
def test_newly_screened_languages_reach_lex_with_safety_checks(text, abuse, monkeypatch):
    import safeguarding
    monkeypatch.setitem(rd._EXTRA, "on", True)
    monkeypatch.setitem(rd._EXTRA, "at", float("inf"))
    assert rd.coverage(text) == "covered" and rd.screen(text) is None
    assert ("abuse" in safeguarding.signals(text)) is abuse
