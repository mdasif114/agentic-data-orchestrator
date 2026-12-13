# Go data API

Deterministic standard-library HTTP service for Open-Meteo locations/current
weather and Frankfurter reference currency rates. No Gemini credential is used.

```sh
go test ./...
go vet ./...
go test -race ./...
LISTEN_ADDR=127.0.0.1:8090 go run ./cmd/server
```

Use the Go version in go.mod. LISTEN_ADDR defaults to 127.0.0.1:8080; Compose uses
0.0.0.0:8080 internally without publishing the backend port. The standalone weather
and currency commands under cmd/ remain available.

| GET route | Parameters | Result |
| --- | --- | --- |
| /health | None | Process liveness |
| /api/v1/locations | city; optional country | Candidate locations with IDs/coordinates |
| /api/v1/weather | lat, lon | Validated current conditions and attribution |
| /api/v1/currency | from, to, amount | Reference rate, conversion, rate date and source |

City names contain 2–100 Unicode characters; country is an optional two-letter
ASCII code. Coordinates must be finite and in range. Currency codes have three
ASCII letters and amount must be finite/nonnegative. Ambiguous city selection
belongs to Python/user orchestration; Go never asks the model to invent data.
Errors return a stable code/message JSON object and appropriate HTTP status.

Clients validate provider schemas, bound response reads and use a ten-second
HTTP timeout. Handlers add a twelve-second deadline. Server read/header/write/idle
timeouts and graceful shutdown remain implemented. Provider/query/raw error
payloads are excluded from application logs.

The server emits slog JSON with operation, trace/span IDs, status and measured
duration. Python's W3C traceparent is continued across the Go handler and provider
HTTP measurements. X-Execution-Span returns bounded real measurements to the
local agent; existing API consumers can ignore this diagnostic header. Provider
measurements end at response headers, not body parsing. See
[observability](../docs/observability.md) for collection/retention semantics.
