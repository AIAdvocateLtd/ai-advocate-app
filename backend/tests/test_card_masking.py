"""Payment card numbers never reach AI providers or logs; other financial details and evidence are kept."""
import logging
import sys

sys.path.insert(0, "/app/backend")
import privacy_scrub as ps  # noqa: E402


def test_cards_masked_keep_last_four():
    for raw in ["4111 1111 1111 1111", "4111-1111-1111-1111", "4111111111111111", "5555 5555 5555 4444", "3782 822463 10005"]:
        out = ps.mask_cards(f"My card is {raw}, please help")
        assert raw not in out and f"[card ending {raw.replace(' ', '').replace('-', '')[-4:]}]" in out


def test_security_code_removed():
    out = ps.mask_cards("card 4111 1111 1111 1111 exp 09/28 CVV: 123")
    assert "123" not in out.split("ending")[-1] and "[card security code]" in out


def test_legitimate_numbers_kept():
    for keep in ["Sort code 12-34-56, account 12345678", "I owe £1,250.00 since 01/11/2026", "Claim number K00MC123",
                 "Case 2026 000 123 456", "Call 07700 900123", "1234 5678 9012 3456", "0000 0000 0000 0000"]:
        assert ps.mask_cards(keep) == keep


def test_ni_numbers_genuine_formats_still_redacted_by_guard():
    assert "[NI number]" in ps.redact_text("My NI is AB 12 34 56 C")
    assert "[NI number]" in ps.redact_text("NI number JG103759A")


def test_llm_messages_and_logs_masked(caplog):
    ps.install_card_guard()
    from emergentintegrations.llm.chat import UserMessage, LlmChat
    assert "4111111111111111" not in UserMessage(text="pay 4111111111111111").text
    chat = LlmChat(api_key="x", session_id="s", system_message="history: 4111 1111 1111 1111")
    assert "4111 1111 1111 1111" not in str(vars(chat))
    with caplog.at_level(logging.INFO):
        logging.getLogger("t").info("got 4111 1111 1111 1111")
    assert "4111 1111 1111 1111" not in caplog.text


def test_litellm_messages_masked(monkeypatch):
    import litellm
    seen = {}
    monkeypatch.setattr(litellm, "acompletion", lambda **k: seen.update(k))
    monkeypatch.setattr(ps.__dict__.get("_x", ps), "_x", None, raising=False)
    from emergentintegrations.llm import chat as _chat
    monkeypatch.setattr(_chat.UserMessage, "_card_guard", False)
    ps.install_card_guard()
    litellm.acompletion(model="m", messages=[{"role": "user", "content": "card 4111 1111 1111 1111"},
                                             {"role": "user", "content": [{"type": "text", "text": "5555555555554444"}]}])
    assert "4111 1111 1111 1111" not in str(seen["messages"]) and "5555555555554444" not in str(seen["messages"])
