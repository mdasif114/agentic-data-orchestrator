# Agentic Data Orchestrator

## Day 1: Weather Integration

Status: Implemented

### Implemented functionality

* Open-Meteo weather client
* Coordinate validation
* HTTP request timeout
* Context cancellation
* JSON response parsing
* Response validation
* WMO weather code interpretation
* Source attribution and timestamps
* HTTP `/api/v1/weather` endpoint
* Deterministic unit tests

### Go concepts learned

* Modules and packages
* Structs and JSON tags
* Functions and methods
* Pointers
* Composition
* HTTP clients
* Context
* Error handling
* Table-driven tests
* HTTP test servers

### Technical decisions

* Use the Go standard library.
* Separate provider responses from application models.
* Reuse HTTP clients.
* Keep API execution deterministic.
* Avoid unnecessary dependencies.

### Verification

* Unit tests pass with `go test ./...`.
* Live provider requests remain manual checks dependent on network access.

## Day 2: Geocoding and Dynamic City Lookup

Status: Implemented

### Implemented functionality

* Open-Meteo geocoding integration
* Dynamic city-to-coordinate resolution
* Country filtering
* Multiple location handling
* Explicit location selection
* Location and weather result composition
* Source attribution and retrieval timestamps
* Backward-compatible coordinate lookup
* HTTP `/api/v1/locations` endpoint
* Deterministic unit tests

### Go concepts learned

* Slices, length and capacity
* Maps
* Range and append
* Struct composition
* Sentinel errors
* Error wrapping and `errors.Is`
* Unicode string handling
* `strings.Builder`
* Callback functions
* Slice expressions

### Technical decisions

* Separate geocoding and weather clients.
* Reuse existing coordinate validation.
* Require selection for ambiguous locations.
* Preserve the coordinate weather flow.
* Execute dependent API calls sequentially.

### Verification

* Unit tests pass with `go test ./...`.
* Live geocoding and weather requests remain manual provider-dependent checks.

## Day 3: Currency Conversion

Status: Implemented

### Implemented functionality

* Frankfurter exchange-rate client
* Three-letter currency code validation
* Nonnegative amount validation
* HTTP timeout and context cancellation
* JSON response parsing and validation
* HTTP `/api/v1/currency` endpoint
* Source and rate-date attribution
* Deterministic unit tests

### Verification

* Unit tests pass with `go test ./...`.

## Python Gemini Agent

Status: Implemented

### Implemented functionality

* Pydantic environment configuration
* Gemini API client with a 15-second timeout and one request attempt
* Stateful Gemini chat session
* Conversation history
* `reset` and `history` CLI commands
* Registered `get_current_weather` tool
* Registered `convert_currency` tool
* Automatic function calling limited to three remote calls
* HTTPX integration with the Go backend
* City and country argument validation
* Location ambiguity and explicit location selection
* Currency code and amount validation
* Structured tool success and error responses
* Backend timeout, connection and HTTP error handling
* CLI latency and token usage reporting
* Unit tests for configuration, Gemini chat setup and both tools

### Verification

* Python tests pass with `uv run python -m pytest -q`: 30 passed.
* Ruff and pytest commands are documented in `agent/README.md`.

## Next milestones

* React / TypeScript browser frontend
* Python agent HTTP API
* Persistent or externally managed conversation history
* Tracing, evaluations and failure recovery
* MCP and explicit workflow frameworks such as LangGraph
