from unittest.mock import Mock

import pytest

from app.config import settings
from app.llm.client import (
    create_chat,
    create_client,
    generate_response,
)
from tools.currency import convert_currency
from tools.weather import get_current_weather


def test_generate_response():
    """Generate a response using the existing chat session."""

    chat = Mock()

    chat.send_message.return_value.text = "Hello"
    chat.send_message.return_value.usage_metadata = None

    result = generate_response(chat, "Hello")

    assert result == "Hello"

    chat.send_message.assert_called_once_with("Hello")


def test_empty_response():
    """Reject an empty response from Gemini."""

    chat = Mock()
    chat.send_message.return_value.text = None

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
    """Create a chat session with the registered weather tool."""

    client = Mock()

    result = create_chat(client)

    client.chats.create.assert_called_once()

    kwargs = client.chats.create.call_args.kwargs
    config = kwargs["config"]

    assert kwargs["model"] == settings.gemini_model
    assert get_current_weather in config.tools
    assert convert_currency in config.tools

    assert config.automatic_function_calling.maximum_remote_calls == 3

    assert result is client.chats.create.return_value
