"""Memory optimisation, search reuse and spend monitoring — no AI calls."""
import asyncio
import os

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
import chat_memory as CM  # noqa: E402
import spend_monitor as SM  # noqa: E402

LONG = ("Short answer: you can claim between one and three times the deposit.\n\n" +
        " ".join(f"This paragraph explains general background number {i} in ordinary prose." for i in range(40)) +
        " Your deposit of £1,250 was paid on 3 March 2025. Under section 214 Housing Act 2004 the court must order 1 to 3 times "
        "the deposit. The usual time limit is 6 years. You should send a letter before claim first.")


def test_condense_keeps_facts_and_drops_padding():
    out = CM.condense(LONG)
    assert len(out) < len(LONG) * 0.5
    for fact in ("£1,250", "3 March 2025", "section 214", "6 years", "letter before claim", "one and three times"):
        assert fact in out, fact
    assert out.endswith(CM.CONDENSED_NOTE)


def test_short_answers_are_never_changed():
    assert CM.condense("Yes — 2 weeks' notice.") == "Yes — 2 weeks' notice."


def test_back_reference_keeps_that_answer_word_for_word():
    hist = [{"user": "q3", "assistant": "Newest answer"}, {"user": "q2", "assistant": "Middle"},
            {"user": "q1", "assistant": LONG}]
    assert CM._referred("Remind me what you said earlier about the deposit claim and the time limit", hist) == {2}
    assert CM._referred("What about the mould?", hist) == set()


@pytest.fixture()
def db():
    loop = asyncio.new_event_loop()
    d = AsyncIOMotorClient(os.environ["MONGO_URL"], io_loop=loop)["test_lex_efficiency"]
    run = loop.run_until_complete

    async def clean():
        for c in await d.list_collection_names():
            await d[c].delete_many({})
    run(clean())
    CM._flag.update(at=-1e9)
    yield d, run
    run(clean())
    loop.close()


def _seed(run, d, n=5):
    run(d.conversations.insert_many([{"user_id": "u1", "session_id": "s1", "user_message": f"Customer fact {i}: paid £{i}00 on {i} May",
                                      "assistant_response": LONG, "created_at": f"2026-12-0{i}"} for i in range(1, n + 1)]))
    run(d.conversations.insert_one({"user_id": "u2", "session_id": "s1", "user_message": "OTHER CUSTOMER", "assistant_response": "x",
                                    "created_at": "2026-12-09"}))


def test_memory_condenses_older_answers_only_and_never_crosses_customers(db):
    d, run = db
    _seed(run, d)
    hist, omitted = run(CM.load_recent_history(d, "u1", "s1", lambda t: t, "What about the mould?"))
    assert len(hist) == 5 and omitted == 0
    assert [h["assistant"] == LONG for h in hist] == [False, False, False, True, True]  # newest two word for word
    assert all(h["user"].startswith("Customer fact") for h in hist)  # customer messages complete
    assert "OTHER CUSTOMER" not in str(hist)


def test_memory_switch_off_restores_original_behaviour(db):
    d, run = db
    _seed(run, d)
    run(d.app_flags.insert_one({"_id": "lex_efficiency", "memory": False}))
    hist, _ = run(CM.load_recent_history(d, "u1", "s1", lambda t: t, "x"))
    assert all(h["assistant"] == LONG for h in hist)


def test_monthly_net_and_classification():
    assert SM.monthly_net("pro") == round(34.99 / 1.2 - (34.99 * 0.015 + 0.20), 2)
    assert SM.monthly_net("free") == 0
    assert SM.classify(3.06, 3.0, {}) == "intensive_usage"
    assert SM.classify(9.5, 3.0, {}) == "unusually_high"
    assert SM.classify(1.0, 3.0, {"burst_blocked": 4}) == "suspected_abuse"


def test_email_states_whether_restricted():
    m = {"today_gbp": 3.06, "d7_gbp": 3.06, "d30_gbp": 3.06, "period_gbp": 3.06, "avg_per_request_gbp": 0.2,
         "est_contribution_30d_gbp": 25.0, "first_week": True}
    html = SM.email_html({"email": "a@b.c", "tier": "pro"}, "unusually_high", m, False)
    assert "no restriction has been applied" in html and "first 7 days" not in html and "last 7 days" in html
    assert "A restriction has been applied" in SM.email_html({"email": "a@b.c", "tier": "pro"}, "unusually_high", m, True)


def test_routine_flag_is_digest_only_and_escalations_email_at_once(db, monkeypatch):
    d, run = db
    import stage3
    sent = []

    async def owner(subject, html):
        sent.append((subject, html))
    monkeypatch.setattr(stage3, "_email_owner", owner)
    old = stage3._db
    stage3.init(d)
    try:
        u = {"id": "p1", "email": "p1@example.com", "tier": "pro", "account_class": "customer", "created_at": "2026-12-01T00:00:00+00:00"}
        run(d.users.insert_one(dict(u)))
        run(stage3._flag(u, "2026-12-21", "flag", 3.06, flag_at=3.0))
        assert sent == [] and run(d.s3_flags.find_one({"level": "flag"}))["category"] == "intensive_usage"
        run(stage3._flag(u, "2026-12-21", "escalated", 9.4, flag_at=3.0))
        assert len(sent) == 1 and "Unusually high" in sent[0][0] and "(no restriction)" in sent[0][0]
        a = run(d.admin_alerts.find_one({"key": "spend:p1:2026-12-21"}))
        assert a and "no restriction applied" in a["detail"]
        assert run(SM.resolve_spend_alerts()) == 1  # that UK day has passed and today's spend is normal
        n = run(SM.weekly_digest(owner))
        assert n in (0, 1)  # the routine flag date may fall outside the 7-day window depending on today's date
    finally:
        stage3.init(old) if old is not None else None


def test_customer_facts_survive_when_old_answers_no_longer_fit(db):
    d, run = db
    huge = "Background. " * 2500  # ~30k chars, cannot be condensed into the budget alongside newer turns
    run(d.conversations.insert_many([{"user_id": "u1", "session_id": "s1", "user_message": f"Fact {i}: Cardiff, notice dated {i} Dec",
                                      "assistant_response": huge + f" Section {i} notice.", "created_at": f"2026-12-0{i}"} for i in range(1, 8)]))
    hist, omitted = run(CM.load_recent_history(d, "u1", "s1", lambda t: t, "list my dates"))
    assert omitted == 0 and [h["user"][:6] for h in hist] == [f"Fact {i}" for i in range(1, 8)]
    assert hist[0]["assistant"] == CM.OMITTED_ANSWER


NARRATIVE = ("Here is how I see your position.\n\n" + " ".join(f"General commentary sentence {i} with no specifics at all." for i in range(40)) +
             " Your manager admitted in the meeting that nobody warned you. The company disputes that the rota was changed."
             " Your colleague Priya is a witness to the verbal agreement about flexible hours. Clause 7 of your contract says"
             " lateness needs a written warning first. Their argument will be that the lateness was gross misconduct."
             " You told me you do not want to return to work there.")


def test_condense_keeps_non_numeric_legal_substance():
    out = CM.condense(NARRATIVE)
    assert len(out) < len(NARRATIVE) * 0.6
    for s in ("admitted", "disputes", "witness to the verbal agreement", "Clause 7", "Their argument", "do not want"):
        assert s in out, s


def test_question_about_dropped_detail_retrieves_the_full_answer():
    padded = ("Opening.\n\n" + " ".join(f"Filler {i} sentence about nothing." for i in range(80)) +
              " The landlord's surveyor Mr Okonkwo inspected the guttering and described dampness spreading across the "
              "northern bedroom ceiling plaster.")
    hist = [{"user": "a", "assistant": "x"}, {"user": "b", "assistant": "y"}, {"user": "c", "assistant": padded}]
    assert "Okonkwo" not in CM.condense(padded)
    assert 2 in CM._referred("What did the surveyor Okonkwo say about the guttering dampness on the bedroom ceiling plaster?", hist)
