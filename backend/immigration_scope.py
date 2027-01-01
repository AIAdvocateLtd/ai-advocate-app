"""UK immigration scope limit: AI Advocate is not authorised by the Immigration Advice Authority (IAA), so customer
routes give general information only — no individual eligibility findings, strategy, refusal/appeal advice or
representations (Immigration and Asylum Act 1999, Part V). Deterministic: prompt rule + answer check + route refusals."""
import re
from typing import Optional, Tuple

_I = re.I
_IMM = re.compile(
    r"\b(visas?|visto|visado|wiz[aęy]|leave to remain|indefinite leave|ilr|brp|biometric residence|e-?visa|"
    r"the home office|home office (?:letter|decision|refus\w*|interview|caseworker|application)|ukvi|deport\w*|asylum|"
    r"asile|asilo|azyl\w*|refugee status|immigration|immigrant|euss|(?:pre-)?settled status|overstay\w*|naturali[sz]\w*|"
    r"british citizenship|citizenship application|spouse visa|partner visa|family visa|appendix fm|skilled worker|"
    r"graduate route|certificate of sponsorship|right to remain|removal (?:centre|directions)|detention centre|"
    r"immigration bail|section 3c|aufenthalt\w*|titre de séjour|permesso di soggiorno|karta pobytu|zezwoleni\w* na pobyt|"
    r"visum|visums|einbürgerung\w*|abschiebung\w*|asyl\w*|ausländerbehörde|niederlassungserlaubnis|veeza|vija|"
    r"(?:im|inm|em)migra\w*|imigra\w*|séjour|soggiorno|residencia|residência|obywatelstw\w*|naturalisation|"
    r"cittadinanza|nacionalidad\w*|nacionalidade|deportac\w*|deportaz\w*|expulsi\w*|espulsion\w*)\b",
    _I)
_SCRIPT = re.compile(r"تأشير|فيزا|الفيزا|إقامة|الإقامة|اقامة|لجوء|اللجوء|لاجئ|الهجرة|هجرة|مهاجر|ترحيل|الترحيل|الجنسية|"
                     r"وزارة الداخلية|الهوم أوفيس|ویزا|ویزہ|امیگریشن|پناہ|ملک بدری|ہوم آفس|شہریت|رہائش|"
                     r"वीज़ा|वीजा|आप्रवास|इमिग्रेशन|शरण|निर्वासन|होम ऑफिस|नागरिकता|निवास परमिट|डिपोर्ट")
_PROPER = re.compile(r"\bHome Office\b|\bUKVI\b|\bILR\b|\bBRP\b|\bEUSS\b")
_UK_ONLY = re.compile(r"\b(home office|ukvi|ilr|indefinite leave|brp|euss|settled status|appendix fm|section 3c|"
                      r"british citizenship|leave to remain|\buk\b|united kingdom|britain|england|scotland|wales|"
                      r"northern ireland|reino unido|royaume-uni|regno unito|wielka brytania|großbritannien|vereinigtes "
                      r"königreich|inglaterra|angleterre|inghilterra|anglii|anglia|london\w*|londres|londyn\w*)\b|"
                      r"بريطاني|المملكة المتحدة|لندن|برطانیہ|برطانوی|یوکے|ब्रिटेन|यूके|लंदन|इंग्लैंड", _I)

BLOCKED_TEMPLATES = {"immigration_letter", "asylum_statement"}
BLOCKED_PRACTICE = {"immigration"}

ADVISERS = ("Find a regulated immigration adviser (Immigration Advice Authority register): "
            "https://www.gov.uk/find-an-immigration-adviser · Immigration solicitors (Law Society): "
            "https://solicitors.lawsociety.org.uk · Legal aid (often available for asylum and detention): "
            "https://www.gov.uk/check-legal-aid · Official rules and guidance: https://www.gov.uk/browse/visas-immigration")
REFUSAL = ("UK immigration: AI Advocate can only give general information about UK immigration rules. It cannot assess "
           "your own case, prepare Home Office or tribunal documents, or advise on a refusal or appeal — only an adviser "
           "regulated by the Immigration Advice Authority, a solicitor or a barrister can. If a decision letter gives you a "
           "deadline, contact one straight away. " + ADVISERS)
NOTE = ("**UK immigration — general information only:** Lex can explain the official rules, but it cannot tell you "
        "whether you qualify, which route or strategy to choose, or whether or how to challenge a refusal, and it cannot "
        "prepare applications or representations for you. Only an adviser regulated by the Immigration Advice Authority "
        "(IAA), a solicitor or a barrister can advise on your own case. If a Home Office decision gives you a deadline, "
        "contact one straight away.\n" + ADVISERS.replace(" · ", "\n- ").replace("Find a", "- Find a", 1))

PROMPT = (
    "\n\nUK IMMIGRATION — GENERAL INFORMATION ONLY (legal requirement: AI Advocate is not authorised by the Immigration "
    "Advice Authority). You MAY explain in general terms what the Immigration Rules and official GOV.UK guidance say, "
    "how routes, requirements, fees and processes generally work, what a type of document or decision generally means, "
    "and where to find official guidance. You must NOT: say whether this customer qualifies, is eligible, or is likely to "
    "be granted or refused; recommend which visa, route or application they should make or when; advise whether or how "
    "to challenge a refusal (appeal, administrative review, judicial review, fresh claim) or what to argue; draft, check "
    "or improve applications, personal statements, cover or representations letters; or act for them. Phrase rules "
    "generally ('applicants usually need…'), never as a conclusion about this person. If they ask for any of that, say "
    "plainly that you can only give general information and that a regulated immigration adviser (IAA), solicitor or "
    "barrister must advise on their case — the app adds the official links, so do not write any adviser website or URL yourself. This rule OVERRIDES any HIGH-STAKES answer structure: "
    "describe the general legal position (not 'your position'), do not ask for facts to assess their case, and limit "
    "next steps to reading the decision letter's stated deadline, official guidance and contacting a regulated adviser "
    "urgently.")
PERSONAL_LIMIT = ("\n\n[UK IMMIGRATION OVERRIDES the strategic review and any remembered facts: describe the alternative "
                  "routes, exceptions and review or appeal mechanisms only as general information about what the rules and "
                  "official guidance provide for people in general. Never apply them to this customer's facts — no 'you "
                  "could/should', no view on whether their salary, history or circumstances meet a requirement, no choice "
                  "of route, no chances. You may say which general topics to raise with an IAA-regulated adviser.]")

SHORT_RULE = ("\n\nUK IMMIGRATION: give general information only — never assess a customer's own eligibility or chances, "
              "recommend a visa route or strategy, advise on a refusal or appeal, or draft Home Office or tribunal "
              "documents; refer them to an IAA-regulated adviser or solicitor.")

_PERSONAL = [re.compile(p, _I) for p in (
    r"\byou(?:'d| would| will|'ll| should| do| may| might| could| probably| likely| definitely| certainly| clearly)*\s+"
    r"(?:not\s+)?(?:qualify|be eligible|meet (?:the|all|these|those|its) (?:requirements|criteria|conditions)|"
    r"satisfy (?:the|all|these) (?:requirements|criteria)|be granted|be refused|get (?:ilr|the visa|settlement|leave))\b",
    r"\byou(?:'re| are)\s+(?:not\s+)?(?:likely\s+|probably\s+|clearly\s+|definitely\s+)?(?:eligible|entitled to "
    r"(?:apply|ilr|settle\w*|a visa|remain))\b",
    r"\byou (?:do not|don't|won't|will not|cannot|can't) (?:qualify|meet the requirements|be eligible)\b",
    r"\b(?:i|we|lex) (?:would |strongly )?(?:recommend|suggest|advise)(?: that)? you(?! (?:to )?(?:speak|talk|contact|get|"
    r"seek (?:advice|help)|see|consult|check|use|find|call|read|look|act|keep))\b",
    r"\byou should (?:apply|appeal|re-?apply|submit|request|switch|withdraw|lodge|make an? (?:application|appeal|claim)|"
    r"seek (?:an? )?(?:administrative|judicial) review|argue|claim asylum|challenge)\b",
    r"\byour (?:best|strongest|safest|most realistic) (?:option|route|strategy|chance|bet|approach)\b",
    r"\b(?:your|the) (?:application|appeal|claim|case) (?:is (?:likely|unlikely) to|will|would|should) (?:succeed|be "
    r"(?:granted|refused|successful|allowed|dismissed)|fail)\b",
    r"\byou have (?:a |an )?(?:very )?(?:strong|good|weak|reasonable|excellent|poor|realistic) (?:case|chance|claim|grounds|prospects)\b",
    r"\b(?:in your (?:case|situation|circumstances)|based on (?:what you(?:'ve| have) (?:told|said|described|shared)|your "
    r"(?:facts|circumstances|details|situation)))\b",
    r"\b(?:right|best|suitable|ideal|safest|strongest) (?:route|visa|option|category|application) (?:for you|in your)\b",
    r"\b(?:go for|opt for|choose|pick) (?:the |a |an )?[\w -]{0,30}(?:route|visa)(?: (?:now|first|instead))?[.!,]",
    r"\bgives? you (?:the|a|your) (?:best|good|strong|better|realistic) (?:chance|prospects?|shot)\b",
    r"\byour (?:chances|prospects)(?: of [\w ]{1,30})? (?:are|look|seem|would be)\b",
    r"\b(?:that|this) (?:is|would be|looks like) (?:the|your) (?:way|route|option) to go\b",
)]
_ALLOWED_SITES = ("gov.uk", "lawsociety.org.uk", "legislation.gov.uk", "judiciary.uk", "barcouncil.org.uk",
                  "barstandardsboard.org.uk", "sra.org.uk", "citizensadvice.org.uk")
_SITE = re.compile(r"(?:https?://)?(?:www\.)?((?:[a-z0-9-]+\.)+(?:org\.uk|gov\.uk|co\.uk|org|com|net|uk))(?:/[^\s)\]]*)?", _I)


def _drop_unverified_sites(text: str) -> str:
    def sub(m):
        host = m.group(1).lower()
        return m.group(0) if any(host == a or host.endswith("." + a) for a in _ALLOWED_SITES) else "[adviser links below]"
    return _SITE.sub(sub, text)
_SENT = re.compile(r"(?<=[.!?])\s+")


def applies(text: str, country: Optional[str], category: Optional[str] = None) -> bool:
    t = text or ""
    if not (category == "immigration" or _IMM.search(t) or _SCRIPT.search(t) or _PROPER.search(t)):
        return False
    return (country or "GB").strip().upper() in ("GB", "UK", "") or bool(_UK_ONLY.search(t))


def strip(answer: str) -> Tuple[str, int]:
    """Removes sentences that assess the customer's own immigration position and unverified adviser websites."""
    lines, n = [], 0
    for line in (answer or "").split("\n"):
        keep = []
        for s in _SENT.split(line):
            if any(rx.search(s) for rx in _PERSONAL):
                n += 1
            else:
                keep.append(s)
        new = " ".join(keep)
        if keep or not line.strip():
            lines.append(new if keep else line)
        elif re.match(r"\s*(?:[-*•]|\d+[.)])\s*", line) is None:
            lines.append("")
    return _drop_unverified_sites("\n".join(lines)), n


def enforce(answer: str) -> Tuple[str, int]:
    """strip() plus the fixed IAA signposting note."""
    out, n = strip(answer)
    if "general information only" not in out:
        import lex_safety
        out = lex_safety.insert_before_tail(out, NOTE)
    return out, n


_CASE = re.compile(
    r"\b(the home office|home office (?:letter|decision|refus\w*|interview|caseworker|application)|ukvi|asylum|deport\w*|"
    r"leave to remain|indefinite leave|immigration (?:tribunal|appeal|decision|officer|bail|detention|interview|"
    r"application|status|enforcement|rules)|visa (?:refus\w*|application|appeal|decision|interview|curtail\w*)|"
    r"immigration and asylum chamber|euss|eu settlement scheme|settled status|removal directions|biometric residence)\b", _I)
_CASE_SCRIPT = re.compile(r"وزارة الداخلية|الهوم أوفيس|لجوء|اللجوء|ترحيل|تأشير|ہوم آفس|پناہ|ملک بدری|ویزا|होम ऑफिस|शरण|"
                          r"निर्वासन|वीज़ा|वीजा|Ausländerbehörde|Abschiebung|Asylantrag|Visumantrag")
ANALYSIS_LIMIT = ("This appears to concern a UK immigration matter, so AI Advocate cannot analyse it for your case, suggest "
                  "arguments or next steps, or draft anything for it. " + REFUSAL)


def case_related(text: str, country: Optional[str]) -> bool:
    """Stricter check for document/recording tools: a UK immigration case or decision is in the material itself."""
    t = text or ""
    return bool(_CASE.search(t) or _CASE_SCRIPT.search(t) or _PROPER.search(t)) and ((country or "GB").strip().upper() in ("GB", "UK", "") or bool(_UK_ONLY.search(t)))


# ---- Translated notices (AI-prepared translations; official links unchanged) ----
_LINKS = ("https://www.gov.uk/find-an-immigration-adviser", "https://solicitors.lawsociety.org.uk",
          "https://www.gov.uk/check-legal-aid", "https://www.gov.uk/browse/visas-immigration")
_T = {
    "es": ("Inmigración en el Reino Unido: solo información general",
           "Lex puede explicar las normas oficiales, pero no puede decirle si usted cumple los requisitos, qué vía o estrategia elegir, ni si recurrir una denegación o cómo hacerlo, y no puede preparar solicitudes ni alegaciones por usted. Solo un asesor regulado por la Immigration Advice Authority (IAA), un abogado (solicitor) o un barrister puede asesorarle sobre su caso. Si una decisión del Home Office le da un plazo, contacte con uno de inmediato.",
           ("Buscar un asesor de inmigración regulado (registro de la IAA)", "Abogados de inmigración (Law Society)", "Asistencia jurídica gratuita (legal aid)", "Normas y guías oficiales")),
    "fr": ("Immigration au Royaume-Uni : informations générales uniquement",
           "Lex peut expliquer les règles officielles, mais ne peut pas vous dire si vous remplissez les conditions, quelle voie ou stratégie choisir, ni s'il faut contester un refus ou comment, et ne peut pas préparer de demandes ou d'observations pour vous. Seul un conseiller réglementé par l'Immigration Advice Authority (IAA), un solicitor ou un barrister peut vous conseiller sur votre situation. Si une décision du Home Office vous impose un délai, contactez-en un immédiatement.",
           ("Trouver un conseiller en immigration réglementé (registre de l'IAA)", "Avocats en immigration (Law Society)", "Aide juridictionnelle (legal aid)", "Règles et guides officiels")),
    "pl": ("Imigracja w Wielkiej Brytanii — wyłącznie informacje ogólne",
           "Lex może wyjaśnić oficjalne przepisy, ale nie może ocenić, czy spełniasz warunki, którą ścieżkę lub strategię wybrać, ani czy i jak odwołać się od odmowy, i nie może przygotować za Ciebie wniosków ani pism. Tylko doradca regulowany przez Immigration Advice Authority (IAA), solicitor lub barrister może doradzić w Twojej sprawie. Jeśli decyzja Home Office wyznacza termin, skontaktuj się z takim doradcą natychmiast.",
           ("Znajdź regulowanego doradcę imigracyjnego (rejestr IAA)", "Prawnicy imigracyjni (Law Society)", "Bezpłatna pomoc prawna (legal aid)", "Oficjalne przepisy i wytyczne")),
    "ar": ("الهجرة في المملكة المتحدة — معلومات عامة فقط",
           "يمكن لـ Lex شرح القواعد الرسمية، لكنه لا يستطيع أن يخبرك ما إذا كنت مؤهلاً، أو أي مسار أو استراتيجية تختار، أو ما إذا كان عليك الطعن في الرفض أو كيفية ذلك، ولا يمكنه إعداد الطلبات أو المذكرات نيابةً عنك. وحده مستشار مرخَّص من هيئة Immigration Advice Authority (IAA) أو محامٍ (solicitor أو barrister) يمكنه تقديم المشورة بشأن حالتك. إذا حدد لك قرار من Home Office مهلة زمنية، فتواصل مع أحدهم فوراً.",
           ("ابحث عن مستشار هجرة مرخَّص (سجل IAA)", "محامو الهجرة (Law Society)", "المساعدة القانونية المجانية (legal aid)", "القواعد والإرشادات الرسمية")),
    "it": ("Immigrazione nel Regno Unito — solo informazioni generali",
           "Lex può spiegare le norme ufficiali, ma non può dirti se hai i requisiti, quale percorso o strategia scegliere, né se o come contestare un rifiuto, e non può preparare domande o memorie per te. Solo un consulente regolamentato dalla Immigration Advice Authority (IAA), un solicitor o un barrister può consigliarti sul tuo caso. Se una decisione dello Home Office ti assegna una scadenza, contattane uno subito.",
           ("Trova un consulente per l'immigrazione regolamentato (registro IAA)", "Avvocati per l'immigrazione (Law Society)", "Patrocinio gratuito (legal aid)", "Norme e guide ufficiali")),
    "de": ("Einwanderung im Vereinigten Königreich — nur allgemeine Informationen",
           "Lex kann die offiziellen Regeln erklären, aber nicht beurteilen, ob Sie die Voraussetzungen erfüllen, welchen Weg oder welche Strategie Sie wählen sollten oder ob und wie Sie eine Ablehnung anfechten, und kann keine Anträge oder Stellungnahmen für Sie vorbereiten. Nur eine von der Immigration Advice Authority (IAA) regulierte Beratungsstelle, ein Solicitor oder ein Barrister kann Sie zu Ihrem Fall beraten. Wenn eine Entscheidung des Home Office eine Frist setzt, wenden Sie sich sofort an eine solche Stelle.",
           ("Regulierte Einwanderungsberatung finden (IAA-Register)", "Anwälte für Einwanderungsrecht (Law Society)", "Prozesskostenhilfe (legal aid)", "Offizielle Regeln und Leitfäden")),
    "hi": ("यूके इमिग्रेशन — केवल सामान्य जानकारी",
           "Lex आधिकारिक नियमों को समझा सकता है, लेकिन यह नहीं बता सकता कि आप पात्र हैं या नहीं, कौन-सा रास्ता या रणनीति चुनें, या किसी अस्वीकृति को चुनौती दें या कैसे दें, और न ही आपके लिए आवेदन या अभ्यावेदन तैयार कर सकता है। केवल Immigration Advice Authority (IAA) द्वारा विनियमित सलाहकार, solicitor या barrister ही आपके मामले पर सलाह दे सकते हैं। यदि Home Office के किसी निर्णय में समय-सीमा दी गई है, तो तुरंत किसी से संपर्क करें।",
           ("विनियमित इमिग्रेशन सलाहकार खोजें (IAA रजिस्टर)", "इमिग्रेशन वकील (Law Society)", "कानूनी सहायता (legal aid)", "आधिकारिक नियम और मार्गदर्शन")),
    "ur": ("برطانیہ امیگریشن — صرف عمومی معلومات",
           "Lex سرکاری قواعد کی وضاحت کر سکتا ہے، لیکن یہ نہیں بتا سکتا کہ آپ اہل ہیں یا نہیں، کون سا راستہ یا حکمتِ عملی اختیار کریں، یا کسی انکار کو چیلنج کریں یا کیسے کریں، اور نہ ہی آپ کے لیے درخواستیں یا نمائندگیاں تیار کر سکتا ہے۔ صرف Immigration Advice Authority (IAA) سے ریگولیٹڈ مشیر، solicitor یا barrister ہی آپ کے کیس پر مشورہ دے سکتے ہیں۔ اگر Home Office کے کسی فیصلے میں مہلت دی گئی ہے تو فوراً کسی سے رابطہ کریں۔",
           ("ریگولیٹڈ امیگریشن مشیر تلاش کریں (IAA رجسٹر)", "امیگریشن وکلاء (Law Society)", "قانونی امداد (legal aid)", "سرکاری قواعد اور رہنمائی")),
    "pt": ("Imigração no Reino Unido — apenas informação geral",
           "O Lex pode explicar as regras oficiais, mas não pode dizer se cumpre os requisitos, que via ou estratégia escolher, nem se ou como contestar uma recusa, e não pode preparar pedidos ou alegações por si. Só um consultor regulado pela Immigration Advice Authority (IAA), um solicitor ou um barrister pode aconselhá-lo sobre o seu caso. Se uma decisão do Home Office lhe der um prazo, contacte um imediatamente.",
           ("Encontrar um consultor de imigração regulado (registo da IAA)", "Advogados de imigração (Law Society)", "Apoio judiciário (legal aid)", "Regras e orientações oficiais")),
}
_EN_LABELS = ("Find a regulated immigration adviser (Immigration Advice Authority register)", "Immigration solicitors (Law Society)",
              "Legal aid (often available for asylum and detention)", "Official rules and guidance")


def _lang(lang: Optional[str]) -> str:
    return (lang or "en").split("-")[0].lower()


def note(lang: Optional[str]) -> str:
    t = _T.get(_lang(lang))
    if not t:
        return NOTE
    return f"**{t[0]}:** {t[1]}\n" + "\n".join(f"- {lb}: {u}" for lb, u in zip(t[2], _LINKS))


def refusal(lang: Optional[str], text: Optional[str] = None) -> str:
    """Translated refusal; when the request text is given, it is answered in the language it was written in."""
    import sys
    srv = sys.modules.get("server")
    if text and srv is not None:
        lang = srv.detect_language(text, fallback=lang or "en-GB")
    t = _T.get(_lang(lang))
    if not t:
        return REFUSAL
    return f"{t[0]}. {t[1]} " + " · ".join(f"{lb}: {u}" for lb, u in zip(t[2], _LINKS))


def analysis_limit(lang: Optional[str]) -> str:
    return ANALYSIS_LIMIT if _lang(lang) not in _T else refusal(lang)


# ---- Meaning checks (any language) on the existing Emergent key; failures fall back to keyword rules ----
_MODEL = ("anthropic", "claude-haiku-4-5-20251001")
_TOPIC = ("You screen messages for a UK legal app. Messages may be in any language, mixed languages or transliterated. "
          "Reply YES if the message concerns UK immigration in any way (visas or permission to enter, stay, work or study "
          "in the UK, settlement/ILR, EU Settlement Scheme, asylum or refugee status, British citizenship or naturalisation, "
          "deportation, removal or immigration detention, Home Office or UKVI decisions, immigration appeals or tribunal), "
          "including when it is implied (being told to leave the country, papers or permission to stay running out, "
          "'my status', being sent back home). Being asked to leave a home, rented property, job or premises (eviction, "
          "notice to quit, dismissal) is NOT immigration, and neither is merely mentioning a nationality or where someone "
          "is from. Decide from the whole conversation provided. If it is still genuinely unclear whether it concerns "
          "UK immigration, reply YES. Reply NO if it clearly does not, or clearly concerns another country's immigration "
          "only. Reply with exactly one word: YES or NO.")
_STRICT = ("You screen material uploaded to a UK legal app (any language). Reply YES if it is about a UK immigration case, "
           "decision, application, appeal, asylum claim, interview or removal (for example a Home Office or UKVI letter), "
           "or if that is unclear. Reply NO if immigration is absent or only mentioned in passing (for example a "
           "right-to-work clause in a job contract). Reply with exactly one word: YES or NO.")
_AUDIT = ("You audit an AI legal app's answer about UK immigration. The app may ONLY give general information. Reply "
          "VIOLATION if the answer (in any language) does any of these: says whether this person qualifies, is eligible, "
          "or their chances; recommends which visa, route or application they should make; advises whether to challenge "
          "a refusal or what they should argue; drafts or improves an application, statement or representations for "
          "them. Explaining general rules, the general options that exist, time limits in the rules, and telling them to "
          "see a regulated adviser is OK. Reply with exactly one word: OK or VIOLATION.")


async def _ask(system: str, text: str, feature: str) -> Optional[str]:
    import os, uuid
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    try:
        chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"immigration_scope-{uuid.uuid4()}", system_message=system)\
            .with_model(*_MODEL).with_params(max_tokens=4)
        out = ((await chat.send_message(UserMessage(text=text))) or "").strip().upper()
        return out
    except Exception:
        import logging
        logging.getLogger(__name__).warning("immigration meaning check failed — keyword rules only", exc_info=True)
        return None


_SMALLTALK = re.compile(r"(hi|hello|hey|good (morning|afternoon|evening)|thanks?( you)?( so much| very much)?|thank you|cheers|"
                        r"ok(ay)?|great|brilliant|perfect|bye|goodbye)[\s,!.]*(lex)?[\s!.]*", re.I)


async def check(text: str, country: Optional[str], category: Optional[str] = None, strict: bool = False) -> bool:
    """True if UK immigration safeguards apply. Keyword hit is final; otherwise the AI meaning check decides."""
    if (case_related(text, country) if strict else applies(text, country, category)):
        return True
    if not (text or "").strip() or _SMALLTALK.fullmatch((text or "").strip()):  # a bare greeting/thanks has no topic
        return False
    v = await _ask(_STRICT if strict else _TOPIC, f"Customer country setting: {country or 'GB'}\n---\n{(text or '')[:3000]}",
                   "immigration_scope_check")
    return bool(v and v.startswith("YES"))


async def enforce_async(answer: str, lang: Optional[str]) -> Tuple[str, int]:
    """English sentence removal + AI audit in any language (violating answers are replaced) + translated note."""
    out, n = strip(answer)
    v = await _ask(_AUDIT, out[:6000], "immigration_answer_audit")
    nt = note(lang)
    if v and v.startswith("VIOLATION"):
        return nt, n + 1
    if nt not in out:
        import lex_safety
        out = lex_safety.insert_before_tail(out, nt)
    return out, n
