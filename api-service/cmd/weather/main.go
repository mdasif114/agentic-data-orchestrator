package main

import (
	"context"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"log"
	"os"
	"os/signal"
	"strings"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/clients"
	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
)

func main() {
	if err := run(); err != nil {
		log.Fatal(err)
	}
}

func run() error {

	// ==================================================
	// COMMON: Application execution mode
	// ==================================================

	mode := flag.String(
		"mode", "weather", "Execution mode: weather or currency",
	)

	// ==================================================
	// DAY 1: Weather using geographic coordinates
	// ==================================================

	latitude := flag.Float64(
		"lat", 53.3498, "Latitude",
	)

	longitude := flag.Float64(
		"lon", -6.2603, "Longitude",
	)

	// ==================================================
	// DAY 2: Geocoding and dynamic city lookup
	// ==================================================

	city := flag.String(
		"city", "", "City name",
	)

	country := flag.String(
		"country", "", "ISO country code",
	)

	locationID := flag.Int64(
		"location-id", 0, "Select a matching location ID",
	)

	// ==================================================
	// DAY 3: Currency conversion
	// ==================================================

	from := flag.String(
		"from", "EUR", "Source currency",
	)

	to := flag.String(
		"to", "GBP", "Target currency",
	)

	amount := flag.Float64(
		"amount", 100, "Amount to convert",
	)

	// ==================================================
	// COMMON: Parse command line arguments
	// ==================================================

	flag.Parse()

	if flag.NArg() != 0 {
		return errors.New("unexpected positional arguments")
	}

	provided := make(map[string]bool)

	flag.Visit(func(f *flag.Flag) {
		provided[f.Name] = true
	})

	// Validate the execution mode.

	if *mode != "weather" && *mode != "currency" {
		return fmt.Errorf(
			"unsupported execution mode: %q", *mode,
		)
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
	// COMMON: JSON response encoder
	// ==================================================

	encoder := json.NewEncoder(os.Stdout)
	encoder.SetIndent("", "  ")

	// ==================================================
	// DAY 3: Execute currency conversion
	// ==================================================

	if *mode == "currency" {

		// Reject weather arguments in currency mode.

		if provided["city"] ||
			provided["country"] ||
			provided["lat"] ||
			provided["lon"] ||
			provided["location-id"] {

			return errors.New(
				"weather arguments cannot be used in currency mode",
			)
		}

		// Initialize the currency API client.

		currencyClient := clients.NewCurrencyClient()

		// Retrieve the exchange rate and convert the amount.

		result, err := currencyClient.Convert(
			ctx,
			*from,
			*to,
			*amount,
		)

		if err != nil {
			return err
		}

		// Return the currency result as JSON.
		// Execution ends here in currency mode.

		return encoder.Encode(result)
	}

	// ==================================================
	// DAY 1 & DAY 2: Validate weather arguments
	// ==================================================

	// Reject currency arguments in weather mode.

	if provided["from"] ||
		provided["to"] ||
		provided["amount"] {

		return errors.New(
			"currency arguments require -mode=currency",
		)
	}

	// City and coordinates are mutually exclusive.

	if provided["city"] &&
		(provided["lat"] || provided["lon"]) {

		return errors.New(
			"use city or coordinates, not both",
		)
	}

	// Country and location ID require a city.

	if !provided["city"] &&
		(provided["country"] || provided["location-id"]) {

		return errors.New(
			"country and location-id require city",
		)
	}

	// Validate location selection.

	if provided["location-id"] && *locationID <= 0 {
		return errors.New(
			"location-id must be positive",
		)
	}

	// Initialize the weather API client.

	weatherClient := clients.NewWeatherClient()

	// ==================================================
	// DAY 1: Weather using latitude and longitude
	// ==================================================

	if !provided["city"] {

		weather, err := weatherClient.GetCurrentWeather(
			ctx,
			*latitude,
			*longitude,
		)

		if err != nil {
			return err
		}

		return encoder.Encode(weather)
	}

	// ==================================================
	// DAY 2: Resolve the city dynamically using geocoding
	// ==================================================

	geocoder := clients.NewGeocodingClient()

	locations, err := geocoder.SearchLocations(
		ctx,
		*city,
		*country,
	)

	if errors.Is(err, clients.ErrLocationNotFound) {
		return fmt.Errorf(
			"%w; try another spelling or country", err,
		)
	}

	if err != nil {
		return err
	}

	// Select the correct location.
	// Ambiguous locations require explicit selection.

	location, err := selectLocation(
		locations,
		*locationID,
	)

	if err != nil {
		return err
	}

	// ==================================================
	// DAY 2: Retrieve weather using resolved coordinates
	// ==================================================

	weather, err := weatherClient.GetCurrentWeather(
		ctx,
		location.Latitude,
		location.Longitude,
	)

	if err != nil {
		return err
	}

	// Combine location and weather information.

	return encoder.Encode(models.CityWeatherResult{
		Location: location,
		Weather:  weather,
	})
}

// ==================================================
// DAY 2: Location selection helper
// ==================================================

func selectLocation(
	locations []models.Location,
	id int64,
) (models.Location, error) {

	// Find the explicitly selected location.

	if id != 0 {

		for _, location := range locations {

			if location.ID == id {
				return location, nil
			}
		}

	} else if len(locations) == 1 {

		// Automatically select a single matching location.

		return locations[0], nil
	}

	// Multiple matching locations or invalid location ID.

	var message strings.Builder

	message.WriteString(
		"location selection required; refine city/country or supply -location-id:",
	)

	for _, location := range locations {

		fmt.Fprintf(
			&message,
			"\n  %d: %s, %s, %s (%s) [%.4f, %.4f]",
			location.ID,
			location.Name,
			location.Region,
			location.Country,
			location.CountryCode,
			location.Latitude,
			location.Longitude,
		)
	}

	return models.Location{},
		errors.New(message.String())
}
