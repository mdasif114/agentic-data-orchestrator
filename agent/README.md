# Agent Service

This directory contains the Python LLM component of the project. It currently
runs as a terminal application: it reads a prompt, sends it to Google's Gemini
API, and prints the generated text. It does **not** currently have a web
frontend, an HTTP server, conversation history, or tool/function calling.

The Go API is a separate service in `backend/`. It provides location, weather,
and currency endpoints, but the current Python agent does not call them yet.
In particular, `BACKEND_BASE_URL` is configured in `app/config.py` but is not
currently used by the agent.

## Current request flow

```text
Terminal user
    │ types a prompt
    ▼
agent/app/main.py
    │ calls generate_response(client, prompt)
    ▼
agent/app/llm/client.py
    │ sends prompt + selected model to Gemini
    │ authenticates with GEMINI_API_KEY
    ▼
Google Gemini API
    │ returns generated text
    ▼
Terminal user
```

1. `app/main.py` reads one line of input. Empty input is ignored, and `exit`
   stops the application.
2. `create_client()` checks for `GEMINI_API_KEY` and builds the Google Gen AI
   client. The key is passed to the SDK as an authentication credential; it is
   not included in the prompt.
3. `generate_response()` sends the current prompt as `contents` to the model
   named by `GEMINI_MODEL`. It requests minimal thinking and prints token usage
   metadata when the provider supplies it.
4. The agent prints the returned text and waits for another prompt.

Each call sends only the latest prompt. The model has no conversation memory
in this implementation. The model generates text only; it is not currently
connected to the Go API as a set of tools and does not execute backend
operations.

## Configuration and API key

Create `agent/.env` locally:

```dotenv
GEMINI_API_KEY=replace-with-your-own-key
GEMINI_MODEL=gemini-3.8-flash
BACKEND_BASE_URL=http://localhost:8080
```

`GEMINI_API_KEY` is required. `GEMINI_MODEL` and `BACKEND_BASE_URL` have
defaults in `app/config.py`; the backend URL is reserved for integration and
has no effect until code uses it. You can also set these values as environment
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

It listens on `http://127.0.0.1:8080`. Starting it does not make the current
CLI agent call it; that connection must first be implemented.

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

## Adding a frontend and connecting the services

There is no frontend in this repository yet. When adding one, keep the Gemini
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
   and HTTP route can use it. Add conversation identifiers/history explicitly
   if multi-turn conversations are needed; the current model request is
   stateless.
3. Implement Gemini function/tool declarations for the supported operations.
   The model should choose a tool and supply arguments, but the Python service
   should validate those arguments and execute the call itself. Do not treat
   arbitrary model output as executable code.
4. Use `settings.backend_base_url` in a server-side HTTP client to call the Go
   endpoints. Handle timeouts, non-2xx responses, and the backend's JSON error
   shape. For weather-by-city flows, call locations first, resolve ambiguity
   if several locations match, then call weather with the selected
   coordinates. Currency conversion can be requested independently.
5. Send the tool result back to Gemini as a tool result, then return the
   model's final response to the browser. Do not expose the Gemini key or
   internal provider credentials to the browser.
6. Add tests for the HTTP route, tool argument validation, backend client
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
  `uv run pytest`.
- If you use the Go data APIs, start `backend/` and set
  `BACKEND_BASE_URL` to the reachable backend address. Implement the Python
  backend client/tool flow described above; setting the URL alone is not
  sufficient.
- If adding a frontend, configure its URL and the agent service's CORS and
  authentication policy. Keep all provider keys on the server.
- Review provider terms, quotas, model availability, and deployment costs.
- Keep personal configuration and credentials out of commits. Use a sanitized
  example file for documenting variable names.
