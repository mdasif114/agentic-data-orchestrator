package models

import "time"

/*
WeatherResult represents the weather data retrieved from an external weather provider.
We should not expose the external provider's raw response as it may change the structure of the data and break our application.ß
So, we are defining this model to represent the weather data in a more structured and application-friendly way.
The JSON tag tells Go how the field should be represented during JSON serialization and deserialization.
Our Go field is named Temperature, but the JSON output will contain:

	{
	"temperature_celsius": 12.5
	}
*/
type WeatherResult struct {
	Latitude         float64   `json:"latitude"`
	Longitude        float64   `json:"longitude"`
	Temperature      float64   `json:"temperature_celsius"`
	Humidity         float64   `json:"humidity_percent"`
	WindSpeed        float64   `json:"wind_speed_kmh"`
	WeatherCode      int       `json:"weather_code"`
	WeatherCondition string    `json:"weather_condition"`
	WeatherTime      time.Time `json:"weather_time"`
	RetrievedAt      time.Time `json:"retrieved_at"`
	Source           string    `json:"source"`
	SourceURL        string    `json:"source_url"`
}
