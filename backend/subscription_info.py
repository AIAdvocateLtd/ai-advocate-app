"""Key subscription information shown before payment (CCR 2013 reg 13 / DMCC Act 2024 s.257 and SI 2026/1275) and
reused in the after-purchase confirmation. Prices come from the server's plan table, so the text is always current."""

KEY_INFO_VERSION = "v2"
TERMS_URL = "https://aiadvocate.co.uk/terms"
TRADER = "AI Advocate Ltd (company 16612244), 20–22 Wenlock Road, London, England, N1 7GU · support@aiadvocate.co.uk"

T = {
    "en-GB": {
        "title": "Before you subscribe", "month": "month", "year": "year",
        "plan": "{label}: £{price} per {per}, paid now and then every {per}{eq}.",
        "eq": " (equivalent to £{monthly} a month)",
        "renew": "It renews automatically until you end it. There is no minimum term: the minimum you commit to is £{price} (one {per}), and no notice is needed to end it.",
        "cancel": "End it any time in Settings → Cancel subscription or by emailing support@aiadvocate.co.uk. You keep access until the end of the period you have paid for and are not charged again.",
        "cool": "14-day right to cancel: you can cancel within 14 days of subscribing. Because you are asking for your plan to start now, the refund is your payment less a proportionate amount for the days used before you cancel.",
        "yearly": "Pro Yearly contracts made from 1 January 2027 can also be cancelled within 14 days after each yearly renewal, with the renewal payment refunded less a proportionate amount for the days used.",
        "rem_month": "For contracts made from 1 January 2027 we email a reminder 3–7 days before a renewal at least once every six months.",
        "rem_year": "For contracts made from 1 January 2027 we email reminders 21–28 days and 3–7 days before each yearly renewal.",
        "terms": "Full Terms and cancellation information", "start": "I want my plan to start now — continue to payment", "not_now": "Not now"},
    "es-ES": {
        "title": "Antes de suscribirse", "month": "mes", "year": "año",
        "plan": "{label}: {price} £ al {per}, se paga ahora y después cada {per}{eq}.",
        "eq": " (equivale a {monthly} £ al mes)",
        "renew": "Se renueva automáticamente hasta que lo finalice. No hay permanencia mínima: el compromiso mínimo es de {price} £ (un {per}) y no hace falta preaviso para finalizarlo.",
        "cancel": "Finalícelo cuando quiera en Ajustes → Cancelar suscripción o escribiendo a support@aiadvocate.co.uk. Conserva el acceso hasta el final del periodo pagado y no se le vuelve a cobrar.",
        "cool": "Derecho de desistimiento de 14 días: puede cancelar en los 14 días siguientes a la suscripción. Como pide que el plan empiece ya, el reembolso será su pago menos una parte proporcional por los días usados antes de cancelar.",
        "yearly": "Los contratos Pro Anual celebrados desde el 1 de enero de 2027 también pueden cancelarse en los 14 días posteriores a cada renovación anual, con reembolso del pago de renovación menos la parte proporcional de los días usados.",
        "rem_month": "En los contratos celebrados desde el 1 de enero de 2027 le enviamos un recordatorio 3–7 días antes de una renovación al menos cada seis meses.",
        "rem_year": "En los contratos celebrados desde el 1 de enero de 2027 le enviamos recordatorios 21–28 días y 3–7 días antes de cada renovación anual.",
        "terms": "Condiciones completas e información de cancelación", "start": "Quiero que mi plan empiece ya — continuar al pago", "not_now": "Ahora no"},
    "fr-FR": {
        "title": "Avant de vous abonner", "month": "mois", "year": "an",
        "plan": "{label} : {price} £ par {per}, payé maintenant puis chaque {per}{eq}.",
        "eq": " (soit {monthly} £ par mois)",
        "renew": "L'abonnement se renouvelle automatiquement jusqu'à ce que vous y mettiez fin. Aucune durée minimale : votre engagement minimal est de {price} £ (un {per}) et aucun préavis n'est requis.",
        "cancel": "Résiliez à tout moment dans Réglages → Annuler l'abonnement ou par e-mail à support@aiadvocate.co.uk. Vous gardez l'accès jusqu'à la fin de la période payée, sans nouveau prélèvement.",
        "cool": "Droit de rétractation de 14 jours : vous pouvez annuler dans les 14 jours suivant l'abonnement. Comme vous demandez un démarrage immédiat, le remboursement correspond à votre paiement moins une part proportionnelle aux jours utilisés avant l'annulation.",
        "yearly": "Les contrats Pro Annuel conclus à partir du 1er janvier 2027 peuvent aussi être annulés dans les 14 jours suivant chaque renouvellement annuel, avec remboursement du renouvellement moins la part des jours utilisés.",
        "rem_month": "Pour les contrats conclus à partir du 1er janvier 2027, nous envoyons un rappel 3 à 7 jours avant un renouvellement au moins une fois tous les six mois.",
        "rem_year": "Pour les contrats conclus à partir du 1er janvier 2027, nous envoyons des rappels 21 à 28 jours et 3 à 7 jours avant chaque renouvellement annuel.",
        "terms": "Conditions complètes et informations de résiliation", "start": "Je veux que mon offre démarre maintenant — continuer vers le paiement", "not_now": "Pas maintenant"},
    "ar-IQ": {
        "title": "قبل الاشتراك", "month": "شهر", "year": "سنة",
        "plan": "{label}: ‏{price} £ لكل {per}، تُدفع الآن ثم كل {per}{eq}.",
        "eq": " (ما يعادل {monthly} £ شهريًا)",
        "renew": "يتجدد تلقائيًا حتى تنهيه. لا توجد مدة دنيا: الحد الأدنى لالتزامك هو {price} £ (‏{per} واحد)، ولا يلزم أي إشعار لإنهائه.",
        "cancel": "أنهِه في أي وقت من الإعدادات ← إلغاء الاشتراك أو بمراسلة support@aiadvocate.co.uk. يبقى وصولك حتى نهاية الفترة المدفوعة ولن يُخصم منك مجددًا.",
        "cool": "حق الإلغاء خلال 14 يومًا: يمكنك الإلغاء خلال 14 يومًا من الاشتراك. بما أنك تطلب بدء خطتك الآن، يكون الاسترداد هو مبلغك ناقصًا جزءًا متناسبًا مع الأيام المستخدمة قبل الإلغاء.",
        "yearly": "يمكن أيضًا إلغاء عقود Pro السنوية المبرمة اعتبارًا من 1 يناير 2027 خلال 14 يومًا بعد كل تجديد سنوي، مع استرداد مبلغ التجديد ناقصًا الجزء المتناسب مع الأيام المستخدمة.",
        "rem_month": "للعقود المبرمة اعتبارًا من 1 يناير 2027 نرسل تذكيرًا قبل التجديد بـ3–7 أيام مرة واحدة على الأقل كل ستة أشهر.",
        "rem_year": "للعقود المبرمة اعتبارًا من 1 يناير 2027 نرسل تذكيرات قبل كل تجديد سنوي بـ21–28 يومًا وبـ3–7 أيام.",
        "terms": "الشروط الكاملة ومعلومات الإلغاء", "start": "أريد أن تبدأ خطتي الآن — المتابعة إلى الدفع", "not_now": "ليس الآن"},
    "pl-PL": {
        "title": "Zanim wykupisz subskrypcję", "month": "miesiąc", "year": "rok",
        "plan": "{label}: {price} £ za {per}, płatne teraz, a potem co {per}{eq}.",
        "eq": " (równowartość {monthly} £ miesięcznie)",
        "renew": "Odnawia się automatycznie, dopóki jej nie zakończysz. Brak minimalnego okresu: minimalne zobowiązanie to {price} £ (jeden {per}), a zakończenie nie wymaga wypowiedzenia.",
        "cancel": "Zakończ w dowolnym momencie w Ustawienia → Anuluj subskrypcję lub pisząc na support@aiadvocate.co.uk. Dostęp trwa do końca opłaconego okresu i nie pobierzemy kolejnych opłat.",
        "cool": "Prawo do odstąpienia w ciągu 14 dni: możesz anulować w ciągu 14 dni od wykupienia. Ponieważ prosisz o natychmiastowy start, zwrot to Twoja płatność pomniejszona proporcjonalnie o dni wykorzystane przed anulowaniem.",
        "yearly": "Umowy Pro Roczny zawarte od 1 stycznia 2027 r. można też anulować w ciągu 14 dni po każdym odnowieniu rocznym, ze zwrotem opłaty za odnowienie pomniejszonej o wykorzystane dni.",
        "rem_month": "W umowach zawartych od 1 stycznia 2027 r. wysyłamy przypomnienie 3–7 dni przed odnowieniem co najmniej raz na sześć miesięcy.",
        "rem_year": "W umowach zawartych od 1 stycznia 2027 r. wysyłamy przypomnienia 21–28 dni oraz 3–7 dni przed każdym odnowieniem rocznym.",
        "terms": "Pełny regulamin i informacje o anulowaniu", "start": "Chcę, aby plan zaczął się teraz — przejdź do płatności", "not_now": "Nie teraz"},
    "de-DE": {
        "title": "Bevor Sie abonnieren", "month": "Monat", "year": "Jahr",
        "plan": "{label}: {price} £ pro {per}, jetzt fällig und danach jeden {per}{eq}.",
        "eq": " (entspricht {monthly} £ pro Monat)",
        "renew": "Das Abo verlängert sich automatisch, bis Sie es beenden. Keine Mindestlaufzeit: Ihre Mindestverpflichtung beträgt {price} £ (ein {per}), eine Kündigungsfrist gibt es nicht.",
        "cancel": "Jederzeit beenden unter Einstellungen → Abo kündigen oder per E-Mail an support@aiadvocate.co.uk. Der Zugang bleibt bis zum Ende des bezahlten Zeitraums, weitere Zahlungen fallen nicht an.",
        "cool": "14-tägiges Widerrufsrecht: Sie können innerhalb von 14 Tagen nach Abschluss widerrufen. Da Sie einen sofortigen Start verlangen, erhalten Sie Ihre Zahlung abzüglich eines anteiligen Betrags für die bis zum Widerruf genutzten Tage zurück.",
        "yearly": "Pro-Jährlich-Verträge ab dem 1. Januar 2027 können außerdem innerhalb von 14 Tagen nach jeder jährlichen Verlängerung widerrufen werden; die Verlängerungszahlung wird abzüglich der genutzten Tage erstattet.",
        "rem_month": "Bei Verträgen ab dem 1. Januar 2027 senden wir mindestens alle sechs Monate 3–7 Tage vor einer Verlängerung eine Erinnerung.",
        "rem_year": "Bei Verträgen ab dem 1. Januar 2027 senden wir 21–28 Tage und 3–7 Tage vor jeder jährlichen Verlängerung eine Erinnerung.",
        "terms": "Vollständige Bedingungen und Kündigungsinformationen", "start": "Mein Tarif soll jetzt starten — weiter zur Zahlung", "not_now": "Nicht jetzt"},
    "hi-IN": {
        "title": "सदस्यता लेने से पहले", "month": "माह", "year": "वर्ष",
        "plan": "{label}: £{price} प्रति {per}, अभी भुगतान और फिर हर {per}{eq}।",
        "eq": " (£{monthly} प्रति माह के बराबर)",
        "renew": "यह तब तक अपने-आप नवीनीकृत होता है जब तक आप इसे समाप्त न करें। कोई न्यूनतम अवधि नहीं: आपकी न्यूनतम प्रतिबद्धता £{price} (एक {per}) है, और समाप्त करने के लिए किसी नोटिस की ज़रूरत नहीं।",
        "cancel": "सेटिंग्स → सदस्यता रद्द करें में या support@aiadvocate.co.uk पर ईमेल करके कभी भी समाप्त करें। भुगतान की गई अवधि के अंत तक पहुँच रहती है और दोबारा शुल्क नहीं लिया जाता।",
        "cool": "14 दिन में रद्द करने का अधिकार: सदस्यता के 14 दिनों के भीतर रद्द कर सकते हैं। चूँकि आप प्लान अभी शुरू करने को कह रहे हैं, रिफ़ंड आपके भुगतान में से रद्द करने से पहले उपयोग किए गए दिनों का आनुपातिक हिस्सा घटाकर होगा।",
        "yearly": "1 जनवरी 2027 से किए गए Pro वार्षिक अनुबंध हर वार्षिक नवीनीकरण के बाद 14 दिनों के भीतर भी रद्द किए जा सकते हैं; नवीनीकरण भुगतान उपयोग किए गए दिनों का हिस्सा घटाकर लौटाया जाता है।",
        "rem_month": "1 जनवरी 2027 से किए गए अनुबंधों के लिए हम हर छह महीने में कम से कम एक बार नवीनीकरण से 3–7 दिन पहले रिमाइंडर ईमेल करते हैं।",
        "rem_year": "1 जनवरी 2027 से किए गए अनुबंधों के लिए हम हर वार्षिक नवीनीकरण से 21–28 दिन और 3–7 दिन पहले रिमाइंडर ईमेल करते हैं।",
        "terms": "पूरी शर्तें और रद्द करने की जानकारी", "start": "मैं चाहता/चाहती हूँ कि मेरा प्लान अभी शुरू हो — भुगतान पर जाएँ", "not_now": "अभी नहीं"},
    "ur-PK": {
        "title": "سبسکرائب کرنے سے پہلے", "month": "ماہ", "year": "سال",
        "plan": "{label}: ‏£{price} فی {per}، ابھی ادائیگی اور پھر ہر {per}{eq}۔",
        "eq": " (£{monthly} ماہانہ کے برابر)",
        "renew": "یہ خود بخود تجدید ہوتا ہے جب تک آپ اسے ختم نہ کریں۔ کوئی کم از کم مدت نہیں: آپ کی کم از کم ذمہ داری £{price} (ایک {per}) ہے، اور ختم کرنے کے لیے کسی نوٹس کی ضرورت نہیں۔",
        "cancel": "سیٹنگز ← سبسکرپشن منسوخ کریں میں یا support@aiadvocate.co.uk پر ای میل کر کے کسی بھی وقت ختم کریں۔ ادا شدہ مدت کے اختتام تک رسائی رہتی ہے اور دوبارہ رقم نہیں لی جاتی۔",
        "cool": "14 دن میں منسوخی کا حق: سبسکرپشن کے 14 دن کے اندر منسوخ کر سکتے ہیں۔ چونکہ آپ پلان ابھی شروع کرنے کی درخواست کر رہے ہیں، واپسی آپ کی ادائیگی میں سے منسوخی سے پہلے استعمال شدہ دنوں کا متناسب حصہ منہا کر کے ہوگی۔",
        "yearly": "1 جنوری 2027 سے کیے گئے Pro سالانہ معاہدے ہر سالانہ تجدید کے بعد 14 دن کے اندر بھی منسوخ کیے جا سکتے ہیں؛ تجدید کی رقم استعمال شدہ دنوں کا حصہ منہا کر کے واپس کی جاتی ہے۔",
        "rem_month": "1 جنوری 2027 سے کیے گئے معاہدوں کے لیے ہم ہر چھ ماہ میں کم از کم ایک بار تجدید سے 3–7 دن پہلے یاد دہانی ای میل کرتے ہیں۔",
        "rem_year": "1 جنوری 2027 سے کیے گئے معاہدوں کے لیے ہم ہر سالانہ تجدید سے 21–28 دن اور 3–7 دن پہلے یاد دہانی ای میل کرتے ہیں۔",
        "terms": "مکمل شرائط اور منسوخی کی معلومات", "start": "میں چاہتا/چاہتی ہوں کہ میرا پلان ابھی شروع ہو — ادائیگی پر جائیں", "not_now": "ابھی نہیں"},
    "it-IT": {
        "title": "Prima di abbonarti", "month": "mese", "year": "anno",
        "plan": "{label}: {price} £ al {per}, pagato ora e poi ogni {per}{eq}.",
        "eq": " (pari a {monthly} £ al mese)",
        "renew": "Si rinnova automaticamente finché non lo interrompi. Nessuna durata minima: l'impegno minimo è di {price} £ (un {per}) e non serve preavviso per interromperlo.",
        "cancel": "Interrompilo quando vuoi in Impostazioni → Annulla abbonamento o scrivendo a support@aiadvocate.co.uk. Mantieni l'accesso fino alla fine del periodo pagato e non ti verrà addebitato altro.",
        "cool": "Diritto di recesso di 14 giorni: puoi annullare entro 14 giorni dall'abbonamento. Poiché chiedi l'avvio immediato, il rimborso è il pagamento meno una quota proporzionale ai giorni usati prima dell'annullamento.",
        "yearly": "I contratti Pro Annuale stipulati dal 1° gennaio 2027 possono essere annullati anche entro 14 giorni da ogni rinnovo annuale, con rimborso del rinnovo meno la quota dei giorni usati.",
        "rem_month": "Per i contratti stipulati dal 1° gennaio 2027 inviamo un promemoria 3–7 giorni prima di un rinnovo almeno una volta ogni sei mesi.",
        "rem_year": "Per i contratti stipulati dal 1° gennaio 2027 inviamo promemoria 21–28 giorni e 3–7 giorni prima di ogni rinnovo annuale.",
        "terms": "Termini completi e informazioni sul recesso", "start": "Voglio che il piano inizi ora — continua al pagamento", "not_now": "Non ora"},
    "pt-PT": {
        "title": "Antes de subscrever", "month": "mês", "year": "ano",
        "plan": "{label}: {price} £ por {per}, pago agora e depois a cada {per}{eq}.",
        "eq": " (equivalente a {monthly} £ por mês)",
        "renew": "Renova-se automaticamente até o terminar. Não há período mínimo: o compromisso mínimo é de {price} £ (um {per}) e não é preciso aviso prévio para terminar.",
        "cancel": "Termine a qualquer momento em Definições → Cancelar subscrição ou por email para support@aiadvocate.co.uk. Mantém o acesso até ao fim do período pago e não volta a ser cobrado.",
        "cool": "Direito de livre resolução de 14 dias: pode cancelar nos 14 dias após subscrever. Como pede que o plano comece já, o reembolso é o seu pagamento menos uma parte proporcional aos dias usados antes de cancelar.",
        "yearly": "Os contratos Pro Anual celebrados a partir de 1 de janeiro de 2027 também podem ser cancelados nos 14 dias após cada renovação anual, com reembolso da renovação menos a parte dos dias usados.",
        "rem_month": "Nos contratos celebrados a partir de 1 de janeiro de 2027 enviamos um lembrete 3–7 dias antes de uma renovação pelo menos uma vez a cada seis meses.",
        "rem_year": "Nos contratos celebrados a partir de 1 de janeiro de 2027 enviamos lembretes 21–28 dias e 3–7 dias antes de cada renovação anual.",
        "terms": "Termos completos e informação de cancelamento", "start": "Quero que o meu plano comece já — continuar para o pagamento", "not_now": "Agora não"},
    "zh-CN": {
        "title": "订阅前须知", "month": "月", "year": "年",
        "plan": "{label}：每{per} £{price}，现在支付，之后每{per}扣费{eq}。",
        "eq": "（相当于每月 £{monthly}）",
        "renew": "订阅会自动续订，直至您终止。没有最低期限：您的最低承诺为 £{price}（一个{per}），终止无需提前通知。",
        "cancel": "可随时在 设置 → 取消订阅 中终止，或发送邮件至 support@aiadvocate.co.uk。您可使用至已付费期限结束，之后不会再扣费。",
        "cool": "14 天取消权：您可在订阅后 14 天内取消。由于您要求套餐立即开始，退款金额为您的付款减去取消前已使用天数的相应比例。",
        "yearly": "自 2027 年 1 月 1 日起订立的 Pro 年付合同，还可在每次年度续订后 14 天内取消，退还续订款项减去已使用天数的相应比例。",
        "rem_month": "对于自 2027 年 1 月 1 日起订立的合同，我们至少每六个月在续订前 3–7 天发送一次提醒邮件。",
        "rem_year": "对于自 2027 年 1 月 1 日起订立的合同，我们在每次年度续订前 21–28 天和 3–7 天发送提醒邮件。",
        "terms": "完整条款及取消信息", "start": "我希望套餐立即开始 — 继续付款", "not_now": "暂不"},
}


def key_info(plan: str, lang: str, price: float, label: str) -> dict:
    s = T.get(lang) or T["en-GB"]
    yearly = plan == "yearly"
    per = s["year"] if yearly else s["month"]
    eq = s["eq"].format(monthly=f"{price / 12:.2f}") if yearly else ""
    lines = [s["plan"].format(label=label, price=f"{price:.2f}", per=per, eq=eq),
             s["renew"].format(price=f"{price:.2f}", per=per), s["cancel"], s["cool"]]
    if yearly:
        lines.append(s["yearly"])
    lines.append(s["rem_year"] if yearly else s["rem_month"])
    return {"version": KEY_INFO_VERSION, "lang": lang if lang in T else "en-GB", "title": s["title"], "lines": lines,
            "terms_label": s["terms"], "terms_url": TERMS_URL, "start": s["start"], "not_now": s["not_now"]}
