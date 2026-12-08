package main

import (
	"context"
	"encoding/json"
	"flag"
	"log"
	"os"
	"os/signal"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/clients"
)

/*
By default, the application retrieves current weather for Dublin.
To retrieve weather for a different location, you can specify the latitude and longitude using command line arguments:
To retrieve London weather:

	go run main.go -lat=51.5074 -lon=-0.1278

To retrieve Paris weather:

	go run ./cmd/weather -lat=48.8566 -lon=2.3522
*/
func main() {
	//Define a numeric command line argument
	latitude := flag.Float64(
		"lat", 53.3498, "Latitude",
	)

	longitude := flag.Float64(
		"lon", -6.2603, "Longitude",
	)

	flag.Parse() //Read supplied arguments

	//Cancel when the user interrupts the process
	ctx, cancel := signal.NotifyContext(
		context.Background(),
		os.Interrupt,
	)

	defer cancel()

	client := clients.NewWeatherClient() //Initialise the API integration

	//Retrieve validated weather data
	weather, err := client.GetCurrentWeather(
		ctx,
		*latitude,
		*longitude,
	)

	if err != nil {
		log.Fatal(err)
	}

	encoder := json.NewEncoder(os.Stdout) //Write JSON to standard output
	encoder.SetIndent("", "  ")

	if err := encoder.Encode(weather); err != nil {
		log.Fatal(err)
	}
}
