package clients

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"net/http"
	"strings"
	"time"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/observability"
)

const currencyEndpoint = "https://api.frankfurter.dev/v2/rate"

var (
	ErrInvalidCurrency = errors.New("invalid currency code")
	ErrInvalidAmount   = errors.New("invalid amount")
	ErrRateNotFound    = errors.New("exchange rate not found")
)

type CurrencyClient struct {
	endpoint   string
	httpClient *http.Client
}

func NewCurrencyClient() *CurrencyClient {
	return &CurrencyClient{
		endpoint: currencyEndpoint,
		httpClient: &http.Client{
			Timeout:   10 * time.Second,
			Transport: observability.Transport{},
		},
	}
}

type currencyResponse struct {
	Date  string   `json:"date"`
	Base  string   `json:"base"`
	Quote string   `json:"quote"`
	Rate  *float64 `json:"rate"`
}

func (c *CurrencyClient) Convert(
	ctx context.Context,
	from, to string,
	amount float64,
) (models.CurrencyResult, error) {

	from = strings.ToUpper(strings.TrimSpace(from))
	to = strings.ToUpper(strings.TrimSpace(to))

	if !validCurrencyCode(from) ||
		!validCurrencyCode(to) {

		return models.CurrencyResult{},
			fmt.Errorf(
				"%w: %q or %q",
				ErrInvalidCurrency, from, to,
			)
	}

	if math.IsNaN(amount) ||
		math.IsInf(amount, 0) ||
		amount < 0 {

		return models.CurrencyResult{},
			fmt.Errorf(
				"%w: amount must be finite and nonnegative",
				ErrInvalidAmount,
			)
	}

	requestURL := fmt.Sprintf(
		"%s/%s/%s",
		c.endpoint,
		from,
		to,
	)

	req, err := http.NewRequestWithContext(
		ctx,
		http.MethodGet,
		requestURL,
		nil,
	)

	if err != nil {
		return models.CurrencyResult{},
			fmt.Errorf(
				"create currency request: %w", err,
			)
	}

	req.Header.Set("Accept", "application/json")

	resp, err := c.httpClient.Do(req)

	if err != nil {
		return models.CurrencyResult{},
			fmt.Errorf(
				"execute currency request: %w", err,
			)
	}

	defer func(Body io.ReadCloser) {
		err := Body.Close()
		if err != nil {

		}
	}(resp.Body)

	switch resp.StatusCode {

	case http.StatusNotFound:
		return models.CurrencyResult{},
			fmt.Errorf(
				"%w: %s to %s",
				ErrRateNotFound, from, to,
			)

	case http.StatusUnprocessableEntity:
		return models.CurrencyResult{},
			fmt.Errorf(
				"%w: provider rejected %s/%s",
				ErrInvalidCurrency, from, to,
			)

	case http.StatusOK:
		// Continue processing.

	default:
		return models.CurrencyResult{},
			fmt.Errorf(
				"currency API returned HTTP %d",
				resp.StatusCode,
			)
	}

	body, err := io.ReadAll(
		io.LimitReader(
			resp.Body,
			maxResponseBytes+1,
		),
	)

	if err != nil {
		return models.CurrencyResult{},
			fmt.Errorf(
				"read currency response: %w", err,
			)
	}

	if len(body) > maxResponseBytes {
		return models.CurrencyResult{},
			errors.New("currency response too large")
	}

	var data currencyResponse

	if err := json.Unmarshal(body, &data); err != nil {
		return models.CurrencyResult{},
			fmt.Errorf(
				"decode currency response: %w", err,
			)
	}

	return normalizeCurrency(
		data,
		from,
		to,
		amount,
	)
}

func validCurrencyCode(code string) bool {

	if len(code) != 3 {
		return false
	}

	for _, char := range code {
		if char < 'A' || char > 'Z' {
			return false
		}
	}

	return true
}

func normalizeCurrency(
	data currencyResponse,
	from, to string,
	amount float64,
) (models.CurrencyResult, error) {

	if data.Base != from || data.Quote != to {
		return models.CurrencyResult{},
			errors.New("unexpected currency pair")
	}

	if data.Rate == nil ||
		*data.Rate <= 0 ||
		math.IsNaN(*data.Rate) ||
		math.IsInf(*data.Rate, 0) {

		return models.CurrencyResult{},
			errors.New("invalid exchange rate")
	}

	if from == to && *data.Rate != 1 {
		return models.CurrencyResult{},
			errors.New("invalid identity exchange rate")
	}

	rateDate, err := time.Parse(
		time.DateOnly,
		data.Date,
	)

	if err != nil {
		return models.CurrencyResult{},
			fmt.Errorf(
				"parse exchange rate date: %w", err,
			)
	}

	now := time.Now().UTC()

	if rateDate.After(now) {
		return models.CurrencyResult{},
			errors.New("exchange rate date is in the future")
	}

	converted := amount * *data.Rate

	if math.IsInf(converted, 0) ||
		math.IsNaN(converted) {

		return models.CurrencyResult{},
			errors.New("invalid conversion result")
	}

	return models.CurrencyResult{
		From:            from,
		To:              to,
		Amount:          amount,
		ExchangeRate:    *data.Rate,
		ConvertedAmount: converted,
		RateDate:        data.Date,
		RetrievedAt:     now,
		Source:          "Frankfurter",
		SourceURL:       "https://frankfurter.dev/",
	}, nil
}
