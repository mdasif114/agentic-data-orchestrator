package clients

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

const locationFixture = `{
    "results": [
        {
            "id": 1,
            "name": "London",
            "latitude": 51.5,
            "longitude": -0.12,
            "country_code": "GB",
            "admin1": "England",
            "timezone": "Europe/London"
        },
        {
            "id": 2,
            "name": "London",
            "latitude": 52,
            "longitude": 0,
            "country_code": "GB"
        }
    ]
}`

func TestSearchLocations(t *testing.T) {

	server := httptest.NewServer(http.HandlerFunc(
		func(w http.ResponseWriter, r *http.Request) {

			q := r.URL.Query()

			if r.Method != http.MethodGet ||
				q.Get("name") != "London" ||
				q.Get("countryCode") != "GB" ||
				q.Get("count") != "10" ||
				q.Get("language") != "en" ||
				q.Get("format") != "json" {

				t.Error("unexpected geocoding request")
			}

			_, _ = w.Write([]byte(locationFixture))
		},
	))

	defer server.Close()

	client := NewGeocodingClient()
	client.endpoint = server.URL

	got, err := client.SearchLocations(
		context.Background(),
		" London ",
		"gb",
	)

	if err != nil {
		t.Fatal(err)
	}

	if len(got) != 2 ||
		got[0].ID != 1 ||
		got[0].Latitude != 51.5 ||
		got[1].Longitude != 0 ||
		got[0].Region != "England" ||
		got[0].SourceURL == "" ||
		got[0].RetrievedAt.IsZero() {

		t.Fatalf("unexpected locations: %+v", got)
	}
}

func TestSearchLocationFailures(t *testing.T) {

	tests := []struct {
		name   string
		status int
		body   string
		want   string
	}{
		{
			"not found", 200, `{}`,
			"location not found",
		},
		{
			"empty list", 200, `{"results":[]}`,
			"location not found",
		},
		{
			"rate limited", 429, `{}`,
			"HTTP 429",
		},
		{
			"bad JSON", 200, `invalid`,
			"decode",
		},
		{
			"null response", 200, `null`,
			"invalid geocoding response",
		},
		{
			"missing coordinates", 200,
			`{"results":[{"id":1,"name":"London"}]}`,
			"invalid location data",
		},
		{
			"invalid coordinates", 200,
			strings.Replace(
				locationFixture, `51.5`, `100`, 1,
			),
			"invalid location data",
		},
		{
			"wrong country", 200,
			strings.Replace(
				locationFixture, `"GB"`, `"CA"`, 1,
			),
			"country filter",
		},
		{
			"large body", 200,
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

			client := NewGeocodingClient()
			client.endpoint = server.URL

			_, err := client.SearchLocations(
				context.Background(),
				"London",
				"GB",
			)

			if err == nil ||
				!strings.Contains(err.Error(), tt.want) {

				t.Fatalf(
					"expected %q, got %v",
					tt.want,
					err,
				)
			}

			if tt.want == "location not found" &&
				!errors.Is(err, ErrLocationNotFound) {

				t.Fatalf(
					"expected ErrLocationNotFound, got %v",
					err,
				)
			}
		})
	}
}

func TestSearchInvalidInput(t *testing.T) {

	client := NewGeocodingClient()
	client.endpoint = ":invalid"

	inputs := [][2]string{
		{" ", "GB"},
		{"L", "GB"},
		{"London", "GBR"},
		{"London", "1B"},
	}

	for _, input := range inputs {

		_, err := client.SearchLocations(
			context.Background(),
			input[0],
			input[1],
		)

		if err == nil ||
			!(strings.Contains(err.Error(), "city must") ||
				strings.Contains(err.Error(), "country code")) {

			t.Fatalf(
				"expected validation error, got %v",
				err,
			)
		}
	}
}

func TestGeocodingCancelledContext(t *testing.T) {

	server := httptest.NewServer(
		http.HandlerFunc(
			func(w http.ResponseWriter, r *http.Request) {
				t.Error("cancelled request reached server")
			},
		),
	)

	defer server.Close()

	client := NewGeocodingClient()
	client.endpoint = server.URL

	ctx, cancel := context.WithCancel(
		context.Background(),
	)

	cancel()

	_, err := client.SearchLocations(
		ctx,
		"London",
		"",
	)

	if !errors.Is(err, context.Canceled) {
		t.Fatalf(
			"expected cancellation, got %v",
			err,
		)
	}
}
