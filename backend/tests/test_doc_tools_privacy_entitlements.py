"""Document security, document-tool legal checks and Free-tier enforcement. Isolated test DB, no AI, no network.
Run: cd /app/backend && AIA_NO_PAID=1 python -m pytest tests/test_doc_tools_privacy_entitlements.py -q"""
import asyncio
import io
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException, UploadFile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
import stage3  # noqa: E402
from tests.test_stage3_limits import run, db, LOOP  # noqa: E402

TDB = db.client["aia_doc_tools_test"]
COLLS = ["users", "conversations", "cases", "evidence", "letters", "reminders", "recordings", "lex_uploads", "vault_items",
         "vault_meta", "case_items", "usage", "s3_consumptions", "llm_usage", "app_settings", "legal_files"]
A = {"id": "doc-a", "email": "doc.a@example.test", "tier": "plus", "subscription_status": "active", "country": "GB"}
B = {"id": "doc-b", "email": "doc.b@example.test", "tier": "plus", "subscription_status": "active", "country": "GB"}
FREE = {"id": "doc-free", "email": "doc.free@example.test", "country": "GB", "email_verified": True}
NO_RESEARCH = {"status": "unavailable", "citations": [], "sources": [], "block": ""}


@pytest.fixture(autouse=True)
def _iso(monkeypatch):
    asyncio.set_event_loop(LOOP)
    monkeypatch.setattr(server, "db", TDB)
    monkeypatch.setattr(stage3, "_db", TDB)
    stage3._cache["settings"] = None
    for c in COLLS:
        run(TDB[c].delete_many({}))
    for u in (A, B, FREE):
        run(TDB.users.insert_one(dict(u)))
    yield
    stage3._cache["settings"] = None
    for c in COLLS:
        run(TDB[c].delete_many({}))


def body(resp):
    async def read():
        return b"".join([c async for c in resp.body_iterator])
    return json.loads(run(read()))


# ------------------------------------------------------------------ Priority 1: document security
def test_cloud_backup_export_is_readable_and_has_no_ciphertext_or_secrets():
    run(TDB.conversations.insert_one({"id": "c1", "user_id": A["id"], "user_message": server.encrypt_text("my landlord kept my deposit"),
                                      "assistant_response": server.encrypt_text("You may be able to claim"), "token": "secret"}))
    run(TDB.conversations.insert_one({"id": "c2", "user_id": B["id"], "user_message": server.encrypt_text("other customer")}))
    out = body(run(server.export_user_data(user=dict(A))))
    raw = json.dumps(out)
    assert "my landlord kept my deposit" in raw and "You may be able to claim" in raw
    assert "enc:v1:" not in raw and "secret" not in raw and "other customer" not in raw


def test_uploaded_document_text_is_encrypted_at_rest_and_owner_only():
    f = UploadFile(filename="letter.txt", file=io.BytesIO(b"Notice of seeking possession. You must leave by 1 March 2027."))
    out = run(server.lex_upload_document(file=f, user=dict(A)))
    stored = run(TDB.lex_uploads.find_one({"id": out["doc_id"]}))
    assert stored["text"].startswith("enc:v1:") and "possession" not in stored["text"]
    assert "possession" in run(server.lex_get_upload(out["doc_id"], user=dict(A)))["text"]
    with pytest.raises(HTTPException) as e:
        run(server.lex_get_upload(out["doc_id"], user=dict(B)))
    assert e.value.status_code == 404


def test_legacy_plaintext_uploads_still_readable():
    run(TDB.lex_uploads.insert_one({"id": "old", "user_id": A["id"], "text": "legacy plain text", "filename": "x.txt"}))
    assert run(server.lex_get_upload("old", user=dict(A)))["text"] == "legacy plain text"


def test_vault_delete_removes_item_and_other_users_cannot_delete():
    run(TDB.vault_items.insert_one({"id": "v1", "user_id": A["id"], "file_b64": "x", "deleted": False}))
    with pytest.raises(HTTPException):
        run(server.vault_delete_item("v1", user=dict(B)))
    assert run(TDB.vault_items.count_documents({"id": "v1"})) == 1
    run(server.vault_delete_item("v1", user=dict(A)))
    assert run(TDB.vault_items.count_documents({"id": "v1"})) == 0


def test_wiped_vault_items_purged_after_24h_only():
    old = (datetime.now(timezone.utc) - timedelta(hours=25)).isoformat()
    new = datetime.now(timezone.utc).isoformat()
    run(TDB.vault_items.insert_many([{"id": "old", "user_id": A["id"], "deleted": True, "deleted_at": old, "purge_after_24h": True},
                                     {"id": "new", "user_id": A["id"], "deleted": True, "deleted_at": new, "purge_after_24h": True},
                                     {"id": "legacy", "user_id": A["id"], "deleted": True, "deleted_at": old},
                                     {"id": "live", "user_id": A["id"], "deleted": False}]))
    run(server._recycle_bin_sweeper())
    assert sorted(d["id"] for d in run(TDB.vault_items.find({}).to_list(10))) == ["legacy", "live", "new"]


# ------------------------------------------------------------------ Priority 2: document-tool legal checks
def test_date_in_letter_detection():
    t = "Please pay by 14 March 2027. Hearing on 03/04/2027."
    assert server._date_in_text("2027-03-14", t) is True
    assert server._date_in_text("2027-04-03", t) is True
    assert server._date_in_text("2027-05-01", t) is False
    assert server._date_in_text("not a date", t) is None


def test_verification_label_states_when_unavailable():
    v = server._tool_verification(NO_RESEARCH)
    assert v["status"] == "unavailable" and "not available" in v["note"]
    research = {"citations": [{"n": 1, "title": "Housing Act 1988 s.8 (legislation.gov.uk)", "url": "https://www.legislation.gov.uk/ukpga/1988/50/section/8", "source": "official"},
                              {"n": 2, "title": "Consumer Rights Act 2015 s.9", "url": "https://www.legislation.gov.uk/ukpga/2015/15/section/9", "source": "official"},
                              {"n": 3, "title": "blog", "url": "https://blog.example", "source": "web"}]}
    ok = server._tool_verification(research, {"text": ["Your landlord relies on the Housing Act 1988."]})
    assert ok["status"] == "official_sources_checked" and [s["url"][-9:] for s in ok["sources"]] == ["section/8"]
    assert server._tool_verification(research, {"text": ["General advice only."]})["status"] == "not_checked"


def test_check_notes_are_split_from_the_text(monkeypatch):
    async def fake_check(text, nation, cites, document=False, skip_lines=None):
        cites.append({"title": "Housing Act 1988 s.21", "url": "https://www.legislation.gov.uk/ukpga/1988/50/section/21"})
        return text + "\n\n-----\n\n**Notes for you — not part of the letter:**\n- s.21 is repealed.\n_OGL_", {}
    monkeypatch.setattr(server.legal_sources, "check_answer", fake_check)
    acc = {}
    out = run(server._tool_check("Section 21 of the Housing Act 1988 applies.", NO_RESEARCH, {"block": ""}, acc))
    assert out == "Section 21 of the Housing Act 1988 applies." and acc["notes"] == ["s.21 is repealed."]
    v = server._tool_verification(NO_RESEARCH, acc)
    assert v["status"] == "official_sources_checked" and v["notes"] == ["s.21 is repealed."]


def _stub_checks(monkeypatch, immigration=False):
    async def research(q, c):
        return NO_RESEARCH, {"block": ""}, ""

    async def check(text, r, j, acc=None):
        return text

    async def imm(*a, **k):
        return immigration
    monkeypatch.setattr(server, "_tool_research", research)
    monkeypatch.setattr(server, "_tool_check", check)
    monkeypatch.setattr(server.immigration_scope, "check", imm)


def test_letter_deadlines_labelled_and_reminders_deduped(monkeypatch):
    _stub_checks(monkeypatch)
    letter = "Pay the penalty by 14 March 2027."
    for _ in range(2):
        p = {"category": "parking_ticket", "summary": "Penalty notice", "suggested_response": "Dear Sir",
             "deadlines": [{"label": "Pay or appeal", "date_iso": "2027-03-14"}, {"label": "Court", "date_iso": "2027-06-01"}]}
        out = run(server._doc_finish(p, letter, NO_RESEARCH, {"block": ""}, "GB", "en-GB", "case1", A["id"]))
    d1, d2 = out["deadlines"]
    assert d1["stated_in_letter"] is True and "stated in the letter" in d1["basis"]
    assert d2["stated_in_letter"] is False and "do not rely" in d2["basis"]
    assert out["legal_verification"]["status"] == "unavailable"
    rem = run(TDB.reminders.find({"user_id": A["id"]}).to_list(10))
    assert len(rem) == 2 and all(r["title"].endswith("(estimate — check)") and r["estimate"] for r in rem)


def test_immigration_letter_saves_no_reminders(monkeypatch):
    _stub_checks(monkeypatch, immigration=True)
    p = {"category": "immigration", "summary": "Home Office refusal", "suggested_response": "Dear Home Office",
         "deadlines": [{"label": "Appeal", "date_iso": "2027-03-14"}]}
    out = run(server._doc_finish(p, "Refusal dated 1 March 2027", NO_RESEARCH, {"block": ""}, "GB", "en-GB", "case1", A["id"]))
    assert out["deadlines"] == [] and out.get("immigration_general_only")
    assert run(TDB.reminders.count_documents({})) == 0


def test_outcome_predictor_no_percentages_and_only_verified_cases(monkeypatch):
    _stub_checks(monkeypatch)
    res = {"success_probability_pct": 80, "outlook": "stronger",
           "key_factors_for": ["You have about a 70% chance of success"], "key_factors_against": [],
           "similar_cases": [{"name": "ParkingEye Ltd v Beavis [2015] UKSC 67", "outcome": "x"},
                             {"name": "Smith v Imaginary Holdings [2019] EWCA Civ 999", "outcome": "y"}],
           "recommended_strategy": "There is a 60% chance the claim succeeds."}
    out = run(server._outcome_finish(res, NO_RESEARCH, {"block": ""}, "parking"))
    assert "success_probability_pct" not in out
    assert "%" not in json.dumps(out["key_factors_for"]) and "60%" not in out["recommended_strategy"]
    assert [c["name"] for c in out["similar_cases"]] == ["ParkingEye Ltd v Beavis [2015] UKSC 67"]
    assert out["cases_note"] and out["legal_verification"]["status"] == "unavailable"


# ------------------------------------------------------------------ Priority 3: Free lifetime allowance
def _exhaust_free():
    run(TDB.usage.insert_one({"user_id": stage3.email_key(FREE["email"]), "bucket": "s3-lifetime", "feature": "free_actions", "count": 2}))


def test_free_lifetime_policy_is_two_total_by_default():
    s = run(stage3.settings())
    assert s["free_lifetime_enabled"] is True and s["free_lifetime_actions"] == 2


def test_free_letter_tool_counts_toward_lifetime_allowance(monkeypatch):
    async def imm(*a, **k):
        return False
    monkeypatch.setattr(server.immigration_scope, "check", imm)
    _exhaust_free()
    req = server.LegalLetterRequest(letter_type="deposit", your_name="A", recipient="Landlord", details="Deposit not returned", tone="firm")
    with pytest.raises(HTTPException) as e:
        run(server.generate_letter(req, user=dict(FREE)))
    assert e.value.status_code == 429


def test_free_recording_analysis_counts_toward_lifetime_allowance():
    _exhaust_free()
    with pytest.raises(HTTPException) as e:
        run(server.analyze_recording(audio=UploadFile(filename="r.webm", file=io.BytesIO(b"x")), language="en-GB", country="GB",
                                     recorded_at=None, ended_at=None, duration_seconds=None, tz_name=None, location_lat=None,
                                     location_lng=None, location_accuracy_m=None, user=dict(FREE)))
    assert e.value.status_code == 429


def test_pro_only_routes_refuse_free_and_plus():
    for u in (FREE, A):
        with pytest.raises(HTTPException) as e:
            run(server.outcome_predict(server.OutcomePredictRequest(case_summary="My landlord kept my deposit for months"), user=dict(u)))
        assert e.value.status_code == 402
