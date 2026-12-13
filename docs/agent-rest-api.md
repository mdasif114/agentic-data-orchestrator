# Agent REST API: implementation and acceptance

Baseline reviewed: `0f7c8a8` on `origin/main` (2026-12-13).
Status: local acceptance passed on 2026-12-13 with gemini-3.5-flash-lite; one transient upstream failure was observed and returned safely.
See [implementation checklist](implementation-checklist.md) for the current gate.

## Setup

FastAPI and Uvicorn are declared and locked. From `agent/`, run:

```bash
uv sync --locked
uv run python -m pytest -v
uv run ruff check .
uv run ruff format --check .
```

When intentionally changing dependencies, regenerate `uv.lock` with `uv lock`
and export with `uv export --locked --no-dev --no-hashes --no-emit-project --output-file requirements.txt`.
Do not upgrade unrelated packages. Configure a valid Gemini key and a model
available to your account using the existing server-side settings.

In another terminal, from `backend/`:

```bash
go test ./...
go run ./cmd/server
```

From `agent/`:

```bash
uv run uvicorn app.api:app --host 127.0.0.1 --port 8000 --workers 1
```

Open <http://127.0.0.1:8000/docs> for Swagger UI. The service requires the configured Gemini key at startup, but `/health` is only process liveness, not a provider availability check. The CLI remains available with `uv run python -m app.main`.

## Contracts

| Method | Route | Meaning |
| --- | --- | --- |
| GET | `/health` | Process liveness |
| POST | `/api/chat` | New session (`null`/omitted ID) or existing session |
| GET | `/api/sessions` | Active local session summaries |
| GET | `/api/sessions/{session_id}` | Public turn records and trace IDs |
| DELETE | `/api/sessions/{session_id}` | Delete session and history (204) |

Send `{"message":"My name is Asif.","session_id":null}` to `/api/chat`. Copy the returned UUID into a second request with `{"message":"What is my name?","session_id":"<returned UUID>"}`. Repeat without an ID to verify independent context. Use the history endpoint to inspect both successful and failed turns; only successful turns enter model history.

`metadata` contains configured model, elapsed milliseconds, token totals (null if any contributing value is missing), reported model calls, accepted tool calls, tool budget and a minimal ordered tool status summary. Rejected calls do not consume the tool budget. Tool results that contain errors are passed to Gemini as before; if it produces a valid final answer, the turn itself is successful. A model/orchestration failure rolls back history and yields a safe 502 or 504. Failed records contain duration, IDs and error but no invented metrics.

Validation errors return 422, missing or expired sessions 404, a full conversation 409, exhausted session capacity 429, and unexpected adapter errors 500. Errors use `code`, `message`, `session_id`, `message_id`, and `trace_id` (nullable when no turn exists).

## Current execution flow

See [current REST sequence](diagrams/agent-rest-api-current.mmd). FastAPI uses synchronous routes so the SDK does not block the event loop. Each session has a lock; the store lock is never held while waiting for it. Deletion and turns serialize, and queued access rechecks that the session still exists. Lock acquisition order is not a FIFO guarantee. The shared provider client is opened and closed by the application lifespan; each turn creates a working chat from copied, curated history. The CLI uses the same conversation service.

Defaults: 32 sessions, 50 recorded turns per session (including failures), 30 minutes idle TTL, 4,000 message characters. Expiry is lazy, checked on session access/list; active or queued sessions are pinned. One worker only. Sessions and trace records disappear at restart or deletion. Input size is a field limit, not a network request-body limit. These are local development choices, not a production security boundary.

`app.trace.current_trace()` exposes the immutable session/message/trace identity during a turn and resets it afterward, including errors. No spans, provider payload inspector, cross-service traceparent propagation, central log store, SSE, cost estimates, React or Docker are implemented here. The future console can already associate completed or failed turn records with a message. The detailed architecture must later be generated from actual instrumented operations, not inferred from summary counters.

## Acceptance gate

- Run all Python tests and Ruff checks with the repository's locked dependencies; do not report the milestone complete until green.
- Run all Go tests using the toolchain in `backend/go.mod`.
- Verify `/health`, general chat, missing-city clarification, weather and currency through the real service.
- Verify session continuation, session isolation, deletion, structured metrics and trace IDs in Swagger UI.
- Verify CLI chat, history, reset, metrics and rollback.
- Inspect logs and responses: no API keys, raw tool arguments or raw provider exception messages should be emitted by the application. Do not enable verbose SDK/HTTP logging with real credentials.
- Keep the API on loopback. Authentication, authorisation, CORS allowlisting, rate limiting, body size limits, retention and stronger resource bounds are required before exposing it beyond local development.

## Verification on 2026-12-13

- Python 3.12.14, repository-locked dependencies: 69 tests passed.
- `uv sync --locked`, Ruff lint and format checks passed (25 files).
- Lock/export repair added only FastAPI, Uvicorn and their missing dependencies;
  all previously locked package versions were retained.
- A running Uvicorn process passed HTTP checks for health, OpenAPI, Swagger page,
  empty sessions and invalid-message errors. This used a placeholder credential
  with no provider requests, so it does not verify Gemini connectivity.
- Mocked tests cover session lifecycle/isolation/concurrency/expiry, trace context,
  failures and rollback, bounded tools and CLI history/reset/metrics.
- Go 1.27.4: `go test ./...` and `go vet ./...` passed for all packages.
- Real Gemini HTTP checks passed: general chat, session memory and isolation,
  missing-city clarification, Dublin location selection followed by successful
  weather, currency conversion, history, trace/message IDs and deletion.
- Live CLI checks passed: model response, history, reset, metrics and exit.
  Failure rollback remains verified by deterministic tests.
- One currency request returned a sanitized 502 UPSTREAM_FAILURE; a separate
  bounded diagnostic request and a fresh HTTP acceptance request succeeded.
  Provider availability is not guaranteed by this acceptance run.
- Go `LISTEN_ADDR` now defaults to `127.0.0.1:8080` but supports an alternate
  address. Live tests used `127.0.0.1:8090` because Cloud reserves port 8080;
  the agent used the matching BACKEND_BASE_URL. No system service was stopped.

The API local acceptance gate passes. The selected branch contains a verified
independent demo frontend foundation; live browser integration, Docker, event
storage and distributed tracing remain later milestones.

Live Go HTTP smoke on 2026-12-13: health, Dublin locations, coordinate weather
and USD/EUR currency returned 200 using the real external data providers.
This verifies Go provider integration, not Gemini tool selection.
