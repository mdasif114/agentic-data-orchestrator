from unittest.mock import patch

import httpx
import pytest

from tools.weather import get_current_weather

# Sample location returned by the Go backend.
LOCATION = {
    "id": 1,
    "name": "Dublin",
    "country_code": "IE",
    "latitude": 53.35,
    "longitude": -6.26,
}


# Additional location for ambiguity tests.
OTHER_LOCATION = {
    **LOCATION,
    "id": 2,
    "latitude": 53.5,
    "longitude": -6.5,
}


# Sample weather returned by the Go backend.
WEATHER = {
    "temperature_celsius": 8.5,
    "weather_condition": "Cloudy",
}


@pytest.fixture
def mock_backend():
    """Replace real HTTP requests with simulated responses."""

    def configure(handler):
        client = httpx.Client(
            base_url="http://localhost:8080",
            transport=httpx.MockTransport(handler),
        )

        return patch(
            "tools.weather.httpx.Client",
            return_value=client,
        )

    return configure


def test_success(mock_backend):
    """Resolve a city and retrieve its weather."""

    paths = []

    def handler(request):
        paths.append(request.url.path)

        if request.url.path == "/api/v1/locations":
            assert request.url.params["city"] == "Dublin"
            assert request.url.params["country"] == "IE"

            return httpx.Response(
                200,
                json=[LOCATION],
            )

        assert request.url.path == "/api/v1/weather"

        assert float(request.url.params["lat"]) == LOCATION["latitude"]

        assert float(request.url.params["lon"]) == LOCATION["longitude"]

        return httpx.Response(200, json=WEATHER)

    with mock_backend(handler):
        result = get_current_weather(" Dublin ", "ie")

    assert result == {
        "success": True,
        "data": {
            "location": LOCATION,
            "weather": WEATHER,
        },
    }

    assert paths == [
        "/api/v1/locations",
        "/api/v1/weather",
    ]


def test_ambiguous_location(mock_backend):
    """Require clarification for multiple matching locations."""

    def handler(request):
        assert request.url.path == "/api/v1/locations"

        return httpx.Response(
            200,
            json=[LOCATION, OTHER_LOCATION],
        )

    with mock_backend(handler):
        result = get_current_weather("Dublin")

    assert result["error"] == "LOCATION_SELECTION_REQUIRED"
    assert len(result["candidates"]) == 2


def test_selected_location(mock_backend):
    """Use the location explicitly selected by the user."""

    def handler(request):
        if request.url.path == "/api/v1/locations":
            return httpx.Response(
                200,
                json=[LOCATION, OTHER_LOCATION],
            )

        assert request.url.path == "/api/v1/weather"

        assert float(request.url.params["lat"]) == OTHER_LOCATION["latitude"]

        assert float(request.url.params["lon"]) == OTHER_LOCATION["longitude"]

        return httpx.Response(200, json=WEATHER)

    with mock_backend(handler):
        result = get_current_weather(
            "Dublin",
            "IE",
            location_id=2,
        )

    assert result["data"]["location"]["id"] == 2


@pytest.mark.parametrize(
    "city,country,location_id,error",
    [
        ("", "IE", 0, "INVALID_CITY"),
        ("Dublin", "Ireland", 0, "INVALID_COUNTRY"),
        ("Dublin", "IE", -1, "INVALID_LOCATION_ID"),
    ],
)
def test_invalid_input(city, country, location_id, error):
    """Reject invalid arguments without calling the backend."""

    with patch("tools.weather.httpx.Client") as client:
        result = get_current_weather(
            city,
            country,
            location_id,
        )

    assert result["error"] == error

    client.assert_not_called()


def test_not_found(mock_backend):
    """Preserve location errors returned by the Go backend."""

    def handler(request):
        assert request.url.path == "/api/v1/locations"

        return httpx.Response(
            404,
            json={
                "code": "data_not_found",
                "message": "Requested data not found",
            },
        )

    with mock_backend(handler):
        result = get_current_weather("Unknown")

    assert result["error"] == "BACKEND_ERROR"
    assert result["status_code"] == 404
    assert result["details"]["code"] == "data_not_found"


@pytest.mark.parametrize(
    "exception,error",
    [
        (httpx.ReadTimeout, "TIMEOUT"),
        (httpx.ConnectError, "SERVICE_UNAVAILABLE"),
    ],
)
def test_network_failure(mock_backend, exception, error):
    """Handle timeout and connection failures."""

    def handler(request):
        raise exception(
            "Test error",
            request=request,
        )

    with mock_backend(handler):
        result = get_current_weather("Dublin")

    assert result["error"] == error


def test_invalid_json(mock_backend):
    """Reject malformed JSON returned by the backend."""

    with mock_backend(
        lambda request: httpx.Response(
            200,
            text="not json",
        )
    ):
        result = get_current_weather("Dublin")

    assert result["error"] == "INVALID_RESPONSE"


def test_invalid_weather(mock_backend):
    """Reject unexpected weather response structures."""

    def handler(request):
        if request.url.path == "/api/v1/locations":
            return httpx.Response(
                200,
                json=[LOCATION],
            )

        return httpx.Response(
            200,
            json={"unexpected": True},
        )

    with mock_backend(handler):
        result = get_current_weather("Dublin")

    assert result["error"] == "INVALID_RESPONSE"
