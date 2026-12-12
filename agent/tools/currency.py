import math

import httpx

from app.config import settings


def _error(code: str, message: str, **details) -> dict:
    """Build a consistent tool error response."""

    return {
        "success": False,
        "error": code,
        "message": message,
        **details,
    }


def _valid_currency(code: str) -> bool:
    """Validate a three-letter currency code."""

    return (
        isinstance(code, str) and len(code) == 3 and code.isascii() and code.isalpha()
    )


def convert_currency(
    from_currency: str,
    to_currency: str,
    amount: float,
) -> dict:
    """Convert money using the latest available exchange rate.

    Args:
        from_currency: Source currency code, such as USD.
        to_currency: Target currency code, such as EUR.
        amount: Nonnegative amount to convert.

    Returns:
        Currency conversion data or a structured error response.
    """

    # Validate currency argument types.
    if not isinstance(from_currency, str) or not isinstance(to_currency, str):
        return _error(
            "INVALID_CURRENCY",
            "Currency codes must be strings.",
        )

    # Normalize currency codes.
    from_currency = from_currency.strip().upper()
    to_currency = to_currency.strip().upper()

    # Validate currency codes.
    if not _valid_currency(from_currency) or not _valid_currency(to_currency):
        return _error(
            "INVALID_CURRENCY",
            "Use three-letter currency codes such as USD or EUR.",
        )

    # Validate the conversion amount.
    if type(amount) not in (int, float):
        return _error(
            "INVALID_AMOUNT",
            "Amount must be numeric.",
        )

    try:
        amount = float(amount)
    except (ValueError, OverflowError):
        return _error(
            "INVALID_AMOUNT",
            "Amount is outside the supported numeric range.",
        )

    if not math.isfinite(amount) or amount < 0:
        return _error(
            "INVALID_AMOUNT",
            "Amount must be finite and nonnegative.",
        )

    print(f"[Tool] convert_currency: {amount} {from_currency} to {to_currency}")

    try:
        # Initialize the HTTP client.
        with httpx.Client(
            base_url=str(settings.backend_base_url),
            timeout=15.0,
        ) as client:
            # Retrieve currency conversion from the Go backend.
            response = client.get(
                "/api/v1/currency",
                params={
                    "from": from_currency,
                    "to": to_currency,
                    "amount": amount,
                },
            )

            response.raise_for_status()

            # Decode the backend response.
            data = response.json()

            # Validate the essential response fields.
            if (
                not isinstance(data, dict)
                or data.get("from") != from_currency
                or data.get("to") != to_currency
                or data.get("amount") != amount
                or type(data.get("exchange_rate")) not in (int, float)
                or not math.isfinite(data["exchange_rate"])
                or data["exchange_rate"] <= 0
                or type(data.get("converted_amount")) not in (int, float)
                or not math.isfinite(data["converted_amount"])
                or data["converted_amount"] < 0
                or not isinstance(data.get("rate_date"), str)
                or not data["rate_date"]
            ):
                return _error(
                    "INVALID_RESPONSE",
                    "Invalid currency data from backend.",
                )

            return {
                "success": True,
                "data": data,
            }

    except httpx.TimeoutException:
        return _error(
            "TIMEOUT",
            "The currency backend timed out.",
        )

    except httpx.HTTPStatusError as exc:
        # Preserve structured errors from the Go backend.
        try:
            details = exc.response.json()
        except ValueError:
            details = None

        return _error(
            "BACKEND_ERROR",
            "The currency conversion request failed.",
            status_code=exc.response.status_code,
            details=details,
        )

    except httpx.RequestError:
        return _error(
            "SERVICE_UNAVAILABLE",
            "Unable to communicate with the Go backend.",
        )

    except (ValueError, OverflowError):
        return _error(
            "INVALID_RESPONSE",
            "The backend returned invalid currency data.",
        )
