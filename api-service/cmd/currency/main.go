package main

import (
	"context"
	"encoding/json"
	"errors"
	"flag"
	"log"
	"os"
	"os/signal"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/clients"
)

func main() {
	if err := run(); err != nil {
		log.Fatal(err)
	}
}

func run() error {

	// ==================================================
	// DAY 3: Currency conversion arguments
	// ==================================================

	from := flag.String(
		"from",
		"EUR",
		"Source currency",
	)

	to := flag.String(
		"to",
		"GBP",
		"Target currency",
	)

	amount := flag.Float64(
		"amount",
		100,
		"Amount to convert",
	)

	// ==================================================
	// COMMON: Parse command line arguments
	// ==================================================

	flag.Parse()

	if flag.NArg() != 0 {
		return errors.New("unexpected positional arguments")
	}

	// ==================================================
	// COMMON: Context and cancellation
	// ==================================================

	ctx, cancel := signal.NotifyContext(
		context.Background(),
		os.Interrupt,
	)

	defer cancel()

	// ==================================================
	// DAY 3: Initialize the currency API client
	// ==================================================

	currencyClient := clients.NewCurrencyClient()

	// ==================================================
	// DAY 3: Retrieve exchange rate and convert amount
	// ==================================================

	result, err := currencyClient.Convert(
		ctx,
		*from,
		*to,
		*amount,
	)

	if err != nil {
		return err
	}

	// ==================================================
	// COMMON: Return formatted JSON response
	// ==================================================

	encoder := json.NewEncoder(os.Stdout)
	encoder.SetIndent("", "  ")

	return encoder.Encode(result)
}
