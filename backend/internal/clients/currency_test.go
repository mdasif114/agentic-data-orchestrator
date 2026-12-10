package clients

import (
	"context"
	"errors"
	"fmt"
	"math"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

const validCurrencyResponse = `{
	"date": "2025-01-02",
	"base": "EUR",
	"quote": "GBP",
	"rate": 0.875
}`

func TestCurrencyConversion(t *testing.T) {

	server := httptest.NewServer(
		http.HandlerFunc(
			func(w http.ResponseWriter, r *http.Request) {

				if r.Method != http.MethodGet ||
					r.URL.Path != "/EUR/GBP" {

					t.Errorf(
						"unexpected request: %s %s",
						r.Method,
						r.URL.Path,
					)

					w.WriteHeader(http.StatusBadRequest)
					return
				}

				w.Header().Set(
					"Content-Type",
					"application/json",
				)

				fmt.Fprint(w, validCurrencyResponse)
			},
		),
	)

	defer server.Close()

	client := &CurrencyClient{
		endpoint:   server.URL,
		httpClient: server.Client(),
	}

	result, err := client.Convert(
		context.Background(),
		" eur ",
		"gbp",
		500,
	)

	if err != nil {
		t.Fatal(err)
	}

	if result.From != "EUR" ||
		result.To != "GBP" {

		t.Fatalf("unexpected currency pair: %+v", result)
	}

	if math.Abs(result.ConvertedAmount-437.5) > 1e-9 {
		t.Fatalf(
			"expected 437.5, got %f",
			result.ConvertedAmount,
		)
	}

	if result.RateDate != "2025-01-02" {
		t.Fatal("unexpected exchange rate date")
	}

	if result.ExchangeRate != 0.875 ||
		result.Amount != 500 ||
		result.Source == "" ||
		result.RetrievedAt.IsZero() {

		t.Fatalf("invalid result: %+v", result)
	}
}

func TestCurrencyInvalidInput(t *testing.T) {

	tests := []struct {
		name   string
		from   string
		to     string
		amount float64
		want   error
	}{
		{
			"invalid source",
			"EU", "GBP", 100,
			ErrInvalidCurrency,
		},
		{
			"invalid target",
			"EUR", "12P", 100,
			ErrInvalidCurrency,
		},
		{
			"path injection",
			"../", "GBP", 100,
			ErrInvalidCurrency,
		},
		{
			"negative amount",
			"EUR", "GBP", -100,
			ErrInvalidAmount,
		},
		{
			"NaN amount",
			"EUR", "GBP", math.NaN(),
			ErrInvalidAmount,
		},
		{
			"infinite amount",
			"EUR", "GBP", math.Inf(1),
			ErrInvalidAmount,
		},
	}

	// No HTTP client is configured.
	// Invalid input must be rejected before any request.
	client := &CurrencyClient{}

	for _, tt := range tests {

		t.Run(tt.name, func(t *testing.T) {

			_, err := client.Convert(
				context.Background(),
				tt.from,
				tt.to,
				tt.amount,
			)

			if !errors.Is(err, tt.want) {
				t.Fatalf(
					"expected %v, got %v",
					tt.want,
					err,
				)
			}
		})
	}
}

func TestCurrencyInvalidResponse(t *testing.T) {

	tests := []struct {
		name   string
		status int
		body   string
	}{
		{
			"server failure",
			500,
			`{}`,
		},
		{
			"invalid JSON",
			200,
			`invalid`,
		},
		{
			"missing rate",
			200,
			`{"base":"EUR","quote":"GBP","date":"2025-01-02"}`,
		},
		{
			"null rate",
			200,
			`{"base":"EUR","quote":"GBP","date":"2025-01-02","rate":null}`,
		},
		{
			"negative rate",
			200,
			`{"base":"EUR","quote":"GBP","date":"2025-01-02","rate":-1}`,
		},
		{
			"zero rate",
			200,
			`{"base":"EUR","quote":"GBP","date":"2025-01-02","rate":0}`,
		},
		{
			"incorrect currency pair",
			200,
			`{"base":"USD","quote":"GBP","date":"2025-01-02","rate":0.8}`,
		},
		{
			"invalid date",
			200,
			`{"base":"EUR","quote":"GBP","date":"invalid","rate":0.8}`,
		},
		{
			"future rate date",
			200,
			`{"base":"EUR","quote":"GBP","date":"2999-01-01","rate":0.8}`,
		},
		{
			"overflowing conversion",
			200,
			`{"base":"EUR","quote":"GBP","date":"2025-01-02","rate":1e308}`,
		},
		{
			"oversized response",
			200,
			strings.Repeat("x", maxResponseBytes+1),
		},
	}

	for _, tt := range tests {

		t.Run(tt.name, func(t *testing.T) {

			server := httptest.NewServer(
				http.HandlerFunc(
					func(w http.ResponseWriter, r *http.Request) {
						w.WriteHeader(tt.status)
						fmt.Fprint(w, tt.body)
					},
				),
			)

			defer server.Close()

			client := &CurrencyClient{
				endpoint:   server.URL,
				httpClient: server.Client(),
			}

			_, err := client.Convert(
				context.Background(),
				"EUR",
				"GBP",
				100,
			)

			if err == nil {
				t.Fatal("expected an error")
			}
		})
	}
}

func TestCurrencyProviderErrors(t *testing.T) {

	tests := []struct {
		status int
		want   error
	}{
		{404, ErrRateNotFound},
		{422, ErrInvalidCurrency},
	}

	for _, tt := range tests {

		t.Run(fmt.Sprint(tt.status), func(t *testing.T) {

			server := httptest.NewServer(
				http.HandlerFunc(
					func(w http.ResponseWriter, r *http.Request) {
						w.WriteHeader(tt.status)
					},
				),
			)

			defer server.Close()

			client := &CurrencyClient{
				endpoint:   server.URL,
				httpClient: server.Client(),
			}

			_, err := client.Convert(
				context.Background(),
				"EUR",
				"GBP",
				100,
			)

			if !errors.Is(err, tt.want) {
				t.Fatalf(
					"expected %v, got %v",
					tt.want,
					err,
				)
			}
		})
	}
}

func TestCurrencyCancellation(t *testing.T) {

	server := httptest.NewServer(
		http.HandlerFunc(
			func(w http.ResponseWriter, r *http.Request) {
				fmt.Fprint(w, validCurrencyResponse)
			},
		),
	)

	defer server.Close()

	client := &CurrencyClient{
		endpoint:   server.URL,
		httpClient: server.Client(),
	}

	ctx, cancel := context.WithCancel(
		context.Background(),
	)

	cancel()

	_, err := client.Convert(
		ctx,
		"EUR",
		"GBP",
		100,
	)

	if !errors.Is(err, context.Canceled) {
		t.Fatalf(
			"expected context cancellation, got %v",
			err,
		)
	}
}
