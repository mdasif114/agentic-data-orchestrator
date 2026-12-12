from unittest.mock import patch

import httpx
import pytest

from tools.currency import convert_currency

CURRENCY_RESULT = {
    "from": "USD",
    "to": "EUR",
    "amount": 1000.0,
    "exchange_rate": 0.92,
    "converted_amount": 920.0,
    "rate_date": "2026-12-11",
    "source": "Frankfurter",
    "source_url": "https://frankfurter.dev/",
}


@pytest.fixture
def mock_backend():
    """Simulate HTTP responses from the Go backend."""

    def configure(handler):
        client = httpx.Client(
            base_url="http://localhost:8080",
            transport=httpx.MockTransport(handler),
        )

        return patch(
            "tools.currency.httpx.Client",
            return_value=client,
        )

    return configure


def test_success(mock_backend):
    """Convert currency using the Go backend."""

    def handler(request):
        assert request.url.path == "/api/v1/currency"

        assert request.url.params["from"] == "USD"
        assert request.url.params["to"] == "EUR"
        assert float(request.url.params["amount"]) == 1000

        return httpx.Response(
            200,
            json=CURRENCY_RESULT,
        )

    with mock_backend(handler):
        result = convert_currency("usd", "eur", 1000)

    assert result["success"] is True
    assert result["data"] == CURRENCY_RESULT


@pytest.mark.parametrize(
    "source,target,amount,error",
    [
        ("US", "EUR", 1000, "INVALID_CURRENCY"),
        ("USD", "EURO", 1000, "INVALID_CURRENCY"),
        ("USD", "EUR", -100, "INVALID_AMOUNT"),
        ("USD", "EUR", float("nan"), "INVALID_AMOUNT"),
        ("USD", "EUR", float("inf"), "INVALID_AMOUNT"),
    ],
)
def test_invalid_input(source, target, amount, error):
    """Reject invalid arguments before calling the backend."""

    with patch("tools.currency.httpx.Client") as client:
        result = convert_currency(source, target, amount)

    assert result["success"] is False
    assert result["error"] == error

    client.assert_not_called()


def test_backend_error(mock_backend):
    """Preserve errors returned by the Go backend."""

    def handler(request):
        return httpx.Response(
            404,
            json={
                "code": "data_not_found",
                "message": "Requested data not found",
            },
        )

    with mock_backend(handler):
        result = convert_currency("USD", "EUR", 1000)

    assert result["success"] is False
    assert result["error"] == "BACKEND_ERROR"
    assert result["status_code"] == 404


def test_timeout(mock_backend):
    """Handle backend timeouts."""

    def handler(request):
        raise httpx.ReadTimeout(
            "Request timed out",
            request=request,
        )

    with mock_backend(handler):
        result = convert_currency("USD", "EUR", 1000)

    assert result["error"] == "TIMEOUT"


def test_connection_error(mock_backend):
    """Handle unavailable backend services."""

    def handler(request):
        raise httpx.ConnectError(
            "Connection failed",
            request=request,
        )

    with mock_backend(handler):
        result = convert_currency("USD", "EUR", 1000)

    assert result["error"] == "SERVICE_UNAVAILABLE"


def test_invalid_response(mock_backend):
    """Reject malformed currency response structures."""

    def handler(request):
        return httpx.Response(
            200,
            json={"unexpected": True},
        )

    with mock_backend(handler):
        result = convert_currency("USD", "EUR", 1000)

    assert result["error"] == "INVALID_RESPONSE"
