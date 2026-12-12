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

## Next milestone: Agent REST API and frontend

The FastAPI service is implemented for local use, pending acceptance tests. There is no frontend yet. See the [REST API guide](../docs/agent-rest-api.md) and [developer console design](../docs/developer-console.md). When adding the browser console, keep the Gemini
key on the server:

```text
Browser UI
    │ POST user message to your agent endpoint
    ▼
Agent HTTP service (Python)
    ├── sends prompt to Gemini using server-side GEMINI_API_KEY
    ├── exposes approved backend operations as model tools
    └── calls Go API when the model requests a tool
             │
             ▼
       Go API (backend/)
             │ calls Open-Meteo / Frankfurter
             ▼
       structured JSON result
             │ returned to the agent for a final model response
             ▼
Browser UI displays the agent's response
```

To implement that design:

1. Add an HTTP API to the Python service (for example with FastAPI). Define a
   request/response schema for messages and return structured errors. The
   browser should call this service rather than Gemini directly.
2. Move the current prompt handling into a service function so both the CLI
   and HTTP route can use it. Add isolated in-memory sessions, per-session concurrency control and trace identifiers. Persisting sessions is a later milestone.
3. Reuse the registered Gemini tools and keep argument validation in Python.
   Do not treat arbitrary model output as executable code.
4. Reuse `settings.backend_base_url` and the existing weather/currency tool
   implementations. Preserve backend error handling and tool timeouts.
5. Send the tool result back to Gemini as a tool result, then return the
   model's final response to the browser. Do not expose the Gemini key or
   internal provider credentials to the browser.
6. Return typed execution metrics instead of printing from core execution; preserve CLI output via its adapter. Add tests for the HTTP route, tool argument validation, backend client
   success/error/timeout handling, and multi-turn behavior if implemented.
   Configure CORS and authentication appropriate to the deployment before
   exposing the service publicly.

The frontend should render the response and collect user input; it should not
hold the Gemini key or call private provider APIs. The agent service is the
trust boundary that authenticates with the LLM provider, decides whether a
backend tool is appropriate, validates tool arguments, calls the backend, and
formats the result.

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
