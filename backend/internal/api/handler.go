package api

import (
	"context"
	"encoding/json"
	"errors"
	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/observability"
	"log/slog"
	"math"
	"net/http"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/clients"
	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
)

type WeatherProvider interface {
	GetCurrentWeather(context.Context, float64, float64) (models.WeatherResult, error)
}
type LocationProvider interface {
	SearchLocations(context.Context, string, string) ([]models.Location, error)
}
type CurrencyProvider interface {
	Convert(context.Context, string, string, float64) (models.CurrencyResult, error)
}
type Handler struct {
	weather   WeatherProvider
	locations LocationProvider
	currency  CurrencyProvider
}

func NewHandler(weather WeatherProvider, locations LocationProvider, currency CurrencyProvider) http.Handler {
	h := &Handler{weather: weather, locations: locations, currency: currency}
	mux := http.NewServeMux()
	mux.HandleFunc("/health", getOnly(h.health))
	mux.HandleFunc("/api/v1/locations", getOnly(h.searchLocations))
	mux.HandleFunc("/api/v1/weather", getOnly(h.currentWeather))
	mux.HandleFunc("/api/v1/currency", getOnly(h.convertCurrency))
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		writeError(w, http.StatusNotFound, "route_not_found", "Route not found")
	})
	return observability.Middleware(mux)
}

func getOnly(next http.HandlerFunc) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			w.Header().Set("Allow", http.MethodGet)
			writeError(w, http.StatusMethodNotAllowed, "method_not_allowed", "Use GET")
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), 12*time.Second)
		defer cancel()
		next(w, r.WithContext(ctx))
	}
}

func (h *Handler) health(w http.ResponseWriter, r *http.Request) {
	writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
}

func (h *Handler) searchLocations(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	city := strings.TrimSpace(q.Get("city"))
	country := strings.ToUpper(strings.TrimSpace(q.Get("country")))
	if n := utf8.RuneCountInString(city); n < 2 || n > 100 {
		writeError(w, http.StatusBadRequest, "invalid_input", "city must contain 2 to 100 characters")
		return
	}
	if country != "" && !validCode(country, 2) {
		writeError(w, http.StatusBadRequest, "invalid_input", "country must contain two ASCII letters")
		return
	}
	result, err := h.locations.SearchLocations(r.Context(), city, country)
	if err != nil {
		handleProviderError(w, err)
		return
	}
	writeJSON(w, http.StatusOK, result)
}

func (h *Handler) currentWeather(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	lat, latOK := parseNumber(q.Get("lat"))
	lon, lonOK := parseNumber(q.Get("lon"))
	if !latOK || !lonOK || lat < -90 || lat > 90 || lon < -180 || lon > 180 {
		writeError(w, http.StatusBadRequest, "invalid_input", "lat and lon must be valid coordinates")
		return
	}
	result, err := h.weather.GetCurrentWeather(r.Context(), lat, lon)
	if err != nil {
		handleProviderError(w, err)
		return
	}
	writeJSON(w, http.StatusOK, result)
}

func (h *Handler) convertCurrency(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	from := strings.ToUpper(strings.TrimSpace(q.Get("from")))
	to := strings.ToUpper(strings.TrimSpace(q.Get("to")))
	amount, ok := parseNumber(q.Get("amount"))
	if !validCode(from, 3) || !validCode(to, 3) || !ok || amount < 0 {
		writeError(w, http.StatusBadRequest, "invalid_input", "from and to must contain three ASCII letters; amount must be finite and nonnegative")
		return
	}
	result, err := h.currency.Convert(r.Context(), from, to, amount)
	if err != nil {
		handleProviderError(w, err)
		return
	}
	writeJSON(w, http.StatusOK, result)
}

func validCode(s string, n int) bool {
	if len(s) != n {
		return false
	}
	for _, c := range s {
		if c < 'A' || c > 'Z' {
			return false
		}
	}
	return true
}
func parseNumber(s string) (float64, bool) {
	n, err := strconv.ParseFloat(s, 64)
	return n, err == nil && !math.IsNaN(n) && !math.IsInf(n, 0)
}

type errorResponse struct {
	Code    string `json:"code"`
	Message string `json:"message"`
}

func writeError(w http.ResponseWriter, status int, code, message string) {
	writeJSON(w, status, errorResponse{Code: code, Message: message})
}
func writeJSON(w http.ResponseWriter, status int, value any) {
	body, err := json.Marshal(value)
	if err != nil {
		slog.Error("response_encode_failed")
		status = http.StatusInternalServerError
		body = []byte(`{"code":"internal_error","message":"Could not encode response"}`)
	}
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(status)
	_, _ = w.Write(body)
}
func handleProviderError(w http.ResponseWriter, err error) {
	switch {
	case errors.Is(err, context.DeadlineExceeded):
		writeError(w, http.StatusGatewayTimeout, "upstream_timeout", "Data provider timed out")
	case errors.Is(err, context.Canceled):
		writeError(w, http.StatusRequestTimeout, "request_canceled", "Request canceled")
	case errors.Is(err, clients.ErrLocationNotFound), errors.Is(err, clients.ErrRateNotFound):
		writeError(w, http.StatusNotFound, "data_not_found", "Requested data not found")
	case errors.Is(err, clients.ErrInvalidCurrency), errors.Is(err, clients.ErrInvalidAmount):
		writeError(w, http.StatusBadRequest, "invalid_input", "Invalid currency or amount")
	default:
		slog.Warn("provider_request_failed")
		writeError(w, http.StatusBadGateway, "upstream_error", "Data provider request failed")
	}
}
