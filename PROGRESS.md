# Agentic Data Orchestrator

## Current console status — 2026-12-13

All developer-console phases are implemented. The entries below retain the
historical milestone notes; earlier pending/demo descriptions are superseded by
the final acceptance record at the end of this file. Current contracts and limits
are in README.md, docs/agent-rest-api.md and docs/observability.md.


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
* Manual function calling with SDK automatic execution disabled and a three-invocation budget per user turn
* HTTPX integration with the Go backend
* City and country argument validation
* Location ambiguity and explicit location selection
* Currency code and amount validation
* Structured tool success and error responses
* Backend timeout, connection and HTTP error handling
* CLI latency and token usage reporting
* Explicit tool registry, signature binding and structured unknown-tool / invalid-argument errors
* Reject a whole tool-call batch if it exceeds the remaining budget; force a final tool-disabled model response
* Aggregate model calls, tool calls and token usage across model responses
* Restore the curated chat history after an incomplete CLI turn
* Unit tests for configuration, Gemini chat setup, tool registry and both tools

### Verification

* Previously recorded local result: `uv run python -m pytest -q`: 30 passed. This documentation update does not rerun tests; verify the current checkout before the next milestone.
* Ruff and pytest commands are documented in `agent/README.md`.

## Next milestones

Status: REST API merged (0f7c8a8); dependency lock repaired and automated Python/Go checks pass. Live Gemini acceptance remains pending. At the project owner's request, the demo-only React UI foundation is being implemented independently; this does not certify the REST API.

1. **Agent REST API, Structured Responses and Trace Context.** Merged; dependency lock, automated regressions and HTTP smoke verified; live Gemini acceptance pending. See [REST API verification](docs/agent-rest-api.md).
2. **React UI foundation (current).** Five independent feature modules, shared theme/contracts, responsive navigation, four demo scenarios, trace-linked views, component/unit tests and import boundary guard. npm install, lockfile, typecheck, tests, build and manual browser verification are pending. See [frontend guide](frontend/README.md).
3. Interactive chat: real API integration, history, errors and per-message execution links.
4. Docker Compose: frontend, agent, Go backend, health checks and configurable bind addresses.
5. Structured observability: Python logging, Go slog, W3C trace context, OpenTelemetry spans and bounded local storage.
6. Execution Explorer: per-turn logs, dynamic architecture, tool payloads and waterfall.
7. Live events via SSE and dashboard metrics.
8. MCP, LangGraph, RAG, human approval and evaluations when justified.

See [developer console design](docs/developer-console.md) for scope, acceptance criteria and planned contracts. Do not implement real chat integration or Docker until the API and frontend acceptance checks have passed. Keep the existing CLI working.

## 2026-12-13: REST API acceptance repair

Baseline: `0f7c8a8` matched `origin/main`, with a clean working tree.
Reviewed existing documentation and code before changes. Added root AGENTS.md
and [the incremental implementation checklist](docs/implementation-checklist.md).

- Repaired stale uv lockfile and requirements export for the declared FastAPI
  and Uvicorn dependencies, retaining all previously locked package versions.
- Fixed lint/format failures; documented intentional broad exception boundaries
  that sanitise SDK/tool errors and preserve conversation rollback.
- Python 3.12.14: locked install passed, 69 tests passed; Ruff lint and formatting
  passed for 25 files.
- Go 1.27.4: all package tests and `go vet ./...` passed.
- Running Uvicorn: health, OpenAPI, Swagger page, empty sessions and invalid
  request checks passed with a placeholder key. No model request was made.
- Updated service guides and Mermaid diagrams to show the implemented FastAPI
  and in-memory sessions while retaining planned labels for later components.

Status: API milestone still open. Real Gemini chat, clarification, weather and
currency, live session lifecycle and CLI acceptance need server-side credentials.
No Gemini key is configured. Mocked tests are not live-provider verification.
Existing demo frontend foundation on feature/react-developer-console remains under verification;
live integration, Compose, distributed tracing and monitoring remain pending;
no unverified milestone is marked complete.

Live Go HTTP smoke on 2026-12-13: health, Dublin locations, coordinate weather
and USD/EUR currency returned 200 using the real external data providers.
This verifies Go provider integration, not Gemini tool selection.

## 2026-12-13: live acceptance and demo foundation verification

Supersedes the earlier missing-credential blocker. Server-side settings were
configured without exposing the key. gemini-3.5-flash-lite passed live general
chat, memory/isolation, missing-city clarification, explicit Dublin location
selection/weather and currency checks. HTTP history, trace IDs and deletion
passed; live CLI response/history/reset/metrics/exit passed. One currency turn
returned a safe 502 upstream failure; fresh bounded SDK and HTTP checks passed.
Rollback and failure semantics remain covered by automated tests.

Cloud's config server occupied port 8080. Added LISTEN_ADDR to the Go server,
preserving its default. Tested on 8090 with the matching agent BACKEND_BASE_URL;
Go tests, vet and build passed. No system service was stopped.

Frontend dependencies are locked. Reproducible install, boundary checks,
TypeScript, 12 tests and production build passed. Headless Chromium verified
five pages, turn-specific Flow/Logs/back links, 390px mobile navigation, page
overflow and keyboard skip navigation; no browser errors or API/provider calls.
Desktop/mobile screenshots were visually inspected. This is a smoke check,
not a complete accessibility audit.

API local acceptance passes; the existing demo UI foundation is verified.
Live frontend integration, full accessibility/desktop collapse, Compose,
correlated observability, event-derived explorer and measured monitoring remain
pending. Demo fixtures are not real logs, metrics or execution traces.

## Feature: live chat and isolated conversations

Replaced the runtime demo adapter with FastAPI session listing/detail/chat/deletion.
Added validated response contracts, bounded read retries, request timeouts, safe
transport errors and no automatic submission retries. Added the conversations
feature, desktop sidebar collapse, and existing mobile navigation/Markdown/metrics.
Vite proxies same-origin API requests to the local agent. Explorer/monitoring
remain summary views until instrumentation; no runtime fixtures remain.

## Feature: Compose startup

Added backend/agent/frontend images, nginx SPA and same-origin API proxy,
loopback browser port, service health/startup dependencies, server-only Gemini
environment and bounded memory. Containers use unprivileged application users,
read-only filesystems and dropped capabilities. No database or extra service.
See docs/local-startup.md for the single-command workflow.

Compose acceptance passed on 2026-12-13: all three services healthy; public proxy,
SPA deep link, sessions, structured validation, real Gemini chat/history/deletion
passed with scripts/verify-compose.py --live on host port 3001. Reviewed container
ownership, read-only paths, server-only credentials and private service networking.
Fixed stale nginx upstream addresses after agent recreation with Docker DNS
re-resolution. Cloud testing needed temporary proxy/CA overrides and serial image
builds/cache cleanup for its small VFS filesystem. These environment-only overrides
are outside the repository; TLS verification stayed enabled. Runtime configuration
updates were applied to the already-built frontend image to avoid rebuilding node
layers under the Cloud disk limit. A clean default build without this Cloud's
certificate proxy remains an environment-dependent check, not a recorded result.

## Feature: end-to-end execution observability

Added bounded trace retention and JSON operation logging across API/CLI, model,
tool dispatch/validation/execution/rejection, Python backend HTTP, Go handlers and
provider HTTP headers. W3C context propagates to Go; actual backend measurements
are returned through a bounded diagnostic header. Added trace and filtered log
APIs, credential/field redaction, expiry and session cleanup. Browser request logs
use JSON console records and server trace identifiers where available.
74 Python tests and Go tests/vet passed; live Gemini currency verified actual
cross-service span parentage, redaction and deletion. See docs/observability.md.

## Feature: actual execution explorer and architecture

Added React Flow graphs from recorded spans only, selectable tool/HTTP inspection,
measured execution timelines, redacted trace JSON/export, architecture selection
and real log filters/pagination/export. Missing/expired instrumentation is explicit;
there are no fixture paths. Added graph-layout and inspector/missing-data tests.

Explorer acceptance: 16 frontend tests, TypeScript/boundary checks and production
build passed; 75 Python tests passed after hardening nonfinite/redaction payloads.
A real Gemini currency trace was inspected in Chromium: graph node count matched
the actual spans, tool JSON was selectable, architecture and log filters worked,
and 390px mobile overflow was corrected. Screenshot review confirmed rendering.

## Feature: live execution and measured monitoring

Added bounded fetch/SSE submission with early IDs, actual started/completed spans,
heartbeat, gap indication and safe completion/errors. Four live slots and bounded
session-lock waits prevent unbounded queues. Browser disconnection never triggers
a submission retry; server results remain in history. Running duration is unknown.

Added retained-operation metrics, nearest-rank latency percentiles, active turns,
model/tool usage, nullable reported tokens and actual agent/Go health. Gemini health
and costs remain explicitly unavailable. Recharts plots measured turn samples;
polls do not overlap and stale metrics are identified on failure. Hardened HTTP
payload inspection, CLI command logs and backend error log severity.

Python: 81 tests passed. Real-browser SSE verified actual start/completion events,
Gemini/tool execution, matching measured dashboard trace, chart, safe browser logs
and mobile layout. Automated accessibility audit and final checks are recorded in
the acceptance section after the final review.

Live monitoring acceptance: 20 frontend tests, TypeScript/boundary checks and
production build passed; 81 Python tests and Go tests/vet passed. Chromium verified
early live events, final Gemini/tool execution, matching measured chart data,
request logs and 390px mobile layout. Automated axe WCAG 2/2.1 A/AA checks found
no violations across Chat, Explorer, Architecture, Logs and Dashboard after ARIA
fixes. Views are lazy-loaded to avoid loading chart/graph libraries on chat startup.


## Final acceptance and cleanup

Features were developed, reviewed and merged independently:

| Feature | Merge on main |
| --- | --- |
| Live chat and isolated conversations | 0a6909f |
| Docker Compose startup | 9b13465 |
| E2E structured logs and W3C-correlated execution records | 167228e |
| Actual React Flow explorer, architecture and log inspection | c5a213c |
| Live SSE execution and measured Recharts monitoring | 6b70115 |

Final cleanup removes unused demo-era summary code, makes source/docs/diagrams
current, adds log-filter UI regression coverage, fixes active-conversation contrast,
and labels unavailable inspection data. API access timestamps use actual start
time; adapter failures are retained safely; interrupted operations never report
success; malformed/oversized backend telemetry cannot change tool results.

Recorded verification on the final implementation:

- 87 Python tests passed; Ruff lint/format checks passed.
- 19 frontend tests passed, with TypeScript, module-boundary and production-build
  checks. The removed three summary tests covered unused code; two real log-page
  tests were added. Runtime fixtures are absent.
- Go test, vet and race-enabled test suites passed for all packages.
- All three current service images were built from source, using temporary Cloud
  CA/proxy overrides outside the repository with TLS verification enabled. Serial
  builds/cache cleanup fit this Cloud's VFS disk limit. A clean default build
  without Cloud trust overrides was not tested here.
- Compose reported all three services healthy. The versioned smoke script passed
  SPA/proxy/validation, real Gemini chat/history/delete and actual live SSE/tool/
  Go/provider correlation, trace parentage, logs, measured metrics and health.
- Real-browser production checks passed live identity/start/completion, Gemini
  tools, matching measured chart data, browser logs and 390px mobile layout.
- Automated axe WCAG 2/2.1 A/AA audit reported no violations on populated Chat,
  Flow, Architecture, Logs and Dashboard after the selected-text contrast fix.
  Keyboard/desktop/mobile smoke checks supplement it; no full certification is
  claimed.
- Final container CLI checked real Gemini response, history, reset, metrics and
  exit. Credential scans found no configured key in tracked source/frontend assets
  or CLI output. Image source/asset hashes were compared with verified workspace
  files. Provider availability remains network/account dependent.

The supported startup command is docker compose up --build -d after configuring
the server-side environment. Costs/Gemini readiness are explicitly unavailable;
sessions and diagnostics are process-local and disappear at expiry/deletion/restart.
Authentication/public deployment, durable databases, OTLP infrastructure, MCP,
LangGraph, RAG and multiple agents remain outside this developer-console scope.
