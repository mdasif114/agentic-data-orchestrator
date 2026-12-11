import os

import requests


def get_current_weather(city: str, country: str = "") -> dict:
    """Retrieve current weather conditions for a specified city.

    Args:
        city: The city whose current weather is requested.
        country: The country name or country code, if known.

    Returns:
        Weather data or a structured error response.
    """

    # Validate the arguments supplied by the model.
    city = city.strip()
    country = country.strip()

    if not city:
        return {
            "success": False,
            "error": "CITY_REQUIRED",
            "message": "A city must be provided.",
        }

    # Read the backend configuration.
    url = os.getenv("WEATHER_API_URL", "http://localhost:8080/api/v1/weather")

    timeout = float(os.getenv("WEATHER_API_TIMEOUT", "10"))

    params = {"city": city}

    if country:
        params["country"] = country

    print(f"\n[Tool] get_current_weather: {city}, {country}")

    try:
        # Retrieve weather information from the Go backend.
        response = requests.get(url, params=params, timeout=timeout)

        # Preserve location lookup errors for clarification.
        if response.status_code in (400, 404, 409, 422):
            try:
                details = response.json()
            except ValueError:
                details = None

            return {
                "success": False,
                "error": "LOCATION_LOOKUP_FAILED",
                "status_code": response.status_code,
                "details": details,
            }

        # Reject unsuccessful HTTP responses.
        response.raise_for_status()

        # Decode and validate the JSON response.
        data = response.json()

        if not isinstance(data, dict) or not data:
            return {
                "success": False,
                "error": "INVALID_RESPONSE",
                "message": "Unexpected weather response.",
            }

        return {"success": True, "data": data}

    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error": "TIMEOUT",
            "message": "The weather service timed out.",
        }

    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "error": "SERVICE_UNAVAILABLE",
            "message": "The weather backend is unavailable.",
        }

    except requests.exceptions.HTTPError as error:
        return {
            "success": False,
            "error": "HTTP_ERROR",
            "status_code": error.response.status_code,
        }

    except ValueError:
        return {
            "success": False,
            "error": "INVALID_RESPONSE",
            "message": "The backend returned invalid JSON.",
        }

    except requests.exceptions.RequestException:
        return {
            "success": False,
            "error": "REQUEST_FAILED",
            "message": "Unable to retrieve weather information.",
        }
