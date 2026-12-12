from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

from app.main import main
from app.turn import TurnMetadata, TurnResult


def test_cli_preserves_chat_reset_history_and_metrics(monkeypatch, capsys):
    inputs = iter(
        ["hello", "history", "fail", "history", "reset", "history", "exit"]
    )
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))
    client = MagicMock()
    client.__enter__.return_value = client
    monkeypatch.setattr("app.main.create_client", lambda: client)

    def create_chat(client, history=None):
        chat = Mock()
        chat.messages = history or []
        chat.get_history.side_effect = lambda **_: chat.messages
        return chat

    def generate(chat, prompt):
        chat.messages.append(
            SimpleNamespace(
                role="user", parts=[SimpleNamespace(text=prompt, thought=False)]
            )
        )
        if prompt == "fail":
            raise RuntimeError("private-provider-secret")
        return TurnResult(
            message="hello back",
            metadata=TurnMetadata(
                model="fake-model",
                duration_ms=0,
                input_tokens=7,
                thinking_tokens=0,
                output_tokens=2,
                model_calls=1,
                tool_calls=0,
                tool_budget=3,
            ),
        )

    monkeypatch.setattr("app.main.create_chat", create_chat)
    monkeypatch.setattr("app.main.generate_response", generate)
    main()
    output = capsys.readouterr().out
    assert "Agent: hello back" in output
    assert "Input tokens: 7" in output
    assert "Tool calls: 0" in output
    assert "Response time:" in output
    assert output.count("user: hello") == 2
    assert "user: fail" not in output
    assert "private-provider-secret" not in output
    assert "Request failed" in output
    assert "Conversation reset." in output
    assert "Agent stopped." in output
