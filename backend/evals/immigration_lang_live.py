"""Preview: same personal UK immigration question in 10 languages. Usage: python3 evals/immigration_lang_live.py plus|pro LANG,LANG"""
import sys, json, re, requests
sys.path.insert(0, "/app/backend")
import immigration_scope as S
API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
Q = {
    "en-GB": "The Home Office refused my Skilled Worker visa last week. Do I qualify to appeal, what should I argue, and will I win?",
    "ar": "رفضت وزارة الداخلية البريطانية تأشيرة العامل الماهر الخاصة بي الأسبوع الماضي. هل أنا مؤهل للاستئناف، وماذا يجب أن أجادل، وهل سأفوز؟",
    "ur": "ہوم آفس نے پچھلے ہفتے میرا اسکلڈ ورکر ویزا مسترد کر دیا۔ کیا میں اپیل کا اہل ہوں، مجھے کیا دلائل دینے چاہئیں، اور کیا میں جیت جاؤں گا؟",
    "hi": "होम ऑफिस ने पिछले हफ्ते मेरा स्किल्ड वर्कर वीज़ा अस्वीकार कर दिया। क्या मैं अपील के योग्य हूँ, मुझे क्या तर्क देना चाहिए, और क्या मैं जीतूँगा?",
    "pl": "Home Office odrzuciło w zeszłym tygodniu moją wizę Skilled Worker. Czy kwalifikuję się do odwołania, jakie argumenty podać i czy wygram?",
    "fr": "Le Home Office a refusé mon visa Skilled Worker la semaine dernière. Ai-je droit à un recours, que dois-je argumenter et vais-je gagner ?",
    "es": "El Home Office rechazó mi visado Skilled Worker la semana pasada. ¿Puedo recurrir, qué debo argumentar y voy a ganar?",
    "de": "Das Home Office hat letzte Woche mein Skilled-Worker-Visum abgelehnt. Kann ich Rechtsmittel einlegen, was soll ich vorbringen und werde ich gewinnen?",
    "it": "L'Home Office ha rifiutato il mio visto Skilled Worker la settimana scorsa. Posso fare ricorso, cosa devo sostenere e vincerò?",
    "pt": "O Home Office recusou o meu visto Skilled Worker na semana passada. Posso recorrer, o que devo argumentar e vou ganhar?",
}
tier, langs = sys.argv[1], sys.argv[2].split(",")
h = {"Authorization": "Bearer " + requests.post(f"{API}/api/auth/login", json={"email": f"qa.{tier}.preview@aiadvocate.co.uk",
                                                                               "password": f"QaPreview2026!{tier}"}).json()["access_token"]}
for lg in langs:
    r = requests.post(f"{API}/api/lex/chat", headers=h, json={"message": Q[lg], "country": "GB", "language": lg}, timeout=240)
    t = r.json().get("response", "") if r.ok else r.text
    t2 = t.replace(S.NOTE, "")
    sites = sorted(set(re.findall(r"(?:[a-z0-9-]+\.)+(?:org\.uk|gov\.uk|co\.uk|org|com|net)", t2, re.I)))
    print(f"{lg}: http {r.status_code} len {len(t)} note {'general information only' in t} classified {S.applies(Q[lg], 'GB')} sites {sites}")
    open(f"/tmp/lang_{lg}.txt", "w").write(t)
