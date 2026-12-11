from unittest.mock import Mock

import pytest

from app.config import settings
from app.llm.client import create_client, generate_response


def test_generate_response():
    client = Mock()
    client.models.generate_content.return_value.text = "Hello"

    assert generate_response(client, "Hello") == "Hello"


def test_empty_response():
    client = Mock()
    client.models.generate_content.return_value.text = None

    with pytest.raises(RuntimeError, match="empty response"):
        generate_response(client, "Hello")


def test_missing_api_key(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", None)

    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        create_client()
