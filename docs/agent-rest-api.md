# Agent REST API: implementation and acceptance

Baseline: `680116dc4ea7b12823b9879d839089848817b019` on `main`.
Status: implementation proposed; full local verification required before React or Docker.

## Setup

Check out `feature/agent-rest-api` and inspect the commit diff.
FastAPI and Uvicorn are declared in `pyproject.toml`. The lockfile and requirements export must be regenerated locally because the locked SDK was unavailable in the implementation environment. From `agent/`, run:

```bash
uv sync
uv export --no-dev --no-hashes --no-emit-project --output-file requirements.txt
uv run ruff format .
uv run ruff check .
uv run ruff format --check .
uv run python -m pytest -v
```

Commit the updated `uv.lock` and exported `requirements.txt` before merging the API branch. Review the dependency diff; do not upgrade unrelated dependencies intentionally. Use the existing `.env` settings and a valid Gemini API key.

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

The standalone API/session tests were exercised against a local environment with Python 3.13.5, FastAPI 0.128.2, Pydantic 2.13.5 and HTTPX 0.28.1: 18 passed. The repository's locked Gemini SDK and Go 1.27.4 toolchain were unavailable, so SDK-dependent tests, full regression checks and live provider checks are still required. Ruff was unavailable; format and lint locally as shown above. Do not advance to the frontend until all checks pass.
