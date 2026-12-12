"""Exercise the real bounded model loop behind the API with mocked Gemini."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from google.genai import types

from app.api import create_app
from app.llm.client import generate_response
from app.turn import Conversation


def response(text=None, calls=None):
    return SimpleNamespace(text=text, function_calls=calls or [], usage_metadata=None)


@pytest.mark.parametrize(
    "prompt,tool,args,answer",
    [
        ("Hello", None, {}, "Hello there"),
        ("What is the weather?", None, {}, "Which city?"),
        ("Weather in Dublin", "get_current_weather", {"city": "Dublin"}, "Cloudy"),
        (
            "Convert 10 USD to EUR",
            "convert_currency",
            {"from_currency": "USD", "to_currency": "EUR", "amount": 10},
            "Converted amount",
        ),
    ],
)
def test_api_uses_existing_model_loop(monkeypatch, prompt, tool, args, answer):
    chat = Mock()
    chat.get_history.return_value = []
    execute = Mock(return_value={"success": True, "data": {}})
    monkeypatch.setattr("app.llm.client.execute_tool", execute)

    if tool is None:
        chat.send_message.return_value = response(text=answer)
    else:
        chat.send_message.side_effect = [
            response(calls=[types.FunctionCall(id="call-1", name=tool, args=args)]),
            response(text=answer),
        ]

    app = create_app(lambda: Conversation(lambda _: chat, generate_response))
    with TestClient(app) as client:
        result = client.post("/api/chat", json={"message": prompt})

    assert result.status_code == 200
    body = result.json()
    assert body["message"] == answer
    assert body["metadata"]["model_calls"] == (2 if tool else 1)
    assert body["metadata"]["tool_calls"] == (1 if tool else 0)
    if tool is None:
        execute.assert_not_called()
        assert body["metadata"]["tools"] == []
    else:
        execute.assert_called_once_with(tool, args)
        part = chat.send_message.call_args.args[0][0]
        assert part.function_response.id == "call-1"
        assert body["metadata"]["tools"] == [{"name": tool, "status": "success"}]
