package api

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/clients"
	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
)

type fakeProvider struct {
	calls    int
	err      error
	deadline bool
}

func (f *fakeProvider) record(ctx context.Context) error {
	f.calls++
	_, f.deadline = ctx.Deadline()
	return f.err
}
func (f *fakeProvider) GetCurrentWeather(ctx context.Context, lat, lon float64) (models.WeatherResult, error) {
	return models.WeatherResult{Latitude: lat, Longitude: lon, Temperature: 12}, f.record(ctx)
}
func (f *fakeProvider) SearchLocations(ctx context.Context, city, country string) ([]models.Location, error) {
	return []models.Location{{ID: 1, Name: city, CountryCode: country}, {ID: 2, Name: city, CountryCode: country}}, f.record(ctx)
}
func (f *fakeProvider) Convert(ctx context.Context, from, to string, amount float64) (models.CurrencyResult, error) {
	return models.CurrencyResult{From: from, To: to, Amount: amount, ExchangeRate: 0.85, ConvertedAmount: amount * 0.85}, f.record(ctx)
}
func TestHandler(t *testing.T) {
	tests := []struct {
		name, method, path string
		err                error
		status, calls      int
		code               string
	}{
		{"health", "GET", "/health", nil, 200, 0, ""},
		{"locations", "GET", "/api/v1/locations?city=London&country=gb", nil, 200, 1, ""},
		{"weather", "GET", "/api/v1/weather?lat=0&lon=0", nil, 200, 1, ""},
		{"currency", "GET", "/api/v1/currency?from=eur&to=gbp&amount=100", nil, 200, 1, ""},
		{"missing city", "GET", "/api/v1/locations", nil, 400, 0, "invalid_input"},
		{"invalid country", "GET", "/api/v1/locations?city=London&country=GBR", nil, 400, 0, "invalid_input"},
		{"missing coordinate", "GET", "/api/v1/weather?lat=1", nil, 400, 0, "invalid_input"},
		{"latitude out of range", "GET", "/api/v1/weather?lat=91&lon=0", nil, 400, 0, "invalid_input"},
		{"nonfinite coordinate", "GET", "/api/v1/weather?lat=NaN&lon=0", nil, 400, 0, "invalid_input"},
		{"negative amount", "GET", "/api/v1/currency?from=EUR&to=GBP&amount=-1", nil, 400, 0, "invalid_input"},
		{"missing amount", "GET", "/api/v1/currency?from=EUR&to=GBP", nil, 400, 0, "invalid_input"},
		{"invalid currency", "GET", "/api/v1/currency?from=EU&to=GBP&amount=1", nil, 400, 0, "invalid_input"},
		{"unknown city", "GET", "/api/v1/locations?city=London", fmt.Errorf("lookup: %w", clients.ErrLocationNotFound), 404, 1, "data_not_found"},
		{"unknown rate", "GET", "/api/v1/currency?from=EUR&to=GBP&amount=1", clients.ErrRateNotFound, 404, 1, "data_not_found"},
		{"provider rejected currency", "GET", "/api/v1/currency?from=EUR&to=GBP&amount=1", clients.ErrInvalidCurrency, 400, 1, "invalid_input"},
		{"provider failure", "GET", "/api/v1/weather?lat=1&lon=1", errors.New("provider failed"), 502, 1, "upstream_error"},
		{"timeout", "GET", "/api/v1/weather?lat=1&lon=1", context.DeadlineExceeded, 504, 1, "upstream_timeout"},
		{"wrong method", "POST", "/api/v1/weather", nil, 405, 0, "method_not_allowed"},
		{"unknown route", "GET", "/unknown", nil, 404, 0, "route_not_found"},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			fake := &fakeProvider{err: tt.err}
			handler := NewHandler(fake, fake, fake)
			recorder := httptest.NewRecorder()
			handler.ServeHTTP(recorder, httptest.NewRequest(tt.method, tt.path, nil))
			if recorder.Code != tt.status {
				t.Fatalf("status=%d want %d; body=%s", recorder.Code, tt.status, recorder.Body.String())
			}
			if fake.calls != tt.calls {
				t.Fatalf("calls=%d want %d", fake.calls, tt.calls)
			}
			if tt.calls > 0 && !fake.deadline {
				t.Fatal("provider did not receive deadline")
			}
			if got := recorder.Header().Get("Content-Type"); got != "application/json" {
				t.Fatalf("content type=%q", got)
			}
			if tt.code != "" {
				var result errorResponse
				if err := json.Unmarshal(recorder.Body.Bytes(), &result); err != nil {
					t.Fatal(err)
				}
				if result.Code != tt.code {
					t.Fatalf("code=%q want %q", result.Code, tt.code)
				}
			} else if !json.Valid(recorder.Body.Bytes()) {
				t.Fatal("invalid JSON")
			}
			if tt.status == 405 && recorder.Header().Get("Allow") != http.MethodGet {
				t.Fatal("missing Allow header")
			}
		})
	}
}
func TestSuccessfulPayloads(t *testing.T) {
	fake := &fakeProvider{}
	handler := NewHandler(fake, fake, fake)
	request := func(path string) []byte {
		t.Helper()
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		if w.Code != 200 {
			t.Fatalf("status=%d", w.Code)
		}
		return w.Body.Bytes()
	}
	var locations []models.Location
	if err := json.Unmarshal(request("/api/v1/locations?city=London&country=gb"), &locations); err != nil {
		t.Fatal(err)
	}
	if len(locations) != 2 || locations[0].Name != "London" || locations[0].CountryCode != "GB" {
		t.Fatalf("unexpected locations: %+v", locations)
	}
	var weather models.WeatherResult
	if err := json.Unmarshal(request("/api/v1/weather?lat=53.3&lon=-6.2"), &weather); err != nil {
		t.Fatal(err)
	}
	if weather.Latitude != 53.3 || weather.Longitude != -6.2 || weather.Temperature != 12 {
		t.Fatalf("unexpected weather: %+v", weather)
	}
	var currency models.CurrencyResult
	if err := json.Unmarshal(request("/api/v1/currency?from=eur&to=gbp&amount=100"), &currency); err != nil {
		t.Fatal(err)
	}
	if currency.From != "EUR" || currency.To != "GBP" || currency.ConvertedAmount != 85 {
		t.Fatalf("unexpected currency: %+v", currency)
	}
}
