package main

import (
	"strings"
	"testing"

	"github.com/mdasif114/agentic-data-orchestrator/api-service/internal/models"
)

func TestSelectLocation(t *testing.T) {

	locations := []models.Location{
		{
			ID:          1,
			Name:        "London",
			CountryCode: "GB",
		},
		{
			ID:          2,
			Name:        "London",
			CountryCode: "CA",
		},
	}

	// Single match.

	got, err := selectLocation(locations[:1], 0)

	if err != nil || got.ID != 1 {
		t.Fatalf(
			"single location: %+v, %v",
			got,
			err,
		)
	}

	// Explicit location selection.

	got, err = selectLocation(locations, 2)

	if err != nil || got.ID != 2 {
		t.Fatalf(
			"selected location: %+v, %v",
			got,
			err,
		)
	}

	// Ambiguous or invalid selection.

	for _, id := range []int64{0, 999} {

		_, err = selectLocation(locations, id)

		if err == nil ||
			!strings.Contains(
				err.Error(),
				"location selection required",
			) {

			t.Fatalf(
				"expected selection error, got %v",
				err,
			)
		}
	}
}
