package clients

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/observability"
)

const geocodingEndpoint = "https://geocoding-api.open-meteo.com/v1/search"

var ErrLocationNotFound = errors.New("location not found")

type GeocodingClient struct {
	endpoint   string
	httpClient *http.Client
}

func NewGeocodingClient() *GeocodingClient {
	return &GeocodingClient{
		endpoint: geocodingEndpoint,
		httpClient: &http.Client{
			Timeout:   10 * time.Second,
			Transport: observability.Transport{},
		},
	}
}

type geocodingResponse struct {
	Error bool `json:"error"`

	Results []struct {
		ID          int64    `json:"id"`
		Name        string   `json:"name"`
		Country     string   `json:"country"`
		CountryCode string   `json:"country_code"`
		Region      string   `json:"admin1"`
		Latitude    *float64 `json:"latitude"`
		Longitude   *float64 `json:"longitude"`
		Timezone    string   `json:"timezone"`
	} `json:"results"`
}

func (c *GeocodingClient) SearchLocations(
	ctx context.Context,
	city, countryCode string,
) ([]models.Location, error) {

	city = strings.TrimSpace(city)

	countryCode = strings.ToUpper(
		strings.TrimSpace(countryCode),
	)

	if utf8.RuneCountInString(city) < 2 ||
		utf8.RuneCountInString(city) > 100 {

		return nil, fmt.Errorf(
			"city must contain 2 to 100 characters",
		)
	}

	if countryCode != "" &&
		!validCountryCode(countryCode) {

		return nil, fmt.Errorf(
			"country code must contain two ASCII letters",
		)
	}

	params := url.Values{}

	params.Set("name", city)
	params.Set("count", "10")
	params.Set("language", "en")
	params.Set("format", "json")

	if countryCode != "" {
		params.Set("countryCode", countryCode)
	}

	req, err := http.NewRequestWithContext(
		ctx,
		http.MethodGet,
		c.endpoint+"?"+params.Encode(),
		nil,
	)

	if err != nil {
		return nil, fmt.Errorf(
			"create geocoding request: %w", err,
		)
	}

	resp, err := c.httpClient.Do(req)

	if err != nil {
		return nil, fmt.Errorf(
			"execute geocoding request: %w", err,
		)
	}

	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf(
			"geocoding API returned HTTP %d",
			resp.StatusCode,
		)
	}

	body, err := io.ReadAll(
		io.LimitReader(resp.Body, maxResponseBytes+1),
	)

	if err != nil {
		return nil, fmt.Errorf(
			"read geocoding response: %w", err,
		)
	}

	if len(body) > maxResponseBytes {
		return nil, fmt.Errorf(
			"geocoding response too large",
		)
	}

	var data *geocodingResponse

	if err := json.Unmarshal(body, &data); err != nil {
		return nil, fmt.Errorf(
			"decode geocoding response: %w", err,
		)
	}

	if data == nil || data.Error {
		return nil, fmt.Errorf(
			"invalid geocoding response",
		)
	}

	if len(data.Results) == 0 {
		return nil, fmt.Errorf(
			"%w: %q", ErrLocationNotFound, city,
		)
	}

	locations := make(
		[]models.Location,
		0,
		len(data.Results),
	)

	retrievedAt := time.Now().UTC()

	for _, item := range data.Results {

		if item.ID <= 0 ||
			strings.TrimSpace(item.Name) == "" ||
			item.Latitude == nil ||
			item.Longitude == nil ||
			!validCoordinates(
				*item.Latitude, *item.Longitude,
			) {

			return nil, fmt.Errorf(
				"invalid location data for ID %d",
				item.ID,
			)
		}

		if countryCode != "" &&
			item.CountryCode != countryCode {

			return nil, fmt.Errorf(
				"location %d does not match country filter",
				item.ID,
			)
		}

		locations = append(locations, models.Location{
			ID:          item.ID,
			Name:        item.Name,
			Country:     item.Country,
			CountryCode: item.CountryCode,
			Region:      item.Region,
			Latitude:    *item.Latitude,
			Longitude:   *item.Longitude,
			Timezone:    item.Timezone,
			RetrievedAt: retrievedAt,
			Source:      "Open-Meteo / GeoNames (CC BY 4.0)",
			SourceURL:   "https://www.geonames.org/",
		})
	}

	return locations, nil
}

func validCountryCode(code string) bool {
	return len(code) == 2 &&
		code[0] >= 'A' && code[0] <= 'Z' &&
		code[1] >= 'A' && code[1] <= 'Z'
}
