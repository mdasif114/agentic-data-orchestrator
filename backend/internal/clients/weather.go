package clients

import (
	"context"       // Cancellation and deadlines - created using WithCancel, WithDeadline, WithTimeout, or WithValue.
	"encoding/json" // JSON serialization
	"fmt"           // Formatting and errors
	"io"            // Reading response bodies
	"math"          // Numeric validation
	"net/http"
	"net/url" // URL query construction
	"strconv" // String conversions
	"time"    // Timestamps and durations

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/observability"
)

const weatherEndpoint = "https://api.open-meteo.com/v1/forecast"
const maxResponseBytes = 1 << 20

// WeatherClient is a client for fetching weather data from an external provider.
// It contains an HTTP client rather than implementing HTTP communication itself.
type WeatherClient struct {
	endpoint   string
	httpClient *http.Client
}

/*
NewWeatherClient creates a new instance of WeatherClient with the specified endpoint and an HTTP client with a timeout.
Go does not have a dedicated constructor keyword. Instead, we conventionally create functions starting with New.
The & operator obtains a pointer to a value.
The *WeatherClient return type means that the function returns a pointer to a WeatherClient.
*/
func NewWeatherClient() *WeatherClient {
	return &WeatherClient{
		endpoint: weatherEndpoint,
		httpClient: &http.Client{
			Timeout:   10 * time.Second,
			Transport: observability.Transport{},
		},
	}
}

type weatherResponse struct {
	Latitude  *float64 `json:"latitude"`
	Longitude *float64 `json:"longitude"`
	UTCOffset *int     `json:"utc_offset_seconds"`

	Current *struct {
		Time        string   `json:"time"`
		Temperature *float64 `json:"temperature_2m"`
		Humidity    *float64 `json:"relative_humidity_2m"`
		WindSpeed   *float64 `json:"wind_speed_10m"`
		WeatherCode *int     `json:"weather_code"`
	} `json:"current"`

	Units struct {
		Temperature string `json:"temperature_2m"`
		Humidity    string `json:"relative_humidity_2m"`
		WindSpeed   string `json:"wind_speed_10m"`
	} `json:"current_units"`
}

/*
GetCurrentWeather fetches the current weather data for the specified latitude and longitude.
It returns a WeatherResult struct containing the weather information or an error if the request fails.
The additional declaration (c *WeatherClient) is called a method receiver.
It associates the method with the WeatherClient type and gives the method access to its fields.
*/
func (client *WeatherClient) GetCurrentWeather(
	ctx context.Context,
	latitude, longitude float64,
) (models.WeatherResult, error) {

	if !validCoordinates(latitude, longitude) {
		return models.WeatherResult{},
			fmt.Errorf("invalid coordinates")
	}

	params := url.Values{}

	params.Set("latitude",
		strconv.FormatFloat(latitude, 'f', -1, 64))

	params.Set("longitude",
		strconv.FormatFloat(longitude, 'f', -1, 64))

	params.Set("current",
		"temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code")

	params.Set("timezone", "GMT")
	params.Set("temperature_unit", "celsius")
	params.Set("wind_speed_unit", "kmh")
	params.Set("forecast_days", "1")

	req, err := http.NewRequestWithContext(
		ctx,
		http.MethodGet,
		client.endpoint+"?"+params.Encode(), //safely URL encodes the parameters. We avoid manually concatenating user supplied values into URLs.
		nil,
	)

	if err != nil {
		return models.WeatherResult{},
			fmt.Errorf("create weather request: %w", err) //The %w verb wraps the original error while adding useful context.
	}

	resp, err := client.httpClient.Do(req) // The Do method sends the HTTP request and returns the response.

	if err != nil {
		return models.WeatherResult{},
			fmt.Errorf("execute weather request: %w", err)
	}

	// defer resp.Body.Close()
	//defer schedules a function call to execute when the surrounding function returns.
	defer func(Body io.ReadCloser) {
		err := Body.Close()
		if err != nil {
			fmt.Printf("failed to close response body: %v\n", err)
		}
	}(resp.Body)

	if resp.StatusCode != http.StatusOK {
		return models.WeatherResult{},
			fmt.Errorf("weather API returned HTTP %d",
				resp.StatusCode)
	}

	body, err := io.ReadAll(
		io.LimitReader(resp.Body, maxResponseBytes+1),
	)

	if err != nil {
		return models.WeatherResult{},
			fmt.Errorf("read weather response: %w", err)
	}

	if len(body) > maxResponseBytes {
		return models.WeatherResult{},
			fmt.Errorf("weather response too large")
	}

	var data weatherResponse

	// Unmarshal the JSON response into the weatherResponse struct.
	if err := json.Unmarshal(body, &data); err != nil {
		return models.WeatherResult{},
			fmt.Errorf("decode weather response: %w", err)
	}

	return normalizeWeather(data)
}

// validCoordinates checks if the provided latitude and longitude are within valid ranges.
func validCoordinates(lat, lon float64) bool {
	return !math.IsNaN(lat) &&
		!math.IsNaN(lon) &&
		lat >= -90 && lat <= 90 &&
		lon >= -180 && lon <= 180
}

func normalizeWeather(
	data weatherResponse,
) (models.WeatherResult, error) {

	current := data.Current

	if data.Latitude == nil ||
		data.Longitude == nil ||
		data.UTCOffset == nil ||
		current == nil ||
		current.Temperature == nil ||
		current.Humidity == nil ||
		current.WindSpeed == nil ||
		current.WeatherCode == nil {

		return models.WeatherResult{},
			fmt.Errorf("weather response is missing required fields")
	}

	if !validCoordinates(*data.Latitude, *data.Longitude) ||
		*data.UTCOffset != 0 ||
		*current.Humidity < 0 ||
		*current.Humidity > 100 ||
		*current.WindSpeed < 0 {

		return models.WeatherResult{},
			fmt.Errorf("weather response contains invalid values")
	}

	if data.Units.Temperature != "°C" ||
		data.Units.Humidity != "%" ||
		data.Units.WindSpeed != "km/h" {

		return models.WeatherResult{},
			fmt.Errorf("unexpected weather units")
	}

	weatherTime, err := time.Parse(
		"2006-01-02T15:04",
		current.Time,
	)

	if err != nil {
		return models.WeatherResult{},
			fmt.Errorf("parse weather timestamp: %w", err)
	}

	condition := weatherCondition(*current.WeatherCode)

	if condition == "" {
		return models.WeatherResult{},
			fmt.Errorf("unsupported weather code: %d",
				*current.WeatherCode)
	}

	return models.WeatherResult{
		Latitude:         *data.Latitude,
		Longitude:        *data.Longitude,
		Temperature:      *current.Temperature,
		Humidity:         *current.Humidity,
		WindSpeed:        *current.WindSpeed,
		WeatherCode:      *current.WeatherCode,
		WeatherCondition: condition,
		WeatherTime:      weatherTime,
		RetrievedAt:      time.Now().UTC(),
		Source:           "Open-Meteo (CC BY 4.0)",
		SourceURL:        "https://open-meteo.com/",
	}, nil
}

func weatherCondition(code int) string {
	switch code {
	case 0:
		return "Clear sky"
	case 1:
		return "Mainly clear"
	case 2:
		return "Partly cloudy"
	case 3:
		return "Overcast"
	case 45, 48:
		return "Fog"
	case 51, 53, 55:
		return "Drizzle"
	case 56, 57:
		return "Freezing drizzle"
	case 61, 63, 65:
		return "Rain"
	case 66, 67:
		return "Freezing rain"
	case 71, 73, 75:
		return "Snowfall"
	case 77:
		return "Snow grains"
	case 80, 81, 82:
		return "Rain showers"
	case 85, 86:
		return "Snow showers"
	case 95:
		return "Thunderstorm"
	case 96, 99:
		return "Thunderstorm with hail"
	default:
		return ""
	}
}
