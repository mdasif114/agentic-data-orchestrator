package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"strings"
	"testing"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
)

// ==================================================
// Mock currency client
// ==================================================

type MockCurrencyClient struct {
	From   string
	To     string
	Amount float64
	Called bool

	Result models.CurrencyResult
	Err    error
}

// Implement the CurrencyConverter interface.

func (m *MockCurrencyClient) Convert(
	ctx context.Context,
	from, to string,
	amount float64,
) (models.CurrencyResult, error) {

	// Record the received arguments.

	m.From = from
	m.To = to
	m.Amount = amount
	m.Called = true

	// Return predefined data instead of calling an API.

	return m.Result, m.Err
}

// ==================================================
// TEST 1: Default currency arguments
// ==================================================

func TestRunCurrencyDefaultArguments(t *testing.T) {

	mock := &MockCurrencyClient{
		Result: models.CurrencyResult{
			From:            "EUR",
			To:              "GBP",
			Amount:          100,
			ExchangeRate:    0.875,
			ConvertedAmount: 87.5,
		},
	}

	var output bytes.Buffer

	err := runCurrency(
		context.Background(),
		[]string{},
		&output,
		&bytes.Buffer{},
		mock,
	)

	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if !mock.Called {
		t.Fatal("currency client was not called")
	}

	if mock.From != "EUR" {
		t.Errorf("expected EUR, got %s", mock.From)
	}

	if mock.To != "GBP" {
		t.Errorf("expected GBP, got %s", mock.To)
	}

	if mock.Amount != 100 {
		t.Errorf("expected 100, got %f", mock.Amount)
	}
}

// ==================================================
// TEST 2: Custom currency arguments
// ==================================================

func TestRunCurrencyCustomArguments(t *testing.T) {

	mock := &MockCurrencyClient{}

	var output bytes.Buffer

	args := []string{
		"-from=USD",
		"-to=INR",
		"-amount=500",
	}

	err := runCurrency(
		context.Background(),
		args,
		&output,
		&bytes.Buffer{},
		mock,
	)

	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}

	if !mock.Called {
		t.Fatal("currency client was not called")
	}

	if mock.From != "USD" {
		t.Errorf("expected USD, got %s", mock.From)
	}

	if mock.To != "INR" {
		t.Errorf("expected INR, got %s", mock.To)
	}

	if mock.Amount != 500 {
		t.Errorf("expected 500, got %f", mock.Amount)
	}
}

// ==================================================
// TEST 3: Validate JSON output
// ==================================================

func TestRunCurrencyJSONOutput(t *testing.T) {

	mock := &MockCurrencyClient{
		Result: models.CurrencyResult{
			From:            "EUR",
			To:              "GBP",
			Amount:          500,
			ExchangeRate:    0.875,
			ConvertedAmount: 437.5,
			RateDate:        "2025-01-02",
			Source:          "Frankfurter",
		},
	}

	var output bytes.Buffer

	args := []string{
		"-from=EUR",
		"-to=GBP",
		"-amount=500",
	}

	err := runCurrency(
		context.Background(),
		args,
		&output,
		&bytes.Buffer{},
		mock,
	)

	if err != nil {
		t.Fatal(err)
	}

	// Deserialize the generated JSON.

	var result models.CurrencyResult

	err = json.Unmarshal(
		output.Bytes(),
		&result,
	)

	if err != nil {
		t.Fatalf("invalid JSON output: %v", err)
	}

	if result.ConvertedAmount != 437.5 {
		t.Errorf(
			"expected 437.5, got %f",
			result.ConvertedAmount,
		)
	}

	if result.Source != "Frankfurter" {
		t.Errorf(
			"unexpected source: %s",
			result.Source,
		)
	}
}

// ==================================================
// TEST 4: Currency client failure
// ==================================================

func TestRunCurrencyClientError(t *testing.T) {

	expectedError := errors.New(
		"currency API unavailable",
	)

	mock := &MockCurrencyClient{
		Err: expectedError,
	}

	var output bytes.Buffer

	err := runCurrency(
		context.Background(),
		[]string{},
		&output,
		&bytes.Buffer{},
		mock,
	)

	if !errors.Is(err, expectedError) {
		t.Fatalf(
			"expected %v, got %v",
			expectedError,
			err,
		)
	}

	if output.Len() != 0 {
		t.Fatal("unexpected output after client failure")
	}
}

// ==================================================
// TEST 5: Invalid command line arguments
// ==================================================

func TestRunCurrencyInvalidArguments(t *testing.T) {

	tests := []struct {
		name string
		args []string
		want string
	}{
		{
			name: "invalid amount",
			args: []string{"-amount=abc"},
			want: "invalid value",
		},
		{
			name: "unknown flag",
			args: []string{"-unknown=value"},
			want: "flag provided but not defined",
		},
		{
			name: "unexpected positional argument",
			args: []string{"unexpected"},
			want: "unexpected positional arguments",
		},
		{
			name: "obsolete mode flag",
			args: []string{"-mode=currency"},
			want: "flag provided but not defined",
		},
	}

	for _, tt := range tests {

		t.Run(tt.name, func(t *testing.T) {

			mock := &MockCurrencyClient{}

			var output bytes.Buffer

			err := runCurrency(
				context.Background(),
				tt.args,
				&output,
				&bytes.Buffer{},
				mock,
			)

			if err == nil {
				t.Fatal("expected an error")
			}

			if !strings.Contains(
				err.Error(),
				tt.want,
			) {
				t.Errorf(
					"expected %q, got %q",
					tt.want,
					err.Error(),
				)
			}

			// Invalid arguments must not trigger
			// currency client execution.

			if mock.Called {
				t.Fatal(
					"client called with invalid arguments",
				)
			}

			if output.Len() != 0 {
				t.Fatal("unexpected JSON output")
			}
		})
	}
}
