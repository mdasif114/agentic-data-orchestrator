package models

import "time"

type CurrencyResult struct {
	From            string    `json:"from"`
	To              string    `json:"to"`
	Amount          float64   `json:"amount"`
	ExchangeRate    float64   `json:"exchange_rate"`
	ConvertedAmount float64   `json:"converted_amount"`
	RateDate        string    `json:"rate_date"`
	RetrievedAt     time.Time `json:"retrieved_at"`
	Source          string    `json:"source"`
	SourceURL       string    `json:"source_url"`
}
