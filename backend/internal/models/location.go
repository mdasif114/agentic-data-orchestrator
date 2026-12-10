package models

import "time"

type Location struct {
	ID          int64     `json:"id"`
	Name        string    `json:"name"`
	Country     string    `json:"country,omitempty"`
	CountryCode string    `json:"country_code,omitempty"`
	Region      string    `json:"region,omitempty"`
	Latitude    float64   `json:"latitude"`
	Longitude   float64   `json:"longitude"`
	Timezone    string    `json:"timezone,omitempty"`
	Source      string    `json:"source"`
	SourceURL   string    `json:"source_url"`
	RetrievedAt time.Time `json:"retrieved_at"`
}

type CityWeatherResult struct {
	Location Location      `json:"location"`
	Weather  WeatherResult `json:"weather"`
}
