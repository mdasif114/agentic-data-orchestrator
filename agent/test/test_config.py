import pytest
from pydantic import ValidationError

from app.config import Settings


def test_valid_backend_url():
    settings = Settings(
        _env_file=None,
        backend_base_url="http://localhost:8080",
    )

    assert str(settings.backend_base_url) == ("http://localhost:8080/")


def test_invalid_backend_url():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            backend_base_url="invalid-url",
        )


def test_secret_is_masked():
    settings = Settings(
        _env_file=None,
        gemini_api_key="test-secret",
    )

    assert "test-secret" not in repr(settings)


def test_gemini_model(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)

    settings = Settings(_env_file=None)

    assert settings.gemini_model == "gemini-3.8-flash"


def test_gemini_api_key():
    settings = Settings(
        _env_file=None,
        gemini_api_key="test-api-key",
    )

    assert settings.gemini_api_key.get_secret_value() == ("test-api-key")
