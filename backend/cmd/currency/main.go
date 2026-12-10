package main

import (
	"context"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"log"
	"os"
	"os/signal"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/clients"
	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
)

// CurrencyConverter defines the behaviour required
// by the currency command.
type CurrencyConverter interface {
	Convert(
		ctx context.Context,
		from, to string,
		amount float64,
	) (models.CurrencyResult, error)
}

func main() {
	if err := run(); err != nil {
		log.Fatal(err)
	}
}

func run() error {

	// Context and cancellation.

	ctx, cancel := signal.NotifyContext(
		context.Background(),
		os.Interrupt,
	)

	defer cancel()

	// Initialize the real currency client.

	currencyClient := clients.NewCurrencyClient()

	// Inject the real dependencies.

	err := runCurrency(
		ctx,
		os.Args[1:],
		os.Stdout,
		os.Stderr,
		currencyClient,
	)

	if errors.Is(err, flag.ErrHelp) {
		return nil
	}

	return err
}

func runCurrency(
	ctx context.Context,
	args []string,
	output io.Writer,
	errorOutput io.Writer,
	converter CurrencyConverter,
) error {

	// ==================================================
	// Create an independent flag set
	// ==================================================

	flags := flag.NewFlagSet(
		"currency",
		flag.ContinueOnError,
	)

	flags.SetOutput(errorOutput)

	// ==================================================
	// Currency conversion arguments
	// ==================================================

	from := flags.String(
		"from",
		"EUR",
		"Source currency",
	)

	to := flags.String(
		"to",
		"GBP",
		"Target currency",
	)

	amount := flags.Float64(
		"amount",
		100,
		"Amount to convert",
	)

	// ==================================================
	// Parse supplied arguments
	// ==================================================

	if err := flags.Parse(args); err != nil {
		return err
	}

	if flags.NArg() != 0 {
		return errors.New(
			"unexpected positional arguments",
		)
	}

	// ==================================================
	// Execute currency conversion
	// ==================================================

	result, err := converter.Convert(
		ctx,
		*from,
		*to,
		*amount,
	)

	if err != nil {
		return err
	}

	// ==================================================
	// Encode the result as JSON
	// ==================================================

	encoder := json.NewEncoder(output)
	encoder.SetIndent("", "  ")

	return encoder.Encode(result)
}
