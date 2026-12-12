from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from google.genai import types

from app.config import settings
from app.llm.client import (
    create_chat,
    create_client,
    generate_response,
)
from tools.currency import convert_currency
from tools.weather import get_current_weather


def make_response(text=None, function_calls=None, usage=None):
    """Build a simulated Gemini response."""

    return SimpleNamespace(
        text=text,
        function_calls=function_calls or [],
        usage_metadata=usage,
    )


def make_call(name="get_current_weather", args=None):
    """Build a simulated Gemini function call."""

    return types.FunctionCall(
        name=name,
        args=args if args is not None else {"city": "Dublin"},
    )


def test_generate_response():
    """Return a direct response without tools."""

    chat = Mock()

    chat.send_message.return_value = make_response(
        text="Hello",
    )

    result = generate_response(chat, "Hello")
    assert result.message == "Hello"
    assert result.metadata.input_tokens is None
    assert result.metadata.tool_calls == 0

    chat.send_message.assert_called_once_with("Hello")


def test_empty_response():
    """Reject an empty model response."""

    chat = Mock()
    chat.send_message.return_value = make_response()

    with pytest.raises(RuntimeError, match="empty response"):
        generate_response(chat, "Hello")


def test_missing_api_key(monkeypatch):
    """Reject missing Gemini credentials."""

    monkeypatch.setattr(
        settings,
        "gemini_api_key",
        None,
    )

    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        create_client()


def test_create_chat():
    """Register approved tools with manual execution enabled."""

    client = Mock()

    result = create_chat(client)

    kwargs = client.chats.create.call_args.kwargs
    config = kwargs["config"]

    assert kwargs["model"] == settings.gemini_model

    assert get_current_weather in config.tools
    assert convert_currency in config.tools

    assert config.automatic_function_calling.disable is True
    assert config.automatic_continuation is False
    assert config.tool_config.function_calling_config.mode == "AUTO"

    assert result is client.chats.create.return_value


def test_create_chat_with_history():
    """Allow a chat to be restored from existing history."""

    client = Mock()

    history = [
        types.Content(
            role="user",
            parts=[types.Part(text="Hello")],
        ),
        types.Content(
            role="model",
            parts=[types.Part(text="Hi")],
        ),
    ]

    create_chat(client, history=history)

    assert client.chats.create.call_args.kwargs["history"] == history


def test_single_tool_call(monkeypatch):
    """Execute a requested tool and return its result."""

    chat = Mock()

    execute = Mock(
        return_value={
            "success": True,
            "data": {"temperature_celsius": 10},
        }
    )

    monkeypatch.setattr(
        "app.llm.client.execute_tool",
        execute,
    )

    chat.send_message.side_effect = [
        make_response(
            function_calls=[make_call()],
        ),
        make_response(
            text="The temperature is 10°C.",
        ),
    ]

    result = generate_response(
        chat,
        "Weather in Dublin",
    )

    assert result.message == "The temperature is 10°C."
    assert result.metadata.tool_calls == 1
    assert result.metadata.model_calls == 2

    execute.assert_called_once_with(
        "get_current_weather",
        {"city": "Dublin"},
    )

    parts = chat.send_message.call_args.args[0]

    assert parts[0].function_response.response["success"] is True

    assert chat.send_message.call_count == 2


def test_multiple_tool_calls(monkeypatch):
    """Execute multiple tools within a single turn."""

    chat = Mock()

    execute = Mock(
        return_value={"success": True},
    )

    monkeypatch.setattr(
        "app.llm.client.execute_tool",
        execute,
    )

    chat.send_message.side_effect = [
        make_response(
            function_calls=[
                make_call(),
                make_call(
                    name="convert_currency",
                    args={
                        "from_currency": "GBP",
                        "to_currency": "EUR",
                        "amount": 100,
                    },
                ),
            ],
        ),
        make_response(text="Combined response"),
    ]

    assert (
        generate_response(
            chat,
            "Weather and currency",
        ).message
        == "Combined response"
    )

    assert execute.call_count == 2

    parts = chat.send_message.call_args.args[0]

    assert len(parts) == 2

    assert parts[0].function_response.name == "get_current_weather"
    assert parts[1].function_response.name == "convert_currency"


def test_tool_budget_exhausted(monkeypatch):
    """Disable further tool calls after reaching the budget."""

    chat = Mock()

    execute = Mock(
        return_value={"success": True},
    )

    monkeypatch.setattr(
        "app.llm.client.execute_tool",
        execute,
    )

    chat.send_message.side_effect = [
        make_response(function_calls=[make_call()]),
        make_response(function_calls=[make_call()]),
        make_response(function_calls=[make_call()]),
        make_response(text="Final response"),
    ]

    assert (
        generate_response(
            chat,
            "Complex request",
        ).message
        == "Final response"
    )

    assert execute.call_count == 3
    assert chat.send_message.call_count == 4

    config = chat.send_message.call_args.kwargs["config"]

    assert config.tool_config.function_calling_config.mode == "NONE"


def test_tool_batch_exceeds_budget(monkeypatch):
    """Reject a batch that exceeds the remaining budget."""

    chat = Mock()
    execute = Mock()

    monkeypatch.setattr(
        "app.llm.client.execute_tool",
        execute,
    )

    chat.send_message.side_effect = [
        make_response(
            function_calls=[make_call() for _ in range(4)],
        ),
        make_response(text="Execution limit reached"),
    ]

    result = generate_response(
        chat,
        "Complex request",
    )

    assert result.message == "Execution limit reached"
    assert result.metadata.tool_calls == 0
    assert all(tool.status == "rejected" for tool in result.metadata.tools)

    execute.assert_not_called()

    parts = chat.send_message.call_args.args[0]

    assert len(parts) == 4

    assert all(
        part.function_response.response["error"] == "TOOL_LIMIT_REACHED"
        for part in parts
    )


def test_tool_failure(monkeypatch):
    """Return tool errors to Gemini for interpretation."""

    chat = Mock()

    execute = Mock(
        return_value={
            "success": False,
            "error": "SERVICE_UNAVAILABLE",
        }
    )

    monkeypatch.setattr(
        "app.llm.client.execute_tool",
        execute,
    )

    chat.send_message.side_effect = [
        make_response(function_calls=[make_call()]),
        make_response(text="Weather service unavailable"),
    ]

    result = generate_response(
        chat,
        "Weather in Dublin",
    )

    assert result.message == "Weather service unavailable"
    assert result.metadata.tools[0].status == "error"

    parts = chat.send_message.call_args.args[0]

    assert parts[0].function_response.response["error"] == "SERVICE_UNAVAILABLE"


def test_tool_call_after_disabled(monkeypatch):
    """Terminate if Gemini requests tools after being disabled."""

    chat = Mock()

    execute = Mock(
        return_value={"success": True},
    )

    monkeypatch.setattr(
        "app.llm.client.execute_tool",
        execute,
    )

    chat.send_message.side_effect = [
        make_response(
            function_calls=[make_call() for _ in range(3)],
        ),
        make_response(
            function_calls=[make_call()],
        ),
    ]

    with pytest.raises(RuntimeError, match="execution was disabled"):
        generate_response(chat, "Complex request")

    assert execute.call_count == 3


def test_aggregated_token_usage(capsys):
    """Aggregate token usage from every model response."""

    chat = Mock()

    usage = SimpleNamespace(
        prompt_token_count=100,
        thoughts_token_count=10,
        candidates_token_count=20,
    )

    chat.send_message.return_value = make_response(
        text="Hello",
        usage=usage,
    )

    result = generate_response(chat, "Hello")

    assert result.metadata.input_tokens == 100
    assert result.metadata.thinking_tokens == 10
    assert result.metadata.output_tokens == 20
    assert result.metadata.model_calls == 1
    assert result.metadata.tool_calls == 0
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("missing_usage", [False, True])
def test_usage_across_model_calls(monkeypatch, missing_usage):
    chat = Mock()
    monkeypatch.setattr(
        "app.llm.client.execute_tool", Mock(return_value={"success": True})
    )
    usage = SimpleNamespace(
        prompt_token_count=100, thoughts_token_count=0, candidates_token_count=20
    )
    chat.send_message.side_effect = [
        make_response(function_calls=[make_call()], usage=usage),
        make_response(text="Done", usage=None if missing_usage else usage),
    ]
    result = generate_response(chat, "Weather")
    assert result.metadata.input_tokens == (None if missing_usage else 200)
    assert result.metadata.thinking_tokens == (None if missing_usage else 0)
    assert result.metadata.output_tokens == (None if missing_usage else 40)
    assert result.metadata.model_calls == 2
