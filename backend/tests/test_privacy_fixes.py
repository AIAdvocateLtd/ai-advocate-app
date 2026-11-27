import inspect
import privacy_scrub


def test_search_queries_lose_identifiers_but_keep_the_law():
    q = privacy_scrub.scrub_query("My name is Priya Nandakumar, 7 Larch Close SY3 9QT, priya@x.com 07700 900123: "
                                  "deposit not protected Housing Act 2004 s.213 £1,200")
    for bad in ("Priya", "Larch", "SY3", "@", "07700"):
        assert bad not in q
    for keep in ("deposit", "Housing Act 2004", "s.213", "£1,200"):
        assert keep in q


def test_sentry_and_previews_hardened():
    src = open("server.py").read()
    assert "send_default_pii=False" in src and 'max_request_body_size="never"' in src
    assert '"preview": encrypt_text((first_msg or "")[:300])' in src and '"preview": encrypt_text(transcript[:400])' in src
    html = open("/app/frontend/public/index.html").read()
    assert "posthog" not in html.lower()
    js = open("/app/frontend/src/analytics.js").read()
    assert "autocapture: false" in js and "mask_all_text: true" in js and "disable_session_recording: true" in js
    assert "sendDefaultPii: false" in open("/app/frontend/src/sentry.js").read()
