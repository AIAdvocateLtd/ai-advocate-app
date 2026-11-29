# Safety-critical wording for professional language review
Shown in production only after review, when the owner switches on `safety_translations`. Until then customers see the verified English.
Reviewer: check meaning, tone and clarity. Don't change numbers (999, 112, 55), placeholders `{x}`, organisation names or line breaks (⏎).
Source of truth for edits: `frontend/src/i18nLex2.json` (`strings` and `directory`).

## Part 1 — the 14 safety-critical lines

### supportSilent
- **en-GB:** Can't speak? On a mobile, call 999, listen to the operator and press 55 when asked. Pressing 55 doesn't share your location. From a landline, stay on the line.
- **es-ES:** ¿No puedes hablar? Desde un móvil, llama al 999, escucha a la operadora o al operador y pulsa 55 cuando te lo indiquen. Pulsar 55 no comparte tu ubicación. Desde un teléfono fijo, no cuelgues.
- **fr-FR:** Vous ne pouvez pas parler ? Depuis un mobile, appelez le 999, écoutez l'opérateur et appuyez sur 55 lorsqu'on vous le demande. Appuyer sur 55 ne partage pas votre position. Depuis un téléphone fixe, restez en ligne.
- **ar-IQ:** لا تستطيع الكلام؟ من هاتف محمول، اتصل بالرقم 999 واستمع إلى عامل الطوارئ واضغط 55 عند الطلب. الضغط على 55 لا يشارك موقعك. من هاتف أرضي، ابقَ على الخط.
- **pl-PL:** Nie możesz mówić? Na telefonie komórkowym zadzwoń pod 999, słuchaj operatora i naciśnij 55, gdy zostaniesz o to poproszony. Naciśnięcie 55 nie udostępnia Twojej lokalizacji. Z telefonu stacjonarnego pozostań na linii.
- **de-DE:** Sie können nicht sprechen? Rufen Sie mit dem Handy 999 an, hören Sie auf die Vermittlung und drücken Sie 55, wenn Sie dazu aufgefordert werden. Das Drücken von 55 gibt Ihren Standort nicht weiter. Bleiben Sie bei einem Festnetzanschluss in der Leitung.
- **hi-IN:** बोल नहीं सकते? मोबाइल पर 999 पर कॉल करें, ऑपरेटर की बात सुनें और पूछे जाने पर 55 दबाएँ। 55 दबाने से आपकी लोकेशन साझा नहीं होती। लैंडलाइन से कॉल करें तो लाइन पर बने रहें।
- **ur-PK:** بول نہیں سکتے؟ موبائل پر 999 پر کال کریں، آپریٹر کی بات سنیں اور کہا جائے تو 55 دبائیں۔ 55 دبانے سے آپ کی لوکیشن شیئر نہیں ہوتی۔ لینڈ لائن سے کال کی ہو تو لائن پر رہیں۔
- **it-IT:** Non puoi parlare? Da un cellulare, chiama il 999, ascolta l'operatore e premi 55 quando richiesto. Premere 55 non condivide la tua posizione. Da un telefono fisso, resta in linea.
- **pt-PT:** Não pode falar? Num telemóvel, ligue 999, ouça o operador e prima 55 quando lhe for pedido. Premir 55 não partilha a sua localização. De um telefone fixo, permaneça na linha.
- **zh-CN:** 无法说话？使用手机时，请拨打 999，听从接线员指示，在被提示时按 55。按 55 不会共享您的位置。使用座机时，请保持通话。

### supportDangerTitle
- **en-GB:** In immediate danger?
- **es-ES:** ¿Estás en peligro inmediato?
- **fr-FR:** En danger immédiat ?
- **ar-IQ:** هل أنت في خطر مباشر؟
- **pl-PL:** Jesteś w bezpośrednim niebezpieczeństwie?
- **de-DE:** In unmittelbarer Gefahr?
- **hi-IN:** तत्काल खतरे में हैं?
- **ur-PK:** فوری خطرے میں ہیں؟
- **it-IT:** Sei in pericolo immediato?
- **pt-PT:** Em perigo imediato?
- **zh-CN:** 正处于紧急危险中？

### supportLocalEmergency
- **en-GB:** Contact your local emergency services. Choose where you are now to see verified numbers.
- **es-ES:** Contacta con los servicios de emergencia de tu zona. Elige dónde estás ahora para ver los números verificados.
- **fr-FR:** Contactez les services d'urgence locaux. Choisissez où vous êtes actuellement pour voir les numéros vérifiés.
- **ar-IQ:** اتصل بخدمات الطوارئ المحلية لديك. اختر مكانك الآن لعرض الأرقام الموثّقة.
- **pl-PL:** Skontaktuj się z lokalnymi służbami ratunkowymi. Wybierz, gdzie teraz jesteś, aby zobaczyć zweryfikowane numery.
- **de-DE:** Wenden Sie sich an Ihren örtlichen Notdienst. Wählen Sie Ihren aktuellen Standort, um geprüfte Nummern zu sehen.
- **hi-IN:** अपनी स्थानीय आपातकालीन सेवाओं से संपर्क करें। सत्यापित नंबर देखने के लिए चुनें कि आप अभी कहाँ हैं।
- **ur-PK:** اپنی مقامی ہنگامی خدمات سے رابطہ کریں۔ تصدیق شدہ نمبر دیکھنے کے لیے منتخب کریں کہ آپ اس وقت کہاں ہیں۔
- **it-IT:** Contatta i servizi di emergenza locali. Scegli dove ti trovi ora per vedere i numeri verificati.
- **pt-PT:** Contacte os serviços de emergência locais. Escolha onde se encontra agora para ver números verificados.
- **zh-CN:** 请联系当地紧急服务机构。选择您当前所在的地点，即可查看已核实的号码。

### supportLocalEmergencyOther
- **en-GB:** Contact your local emergency services.
- **es-ES:** Contacta con los servicios de emergencia de tu zona.
- **fr-FR:** Contactez les services d'urgence locaux.
- **ar-IQ:** اتصل بخدمات الطوارئ المحلية لديك.
- **pl-PL:** Skontaktuj się z lokalnymi służbami ratunkowymi.
- **de-DE:** Wenden Sie sich an Ihren örtlichen Notdienst.
- **hi-IN:** अपनी स्थानीय आपातकालीन सेवाओं से संपर्क करें।
- **ur-PK:** اپنی مقامی ہنگامی خدمات سے رابطہ کریں۔
- **it-IT:** Contatta i servizi di emergenza locali.
- **pt-PT:** Contacte os serviços de emergência locais.
- **zh-CN:** 请联系当地紧急服务机构。

### famAbuseSafety
- **en-GB:** If you're in immediate danger, call 999 (UK). Mediation is usually not suitable where there is abuse.
- **es-ES:** Si estás en peligro inmediato, llama al 999 (Reino Unido). La mediación normalmente no es adecuada cuando hay maltrato.
- **fr-FR:** Si vous êtes en danger immédiat, appelez le 999 (Royaume-Uni). La médiation n'est généralement pas adaptée en cas de violences.
- **ar-IQ:** إذا كنت في خطر مباشر، اتصل بالرقم 999 (المملكة المتحدة). الوساطة عادةً غير مناسبة عند وجود عنف.
- **pl-PL:** Jeśli jesteś w bezpośrednim niebezpieczeństwie, zadzwoń pod 999 (Wielka Brytania). Mediacja zwykle nie jest odpowiednia, gdy występuje przemoc.
- **de-DE:** Wenn Sie in unmittelbarer Gefahr sind, rufen Sie 999 an (Vereinigtes Königreich). Bei Gewalt ist Mediation in der Regel nicht geeignet.
- **hi-IN:** यदि आप तत्काल खतरे में हैं, तो 999 (यूके) पर कॉल करें। जहाँ हिंसा या दुर्व्यवहार हो, वहाँ मध्यस्थता आमतौर पर उपयुक्त नहीं होती।
- **ur-PK:** اگر آپ کو فوری خطرہ ہے تو 999 (UK) پر کال کریں۔ جہاں تشدد ہو وہاں ثالثی عموماً مناسب نہیں ہوتی۔
- **it-IT:** Se sei in pericolo immediato, chiama il 999 (Regno Unito). La mediazione di solito non è adatta in presenza di violenza.
- **pt-PT:** Se estiver em perigo imediato, ligue 999 (Reino Unido). A mediação normalmente não é adequada quando há violência.
- **zh-CN:** 如果您正处于紧急危险中，请拨打 999（英国）。存在家庭暴力的情况下，通常不适合进行调解。

### srvRestrictedHold
- **en-GB:** For your privacy, Lex cannot currently process certain sensitive personal information, including identifiable health information, criminal allegations, arrests or convictions, and other specially protected personal details.⏎⏎Please rephrase your question without including those personal details. Lex can still help explain general legal rights, procedures and available options.
- **es-ES:** Para proteger tu privacidad, Lex no puede procesar por el momento determinada información personal sensible, como datos de salud identificables, acusaciones penales, detenciones o condenas, y otros datos personales especialmente protegidos.⏎⏎Por favor, reformula tu pregunta sin incluir esos datos personales. Lex puede seguir ayudándote a entender tus derechos generales, los procedimientos y las opciones disponibles.
- **fr-FR:** Pour protéger votre vie privée, Lex ne peut actuellement pas traiter certaines informations personnelles sensibles, notamment les informations de santé identifiables, les accusations pénales, arrestations ou condamnations, et d'autres données personnelles spécialement protégées.⏎⏎Veuillez reformuler votre question sans inclure ces informations personnelles. Lex peut toujours vous aider à comprendre vos droits, les procédures et les options disponibles d'une manière générale.
- **ar-IQ:** حفاظاً على خصوصيتك، لا يستطيع Lex حالياً معالجة بعض المعلومات الشخصية الحساسة، ومنها المعلومات الصحية التي يمكن أن تكشف هوية الشخص، والاتهامات الجنائية، وحالات التوقيف أو الإدانة، وغيرها من البيانات الشخصية المحمية بشكل خاص.⏎⏎يرجى إعادة صياغة سؤالك دون تضمين هذه التفاصيل الشخصية. لا يزال بإمكان Lex شرح الحقوق القانونية العامة والإجراءات والخيارات المتاحة.
- **pl-PL:** Dla Twojej prywatności Lex nie może obecnie przetwarzać niektórych wrażliwych danych osobowych, w tym możliwych do zidentyfikowania informacji o zdrowiu, zarzutów karnych, aresztowań lub wyroków skazujących oraz innych szczególnie chronionych danych osobowych.⏎⏎Sformułuj pytanie ponownie, bez tych danych osobowych. Lex nadal może pomóc wyjaśnić ogólne prawa, procedury i dostępne możliwości.
- **de-DE:** Zum Schutz Ihrer Privatsphäre kann Lex derzeit bestimmte sensible personenbezogene Informationen nicht verarbeiten, darunter identifizierbare Gesundheitsinformationen, strafrechtliche Vorwürfe, Festnahmen oder Verurteilungen sowie andere besonders geschützte personenbezogene Angaben.⏎⏎Bitte formulieren Sie Ihre Frage ohne diese persönlichen Angaben um. Lex kann Ihnen weiterhin allgemeine Rechte, Verfahren und Möglichkeiten erklären.
- **hi-IN:** आपकी गोपनीयता के लिए, Lex फ़िलहाल कुछ संवेदनशील व्यक्तिगत जानकारी को प्रोसेस नहीं कर सकता, जिसमें पहचान योग्य स्वास्थ्य जानकारी, आपराधिक आरोप, गिरफ़्तारियाँ या दोषसिद्धियाँ, और अन्य विशेष रूप से संरक्षित व्यक्तिगत विवरण शामिल हैं।⏎⏎कृपया इन व्यक्तिगत विवरणों के बिना अपना प्रश्न दोबारा लिखें। Lex फिर भी सामान्य कानूनी अधिकार, प्रक्रियाएँ और उपलब्ध विकल्प समझाने में मदद कर सकता है।
- **ur-PK:** آپ کی پرائیویسی کے لیے، Lex فی الحال بعض حساس ذاتی معلومات پر کارروائی نہیں کر سکتا، جن میں قابلِ شناخت صحت کی معلومات، مجرمانہ الزامات، گرفتاریاں یا سزائیں، اور دیگر خصوصی طور پر محفوظ ذاتی تفصیلات شامل ہیں۔⏎⏎براہِ کرم اپنا سوال ان ذاتی تفصیلات کے بغیر دوبارہ لکھیں۔ Lex اب بھی عمومی قانونی حقوق، طریقہ کار اور دستیاب اختیارات سمجھانے میں مدد کر سکتا ہے۔
- **it-IT:** Per la tua privacy, al momento Lex non può elaborare alcune informazioni personali sensibili, tra cui informazioni sanitarie identificabili, accuse penali, arresti o condanne e altri dati personali particolarmente protetti.⏎⏎Riformula la domanda senza includere questi dati personali. Lex può comunque aiutarti a comprendere i diritti, le procedure e le opzioni disponibili in generale.
- **pt-PT:** Para proteger a sua privacidade, o Lex não pode, de momento, tratar determinadas informações pessoais sensíveis, incluindo informações de saúde identificáveis, acusações criminais, detenções ou condenações, e outros dados pessoais especialmente protegidos.⏎⏎Por favor, reformule a sua pergunta sem incluir esses dados pessoais. O Lex continua a poder ajudar a explicar direitos, procedimentos e opções disponíveis em termos gerais.
- **zh-CN:** 为保护您的隐私，Lex 目前无法处理某些敏感个人信息，包括可识别身份的健康信息、刑事指控、逮捕或定罪记录，以及其他受特别保护的个人详细信息。⏎⏎请在不包含这些个人信息的情况下重新表述您的问题。Lex 仍可帮助您了解一般的法律权利、程序和可选方案。

### srvUploadHold
- **en-GB:** For your privacy, Lex cannot currently read uploaded documents, recordings or images while its privacy safeguards are being finalised. You can still describe your situation in general terms, without personal health or criminal details, and Lex can explain your rights, procedures and options.
- **es-ES:** Para proteger tu privacidad, Lex no puede leer por ahora documentos, grabaciones ni imágenes subidos mientras se ultiman las medidas de protección de la privacidad. Aun así, puedes describir tu situación en términos generales, sin datos personales de salud ni penales, y Lex te explicará tus derechos, los procedimientos y tus opciones.
- **fr-FR:** Pour protéger votre vie privée, Lex ne peut actuellement pas lire les documents, enregistrements ou images importés, le temps que ses mesures de protection de la vie privée soient finalisées. Vous pouvez toujours décrire votre situation en termes généraux, sans données de santé ni informations pénales personnelles, et Lex pourra vous expliquer vos droits, les procédures et vos options.
- **ar-IQ:** حفاظاً على خصوصيتك، لا يستطيع Lex حالياً قراءة المستندات أو التسجيلات أو الصور المرفوعة بينما يجري إكمال ضمانات الخصوصية. لا يزال بإمكانك وصف وضعك بعبارات عامة، دون تفاصيل صحية أو جنائية شخصية، وسيشرح لك Lex حقوقك والإجراءات والخيارات.
- **pl-PL:** Dla Twojej prywatności Lex nie może obecnie odczytywać przesłanych dokumentów, nagrań ani obrazów, dopóki trwa finalizowanie zabezpieczeń prywatności. Nadal możesz opisać swoją sytuację ogólnie, bez danych o zdrowiu i danych karnych, a Lex wyjaśni Twoje prawa, procedury i możliwości.
- **de-DE:** Zum Schutz Ihrer Privatsphäre kann Lex derzeit keine hochgeladenen Dokumente, Aufnahmen oder Bilder lesen, solange die Datenschutzvorkehrungen fertiggestellt werden. Sie können Ihre Situation weiterhin allgemein beschreiben, ohne persönliche Gesundheits- oder Strafdaten, und Lex kann Ihnen Ihre Rechte, Verfahren und Möglichkeiten erklären.
- **hi-IN:** आपकी गोपनीयता के लिए, जब तक गोपनीयता सुरक्षा उपाय अंतिम रूप नहीं ले लेते, Lex फ़िलहाल अपलोड किए गए दस्तावेज़, रिकॉर्डिंग या छवियाँ नहीं पढ़ सकता। आप फिर भी व्यक्तिगत स्वास्थ्य या आपराधिक विवरणों के बिना अपनी स्थिति को सामान्य शब्दों में बता सकते हैं, और Lex आपके अधिकार, प्रक्रियाएँ और विकल्प समझा सकता है।
- **ur-PK:** آپ کی پرائیویسی کے لیے، جب تک اس کے تحفظاتی اقدامات کو حتمی شکل دی جا رہی ہے، Lex فی الحال اپ لوڈ کی گئی دستاویزات، ریکارڈنگز یا تصاویر نہیں پڑھ سکتا۔ آپ پھر بھی اپنی صورتِ حال عمومی انداز میں، ذاتی صحت یا مجرمانہ تفصیلات کے بغیر بیان کر سکتے ہیں، اور Lex آپ کے حقوق، طریقہ کار اور اختیارات سمجھا سکتا ہے۔
- **it-IT:** Per la tua privacy, al momento Lex non può leggere documenti, registrazioni o immagini caricati mentre le sue misure di tutela della privacy sono in fase di definizione. Puoi comunque descrivere la tua situazione in termini generali, senza dati personali sulla salute o di natura penale, e Lex potrà spiegarti i tuoi diritti, le procedure e le opzioni.
- **pt-PT:** Para proteger a sua privacidade, o Lex não pode, de momento, ler documentos, gravações ou imagens carregados enquanto as salvaguardas de privacidade estão a ser finalizadas. Pode continuar a descrever a sua situação em termos gerais, sem dados pessoais de saúde ou criminais, e o Lex pode explicar os seus direitos, procedimentos e opções.
- **zh-CN:** 为保护您的隐私，在隐私保护措施最终完善之前，Lex 目前无法读取上传的文档、录音或图片。您仍可以笼统地描述您的情况，无需涉及个人健康或刑事方面的细节，Lex 可以为您讲解您的权利、程序和可选方案。

### srvLanguageHold
- **en-GB:** For your privacy, Lex can't yet check messages in this language for sensitive personal details, so this message has not been sent and nothing was used.⏎⏎While this privacy safeguard is in place, please write to Lex in English or one of the app's languages, without personal health or criminal details. If you're in danger, contact your local emergency services now. Help & Support lists verified helplines.
- **es-ES:** Para proteger tu privacidad, Lex todavía no puede comprobar si los mensajes en este idioma contienen datos personales sensibles, por lo que este mensaje no se ha enviado y no se ha consumido nada.⏎⏎Mientras esta medida de protección de la privacidad siga activa, escribe a Lex en inglés o en uno de los idiomas de la app, sin datos personales de salud ni penales. Si estás en peligro, contacta ahora con los servicios de emergencia de tu zona. En Ayuda y apoyo encontrarás líneas de ayuda verificadas.
- **fr-FR:** Pour protéger votre vie privée, Lex ne peut pas encore vérifier dans cette langue la présence d'informations personnelles sensibles dans les messages ; ce message n'a donc pas été envoyé et aucune unité n'a été utilisée.⏎⏎Tant que cette mesure de protection est en place, veuillez écrire à Lex en anglais ou dans l'une des langues de l'application, sans données de santé ni informations pénales personnelles. Si vous êtes en danger, contactez dès maintenant les services d'urgence locaux. La rubrique Aide et assistance répertorie des lignes d'aide vérifiées.
- **ar-IQ:** حفاظاً على خصوصيتك، لا يستطيع Lex بعد فحص الرسائل بهذه اللغة بحثاً عن تفاصيل شخصية حساسة، لذلك لم تُرسل هذه الرسالة ولم يُستهلك أي رصيد.⏎⏎ما دام هذا الإجراء الخاص بالخصوصية قائماً، يرجى الكتابة إلى Lex بالإنجليزية أو بإحدى لغات التطبيق، دون تفاصيل صحية أو جنائية شخصية. إذا كنت في خطر، اتصل بخدمات الطوارئ المحلية لديك الآن. تعرض صفحة المساعدة والدعم خطوط مساعدة موثّقة.
- **pl-PL:** Dla Twojej prywatności Lex nie potrafi jeszcze sprawdzać w tym języku wiadomości pod kątem wrażliwych danych osobowych, dlatego ta wiadomość nie została wysłana i nic nie zostało zużyte.⏎⏎Dopóki obowiązuje to zabezpieczenie prywatności, pisz do Lex po angielsku lub w jednym z języków aplikacji, bez danych o zdrowiu i danych karnych. Jeśli jesteś w niebezpieczeństwie, natychmiast skontaktuj się z lokalnymi służbami ratunkowymi. W sekcji Pomoc i wsparcie znajdziesz zweryfikowane infolinie.
- **de-DE:** Zum Schutz Ihrer Privatsphäre kann Lex Nachrichten in dieser Sprache noch nicht auf sensible personenbezogene Angaben prüfen. Deshalb wurde diese Nachricht nicht gesendet und nichts verbraucht.⏎⏎Solange diese Datenschutzvorkehrung gilt, schreiben Sie Lex bitte auf Englisch oder in einer der Sprachen der App, ohne persönliche Gesundheits- oder Strafdaten. Wenn Sie in Gefahr sind, wenden Sie sich jetzt an Ihren örtlichen Notdienst. Unter Hilfe & Support finden Sie geprüfte Hilfetelefone.
- **hi-IN:** आपकी गोपनीयता के लिए, Lex अभी इस भाषा के संदेशों में संवेदनशील व्यक्तिगत विवरणों की जाँच नहीं कर सकता, इसलिए यह संदेश भेजा नहीं गया और कुछ भी खर्च नहीं हुआ।⏎⏎जब तक यह गोपनीयता सुरक्षा उपाय लागू है, कृपया Lex को अंग्रेज़ी या ऐप की किसी अन्य भाषा में, व्यक्तिगत स्वास्थ्य या आपराधिक विवरणों के बिना लिखें। यदि आप खतरे में हैं, तो अभी अपनी स्थानीय आपातकालीन सेवाओं से संपर्क करें। सहायता और समर्थन में सत्यापित हेल्पलाइन सूचीबद्ध हैं।
- **ur-PK:** آپ کی پرائیویسی کے لیے، Lex ابھی اس زبان کے پیغامات میں حساس ذاتی تفصیلات کی جانچ نہیں کر سکتا، اس لیے یہ پیغام بھیجا نہیں گیا اور کچھ بھی استعمال نہیں ہوا۔⏎⏎جب تک یہ پرائیویسی تحفظ نافذ ہے، براہِ کرم Lex کو انگریزی یا ایپ کی کسی اور زبان میں لکھیں، ذاتی صحت یا مجرمانہ تفصیلات کے بغیر۔ اگر آپ خطرے میں ہیں تو ابھی اپنی مقامی ہنگامی خدمات سے رابطہ کریں۔ مدد اور معاونت میں تصدیق شدہ ہیلپ لائنز درج ہیں۔
- **it-IT:** Per la tua privacy, Lex non è ancora in grado di verificare in questa lingua la presenza di dati personali sensibili nei messaggi, quindi questo messaggio non è stato inviato e non è stato utilizzato nulla.⏎⏎Finché questa misura di tutela della privacy resta attiva, scrivi a Lex in inglese o in una delle lingue dell'app, senza dati personali sulla salute o di natura penale. Se sei in pericolo, contatta subito i servizi di emergenza locali. In Aiuto e supporto trovi le linee di assistenza verificate.
- **pt-PT:** Para proteger a sua privacidade, o Lex ainda não consegue verificar mensagens neste idioma quanto a dados pessoais sensíveis, por isso esta mensagem não foi enviada e não foi utilizada nenhuma unidade.⏎⏎Enquanto esta salvaguarda de privacidade estiver em vigor, escreva ao Lex em inglês ou num dos idiomas da app, sem dados pessoais de saúde ou criminais. Se estiver em perigo, contacte já os serviços de emergência locais. A secção Ajuda e Apoio apresenta linhas de apoio verificadas.
- **zh-CN:** 为保护您的隐私，Lex 暂时无法检查此语言的消息中是否含有敏感个人信息，因此这条消息未被发送，也没有使用任何单位。⏎⏎在此隐私保护措施生效期间，请使用英语或应用支持的其他语言向 Lex 发送消息，且不要包含个人健康或刑事方面的细节。如果您处于危险中，请立即联系当地紧急服务机构。“帮助与支持”中列有已核实的求助热线。

### supportSafeBody
- **en-GB:** Visiting support pages and calling helplines can leave traces: browser history, call logs, shared devices and account activity.⏎If it's safe to, use a private browsing window, a trusted person's phone or a public computer, and check your call log after calling.⏎AI Advocate can't erase your device history or stop someone monitoring your device.
- **es-ES:** Visitar páginas de apoyo y llamar a líneas de ayuda puede dejar rastros: historial del navegador, registro de llamadas, dispositivos compartidos y actividad de las cuentas.⏎Si es seguro, usa una ventana de navegación privada, el teléfono de una persona de confianza o un ordenador público, y revisa tu registro de llamadas después de llamar.⏎AI Advocate no puede borrar el historial de tu dispositivo ni impedir que alguien lo vigile.
- **fr-FR:** Consulter les pages d'aide et appeler des lignes d'écoute peut laisser des traces : historique de navigation, journaux d'appels, appareils partagés et activité des comptes.⏎Si vous pouvez le faire en toute sécurité, utilisez une fenêtre de navigation privée, le téléphone d'une personne de confiance ou un ordinateur public, et vérifiez votre journal d'appels après avoir appelé.⏎AI Advocate ne peut pas effacer l'historique de votre appareil ni empêcher quelqu'un de surveiller votre appareil.
- **ar-IQ:** قد تترك زيارة صفحات الدعم والاتصال بخطوط المساعدة آثاراً: سجل التصفح وسجل المكالمات والأجهزة المشتركة ونشاط الحساب.⏎إذا كان ذلك آمناً، استخدم نافذة تصفح خاصة أو هاتف شخص موثوق أو حاسوباً عاماً، وتحقق من سجل مكالماتك بعد الاتصال.⏎لا يستطيع AI Advocate مسح سجل جهازك ولا منع أي شخص من مراقبة جهازك.
- **pl-PL:** Odwiedzanie stron pomocowych i dzwonienie na infolinie może zostawiać ślady: historię przeglądarki, rejestr połączeń, wspólne urządzenia i aktywność na kontach.⏎Jeśli to bezpieczne, użyj okna przeglądania prywatnego, telefonu zaufanej osoby lub komputera publicznego i sprawdź rejestr połączeń po rozmowie.⏎AI Advocate nie może usunąć historii Twojego urządzenia ani powstrzymać kogoś przed monitorowaniem Twojego urządzenia.
- **de-DE:** Der Besuch von Hilfeseiten und Anrufe bei Hilfetelefonen können Spuren hinterlassen: Browserverlauf, Anrufliste, gemeinsam genutzte Geräte und Kontoaktivitäten.⏎Wenn es sicher ist, nutzen Sie ein privates Browserfenster, das Telefon einer Vertrauensperson oder einen öffentlichen Computer, und prüfen Sie nach dem Anruf Ihre Anrufliste.⏎AI Advocate kann den Verlauf Ihres Geräts nicht löschen und nicht verhindern, dass jemand Ihr Gerät überwacht.
- **hi-IN:** सहायता पेज देखने और हेल्पलाइन पर कॉल करने से निशान रह सकते हैं: ब्राउज़र हिस्ट्री, कॉल लॉग, साझा डिवाइस और अकाउंट गतिविधि।⏎यदि सुरक्षित हो, तो प्राइवेट ब्राउज़िंग विंडो, किसी भरोसेमंद व्यक्ति के फ़ोन या सार्वजनिक कंप्यूटर का उपयोग करें, और कॉल के बाद अपना कॉल लॉग जाँच लें।⏎AI Advocate आपके डिवाइस की हिस्ट्री मिटा नहीं सकता और न ही किसी को आपके डिवाइस की निगरानी करने से रोक सकता है।
- **ur-PK:** معاونت کے صفحات دیکھنے اور ہیلپ لائنز کو کال کرنے سے نشانات رہ سکتے ہیں: براؤزر کی ہسٹری، کال لاگز، مشترکہ ڈیوائسز اور اکاؤنٹ کی سرگرمی۔⏎اگر محفوظ ہو تو پرائیویٹ براؤزنگ ونڈو، کسی قابلِ اعتماد شخص کا فون یا عوامی کمپیوٹر استعمال کریں، اور کال کرنے کے بعد اپنا کال لاگ دیکھ لیں۔⏎AI Advocate آپ کی ڈیوائس کی ہسٹری مٹا نہیں سکتا اور نہ ہی کسی کو آپ کی ڈیوائس کی نگرانی سے روک سکتا ہے۔
- **it-IT:** Visitare le pagine di supporto e chiamare le linee di assistenza può lasciare tracce: cronologia del browser, registro delle chiamate, dispositivi condivisi e attività degli account.⏎Se è sicuro farlo, usa una finestra di navigazione privata, il telefono di una persona fidata o un computer pubblico, e controlla il registro delle chiamate dopo aver chiamato.⏎AI Advocate non può cancellare la cronologia del tuo dispositivo né impedire che qualcuno lo monitori.
- **pt-PT:** Visitar páginas de apoio e ligar para linhas de apoio pode deixar rasto: histórico do navegador, registo de chamadas, dispositivos partilhados e atividade da conta.⏎Se for seguro, use uma janela de navegação privada, o telemóvel de uma pessoa de confiança ou um computador público, e verifique o registo de chamadas depois de ligar.⏎O AI Advocate não pode apagar o histórico do seu dispositivo nem impedir que alguém o monitorize.
- **zh-CN:** 访问支持页面和拨打求助热线可能会留下痕迹：浏览器历史记录、通话记录、共用设备和账户活动。⏎如果条件安全，请使用无痕浏览窗口、可信任者的手机或公共电脑，并在通话后检查您的通话记录。⏎AI Advocate 无法清除您设备上的历史记录，也无法阻止他人监控您的设备。

### supportNoLocal
- **en-GB:** We don't yet have verified specialist services for this country. In an emergency, contact your local emergency services.
- **es-ES:** Todavía no disponemos de servicios especializados verificados para este país. En caso de emergencia, contacta con los servicios de emergencia de tu zona.
- **fr-FR:** Nous n'avons pas encore de services spécialisés vérifiés pour ce pays. En cas d'urgence, contactez les services d'urgence locaux.
- **ar-IQ:** لا تتوفر لدينا بعد خدمات متخصصة موثّقة لهذا البلد. في حالات الطوارئ، اتصل بخدمات الطوارئ المحلية لديك.
- **pl-PL:** Nie mamy jeszcze zweryfikowanych wyspecjalizowanych usług dla tego kraju. W sytuacji zagrożenia skontaktuj się z lokalnymi służbami ratunkowymi.
- **de-DE:** Für dieses Land haben wir noch keine geprüften Fachstellen. Wenden Sie sich im Notfall an Ihren örtlichen Notdienst.
- **hi-IN:** इस देश के लिए हमारे पास अभी सत्यापित विशेषज्ञ सेवाएँ नहीं हैं। आपातकाल में अपनी स्थानीय आपातकालीन सेवाओं से संपर्क करें।
- **ur-PK:** اس ملک کے لیے ہمارے پاس ابھی تصدیق شدہ ماہر خدمات موجود نہیں ہیں۔ ہنگامی صورت میں اپنی مقامی ہنگامی خدمات سے رابطہ کریں۔
- **it-IT:** Non disponiamo ancora di servizi specializzati verificati per questo paese. In caso di emergenza, contatta i servizi di emergenza locali.
- **pt-PT:** Ainda não dispomos de serviços especializados verificados para este país. Em caso de emergência, contacte os serviços de emergência locais.
- **zh-CN:** 我们暂时没有该国家的已核实专业服务。如遇紧急情况，请联系当地紧急服务机构。

### supportDisclaimer
- **en-GB:** AI Advocate is not an emergency service and never contacts anyone for you. Services are run by the organisations named; check their websites for the latest details.
- **es-ES:** AI Advocate no es un servicio de emergencias y nunca contacta con nadie en tu nombre. Los servicios los prestan las organizaciones indicadas; consulta sus sitios web para ver la información más reciente.
- **fr-FR:** AI Advocate n'est pas un service d'urgence et ne contacte jamais personne à votre place. Les services sont gérés par les organisations mentionnées ; consultez leurs sites web pour les informations les plus récentes.
- **ar-IQ:** AI Advocate ليس خدمة طوارئ ولا يتصل بأي جهة نيابةً عنك. الخدمات تديرها الجهات المذكورة؛ راجع مواقعها الإلكترونية لمعرفة أحدث التفاصيل.
- **pl-PL:** AI Advocate nie jest służbą ratunkową i nigdy nikogo za Ciebie nie powiadamia. Usługi są prowadzone przez wymienione organizacje; aktualne informacje znajdziesz na ich stronach internetowych.
- **de-DE:** AI Advocate ist kein Notdienst und kontaktiert niemals jemanden für Sie. Die Angebote werden von den genannten Organisationen betrieben; aktuelle Angaben finden Sie auf deren Websites.
- **hi-IN:** AI Advocate कोई आपातकालीन सेवा नहीं है और आपकी ओर से कभी किसी से संपर्क नहीं करता। सेवाएँ उल्लिखित संगठनों द्वारा चलाई जाती हैं; नवीनतम जानकारी के लिए उनकी वेबसाइट देखें।
- **ur-PK:** AI Advocate ہنگامی سروس نہیں ہے اور آپ کی طرف سے کبھی کسی سے رابطہ نہیں کرتا۔ خدمات مذکورہ اداروں کے زیرِ انتظام ہیں؛ تازہ ترین تفصیلات کے لیے ان کی ویب سائٹس دیکھیں۔
- **it-IT:** AI Advocate non è un servizio di emergenza e non contatta mai nessuno per tuo conto. I servizi sono gestiti dalle organizzazioni indicate; consulta i loro siti web per i dettagli più aggiornati.
- **pt-PT:** O AI Advocate não é um serviço de emergência e nunca contacta ninguém por si. Os serviços são prestados pelas organizações indicadas; consulte os respetivos sites para obter as informações mais recentes.
- **zh-CN:** AI Advocate 不是紧急服务机构，也绝不会代您联系任何人。各项服务由所列机构运营；最新详情请查看其网站。

### srvSgNoLocation
- **en-GB:** If you're in danger, contact your local emergency services now. Tell Lex which country you're in and we'll show verified support services there.
- **es-ES:** Si estás en peligro, contacta ahora con los servicios de emergencia de tu zona. Dile a Lex en qué país estás y te mostraremos los servicios de apoyo verificados allí.
- **fr-FR:** Si vous êtes en danger, contactez dès maintenant les services d'urgence locaux. Indiquez à Lex dans quel pays vous vous trouvez et nous vous montrerons les services d'aide vérifiés sur place.
- **ar-IQ:** إذا كنت في خطر، اتصل بخدمات الطوارئ المحلية لديك الآن. أخبر Lex بالبلد الذي توجد فيه وسنعرض لك خدمات الدعم الموثّقة هناك.
- **pl-PL:** Jeśli jesteś w niebezpieczeństwie, natychmiast skontaktuj się z lokalnymi służbami ratunkowymi. Powiedz Lex, w jakim kraju jesteś, a pokażemy zweryfikowane usługi wsparcia w tym kraju.
- **de-DE:** Wenn Sie in Gefahr sind, wenden Sie sich jetzt an Ihren örtlichen Notdienst. Sagen Sie Lex, in welchem Land Sie sich befinden, dann zeigen wir Ihnen dort geprüfte Hilfsangebote.
- **hi-IN:** यदि आप खतरे में हैं, तो अभी अपनी स्थानीय आपातकालीन सेवाओं से संपर्क करें। Lex को बताएँ कि आप किस देश में हैं, और हम वहाँ की सत्यापित सहायता सेवाएँ दिखाएँगे।
- **ur-PK:** اگر آپ خطرے میں ہیں تو ابھی اپنی مقامی ہنگامی خدمات سے رابطہ کریں۔ Lex کو بتائیں کہ آپ کس ملک میں ہیں اور ہم وہاں کی تصدیق شدہ معاونتی خدمات دکھائیں گے۔
- **it-IT:** Se sei in pericolo, contatta subito i servizi di emergenza locali. Indica a Lex in quale paese ti trovi e ti mostreremo i servizi di supporto verificati disponibili lì.
- **pt-PT:** Se estiver em perigo, contacte já os serviços de emergência locais. Diga ao Lex em que país se encontra e mostraremos os serviços de apoio verificados nesse país.
- **zh-CN:** 如果您处于危险中，请立即联系当地紧急服务机构。告诉 Lex 您所在的国家，我们将为您显示当地已核实的支持服务。

### srvSgNoLocal
- **en-GB:** We don't yet have verified specialist services for this country. In an emergency, contact your local emergency services.
- **es-ES:** Todavía no disponemos de servicios especializados verificados para este país. En caso de emergencia, contacta con los servicios de emergencia de tu zona.
- **fr-FR:** Nous n'avons pas encore de services spécialisés vérifiés pour ce pays. En cas d'urgence, contactez les services d'urgence locaux.
- **ar-IQ:** لا تتوفر لدينا بعد خدمات متخصصة موثّقة لهذا البلد. في حالات الطوارئ، اتصل بخدمات الطوارئ المحلية لديك.
- **pl-PL:** Nie mamy jeszcze zweryfikowanych wyspecjalizowanych usług dla tego kraju. W sytuacji zagrożenia skontaktuj się z lokalnymi służbami ratunkowymi.
- **de-DE:** Für dieses Land haben wir noch keine geprüften Fachstellen. Wenden Sie sich im Notfall an Ihren örtlichen Notdienst.
- **hi-IN:** इस देश के लिए हमारे पास अभी सत्यापित विशेषज्ञ सेवाएँ नहीं हैं। आपातकाल में अपनी स्थानीय आपातकालीन सेवाओं से संपर्क करें।
- **ur-PK:** اس ملک کے لیے ہمارے پاس ابھی تصدیق شدہ ماہر خدمات موجود نہیں ہیں۔ ہنگامی صورت میں اپنی مقامی ہنگامی خدمات سے رابطہ کریں۔
- **it-IT:** Non disponiamo ancora di servizi specializzati verificati per questo paese. In caso di emergenza, contatta i servizi di emergenza locali.
- **pt-PT:** Ainda não dispomos de serviços especializados verificados para este país. Em caso de emergência, contacte os serviços de emergência locais.
- **zh-CN:** 我们暂时没有该国家的已核实专业服务。如遇紧急情况，请联系当地紧急服务机构。

### srvSgUnassessed
- **en-GB:** Lex can't automatically check messages in this language for safety concerns. If you're in danger, contact your local emergency services now. Help & Support lists verified helplines.
- **es-ES:** Lex no puede comprobar automáticamente si los mensajes en este idioma plantean problemas de seguridad. Si estás en peligro, contacta ahora con los servicios de emergencia de tu zona. En Ayuda y apoyo encontrarás líneas de ayuda verificadas.
- **fr-FR:** Lex ne peut pas vérifier automatiquement les risques pour la sécurité dans les messages écrits dans cette langue. Si vous êtes en danger, contactez dès maintenant les services d'urgence locaux. La rubrique Aide et assistance répertorie des lignes d'aide vérifiées.
- **ar-IQ:** لا يستطيع Lex فحص الرسائل بهذه اللغة تلقائياً بحثاً عن مخاوف تتعلق بالسلامة. إذا كنت في خطر، اتصل بخدمات الطوارئ المحلية لديك الآن. تعرض صفحة المساعدة والدعم خطوط مساعدة موثّقة.
- **pl-PL:** Lex nie może automatycznie sprawdzać wiadomości w tym języku pod kątem zagrożeń bezpieczeństwa. Jeśli jesteś w niebezpieczeństwie, natychmiast skontaktuj się z lokalnymi służbami ratunkowymi. W sekcji Pomoc i wsparcie znajdziesz zweryfikowane infolinie.
- **de-DE:** Lex kann Nachrichten in dieser Sprache nicht automatisch auf Sicherheitsbedenken prüfen. Wenn Sie in Gefahr sind, wenden Sie sich jetzt an Ihren örtlichen Notdienst. Unter Hilfe & Support finden Sie geprüfte Hilfetelefone.
- **hi-IN:** Lex इस भाषा के संदेशों में सुरक्षा संबंधी चिंताओं की अपने आप जाँच नहीं कर सकता। यदि आप खतरे में हैं, तो अभी अपनी स्थानीय आपातकालीन सेवाओं से संपर्क करें। सहायता और समर्थन में सत्यापित हेल्पलाइन सूचीबद्ध हैं।
- **ur-PK:** Lex اس زبان کے پیغامات میں حفاظتی خدشات کی خود بخود جانچ نہیں کر سکتا۔ اگر آپ خطرے میں ہیں تو ابھی اپنی مقامی ہنگامی خدمات سے رابطہ کریں۔ مدد اور معاونت میں تصدیق شدہ ہیلپ لائنز درج ہیں۔
- **it-IT:** Lex non è in grado di verificare automaticamente in questa lingua se i messaggi contengono segnali di pericolo. Se sei in pericolo, contatta subito i servizi di emergenza locali. In Aiuto e supporto trovi le linee di assistenza verificate.
- **pt-PT:** O Lex não consegue verificar automaticamente mensagens neste idioma quanto a preocupações de segurança. Se estiver em perigo, contacte já os serviços de emergência locais. A secção Ajuda e Apoio apresenta linhas de apoio verificadas.
- **zh-CN:** Lex 无法自动检查此语言的消息是否存在安全隐患。如果您处于危险中，请立即联系当地紧急服务机构。“帮助与支持”中列有已核实的求助热线。

## Part 2 — helpline directory text (names, who it's for, hours, contact options)
Organisation names stay in English (shown under any translated name).

### 1-2-1 chat on the website
- **es-ES:** Chat individual (1-2-1) en la página web
- **fr-FR:** Chat individuel (1-to-1) sur le site web
- **ar-IQ:** محادثة فردية (1-2-1) عبر الموقع الإلكتروني
- **pl-PL:** Czat indywidualny (1-2-1) na stronie internetowej
- **de-DE:** 1:1-Chat auf der Website
- **hi-IN:** वेबसाइट पर 1-2-1 चैट
- **ur-PK:** ویب سائٹ پر ون-ٹو-ون (1-2-1) چیٹ
- **it-IT:** Chat individuale (1-2-1) sul sito web
- **pt-PT:** Chat individual (1-2-1) no website
- **zh-CN:** 网站一对一在线聊天

### 24 hours
- **es-ES:** 24 horas
- **fr-FR:** 24 h/24
- **ar-IQ:** على مدار 24 ساعة
- **pl-PL:** 24 godziny na dobę
- **de-DE:** 24 Stunden
- **hi-IN:** 24 घंटे
- **ur-PK:** 24 گھنٹے
- **it-IT:** 24 ore su 24
- **pt-PT:** 24 horas
- **zh-CN:** 24小时

### 24 hours, every day
- **es-ES:** 24 horas, todos los días
- **fr-FR:** 24 h/24, 7 j/7
- **ar-IQ:** 24 ساعة، كل يوم
- **pl-PL:** 24 godziny na dobę, codziennie
- **de-DE:** 24 Stunden, täglich
- **hi-IN:** 24 घंटे, हर दिन
- **ur-PK:** 24 گھنٹے، ہر روز
- **it-IT:** 24 ore su 24, tutti i giorni
- **pt-PT:** 24 horas, todos os dias
- **zh-CN:** 每天24小时

### Adults worried about a child.
- **es-ES:** Adultos preocupados por un menor.
- **fr-FR:** Adultes inquiets pour un enfant.
- **ar-IQ:** البالغون القلقون على طفل.
- **pl-PL:** Dorośli zaniepokojeni sytuacją dziecka.
- **de-DE:** Erwachsene, die sich um ein Kind sorgen.
- **hi-IN:** वे वयस्क जो किसी बच्चे को लेकर चिंतित हैं।
- **ur-PK:** وہ بالغ افراد جو کسی بچے کے بارے میں فکر مند ہیں۔
- **it-IT:** Adulti preoccupati per un minore.
- **pt-PT:** Adultos preocupados com uma criança.
- **zh-CN:** 担心儿童安全的成年人。

### Anyone affected by stalking. Check the website for coverage.
- **es-ES:** Cualquier persona afectada por acoso (stalking). Consulta la página web para ver la cobertura.
- **fr-FR:** Toute personne victime de harcèlement obsessionnel (stalking). Consultez le site web pour connaître la zone couverte.
- **ar-IQ:** أي شخص متأثر بالملاحقة (Stalking). تحقق من الموقع الإلكتروني لمعرفة نطاق التغطية.
- **pl-PL:** Osoby dotknięte stalkingiem. Zakres pomocy sprawdź na stronie internetowej.
- **de-DE:** Alle, die von Stalking betroffen sind. Informationen zum Einzugsgebiet finden Sie auf der Website.
- **hi-IN:** स्टॉकिंग (पीछा किए जाने) से प्रभावित कोई भी व्यक्ति। कवरेज के लिए वेबसाइट देखें।
- **ur-PK:** کوئی بھی شخص جو stalking (پیچھا کرنے اور ہراساں کرنے) سے متاثر ہو۔ کوریج کے لیے ویب سائٹ دیکھیں۔
- **it-IT:** Chiunque sia vittima di stalking. Controlla il sito web per la copertura del servizio.
- **pt-PT:** Qualquer pessoa afetada por perseguição (stalking). Consulte o website para verificar a cobertura.
- **zh-CN:** 任何受跟踪骚扰影响的人。覆盖范围请查看网站。

### Anyone aged 16 or over in England and Wales affected by sexual violence.
- **es-ES:** Cualquier persona de 16 años o más en Inglaterra y Gales afectada por violencia sexual.
- **fr-FR:** Toute personne de 16 ans ou plus en Angleterre et au pays de Galles touchée par des violences sexuelles.
- **ar-IQ:** أي شخص يبلغ 16 عامًا فأكثر في إنجلترا وويلز ومتأثر بالعنف الجنسي.
- **pl-PL:** Osoby w wieku 16 lat lub starsze w Anglii i Walii, które doświadczyły przemocy seksualnej.
- **de-DE:** Alle ab 16 Jahren in England und Wales, die von sexualisierter Gewalt betroffen sind.
- **hi-IN:** इंग्लैंड और वेल्स में यौन हिंसा से प्रभावित 16 वर्ष या उससे अधिक आयु का कोई भी व्यक्ति।
- **ur-PK:** انگلینڈ اور ویلز میں 16 سال یا اس سے زیادہ عمر کا کوئی بھی شخص جو جنسی تشدد سے متاثر ہو۔
- **it-IT:** Chiunque abbia 16 anni o più in Inghilterra e Galles e sia stato colpito da violenza sessuale.
- **pt-PT:** Qualquer pessoa com 16 anos ou mais, em Inglaterra e no País de Gales, afetada por violência sexual.
- **zh-CN:** 英格兰和威尔士境内、年满16岁、受性暴力影响的任何人。

### Anyone in England experiencing domestic abuse, or worried about someone.
- **es-ES:** Cualquier persona en Inglaterra que sufra violencia doméstica o esté preocupada por alguien.
- **fr-FR:** Toute personne en Angleterre victime de violences conjugales ou inquiète pour un proche.
- **ar-IQ:** أي شخص في إنجلترا يتعرض للإساءة الأسرية، أو قلق على شخص ما.
- **pl-PL:** Osoby w Anglii doświadczające przemocy domowej lub zaniepokojone sytuacją innej osoby.
- **de-DE:** Alle in England, die häusliche Gewalt erleben oder sich um jemanden sorgen.
- **hi-IN:** इंग्लैंड में घरेलू दुर्व्यवहार का सामना कर रहा या किसी के बारे में चिंतित कोई भी व्यक्ति।
- **ur-PK:** انگلینڈ میں کوئی بھی شخص جو گھریلو زیادتی کا سامنا کر رہا ہو، یا کسی کے بارے میں فکر مند ہو۔
- **it-IT:** Chiunque in Inghilterra subisca violenza domestica o sia preoccupato per qualcuno.
- **pt-PT:** Qualquer pessoa em Inglaterra que esteja a viver uma situação de violência doméstica ou preocupada com alguém.
- **zh-CN:** 英格兰境内遭受家庭暴力或担心他人遭受家庭暴力的任何人。

### Anyone in Northern Ireland affected by domestic or sexual abuse.
- **es-ES:** Cualquier persona en Irlanda del Norte afectada por maltrato doméstico o abuso sexual.
- **fr-FR:** Toute personne en Irlande du Nord touchée par des violences conjugales ou sexuelles.
- **ar-IQ:** أي شخص في أيرلندا الشمالية متأثر بالإساءة الأسرية أو الجنسية.
- **pl-PL:** Osoby w Irlandii Północnej dotknięte przemocą domową lub seksualną.
- **de-DE:** Alle in Nordirland, die von häuslicher oder sexualisierter Gewalt betroffen sind.
- **hi-IN:** उत्तरी आयरलैंड में घरेलू या यौन दुर्व्यवहार से प्रभावित कोई भी व्यक्ति।
- **ur-PK:** شمالی آئرلینڈ میں کوئی بھی شخص جو گھریلو یا جنسی زیادتی سے متاثر ہو۔
- **it-IT:** Chiunque in Irlanda del Nord sia colpito da abusi domestici o sessuali.
- **pt-PT:** Qualquer pessoa na Irlanda do Norte afetada por abuso doméstico ou sexual.
- **zh-CN:** 北爱尔兰境内受家庭暴力或性虐待影响的任何人。

### Anyone in Scotland affected by domestic abuse or forced marriage, and people supporting them.
- **es-ES:** Cualquier persona en Escocia afectada por violencia doméstica o matrimonio forzado, y quienes la apoyan.
- **fr-FR:** Toute personne en Écosse touchée par des violences conjugales ou un mariage forcé, ainsi que les personnes qui les soutiennent.
- **ar-IQ:** أي شخص في اسكتلندا متأثر بالإساءة الأسرية أو الزواج القسري، والأشخاص الذين يدعمونهم.
- **pl-PL:** Osoby w Szkocji dotknięte przemocą domową lub przymusowym małżeństwem oraz osoby, które je wspierają.
- **de-DE:** Alle in Schottland, die von häuslicher Gewalt oder Zwangsheirat betroffen sind, sowie Menschen, die sie unterstützen.
- **hi-IN:** स्कॉटलैंड में घरेलू दुर्व्यवहार या जबरन विवाह से प्रभावित कोई भी व्यक्ति, और उनकी सहायता करने वाले लोग।
- **ur-PK:** سکاٹ لینڈ میں کوئی بھی شخص جو گھریلو زیادتی یا جبری شادی سے متاثر ہو، اور ان کی مدد کرنے والے افراد۔
- **it-IT:** Chiunque in Scozia sia colpito da violenza domestica o matrimonio forzato, e le persone che le sostengono.
- **pt-PT:** Qualquer pessoa na Escócia afetada por violência doméstica ou casamento forçado, e pessoas que as apoiam.
- **zh-CN:** 苏格兰境内受家庭暴力或强迫婚姻影响的任何人，以及为他们提供支持的人。

### Anyone in Wales affected by domestic abuse, sexual violence or violence against women.
- **es-ES:** Cualquier persona en Gales afectada por violencia doméstica, violencia sexual o violencia contra las mujeres.
- **fr-FR:** Toute personne au pays de Galles touchée par des violences conjugales, des violences sexuelles ou des violences faites aux femmes.
- **ar-IQ:** أي شخص في ويلز متأثر بالإساءة الأسرية أو العنف الجنسي أو العنف ضد المرأة.
- **pl-PL:** Osoby w Walii dotknięte przemocą domową, przemocą seksualną lub przemocą wobec kobiet.
- **de-DE:** Alle in Wales, die von häuslicher Gewalt, sexualisierter Gewalt oder Gewalt gegen Frauen betroffen sind.
- **hi-IN:** वेल्स में घरेलू दुर्व्यवहार, यौन हिंसा या महिलाओं के विरुद्ध हिंसा से प्रभावित कोई भी व्यक्ति।
- **ur-PK:** ویلز میں کوئی بھی شخص جو گھریلو زیادتی، جنسی تشدد یا خواتین کے خلاف تشدد سے متاثر ہو۔
- **it-IT:** Chiunque in Galles sia colpito da violenza domestica, violenza sessuale o violenza contro le donne.
- **pt-PT:** Qualquer pessoa no País de Gales afetada por violência doméstica, violência sexual ou violência contra as mulheres.
- **zh-CN:** 威尔士境内受家庭暴力、性暴力或针对女性的暴力影响的任何人。

### Anyone in immediate danger or needing urgent help.
- **es-ES:** Cualquier persona en peligro inmediato o que necesite ayuda urgente.
- **fr-FR:** Toute personne en danger immédiat ou ayant besoin d'une aide urgente.
- **ar-IQ:** أي شخص في خطر مباشر أو يحتاج إلى مساعدة عاجلة.
- **pl-PL:** Osoby w bezpośrednim niebezpieczeństwie lub potrzebujące pilnej pomocy.
- **de-DE:** Alle, die sich in unmittelbarer Gefahr befinden oder dringend Hilfe benötigen.
- **hi-IN:** तत्काल खतरे में या तुरंत सहायता की आवश्यकता वाला कोई भी व्यक्ति।
- **ur-PK:** کوئی بھی شخص جو فوری خطرے میں ہو یا اسے ہنگامی مدد کی ضرورت ہو۔
- **it-IT:** Chiunque sia in pericolo immediato o abbia bisogno di aiuto urgente.
- **pt-PT:** Qualquer pessoa em perigo imediato ou que precise de ajuda urgente.
- **zh-CN:** 处于紧急危险中或需要紧急帮助的任何人。

### Anyone in the EU needing emergency help.
- **es-ES:** Cualquier persona en la UE que necesite ayuda de emergencia.
- **fr-FR:** Toute personne dans l'UE ayant besoin d'une aide d'urgence.
- **ar-IQ:** أي شخص في الاتحاد الأوروبي يحتاج إلى مساعدة طارئة.
- **pl-PL:** Osoby w UE potrzebujące pomocy w nagłej sytuacji.
- **de-DE:** Alle in der EU, die Notfallhilfe benötigen.
- **hi-IN:** यूरोपीय संघ (EU) में आपातकालीन सहायता की आवश्यकता वाला कोई भी व्यक्ति।
- **ur-PK:** یورپی یونین میں کوئی بھی شخص جسے ہنگامی مدد کی ضرورت ہو۔
- **it-IT:** Chiunque nell'UE abbia bisogno di aiuto in caso di emergenza.
- **pt-PT:** Qualquer pessoa na UE que precise de ajuda de emergência.
- **zh-CN:** 在欧盟境内需要紧急救助的任何人。

### Anyone who needs to talk, whatever you're going through.
- **es-ES:** Cualquier persona que necesite hablar, sea cual sea la situación por la que esté pasando.
- **fr-FR:** Toute personne qui a besoin de parler, quelle que soit la situation qu'elle traverse.
- **ar-IQ:** أي شخص يحتاج إلى التحدث، مهما كانت الظروف التي تمر بها.
- **pl-PL:** Każdy, kto potrzebuje z kimś porozmawiać, niezależnie od tego, przez co przechodzi.
- **de-DE:** Alle, die reden möchten, egal was Sie gerade durchmachen.
- **hi-IN:** कोई भी व्यक्ति जिसे बात करने की ज़रूरत है, चाहे आप किसी भी स्थिति से गुज़र रहे हों।
- **ur-PK:** کوئی بھی شخص جسے بات کرنے کی ضرورت ہو، چاہے آپ کسی بھی صورتحال سے گزر رہے ہوں۔
- **it-IT:** Chiunque abbia bisogno di parlare, qualunque cosa stia attraversando.
- **pt-PT:** Qualquer pessoa que precise de falar, independentemente do que esteja a atravessar.
- **zh-CN:** 无论您正在经历什么，只要需要倾诉的任何人。

### Anyone worried about forced marriage, including British nationals abroad.
- **es-ES:** Cualquier persona preocupada por un matrimonio forzado, incluidos los ciudadanos británicos en el extranjero.
- **fr-FR:** Toute personne inquiète au sujet d'un mariage forcé, y compris les ressortissants britanniques à l'étranger.
- **ar-IQ:** أي شخص قلق بشأن الزواج القسري، بما في ذلك المواطنون البريطانيون في الخارج.
- **pl-PL:** Osoby zaniepokojone przymusowym małżeństwem, w tym obywatele brytyjscy przebywający za granicą.
- **de-DE:** Alle, die sich Sorgen wegen einer Zwangsheirat machen, auch britische Staatsangehörige im Ausland.
- **hi-IN:** जबरन विवाह को लेकर चिंतित कोई भी व्यक्ति, जिनमें विदेश में रह रहे ब्रिटिश नागरिक भी शामिल हैं।
- **ur-PK:** کوئی بھی شخص جو جبری شادی کے بارے میں فکر مند ہو، بشمول بیرونِ ملک موجود برطانوی شہری۔
- **it-IT:** Chiunque sia preoccupato per un matrimonio forzato, compresi i cittadini britannici all'estero.
- **pt-PT:** Qualquer pessoa preocupada com casamento forçado, incluindo cidadãos britânicos no estrangeiro.
- **zh-CN:** 担心强迫婚姻的任何人，包括身在海外的英国公民。

### Can't speak? On a mobile, call 999, listen to the operator and press 55 when prompted. Pressing 55 does not track your location. From a landline, stay on the line.
- **es-ES:** ¿No puedes hablar? Desde un móvil, llama al 999, escucha al operador y pulsa 55 cuando te lo indique. Pulsar 55 no rastrea tu ubicación. Desde un teléfono fijo, no cuelgues.
- **fr-FR:** Vous ne pouvez pas parler ? Depuis un mobile, appelez le 999, écoutez l'opérateur et appuyez sur 55 lorsque vous y êtes invité. Appuyer sur 55 ne permet pas de suivre votre position. Depuis un téléphone fixe, restez en ligne.
- **ar-IQ:** لا تستطيع التحدث؟ من الهاتف المحمول، اتصل بالرقم 999، واستمع إلى المشغّل ثم اضغط 55 عند الطلب. الضغط على 55 لا يتتبع موقعك. من الهاتف الأرضي، ابقَ على الخط.
- **pl-PL:** Nie możesz mówić? Na telefonie komórkowym zadzwoń pod numer 999, wysłuchaj operatora i po usłyszeniu polecenia naciśnij 55. Naciśnięcie 55 nie umożliwia ustalenia Twojej lokalizacji. Dzwoniąc z telefonu stacjonarnego, pozostań na linii.
- **de-DE:** Sie können nicht sprechen? Rufen Sie mit dem Handy die 999 an, hören Sie auf die Vermittlung und drücken Sie auf Aufforderung die 55. Das Drücken der 55 ortet Ihren Standort nicht. Bleiben Sie im Festnetz in der Leitung.
- **hi-IN:** बोल नहीं सकते? मोबाइल पर 999 पर कॉल करें, ऑपरेटर की बात सुनें और कहे जाने पर 55 दबाएँ। 55 दबाने से आपकी लोकेशन ट्रैक नहीं होती। लैंडलाइन से कॉल कर रहे हों तो लाइन पर बने रहें।
- **ur-PK:** بول نہیں سکتے؟ موبائل پر 999 پر کال کریں، آپریٹر کی بات سنیں اور کہا جانے پر 55 دبائیں۔ 55 دبانے سے آپ کا مقام ٹریک نہیں ہوتا۔ لینڈ لائن سے کال کی صورت میں لائن پر موجود رہیں۔
- **it-IT:** Non puoi parlare? Da un cellulare, chiama il 999, ascolta l'operatore e premi 55 quando richiesto. Premere 55 non rintraccia la tua posizione. Da un telefono fisso, resta in linea.
- **pt-PT:** Não consegue falar? Num telemóvel, ligue 999, ouça o operador e prima 55 quando lhe for pedido. Premir 55 não rastreia a sua localização. Num telefone fixo, mantenha-se na linha.
- **zh-CN:** 无法说话？使用手机时，请拨打999，听接线员提示，并在提示时按55。按55不会追踪您的位置。使用座机时，请保持通话。

### Childline
- **es-ES:** Childline
- **fr-FR:** Childline
- **ar-IQ:** Childline
- **pl-PL:** Childline
- **de-DE:** Childline
- **hi-IN:** Childline
- **ur-PK:** Childline
- **it-IT:** Childline
- **pt-PT:** Childline
- **zh-CN:** Childline

### Children and young people under 19.
- **es-ES:** Niños y jóvenes menores de 19 años.
- **fr-FR:** Enfants et jeunes de moins de 19 ans.
- **ar-IQ:** الأطفال والشباب دون 19 عامًا.
- **pl-PL:** Dzieci i młodzież poniżej 19. roku życia.
- **de-DE:** Kinder und Jugendliche unter 19 Jahren.
- **hi-IN:** 19 वर्ष से कम आयु के बच्चे और युवा।
- **ur-PK:** 19 سال سے کم عمر کے بچے اور نوجوان۔
- **it-IT:** Bambini e giovani sotto i 19 anni.
- **pt-PT:** Crianças e jovens com menos de 19 anos.
- **zh-CN:** 19岁以下的儿童和青少年。

### Domestic and Sexual Abuse Helpline (Northern Ireland)
- **es-ES:** Domestic and Sexual Abuse Helpline (Northern Ireland) (línea de ayuda sobre maltrato doméstico y abuso sexual en Irlanda del Norte)
- **fr-FR:** Domestic and Sexual Abuse Helpline (Irlande du Nord)
- **ar-IQ:** خط المساعدة للإساءة الأسرية والجنسية (أيرلندا الشمالية)
- **pl-PL:** Domestic and Sexual Abuse Helpline (Irlandia Północna)
- **de-DE:** Domestic and Sexual Abuse Helpline (Nordirland)
- **hi-IN:** घरेलू और यौन दुर्व्यवहार हेल्पलाइन (उत्तरी आयरलैंड)
- **ur-PK:** گھریلو اور جنسی زیادتی کی ہیلپ لائن (شمالی آئرلینڈ)
- **it-IT:** Domestic and Sexual Abuse Helpline (Irlanda del Nord)
- **pt-PT:** Domestic and Sexual Abuse Helpline (Irlanda do Norte)
- **zh-CN:** 家庭暴力和性虐待求助热线（北爱尔兰）

### Emergency services (police, ambulance, fire)
- **es-ES:** Servicios de emergencia (policía, ambulancia, bomberos)
- **fr-FR:** Services d'urgence (police, ambulance, pompiers)
- **ar-IQ:** خدمات الطوارئ (الشرطة، الإسعاف، الإطفاء)
- **pl-PL:** Służby ratunkowe (policja, pogotowie, straż pożarna)
- **de-DE:** Rettungsdienste (Polizei, Krankenwagen, Feuerwehr)
- **hi-IN:** आपातकालीन सेवाएँ (पुलिस, एम्बुलेंस, दमकल)
- **ur-PK:** ہنگامی خدمات (پولیس، ایمبولینس، فائر سروس)
- **it-IT:** Servizi di emergenza (polizia, ambulanza, vigili del fuoco)
- **pt-PT:** Serviços de emergência (polícia, ambulância, bombeiros)
- **zh-CN:** 紧急服务（警察、救护车、消防）

### European emergency number
- **es-ES:** Número europeo de emergencias
- **fr-FR:** Numéro d'urgence européen
- **ar-IQ:** رقم الطوارئ الأوروبي
- **pl-PL:** Europejski numer alarmowy
- **de-DE:** Europäische Notrufnummer
- **hi-IN:** यूरोपीय आपातकालीन नंबर
- **ur-PK:** یورپی ہنگامی نمبر
- **it-IT:** Numero di emergenza europeo
- **pt-PT:** Número europeu de emergência
- **zh-CN:** 欧洲紧急电话号码

### Family Rights Group advice line
- **es-ES:** Línea de asesoramiento de Family Rights Group
- **fr-FR:** Ligne de conseil du Family Rights Group
- **ar-IQ:** خط الاستشارات التابع لـ Family Rights Group
- **pl-PL:** Infolinia Family Rights Group
- **de-DE:** Beratungstelefon der Family Rights Group
- **hi-IN:** Family Rights Group सलाह लाइन
- **ur-PK:** Family Rights Group کی ایڈوائس لائن
- **it-IT:** Linea di consulenza del Family Rights Group
- **pt-PT:** Linha de aconselhamento do Family Rights Group
- **zh-CN:** Family Rights Group 咨询热线

### Forced Marriage Unit (UK Government)
- **es-ES:** Forced Marriage Unit (Unidad de Matrimonios Forzados del Gobierno del Reino Unido)
- **fr-FR:** Forced Marriage Unit (gouvernement britannique)
- **ar-IQ:** وحدة الزواج القسري (حكومة المملكة المتحدة)
- **pl-PL:** Forced Marriage Unit (rząd Wielkiej Brytanii)
- **de-DE:** Forced Marriage Unit (Regierung des Vereinigten Königreichs)
- **hi-IN:** जबरन विवाह इकाई (Forced Marriage Unit, यूके सरकार)
- **ur-PK:** Forced Marriage Unit (برطانوی حکومت)
- **it-IT:** Forced Marriage Unit (Governo del Regno Unito)
- **pt-PT:** Forced Marriage Unit (Governo do Reino Unido)
- **zh-CN:** 强迫婚姻处理小组（Forced Marriage Unit，英国政府）

### LGBT+ people experiencing domestic abuse.
- **es-ES:** Personas LGBT+ que sufren violencia doméstica.
- **fr-FR:** Personnes LGBT+ victimes de violences conjugales.
- **ar-IQ:** الأشخاص من مجتمع الميم+ (LGBT+) الذين يتعرضون للإساءة الأسرية.
- **pl-PL:** Osoby LGBT+ doświadczające przemocy domowej.
- **de-DE:** LGBT+-Personen, die häusliche Gewalt erleben.
- **hi-IN:** घरेलू दुर्व्यवहार का सामना कर रहे LGBT+ लोग।
- **ur-PK:** LGBT+ افراد جو گھریلو زیادتی کا سامنا کر رہے ہوں۔
- **it-IT:** Persone LGBT+ che subiscono violenza domestica.
- **pt-PT:** Pessoas LGBT+ que sofrem violência doméstica.
- **zh-CN:** 遭受家庭暴力的LGBT+人士。

### Live Fear Free helpline (Welsh Government)
- **es-ES:** Línea de ayuda Live Fear Free (Gobierno de Gales)
- **fr-FR:** Ligne d'assistance Live Fear Free (gouvernement gallois)
- **ar-IQ:** خط المساعدة Live Fear Free (حكومة ويلز)
- **pl-PL:** Infolinia Live Fear Free (rząd Walii)
- **de-DE:** Live Fear Free helpline (Regierung von Wales)
- **hi-IN:** Live Fear Free हेल्पलाइन (वेल्श सरकार)
- **ur-PK:** Live Fear Free ہیلپ لائن (ویلش حکومت)
- **it-IT:** Linea di assistenza Live Fear Free (Governo gallese)
- **pt-PT:** Linha de apoio Live Fear Free (Governo do País de Gales)
- **zh-CN:** Live Fear Free 求助热线（威尔士政府）

### Live chat on the website
- **es-ES:** Chat en directo en la página web
- **fr-FR:** Chat en direct sur le site web
- **ar-IQ:** محادثة مباشرة عبر الموقع الإلكتروني
- **pl-PL:** Czat na żywo na stronie internetowej
- **de-DE:** Live-Chat auf der Website
- **hi-IN:** वेबसाइट पर लाइव चैट
- **ur-PK:** ویب سائٹ پر لائیو چیٹ
- **it-IT:** Chat dal vivo sul sito web
- **pt-PT:** Chat em direto no website
- **zh-CN:** 网站在线聊天

### Men experiencing domestic abuse, and people supporting them.
- **es-ES:** Hombres que sufren violencia doméstica y personas que les apoyan.
- **fr-FR:** Hommes victimes de violences conjugales, et personnes qui les soutiennent.
- **ar-IQ:** الرجال الذين يتعرضون للإساءة الأسرية، والأشخاص الذين يدعمونهم.
- **pl-PL:** Mężczyźni doświadczający przemocy domowej oraz osoby, które ich wspierają.
- **de-DE:** Männer, die häusliche Gewalt erleben, sowie Menschen, die sie unterstützen.
- **hi-IN:** घरेलू दुर्व्यवहार का सामना कर रहे पुरुष, और उनकी सहायता करने वाले लोग।
- **ur-PK:** وہ مرد جو گھریلو زیادتی کا سامنا کر رہے ہوں، اور ان کی مدد کرنے والے افراد۔
- **it-IT:** Uomini che subiscono violenza domestica e persone che li sostengono.
- **pt-PT:** Homens que sofrem violência doméstica e pessoas que os apoiam.
- **zh-CN:** 遭受家庭暴力的男性，以及为他们提供支持的人。

### Men's Advice Line (Respect)
- **es-ES:** Men's Advice Line (Respect)
- **fr-FR:** Men's Advice Line (Respect)
- **ar-IQ:** Men's Advice Line (Respect)
- **pl-PL:** Men's Advice Line (Respect)
- **de-DE:** Men's Advice Line (Respect)
- **hi-IN:** Men's Advice Line (Respect)
- **ur-PK:** Men's Advice Line (Respect)
- **it-IT:** Men's Advice Line (Respect)
- **pt-PT:** Men's Advice Line (Respect)
- **zh-CN:** Men's Advice Line（Respect）

### Mon and Wed 9:30am to 8pm; Tue, Thu and Fri 9:30am to 4pm; closed weekends and bank holidays
- **es-ES:** Lun. y mié. de 9:30 a 20:00; mar., jue. y vie. de 9:30 a 16:00; cerrado los fines de semana y festivos
- **fr-FR:** Lun et mer de 9h30 à 20h ; mar, jeu et ven de 9h30 à 16h ; fermé le week-end et les jours fériés
- **ar-IQ:** الاثنين والأربعاء من 9:30 صباحًا إلى 8 مساءً؛ الثلاثاء والخميس والجمعة من 9:30 صباحًا إلى 4 مساءً؛ مغلق في عطلات نهاية الأسبوع والعطل الرسمية
- **pl-PL:** pon. i śr. 9:30–20:00; wt., czw. i pt. 9:30–16:00; zamknięte w weekendy i w dni ustawowo wolne od pracy (bank holidays)
- **de-DE:** Mo und Mi 9:30 bis 20:00 Uhr; Di, Do und Fr 9:30 bis 16:00 Uhr; an Wochenenden und gesetzlichen Feiertagen (Bank Holidays) geschlossen
- **hi-IN:** सोम और बुध सुबह 9:30 बजे से रात 8 बजे तक; मंगल, गुरु और शुक्र सुबह 9:30 बजे से शाम 4 बजे तक; सप्ताहांत और बैंक अवकाश पर बंद
- **ur-PK:** پیر اور بدھ صبح 9:30 بجے سے رات 8 بجے تک؛ منگل، جمعرات اور جمعہ صبح 9:30 بجے سے شام 4 بجے تک؛ ہفتہ اور اتوار اور بینک کی چھٹیوں پر بند
- **it-IT:** Lun e mer 9:30-20:00; mar, gio e ven 9:30-16:00; chiuso nei fine settimana e nei giorni festivi (bank holiday)
- **pt-PT:** Seg e qua das 9:30 às 20:00; ter, qui e sex das 9:30 às 16:00; fechado aos fins de semana e feriados
- **zh-CN:** 周一和周三上午9:30至晚上8点；周二、周四和周五上午9:30至下午4点；周末和公共假日不开放

### Monday to Friday, 10am to 4pm (email 11am to 4pm, every day)
- **es-ES:** De lunes a viernes, de 10:00 a 16:00 (correo electrónico: de 11:00 a 16:00, todos los días)
- **fr-FR:** Du lundi au vendredi, de 10h à 16h (e-mail de 11h à 16h, tous les jours)
- **ar-IQ:** من الاثنين إلى الجمعة، من 10 صباحًا إلى 4 مساءً (البريد الإلكتروني من 11 صباحًا إلى 4 مساءً، كل يوم)
- **pl-PL:** Od poniedziałku do piątku, 10:00–16:00 (e-mail: 11:00–16:00, codziennie)
- **de-DE:** Montag bis Freitag, 10:00 bis 16:00 Uhr (E-Mail täglich 11:00 bis 16:00 Uhr)
- **hi-IN:** सोमवार से शुक्रवार, सुबह 10 बजे से शाम 4 बजे तक (ईमेल: हर दिन सुबह 11 बजे से शाम 4 बजे तक)
- **ur-PK:** پیر سے جمعہ، صبح 10 بجے سے شام 4 بجے تک (ای میل: ہر روز صبح 11 بجے سے شام 4 بجے تک)
- **it-IT:** Dal lunedì al venerdì, 10:00-16:00 (email 11:00-16:00, tutti i giorni)
- **pt-PT:** De segunda a sexta-feira, das 10:00 às 16:00 (email das 11:00 às 16:00, todos os dias)
- **zh-CN:** 周一至周五，上午10点至下午4点（电子邮件：每天上午11点至下午4点）

### Monday to Friday, 10am to 5pm
- **es-ES:** De lunes a viernes, de 10:00 a 17:00
- **fr-FR:** Du lundi au vendredi, de 10h à 17h
- **ar-IQ:** من الاثنين إلى الجمعة، من 10 صباحًا إلى 5 مساءً
- **pl-PL:** Od poniedziałku do piątku, 10:00–17:00
- **de-DE:** Montag bis Freitag, 10:00 bis 17:00 Uhr
- **hi-IN:** सोमवार से शुक्रवार, सुबह 10 बजे से शाम 5 बजे तक
- **ur-PK:** پیر سے جمعہ، صبح 10 بجے سے شام 5 بجے تک
- **it-IT:** Dal lunedì al venerdì, 10:00-17:00
- **pt-PT:** De segunda a sexta-feira, das 10:00 às 17:00
- **zh-CN:** 周一至周五，上午10点至下午5点

### Monday to Friday, 9:15am to 4:30pm (temporarily reduced hours, per Galop)
- **es-ES:** De lunes a viernes, de 9:15 a 16:30 (horario reducido temporalmente, según Galop)
- **fr-FR:** Du lundi au vendredi, de 9h15 à 16h30 (horaires temporairement réduits, selon Galop)
- **ar-IQ:** من الاثنين إلى الجمعة، من 9:15 صباحًا إلى 4:30 مساءً (ساعات عمل مخفضة مؤقتًا، بحسب Galop)
- **pl-PL:** Od poniedziałku do piątku, 9:15–16:30 (godziny tymczasowo skrócone, według Galop)
- **de-DE:** Montag bis Freitag, 9:15 bis 16:30 Uhr (vorübergehend verkürzte Öffnungszeiten, laut Galop)
- **hi-IN:** सोमवार से शुक्रवार, सुबह 9:15 बजे से शाम 4:30 बजे तक (Galop के अनुसार समय अस्थायी रूप से कम किया गया है)
- **ur-PK:** پیر سے جمعہ، صبح 9:15 بجے سے شام 4:30 بجے تک (Galop کے مطابق اوقات عارضی طور پر کم کیے گئے ہیں)
- **it-IT:** Dal lunedì al venerdì, 9:15-16:30 (orari temporaneamente ridotti, secondo Galop)
- **pt-PT:** De segunda a sexta-feira, das 9:15 às 16:30 (horário temporariamente reduzido, segundo a Galop)
- **zh-CN:** 周一至周五，上午9:15至下午4:30（服务时间暂时缩短，据Galop称）

### Monday to Friday, 9:30am to 3pm (not bank holidays)
- **es-ES:** De lunes a viernes, de 9:30 a 15:00 (excepto festivos)
- **fr-FR:** Du lundi au vendredi, de 9 h 30 à 15 h (sauf jours fériés)
- **ar-IQ:** من الاثنين إلى الجمعة، من 9:30 صباحًا إلى 3 مساءً (ما عدا العطل الرسمية)
- **pl-PL:** Od poniedziałku do piątku, 9:30 do 15:00 (z wyjątkiem świąt państwowych)
- **de-DE:** Montag bis Freitag, 9:30 bis 15:00 Uhr (nicht an Feiertagen, bank holidays)
- **hi-IN:** सोमवार से शुक्रवार, सुबह 9:30 बजे से दोपहर 3 बजे तक (बैंक अवकाश पर नहीं)
- **ur-PK:** پیر سے جمعہ، صبح 9:30 بجے سے دوپہر 3 بجے تک (بینک کی چھٹیوں پر نہیں)
- **it-IT:** Dal lunedì al venerdì, dalle 9:30 alle 15:00 (esclusi i giorni festivi)
- **pt-PT:** De segunda a sexta-feira, das 9:30 às 15:00 (exceto feriados)
- **zh-CN:** 周一至周五，上午9:30至下午3点（公共假日除外）

### Monday to Friday, 9am to 5pm
- **es-ES:** De lunes a viernes, de 9:00 a 17:00
- **fr-FR:** Du lundi au vendredi, de 9h à 17h
- **ar-IQ:** من الاثنين إلى الجمعة، من 9 صباحًا إلى 5 مساءً
- **pl-PL:** Od poniedziałku do piątku, 9:00–17:00
- **de-DE:** Montag bis Freitag, 9:00 bis 17:00 Uhr
- **hi-IN:** सोमवार से शुक्रवार, सुबह 9 बजे से शाम 5 बजे तक
- **ur-PK:** پیر سے جمعہ، صبح 9 بجے سے شام 5 بجے تک
- **it-IT:** Dal lunedì al venerdì, 9:00-17:00
- **pt-PT:** De segunda a sexta-feira, das 9:00 às 17:00
- **zh-CN:** 周一至周五，上午9点至下午5点

### NSPCC Helpline
- **es-ES:** Línea de ayuda de NSPCC
- **fr-FR:** NSPCC Helpline
- **ar-IQ:** NSPCC Helpline
- **pl-PL:** NSPCC Helpline
- **de-DE:** NSPCC Helpline
- **hi-IN:** NSPCC Helpline
- **ur-PK:** NSPCC Helpline
- **it-IT:** NSPCC Helpline
- **pt-PT:** Linha de apoio da NSPCC
- **zh-CN:** NSPCC Helpline

### National Domestic Abuse Helpline (run by Refuge)
- **es-ES:** Línea nacional de ayuda contra la violencia doméstica (National Domestic Abuse Helpline, gestionada por Refuge)
- **fr-FR:** National Domestic Abuse Helpline (gérée par Refuge)
- **ar-IQ:** الخط الوطني للمساعدة في الإساءة الأسرية (تديره Refuge)
- **pl-PL:** National Domestic Abuse Helpline (prowadzona przez Refuge)
- **de-DE:** National Domestic Abuse Helpline (betrieben von Refuge)
- **hi-IN:** राष्ट्रीय घरेलू दुर्व्यवहार हेल्पलाइन (Refuge द्वारा संचालित)
- **ur-PK:** نیشنل ڈومیسٹک ابیوز ہیلپ لائن (Refuge کے زیرِ انتظام)
- **it-IT:** National Domestic Abuse Helpline (gestita da Refuge)
- **pt-PT:** Linha Nacional de Apoio à Violência Doméstica (National Domestic Abuse Helpline, gerida pela Refuge)
- **zh-CN:** 全国家庭暴力求助热线（由Refuge运营）

### National LGBT+ Domestic Abuse Helpline (Galop)
- **es-ES:** Línea nacional de ayuda LGBT+ contra la violencia doméstica (Galop)
- **fr-FR:** National LGBT+ Domestic Abuse Helpline (Galop)
- **ar-IQ:** الخط الوطني للمساعدة في الإساءة الأسرية لمجتمع الميم+ (Galop)
- **pl-PL:** National LGBT+ Domestic Abuse Helpline (Galop)
- **de-DE:** National LGBT+ Domestic Abuse Helpline (Galop)
- **hi-IN:** राष्ट्रीय LGBT+ घरेलू दुर्व्यवहार हेल्पलाइन (Galop)
- **ur-PK:** نیشنل LGBT+ ڈومیسٹک ابیوز ہیلپ لائن (Galop)
- **it-IT:** National LGBT+ Domestic Abuse Helpline (Galop)
- **pt-PT:** Linha Nacional de Apoio à Violência Doméstica LGBT+ (Galop)
- **zh-CN:** 全国LGBT+家庭暴力求助热线（Galop）

### National Stalking Helpline (Suzy Lamplugh Trust)
- **es-ES:** Línea nacional de ayuda contra el acoso (National Stalking Helpline, Suzy Lamplugh Trust)
- **fr-FR:** National Stalking Helpline (Suzy Lamplugh Trust)
- **ar-IQ:** الخط الوطني للمساعدة في الملاحقة (Suzy Lamplugh Trust)
- **pl-PL:** National Stalking Helpline (Suzy Lamplugh Trust)
- **de-DE:** National Stalking Helpline (Suzy Lamplugh Trust)
- **hi-IN:** राष्ट्रीय स्टॉकिंग हेल्पलाइन (Suzy Lamplugh Trust)
- **ur-PK:** نیشنل سٹاکنگ ہیلپ لائن (Suzy Lamplugh Trust)
- **it-IT:** National Stalking Helpline (Suzy Lamplugh Trust)
- **pt-PT:** Linha Nacional de Apoio a Vítimas de Perseguição (National Stalking Helpline, Suzy Lamplugh Trust)
- **zh-CN:** 全国跟踪骚扰求助热线（Suzy Lamplugh Trust）

### Out of hours: 020 7008 5000 (GOV.UK).
- **es-ES:** Fuera de horario: 020 7008 5000 (GOV.UK).
- **fr-FR:** En dehors des heures d'ouverture : 020 7008 5000 (GOV.UK).
- **ar-IQ:** خارج ساعات العمل: 020 7008 5000 (GOV.UK).
- **pl-PL:** Poza godzinami pracy: 020 7008 5000 (GOV.UK).
- **de-DE:** Außerhalb der Geschäftszeiten: 020 7008 5000 (GOV.UK).
- **hi-IN:** कार्य समय के बाहर: 020 7008 5000 (GOV.UK)।
- **ur-PK:** دفتری اوقات کے بعد: 020 7008 5000 (GOV.UK)۔
- **it-IT:** Fuori orario: 020 7008 5000 (GOV.UK).
- **pt-PT:** Fora do horário de expediente: 020 7008 5000 (GOV.UK).
- **zh-CN:** 非工作时间：020 7008 5000（GOV.UK）。

### Parents and family members involved with children's services.
- **es-ES:** Padres y familiares en contacto con los servicios de protección de menores.
- **fr-FR:** Parents et membres de la famille en lien avec les services de protection de l'enfance.
- **ar-IQ:** الآباء وأفراد الأسرة المتعاملون مع خدمات رعاية الأطفال.
- **pl-PL:** Rodzice i członkowie rodzin, wobec których toczą się działania służb opieki nad dziećmi.
- **de-DE:** Eltern und Familienangehörige, die mit dem Jugendamt bzw. den Kinder- und Jugendhilfediensten (children's services) zu tun haben.
- **hi-IN:** बाल सेवाओं (children's services) से जुड़े माता-पिता और परिवार के सदस्य।
- **ur-PK:** والدین اور خاندان کے وہ افراد جن کا بچوں کی سماجی خدمات (children's services) سے واسطہ ہو۔
- **it-IT:** Genitori e familiari coinvolti con i servizi per l'infanzia.
- **pt-PT:** Pais e familiares envolvidos com os serviços de proteção de menores (children's services).
- **zh-CN:** 与儿童服务机构有接触的父母和家庭成员。

### Police non-emergency
- **es-ES:** Policía (asuntos no urgentes)
- **fr-FR:** Police (hors urgence)
- **ar-IQ:** الشرطة في الحالات غير الطارئة
- **pl-PL:** Policja – sprawy niepilne
- **de-DE:** Polizei (kein Notfall)
- **hi-IN:** पुलिस (गैर-आपातकालीन)
- **ur-PK:** پولیس (غیر ہنگامی)
- **it-IT:** Polizia, numero non di emergenza
- **pt-PT:** Polícia – situações não urgentes
- **zh-CN:** 警方非紧急报警电话

### Rape Crisis 24/7 Support Line
- **es-ES:** Rape Crisis 24/7 Support Line (línea de apoyo 24 horas, 7 días a la semana)
- **fr-FR:** Rape Crisis 24/7 Support Line
- **ar-IQ:** Rape Crisis 24/7 Support Line
- **pl-PL:** Rape Crisis 24/7 Support Line
- **de-DE:** Rape Crisis 24/7 Support Line
- **hi-IN:** Rape Crisis 24/7 Support Line
- **ur-PK:** Rape Crisis 24/7 سپورٹ لائن
- **it-IT:** Rape Crisis 24/7 Support Line
- **pt-PT:** Rape Crisis 24/7 Support Line
- **zh-CN:** Rape Crisis 24/7 支持热线

### Reporting crimes that are not an emergency.
- **es-ES:** Denuncia de delitos que no sean una emergencia.
- **fr-FR:** Signalement de infractions qui ne relèvent pas de l'urgence.
- **ar-IQ:** الإبلاغ عن الجرائم التي ليست حالة طارئة.
- **pl-PL:** Zgłaszanie przestępstw, które nie wymagają natychmiastowej interwencji.
- **de-DE:** Zur Meldung von Straftaten, die kein Notfall sind.
- **hi-IN:** ऐसे अपराधों की रिपोर्ट करना जो आपातकालीन नहीं हैं।
- **ur-PK:** ایسے جرائم کی اطلاع دینا جو ہنگامی نوعیت کے نہ ہوں۔
- **it-IT:** Per denunciare reati che non sono un'emergenza.
- **pt-PT:** Para denunciar crimes que não sejam uma emergência.
- **zh-CN:** 报告非紧急情况的犯罪。

### Samaritans
- **es-ES:** Samaritans
- **fr-FR:** Samaritans
- **ar-IQ:** Samaritans
- **pl-PL:** Samaritans
- **de-DE:** Samaritans
- **hi-IN:** Samaritans
- **ur-PK:** Samaritans
- **it-IT:** Samaritans
- **pt-PT:** Samaritans
- **zh-CN:** Samaritans

### Scotland's Domestic Abuse and Forced Marriage Helpline
- **es-ES:** Línea de ayuda de Escocia sobre violencia doméstica y matrimonio forzado (Scotland's Domestic Abuse and Forced Marriage Helpline)
- **fr-FR:** Helpline écossaise contre les violences conjugales et les mariages forcés (Scotland's Domestic Abuse and Forced Marriage Helpline)
- **ar-IQ:** الخط الاسكتلندي للمساعدة في الإساءة الأسرية والزواج القسري
- **pl-PL:** Scotland's Domestic Abuse and Forced Marriage Helpline
- **de-DE:** Scotland's Domestic Abuse and Forced Marriage Helpline
- **hi-IN:** स्कॉटलैंड की घरेलू दुर्व्यवहार और जबरन विवाह हेल्पलाइन
- **ur-PK:** سکاٹ لینڈ کی گھریلو زیادتی اور جبری شادی کی ہیلپ لائن
- **it-IT:** Helpline scozzese per la violenza domestica e i matrimoni forzati (Scotland's Domestic Abuse and Forced Marriage Helpline)
- **pt-PT:** Linha de Apoio à Violência Doméstica e ao Casamento Forçado da Escócia (Scotland's Domestic Abuse and Forced Marriage Helpline)
- **zh-CN:** 苏格兰家庭暴力和强迫婚姻求助热线

### Text or WhatsApp 07401 288 595
- **es-ES:** Mensaje de texto o WhatsApp al 07401 288 595
- **fr-FR:** SMS ou WhatsApp au 07401 288 595
- **ar-IQ:** رسالة نصية أو واتساب على الرقم 07401 288 595
- **pl-PL:** SMS lub WhatsApp: 07401 288 595
- **de-DE:** SMS oder WhatsApp an 07401 288 595
- **hi-IN:** 07401 288 595 पर टेक्स्ट या WhatsApp करें
- **ur-PK:** 07401 288 595 پر ٹیکسٹ یا WhatsApp کریں
- **it-IT:** SMS o WhatsApp al 07401 288 595
- **pt-PT:** Envie SMS ou WhatsApp para 07401 288 595
- **zh-CN:** 短信或WhatsApp：07401 288 595

### Webchat (see website for times)
- **es-ES:** Chat web (consulta los horarios en la página web)
- **fr-FR:** Chat en ligne (horaires sur le site web)
- **ar-IQ:** محادثة عبر الموقع (راجع الموقع الإلكتروني لمعرفة المواعيد)
- **pl-PL:** Czat internetowy (godziny dostępności na stronie internetowej)
- **de-DE:** Webchat (Zeiten siehe Website)
- **hi-IN:** वेबचैट (समय के लिए वेबसाइट देखें)
- **ur-PK:** ویب چیٹ (اوقات کے لیے ویب سائٹ دیکھیں)
- **it-IT:** Chat web (orari sul sito web)
- **pt-PT:** Webchat (consulte o website para ver os horários)
- **zh-CN:** 网络聊天（时间请见网站）

### Webchat on the website
- **es-ES:** Chat web en la página web
- **fr-FR:** Chat en ligne sur le site web
- **ar-IQ:** محادثة عبر الموقع الإلكتروني
- **pl-PL:** Czat internetowy na stronie
- **de-DE:** Webchat auf der Website
- **hi-IN:** वेबसाइट पर वेबचैट
- **ur-PK:** ویب سائٹ پر ویب چیٹ
- **it-IT:** Chat web sul sito web
- **pt-PT:** Webchat no website
- **zh-CN:** 网站网络聊天

## Reviewer notes from drafting
- zh-CN `famAbuseSafety`: "abuse" rendered as domestic violence (narrower) — confirm.
- zh-CN / hi-IN / ur-PK translate official helpline names; the English name is displayed underneath.
