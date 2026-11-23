import asyncio
import eu_law
import global_law
import law_watch as W
import legal_reasoning as R
import legal_research


class _Col:
    def __init__(self, docs=None):
        self.docs = {d["_id"]: d for d in docs or []}

    async def find_one(self, q, *a, **k):
        return self.docs.get(q.get("_id"))


class _DB:
    def __init__(self, settings):
        self.law_watch_settings = _Col(settings)


def test_monitoring_on_by_default_but_admin_off_and_stop_win():
    on = asyncio.run(W.schedule_state(_DB([])))
    off = asyncio.run(W.schedule_state(_DB([{"_id": "schedule", "enabled": False}])))
    stop = asyncio.run(W.schedule_state(_DB([{"_id": "emergency_stop", "on": True}])))
    assert on["enabled"] is True and off["enabled"] is False and stop["enabled"] is False


def test_eu_law_for_all_member_states():
    assert len(eu_law.EU_COUNTRIES) == 27 and eu_law.wanted("my personal data", "IE")
    assert [a["celex"] for a in eu_law.pick("A company refuses to give me a copy of my personal data")][0] == "32016R0679"


def test_retrieval_dates_in_source_labels():
    uk = legal_research.as_source({"label": "ERA 1996 s.94", "verdict": "in_force", "url": "u", "retrieved": "23 November 2026"}, None)
    nat = global_law._as_source({"label": "KSchG — § 1", "status": "in_force", "url": "u", "retrieved": "20 November 2026"}, "DE", "topic")
    assert "retrieved 23 November 2026" in uk["title"] and "retrieved 20 November 2026" in nat["title"]


def test_non_uk_official_citation_is_recognised():
    url = "https://www.gesetze-im-internet.de/kschg/__1.html"
    cites = {1: {"n": 1, "source": "official", "url": url, "title": "KSchG — § 1 (Germany national law; status: in force; retrieved 20 November 2026)"}}
    body = "Die Kündigung ist rechtsunwirksam, wenn sie sozial ungerechtfertigt ist."
    st, _ = R._law_verified("Current law (checked): KSchG says \"Die Kündigung ist rechtsunwirksam, wenn sie sozial ungerechtfertigt ist\" [1].",
                            {}, cites, {url: body})
    assert st == "verified"
    st2, _ = R._law_verified("Current law (checked): protection applies after six months [1].", {}, cites, {url: body})
    assert st2 == "text_located"
    web = {1: {**cites[1], "source": "web"}}
    assert R._law_verified("Current law (checked): protection applies [1].", {}, web, {url: body})[0] == "unverified"
    eu = {1: {"n": 1, "source": "official", "url": "https://eur-lex.europa.eu/x", "title": "GDPR — Art 15 (official EU text; original version as adopted, later amendments may not be shown; in force in the EU)"}}
    assert R._law_verified("Current law (checked): \"The data subject shall have the right to obtain confirmation\" [1].", {}, eu,
                           {"https://eur-lex.europa.eu/x": "The data subject shall have the right to obtain confirmation"})[0] == "text_located"


def test_dismissal_with_safety_report_retrieves_s100_103A_128():
    import legal_research as LR
    q = ("I reported an accident and safety breach on 10 November 2026, refused to operate dangerous equipment on 16 November "
         "and was dismissed without notice on 20 November 2026 in England.")
    paths = [p["path"].rsplit("/", 1)[-1] for p in LR.pick(q, "england")]
    for s in ("103A", "100", "128", "94", "108"):
        assert s in paths, (s, paths)


def test_interim_relief_deadline_and_no_duplicates():
    from datetime import date
    import deadline_calc as D
    c = {"type": "employment_tribunal", "event_date": "2026-11-20", "claim_type": "unknown", "jurisdiction": "england",
         "dismissed": True, "interim_relief": "possible"}
    items = D.compute_annotated([c, dict(c)], date(2026, 11, 21))
    ir = [i for i in items if i[1] and i[1].startswith("Interim relief")]
    assert ir and ir[0][2] == date(2026, 11, 27) and "s.128(2)" in ir[0][0] and "does NOT extend" in ir[0][0]
    acas = [i for i in items if i[1] and "ACAS" in i[1]]
    assert acas[0][2] == date(2027, 5, 19)  # 6 months less one day (ERA 2025, dismissal on/after 1 Oct 2026)
    assert "estimate" in ir[0][1] and "estimate" not in acas[0][1]  # eligibility unknown → estimate; general rule → calculated
    approx = D.compute_annotated([{**c, "approx": True}], date(2026, 11, 21))
    assert all("estimate" in i[1] for i in approx if i[1])
    none = D.compute_annotated([{**c, "interim_relief": "none"}], date(2026, 11, 21))
    assert not any(i[1] and i[1].startswith("Interim relief") for i in none)


def test_no_uk_deadline_for_crown_dependency():
    import deadline_calc as D
    out, rep = D.ensure_et_points("The tribunal time limit is unclear.", "I was dismissed in Jersey, what is the time limit?", None)
    assert rep["added"] == [] and out == "The tribunal time limit is unclear."
