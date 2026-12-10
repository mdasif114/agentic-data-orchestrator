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

	latitude := flag.Float64(
		"lat", 53.3498, "Latitude",
	)

	longitude := flag.Float64(
		"lon", -6.2603, "Longitude",
	)

	city := flag.String(
		"city", "", "City name",
	)

	country := flag.String(
		"country", "", "ISO country code",
	)

	locationID := flag.Int64(
		"location-id", 0, "Select a matching location ID",
	)

	flag.Parse()

	provided := make(map[string]bool)

	flag.Visit(func(f *flag.Flag) {
		provided[f.Name] = true
	})

	if provided["city"] &&
		(provided["lat"] || provided["lon"]) {

		return errors.New(
			"use city or coordinates, not both",
		)
	}

	if !provided["city"] &&
		(provided["country"] || provided["location-id"]) {

		return errors.New(
			"country and location-id require city",
		)
	}

	if provided["location-id"] && *locationID <= 0 {
		return errors.New(
			"location-id must be positive",
		)
	}

	ctx, cancel := signal.NotifyContext(
		context.Background(),
		os.Interrupt,
	)

	defer cancel()

	weatherClient := clients.NewWeatherClient()

	encoder := json.NewEncoder(os.Stdout)
	encoder.SetIndent("", "  ")

	// Preserve Day 1 coordinate based execution.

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

	// Day 2: Resolve the city dynamically.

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

	location, err := selectLocation(
		locations,
		*locationID,
	)

	if err != nil {
		return err
	}

	// Execute weather API using resolved coordinates.

	weather, err := weatherClient.GetCurrentWeather(
		ctx,
		location.Latitude,
		location.Longitude,
	)

	if err != nil {
		return err
	}

	return encoder.Encode(models.CityWeatherResult{
		Location: location,
		Weather:  weather,
	})
}

func selectLocation(
	locations []models.Location,
	id int64,
) (models.Location, error) {

	if id != 0 {

		for _, location := range locations {

			if location.ID == id {
				return location, nil
			}
		}

	} else if len(locations) == 1 {
		return locations[0], nil
	}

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
