# Agentic Data Orchestrator

A practical agentic AI application that interprets natural language requests, selects approved tools, calls deterministic data services and generates grounded responses.

The project combines a Go backend with a Python Gemini agent accessible through the terminal and a local FastAPI service. The agent has conversation memory and registered weather and currency tools. A browser-based Agentic AI Developer Console uses the Sage & Calm Minimalism theme and the FastAPI chat/session endpoints.

## Implemented functionality

- Go HTTP API for health checks, locations, weather and currency conversion.
- Open-Meteo geocoding and weather clients.
- Frankfurter exchange-rate client.
- Gemini chat session with in-process conversation history.
- Registered Gemini function tools for weather and currency operations.
- Manual, allowlisted tool execution with a maximum of three accepted tool invocations per user turn.
- Location ambiguity handling and explicit location selection.
- Argument and response validation in the Python tools.
- Structured backend errors, HTTP timeouts and connection error handling.
- CLI commands for reset and history, plus latency and token usage output.
- Unit tests for the Go API and Python agent.

## Business problem

Users often need information from different APIs but do not know which service to query, which parameters to supply or how to interpret the returned data. The orchestrator is intended to provide a single conversational interface that handles these decisions while keeping external data retrieval and validation in deterministic application code.

For example:

```text
User: How is the weather today?
Agent: Which city would you like the weather for?
User: Dublin
Agent: [Retrieves current weather through the Go backend and summarises it.]
```

The weather and currency flows are now integrated: Gemini calls approved Python tools, Python validates arguments and calls the Go API, and Gemini summarizes the returned structured data.

## Technology stack

| Component | Technology | Responsibility |
| --- | --- | --- |
| Backend | Go | External API integration, data validation and HTTP endpoints |
| Agent | Python 3.12 | Conversation management, tool selection and execution orchestration |
| LLM | Google Gemini | Intent interpretation, clarification and response generation |
| Model SDK | `google-genai` | Gemini API communication |
| Configuration | Pydantic, Pydantic Settings | Environment configuration and runtime validation |
| Agent HTTP client | HTTPX | Communication with Go backend tools |
| Package management | uv | Python environments and reproducible dependencies |
| Testing | pytest, Go testing | Unit and integration tests |
| Code quality | Ruff | Python linting and formatting |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS | Modular demo console; live REST integration planned |
| Workflow framework | LangGraph (future) | Explicit state and orchestration when justified |

An OpenAI implementation is retained in comments for learning purposes. Gemini is the active provider. Switching providers in the future will require updating the implementation, not just changing the model name.

## Architecture

```text
                      ┌────────────────────────┐
                      │ React / TypeScript UI  │  Demo foundation
                      └───────────┬────────────┘
                                  │
┌───────────────┐                 ▼
│ Terminal CLI  │──────► Python Agent ◄──────► Gemini API
└───────────────┘                 │
                                  │ HTTP / JSON
                                  ▼
                             Go Backend
                                  │
                                  ▼
                           External APIs
```

The current CLI remains supported. The browser calls FastAPI through a same-origin proxy, not the Gemini API or Go API directly. See [target architecture](docs/diagrams/target-architecture.mmd) and [REST API sequence](docs/diagrams/rest-api-sequence.mmd).

### Separation of responsibilities

- Gemini interprets requests, asks for missing information and selects registered tools.
- Python owns conversation state, tool dispatch, argument validation and backend HTTP calls.
- Go owns external API integrations and deterministic data processing.
- External services provide authoritative data such as current weather.
- React provides live chat, server history and isolated conversation sessions.

The LLM does not execute Go functions directly. It requests a named tool with arguments; Python validates and executes the request and returns the result to the LLM.

### Architecture and workflow diagrams

### System Architecture

[View System Architecture](docs/diagrams/architecture.mmd)

### Agent Workflow

[View Agent Workflow](docs/diagrams/agent-workflow.mmd)

### Weather API Sequence Diagram

[View Weather Sequence Diagram](docs/diagrams/weather-sequence.mmd)


## Current agent behaviour

- Natural language requests through a terminal CLI.
- Gemini client reused throughout the application session.
- Conversation history maintained using the Gemini SDK chat session.
- System instructions guide concise responses, clarification and avoidance of fabricated live data.
- Configurable model and credentials via environment variables.
- Registered `get_current_weather` and `convert_currency` tools.
- Manual Gemini function calling: SDK automatic execution disabled; Python enforces a three-invocation budget per turn, including invalid or failed invocations.
- Weather city-to-location resolution and clarification for ambiguous locations.
- Currency conversion through the Go `/api/v1/currency` route.
- HTTP timeout of 15 seconds and one request attempt in the current debugging configuration.
- Minimal thinking configuration to reduce reasoning overhead on supported models.
- Request latency and input, thinking and output token counts displayed in the CLI.
- Graceful exit on `Ctrl+C` or end of input.

### CLI commands

| Command | Description |
| --- | --- |
| `exit` | Close the application |
| `reset` | Create a fresh chat session and discard the current conversation context |
| `history` | Display conversation messages held by the current chat session |

Conversation memory is temporary. It is not persisted across process restarts. Reusing the HTTP client alone does not provide conversation memory.

## Repository structure

```text
agentic-data-orchestrator/
├── backend/                  # Existing Go backend
│   └── ...
├── agent/                    # Python Gemini agent
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py          # Environment settings
│   │   ├── main.py            # Terminal interaction
│   │   └── llm/
│   │       ├── __init__.py
│   │       └── client.py     # Gemini client and chat session
│   ├── test/
│   │   ├── test_config.py
│   │   └── test_llm_client.py
│   ├── tools/
│   │   ├── weather.py
│   │   └── currency.py
│   ├── .env                  # Local only; never commit
│   ├── pyproject.toml
│   └── uv.lock
├── frontend/                 # Modular React developer console
├── .gitignore
└── README.md
```

The Python test directory is named `test/`, as shown by the codebase.

## Local development

### Prerequisites

- Go toolchain compatible with the backend's `go.mod`.
- Python 3.12 (the selected project version).
- [uv](https://docs.astral.sh/uv/).
- Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
- Internet access for the hosted Gemini model and external APIs.

### Python agent setup

From the repository root:

```bash
cd agent
uv sync
```

Create `agent/.env` with the following configuration. Use your own API key; never paste credentials into source code.

```dotenv
GEMINI_API_KEY=your-api-key
GEMINI_MODEL=gemini-3.8-flash
BACKEND_BASE_URL=http://localhost:8080

# Optional OpenAI configuration, currently inactive
# OPENAI_API_KEY=
# OPENAI_MODEL=gpt-4.1-mini
```

Model availability depends on the API account and may change. The backend URL defaults to `http://localhost:8080`.

Run the agent:

```bash
uv run python -m app.main
```

Example of the currently supported interaction:

```text
Agentic Data Orchestrator
Gemini model: gemini-3.8-flash
Commands: exit, reset, history

You: My name is Asif.
Agent: Hello Asif!

You: What is my name?
Agent: Your name is Asif.

You: reset
Conversation reset.

You: What is my name?
Agent: I don't know your name yet.
```

The actual model output and timing may vary.

### Backend

From the repository root:

```bash
cd backend
go test ./...
```

Run the Go API:

```bash
cd backend
go run ./cmd/server
```

The server listens on `127.0.0.1:8080`.

### Tests and code quality

From `agent/`:

```bash
uv run python -m pytest -v
uv run ruff check .
uv run ruff format --check .
```

To apply formatting:

```bash
uv run ruff format .
```

Previous local verification is recorded in PROGRESS.md; rerun both suites after pulling changes. Unit tests mock provider and backend HTTP dependencies where appropriate.

## Configuration and security

This project uses a local `.env` file and documents the required variables here instead of maintaining a separate `.env.example`.

Recommended root `.gitignore` entries:

```gitignore
agent/.env
.env.*
.venv/
__pycache__/
*.pyc
.pytest_cache/
.ruff_cache/
node_modules/
dist/
```

Commit `pyproject.toml`, `uv.lock`, `go.mod` and `go.sum` (when present). Never commit API keys, virtual environments or credentials. Pydantic's `SecretStr` masks secrets in ordinary representations but is not a substitute for secure secret storage.

Tool execution uses an explicit allowlist, validates model-generated arguments and applies bounded timeouts. The model does not receive unrestricted access to arbitrary backend URLs or executable code.

## Native function calling

Gemini has two registered Python functions:

| Function | Required data | Go route |
| --- | --- | --- |
| `get_current_weather` | City; optional country and selected location ID | `/api/v1/locations`, then `/api/v1/weather` |
| `convert_currency` | Source currency, target currency and amount | `/api/v1/currency` |

Tool implementations validate model-generated arguments, normalize codes, call only approved backend routes, validate response structure and return structured success or error dictionaries. Weather ambiguity is returned to Gemini as candidates for user selection rather than resolved automatically.

## Observability and performance

During local development, the CLI prints request duration and reported token counts. Example observations:

| Observation | Response time |
| --- | ---: |
| Gemini 3.6 Flash, identity question | 13.11 s |
| Gemini 3.5 Flash Lite, weather question | 1.04 s |
| Gemini 3.5 Flash Lite, memory retrieval | 0.63 s |
| Gemini 3.5 Flash Lite, after reset | 0.65 s |

These measurements were taken using different prompts and are not a controlled benchmark or a performance guarantee. Future agent latency will also include tool execution and additional model calls.

## Roadmap

| Milestone | Status |
| --- | --- |
| Go weather integration | Developed in earlier milestones |
| Python project configuration | Implemented |
| Gemini connectivity | Verified interactively |
| Client reuse, latency and token monitoring | Implemented |
| Conversation memory and reset | Verified interactively |
| Currency conversion integration | Implemented |
| Native function calling and Go integration | Implemented |
| Runtime tool validation and bounded agent loop | Implemented |
| Agent REST API, structured responses and trace context | Local API acceptance passed |
| React Sage & Calm chat console | Live chat and isolated sessions implemented |
| Docker Compose local startup | Planned |
| Structured logs, distributed tracing and execution explorer | Planned |
| Live execution events and dashboard | Planned |
| MCP, LangGraph, RAG and evaluations | Future learning milestones |

## Next milestone and developer console

**Current implementation milestone: Modular React UI Foundation.** The REST API locked Python checks (69 tests), Go tests/vet and HTTP smoke checks pass; live Gemini API/CLI checks now pass with server-side credentials. The frontend foundation uses demo data only. See [frontend setup and acceptance](frontend/README.md), [module boundaries](docs/diagrams/frontend-modules.mmd) and [REST API verification](docs/agent-rest-api.md). Docker Compose and distributed tracing remain planned.

* [Implementation checklist](docs/implementation-checklist.md)
* [Engineering workflow](AGENTS.md)
* [Developer console design, roadmap and API contracts](docs/developer-console.md)
* [Current agent workflow](docs/diagrams/agent-workflow.mmd)
* [Target system architecture](docs/diagrams/target-architecture.mmd)
* [Planned browser request sequence](docs/diagrams/rest-api-sequence.mmd)
* [Progress and previous verification](PROGRESS.md)

The console will include Chat, Execution Explorer, Architecture, System Logs and Dashboard. Each user turn will link to its own recorded trace and logs. Architecture views must reflect actual executed operations, including skipped tools, clarification, errors and repeated model calls. The initial local release will keep sessions in memory and use a single agent process.

Docker Compose will eventually start React, Python and Go together with `docker compose up --build -d`. This is a target command, not a working command yet. The Go server currently binds to loopback; container networking requires a configurable listen address.

## Engineering principles

Keep business logic deterministic wherever possible. Use the LLM for interpreting natural language and choosing tools, not for inventing data. Introduce frameworks, persistent memory, databases and additional services only when requirements justify them.

The project follows an incremental development cycle: design, implement, test, evaluate and improve.

The Go server accepts `LISTEN_ADDR` (default `127.0.0.1:8080`). For a local
port conflict, run it with `LISTEN_ADDR=127.0.0.1:8090` and configure
`BACKEND_BASE_URL=http://127.0.0.1:8090` for the agent.

## Complete local startup

See [local startup](docs/local-startup.md). Configure the root `.env` from
`.env.example`, then run `docker compose up --build -d` and open
http://localhost:3000. Only the agent receives Gemini credentials.

Execution instrumentation and log/trace API limits are documented in
[observability](docs/observability.md). Paths reflect recorded operations only.
