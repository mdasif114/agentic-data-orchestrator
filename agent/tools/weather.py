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


def _valid_coordinate(value, minimum: float, maximum: float) -> bool:
    """Validate a geographic coordinate."""

    return type(value) in (int, float) and minimum <= value <= maximum


def _valid_location(location) -> bool:
    """Validate location data returned by the Go backend."""

    return (
        isinstance(location, dict)
        and type(location.get("id")) is int
        and location["id"] > 0
        and isinstance(location.get("name"), str)
        and bool(location["name"].strip())
        and _valid_coordinate(location.get("latitude"), -90, 90)
        and _valid_coordinate(location.get("longitude"), -180, 180)
    )


def get_current_weather(
    city: str,
    country: str = "",
    location_id: int = 0,
) -> dict:
    """Retrieve current weather for a city, not a forecast.

    Args:
        city: City name, such as Dublin or London.
        country: Optional two-letter ISO country code,
            such as IE or GB.
        location_id: ID of a location explicitly selected
            by the user. Use zero when no location has
            been selected.
    """

    # Validate the arguments supplied by the LLM.
    if not isinstance(city, str) or not 2 <= len(city.strip()) <= 100:
        return _error(
            "INVALID_CITY",
            "City must contain 2 to 100 characters.",
        )

    if not isinstance(country, str):
        return _error(
            "INVALID_COUNTRY",
            "Country must be a two-letter code.",
        )

    city = city.strip()
    country = country.strip().upper()

    if country and not (len(country) == 2 and country.isascii() and country.isalpha()):
        return _error(
            "INVALID_COUNTRY",
            "Use a two-letter country code.",
        )

    if type(location_id) is not int or location_id < 0:
        return _error(
            "INVALID_LOCATION_ID",
            "Location ID must be a nonnegative integer.",
        )

    # Prepare the location search parameters.
    params = {"city": city}

    if country:
        params["country"] = country

    print(
        f"[Tool] get_current_weather: "
        f"city={city}, "
        f"country={country}, "
        f"location_id={location_id}"
    )

    try:
        # Reuse the HTTP client for both backend requests.
        with httpx.Client(
            base_url=str(settings.backend_base_url),
            timeout=15.0,
        ) as client:
            # Resolve the city into geographic locations.
            response = client.get(
                "/api/v1/locations",
                params=params,
            )

            response.raise_for_status()
            locations = response.json()

            # Validate the location response.
            if not isinstance(locations, list) or not all(
                _valid_location(item) for item in locations
            ):
                return _error(
                    "INVALID_RESPONSE",
                    "Invalid location data from backend.",
                )

            if not locations:
                return _error(
                    "LOCATION_NOT_FOUND",
                    "No matching locations found.",
                )

            # Resolve an explicitly selected location.
            if location_id:
                location = next(
                    (item for item in locations if item["id"] == location_id),
                    None,
                )

                if location is None:
                    return _error(
                        "INVALID_LOCATION_ID",
                        "Selected location was not found.",
                        candidates=locations,
                    )

            # Automatically select a single matching location.
            elif len(locations) == 1:
                location = locations[0]

            # Multiple matches require user clarification.
            else:
                return _error(
                    "LOCATION_SELECTION_REQUIRED",
                    "Ask the user to select a location.",
                    candidates=locations,
                )

            # Retrieve weather using the resolved coordinates.
            response = client.get(
                "/api/v1/weather",
                params={
                    "lat": location["latitude"],
                    "lon": location["longitude"],
                },
            )

            response.raise_for_status()
            weather = response.json()

            # Validate the essential weather fields.
            if (
                not isinstance(weather, dict)
                or type(weather.get("temperature_celsius")) not in (int, float)
                or not math.isfinite(weather["temperature_celsius"])
                or not isinstance(weather.get("weather_condition"), str)
            ):
                return _error(
                    "INVALID_RESPONSE",
                    "Invalid weather data from backend.",
                )

            # Combine the location and weather information.
            return {
                "success": True,
                "data": {
                    "location": location,
                    "weather": weather,
                },
            }

    except httpx.TimeoutException:
        return _error(
            "TIMEOUT",
            "The Go backend timed out.",
        )

    except httpx.HTTPStatusError as exc:
        # Preserve structured errors returned by the Go API.
        try:
            details = exc.response.json()
        except ValueError:
            details = None

        return _error(
            "BACKEND_ERROR",
            "The Go backend rejected or could not complete the request.",
            status_code=exc.response.status_code,
            details=details,
        )

    except httpx.RequestError:
        return _error(
            "SERVICE_UNAVAILABLE",
            "Unable to communicate with the Go backend.",
        )

    except ValueError:
        return _error(
            "INVALID_RESPONSE",
            "The Go backend returned invalid JSON.",
        )
