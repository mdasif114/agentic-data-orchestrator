# Agent Service

This directory contains the Python LLM component of the project. It runs as a
terminal application or local HTTP API, maintains isolated in-process conversation state and executes
registered weather and currency tools against the Go API.

The Go API in `backend/` provides location, weather and currency endpoints.
Python calls those endpoints through `httpx` only after Gemini selects an
approved tool and Python validates its arguments.

## Current request flow

```text
Terminal user
    │ types a prompt
    ▼
agent/app/main.py
    │ calls generate_response(chat, prompt)
    ▼
agent/app/llm/client.py
    │ sends prompt + selected model to Gemini
    │ authenticates with GEMINI_API_KEY
    ▼
Google Gemini API
    │ requests a registered tool when needed
    ▼
Python tool: weather or currency
    │ validates arguments and calls Go HTTP API
    ▼
Go API
    │ calls Open-Meteo or Frankfurter
    ▼
Python tool
    │ returns structured result to Gemini
    ▼
Gemini
    │ generates grounded text
    ▼
Terminal user
```

1. `app/main.py` reads one line of input. Empty input is ignored; `exit` stops
   the application. `reset` creates a new chat and `history` prints the chat
   history.
2. `create_client()` checks for `GEMINI_API_KEY` and builds the Google Gen AI
   client. The key is passed to the SDK as an authentication credential; it is
   not included in the prompt.
3. `Conversation.run()` creates a working chat from the last committed history.
   `generate_response()` returns typed results and reported token usage; the CLI
   prints the metrics while the HTTP API returns JSON.
4. Registered functions `get_current_weather` and `convert_currency` are
   available to Gemini. SDK automatic function calling is disabled. Python manually executes up to
   three accepted tool invocations per turn, including invalid or failed calls.
   The registry binds arguments before execution. If a batch exceeds the
   remaining budget, the entire batch is rejected; subsequent model calls have
   tools disabled.
5. The tools validate inputs and responses, call the Go API and return
   structured success or error dictionaries.
6. Both adapters share copy-on-write history and commit only successful turns.
   The CLI displays the structured metrics and latency; the API records a turn
   summary with session, message and trace IDs.

Conversation memory lasts only for the process. It is reset with `reset` or
discarded when the process exits.

## Configuration and API key

Create `agent/.env` locally:

```dotenv
GEMINI_API_KEY=replace-with-your-own-key
GEMINI_MODEL=gemini-3.8-flash
BACKEND_BASE_URL=http://localhost:8080
```

`GEMINI_API_KEY` is required. `GEMINI_MODEL` and `BACKEND_BASE_URL` have
defaults in `app/config.py`. You can also set these values as environment
variables. Pydantic Settings loads the `.env` file from the current working
directory, so run the application from `agent/`.

Get a key from the model provider for your own account. Never commit `.env`,
put the key in frontend code, return it in an API response, or log it. For a
deployed app, store it in the server's secret manager/environment. If a key is
exposed, revoke it with the provider and replace it.

## Running locally

Prerequisites: Python 3.12 or newer and `uv`.

From the repository root:

```bash
cd agent
uv sync
uv run python -m app.main
```

The Go service can be run separately from the repository root:

```bash
cd backend
go run ./cmd/server
```

It listens on `http://127.0.0.1:8080`. The weather and currency tools connect
to it when Gemini invokes them.

## Go backend API

The Go HTTP server exposes these `GET` routes:

| Route | Query parameters | Purpose |
|---|---|---|
| `/health` | None | Health check |
| `/api/v1/locations` | `city` (required), `country` (optional, 2-letter code) | Search locations and get coordinates |
| `/api/v1/weather` | `lat`, `lon` | Retrieve weather for coordinates |
| `/api/v1/currency` | `from`, `to`, `amount` | Convert an amount between currencies |

Example requests:

```bash
curl 'http://localhost:8080/api/v1/locations?city=Dublin&country=IE'
curl 'http://localhost:8080/api/v1/weather?lat=53.3498&lon=-6.2603'
curl 'http://localhost:8080/api/v1/currency?from=USD&to=EUR&amount=25'
```

Successful responses are JSON application models. Errors are JSON objects
with `code` and `message` fields. The backend currently obtains weather and
geocoding data from Open-Meteo and exchange-rate data from Frankfurter; those
clients do not require provider API keys in the current implementation.

## REST API and next milestone

Run `uv run uvicorn app.api:app --host 127.0.0.1 --port 8000 --workers 1`
from `agent/`. The API implements chat and in-memory session listing, detail and
deletion. It shares the conversation service with the CLI and returns typed
metrics and trace identities. See the [REST API guide](../docs/agent-rest-api.md)
for contracts, limits, errors and acceptance results.

The locked Python suite passes (69 tests), along with lint and formatting.
Live API and CLI acceptance passed on 2026-12-13; see the REST guide for results and transient provider failures. The selected feature branch includes a demo-only frontend foundation. Follow the [implementation checklist](../docs/implementation-checklist.md)
and [console design](../docs/developer-console.md) after the API gate passes.
Keep the Gemini key exclusively on the server.

## Checklist when cloning or adapting this agent

- Create a provider API key in your own account and set `GEMINI_API_KEY`
  locally or in your deployment's secret store. Do not reuse another
  developer's key.
- Choose a model available to your account and set `GEMINI_MODEL` if the
  default is not suitable.
- Install the Python dependencies with `uv sync`; run tests with
  `uv run python -m pytest -q`.
- If you use the Go data APIs, start `backend/` and set
  `BACKEND_BASE_URL` to the reachable backend address.
- If adding a frontend, configure its URL and the agent service's CORS and
  authentication policy. Keep all provider keys on the server.
- Review provider terms, quotas, model availability, and deployment costs.
- Keep personal configuration and credentials out of commits. Use a sanitized
  example file for documenting variable names.

The Go server accepts `LISTEN_ADDR` (default `127.0.0.1:8080`). For a local
port conflict, run it with `LISTEN_ADDR=127.0.0.1:8090` and configure
`BACKEND_BASE_URL=http://127.0.0.1:8090` for the agent.

Docker runs this application with one Uvicorn worker on internal port 8010,
BACKEND_BASE_URL=http://backend:8080 and a server-only key. See
[Compose startup](../docs/local-startup.md). Health checks indicate process
liveness, not upstream Gemini availability.

The API and CLI now record actual operation spans and safe JSON logs. See
[observability](../docs/observability.md) for trace/log endpoints, redaction and
bounded in-memory retention. Model prompts and private reasoning are excluded.
