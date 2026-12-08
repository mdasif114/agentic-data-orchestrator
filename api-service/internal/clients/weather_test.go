package clients

import (
	"context"
	"errors"
	"math"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

/* GO has a built in testing framework.
Test files must end with: _test.go
GO provides httptest, which allows us to simulate an HTTP server locally.
We should never depend on live weather data when executing unit tests.
External APIs can be unavailable, return different results or impose rate limits.
*/

const fixture = `{
    "latitude": 53.35,
    "longitude": -6.25,
    "utc_offset_seconds": 0,
    "current_units": {
        "temperature_2m": "°C",
        "relative_humidity_2m": "%",
        "wind_speed_10m": "km/h"
    },
    "current": {
        "time": "2026-12-07T12:00",
        "temperature_2m":0,
        "relative_humidity_2m":82,
        "wind_speed_10m":0,
        "weather_code":0
    }
}`

func TestGetCurrentWeather(t *testing.T) {

	server := httptest.NewServer(http.HandlerFunc(
		func(w http.ResponseWriter, r *http.Request) {

			if r.Method != http.MethodGet ||
				r.URL.Query().Get("latitude") != "53.3498" ||
				r.URL.Query().Get("longitude") != "-6.2603" ||
				r.URL.Query().Get("current") !=
					"temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code" ||
				r.URL.Query().Get("timezone") != "GMT" {

				t.Error("unexpected weather request")
			}

			w.Header().Set(
				"Content-Type", "application/json",
			)

			_, _ = w.Write([]byte(fixture))
		},
	))

	defer server.Close()

	client := NewWeatherClient()
	client.endpoint = server.URL

	got, err := client.GetCurrentWeather(
		context.Background(),
		53.3498,
		-6.2603,
	)

	if err != nil {
		t.Fatal(err)
	}

	if got.Temperature != 0 ||
		got.WindSpeed != 0 ||
		got.Humidity != 82 ||
		got.WeatherCode != 0 ||
		got.WeatherCondition != "Clear sky" ||
		got.WeatherTime.Format("2006-01-02T15:04Z07:00") !=
			"2026-12-07T12:00Z" ||
		got.RetrievedAt.IsZero() ||
		got.SourceURL == "" {

		t.Fatalf("unexpected result: %+v", got)
	}
}

func TestGetCurrentWeatherFailures(t *testing.T) {

	tests := []struct {
		name   string
		status int
		body   string
		want   string
	}{
		{
			"rate limited", 429, "{}",
			"HTTP 429",
		},
		{
			"server error", 500, "{}",
			"HTTP 500",
		},
		{
			"invalid JSON", 200, "not-json",
			"decode",
		},
		{
			"missing field", 200,
			strings.Replace(
				fixture,
				`"temperature_2m":0`,
				`"temperature_2m":null`,
				1,
			),
			"missing required",
		},
		{
			"invalid humidity", 200,
			strings.Replace(
				fixture,
				`"relative_humidity_2m":82`,
				`"relative_humidity_2m":101`,
				1,
			),
			"invalid values",
		},
		{
			"wrong units", 200,
			strings.Replace(fixture, "°C", "°F", 1),
			"unexpected weather units",
		},
		{
			"invalid time", 200,
			strings.Replace(
				fixture,
				"2026-12-07T12:00",
				"bad-time",
				1,
			),
			"parse weather timestamp",
		},
		{
			"unknown code", 200,
			strings.Replace(
				fixture,
				`"weather_code":0`,
				`"weather_code":999`,
				1,
			),
			"unsupported weather code",
		},
		{
			"oversized body", 200,
			strings.Repeat("x", maxResponseBytes+1),
			"too large",
		},
	}

	for _, tt := range tests {

		t.Run(tt.name, func(t *testing.T) {

			server := httptest.NewServer(
				http.HandlerFunc(
					func(w http.ResponseWriter,
						r *http.Request) {

						w.WriteHeader(tt.status)
						_, _ = w.Write([]byte(tt.body))
					},
				),
			)

			defer server.Close()

			client := NewWeatherClient()
			client.endpoint = server.URL // Our client is not permanently coupled to the real API endpoint. Because the tests belong to the same clients package, they can replace the private endpoint field with the simulated server URL.

			_, err := client.GetCurrentWeather(
				context.Background(),
				53.3498,
				-6.2603,
			)

			if err == nil ||
				!strings.Contains(err.Error(), tt.want) {

				t.Fatalf(
					"expected %q, got %v",
					tt.want,
					err,
				)
			}
		})
	}
}

func TestInvalidCoordinates(t *testing.T) {

	client := NewWeatherClient()
	client.endpoint = ":invalid"

	coordinates := [][2]float64{
		{91, 0},
		{0, 181},
		{math.NaN(), 0},
		{0, math.Inf(1)},
	}

	for _, coords := range coordinates {

		_, err := client.GetCurrentWeather(
			context.Background(),
			coords[0],
			coords[1],
		)

		if err == nil ||
			err.Error() != "invalid coordinates" {

			t.Fatalf(
				"expected invalid coordinates, got %v",
				err,
			)
		}
	}
}

func TestCancelledContext(t *testing.T) {

	server := httptest.NewServer(
		http.HandlerFunc(
			func(w http.ResponseWriter, r *http.Request) {
				t.Error("cancelled request reached server")
			},
		),
	)

	defer server.Close()

	client := NewWeatherClient()
	client.endpoint = server.URL

	ctx, cancel := context.WithCancel(
		context.Background(),
	)

	cancel()

	_, err := client.GetCurrentWeather(
		ctx,
		53.3498,
		-6.2603,
	)

	if !errors.Is(err, context.Canceled) {
		t.Fatalf("expected cancellation, got %v", err)
	}
}
