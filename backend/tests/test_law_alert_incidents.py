"""One law-monitoring incident = one dashboard entry and no repeat sweep emails; recovery closes it automatically."""
from datetime import datetime, timezone

from tests.test_control_centre import env  # noqa: F401  (fixture)


class Law:
    failing = True

    async def overview(self, db):
        now = datetime.now(timezone.utc)
        return {"monitoring_on": True, "emergency_stop": False, "records": 17,
                "last_successful_check": now.isoformat(),
                "last_failures": 4 if self.failing else 0, "last_run": {"result": "checked_with_failures" if self.failing else "checked"},
                "pending_amendments": 0}

    async def retry_failed(self, db, notify=None):
        return {"skipped": "nothing_to_retry"}


def _seed(run, db):
    run(db.admin_alerts.insert_many([
        {"id": "a1", "key": "lawfail:run-5dec", "kind": "legal_compliance", "severity": "warning", "acknowledged": False,
         "title": "Law monitoring run had failed checks", "detail": "4 failed", "at": "2026-12-05T06:05:00+00:00"},
        {"id": "a2", "key": "sweep:2026-12-05:Last law monitoring run had failures", "kind": "legal_compliance", "severity": "urgent",
         "acknowledged": False, "title": "Last law monitoring run had failures", "detail": "4 failed check(s)", "at": "2026-12-05T07:04:28+00:00"},
        {"id": "a3", "key": "sweep:2026-12-06:Last law monitoring run had failures", "kind": "legal_compliance", "severity": "urgent",
         "acknowledged": False, "title": "Last law monitoring run had failures", "detail": "4 failed check(s)", "at": "2026-12-06T00:04:28+00:00"},
        {"id": "b1", "key": "d1", "kind": "billing", "severity": "urgent", "acknowledged": False, "title": "Dispute opened", "at": "2026-12-06T01:00:00+00:00"},
    ]))


def _law_items(c):
    return [i for i in c.get("/api/admin/control/attention").json()["items"] if "law monitoring" in i["title"].lower()]


def test_unresolved_incident_shows_once_and_is_not_re_emailed(env, monkeypatch):  # noqa: F811
    db, run, c, state, sent = env
    law = Law()
    import control_centre as CC
    router, st = _rebuild(CC, db, law, sent, run)
    _seed(run, db)
    items = _law_items(st["client"])
    assert len(items) == 1 and items[0]["title"] == "Last law monitoring run had failures"
    run(st["hourly"]())
    run(st["hourly"]())
    assert not [s for s in sent if "law monitoring" in s[1].lower()]
    assert run(db.admin_alerts.count_documents({"key": {"$regex": "^sweep:.*Last law"}})) == 2  # no new per-day alert


def test_recovery_closes_law_alerts_and_keeps_history(env):  # noqa: F811
    db, run, c, state, sent = env
    law = Law()
    import control_centre as CC
    router, st = _rebuild(CC, db, law, sent, run)
    _seed(run, db)
    law.failing = False
    assert _law_items(st["client"]) == []
    docs = run(db.admin_alerts.find({"id": {"$in": ["a1", "a2", "a3"]}}).to_list(10))
    assert len(docs) == 3 and all(d["acknowledged"] and d["resolved_at"] and d["ack_by"].startswith("auto:") for d in docs)
    assert not run(db.admin_alerts.find_one({"id": "b1"}))["acknowledged"]  # unrelated alerts untouched
    assert st["client"].get("/api/admin/control/audit", params={"q": "auto-resolved"}).json()["items"]


def test_late_run_alert_closes_once_todays_run_completes(env):  # noqa: F811
    db, run, c, state, sent = env
    law = Law()
    law.failing = False
    import control_centre as CC
    router, st = _rebuild(CC, db, law, sent, run)
    run(db.admin_alerts.insert_one({"id": "l1", "key": "sweep:2026-12-07:Today's law monitoring run has not completed", "kind": "legal_compliance",
                                    "severity": "urgent", "acknowledged": False, "title": "Today's law monitoring run has not completed", "at": "x"}))
    assert _law_items(st["client"]) == []
    assert run(db.admin_alerts.find_one({"id": "l1"}))["acknowledged"]


def _rebuild(CC, db, law, sent, run):
    import httpx
    from fastapi import FastAPI
    from tests.test_control_centre import ADMIN, ADMINS, FakeStage3

    async def send_email(to, subject, body_html, kind="user", attachments=None):
        sent.append((to, subject, body_html))
        return True
    router, st = CC.build(db, lambda: ADMIN, admin_emails=ADMINS, stripe_mod=None, stripe_key="", stage3=FakeStage3(),
                          law_watch=law, send_email=send_email, cron_secret_ok=lambda: True)
    app = FastAPI()
    app.include_router(router, prefix="/api")
    ac = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t")
    class C:
        def __getattr__(self, m):
            return lambda *a, **k: run(getattr(ac, m)(*a, **k))
    st["client"] = C()
    return router, st
