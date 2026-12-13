# Agentic Data Orchestrator

A local developer console for learning agentic AI end to end. A Python Gemini
agent selects approved weather/currency tools, a Go backend retrieves and validates
real data, and a React console exposes conversations and actual execution records.
The terminal CLI remains supported.

## Start the complete application

Requirements: Docker with Compose v2, internet access and a Gemini key/model
available to your account. Copy `.env.example` to `.env` and set your server key.

```sh
docker compose up --build -d
```

Open http://localhost:3000. Set WEB_PORT to choose another host port. Only the
frontend is published, bound to loopback; nginx proxies `/api/` to one agent worker.
Go and Python communicate over the Compose network. Only Python receives the key.
See [startup, health checks and Cloud build limitations](docs/local-startup.md).

## Implemented console

- Live Gemini chat with Markdown, server history, isolated conversation sessions,
  new/delete conversation, safe failures and reported latency/model/token/tool metrics.
- Sage & Calm theme, reusable UI, desktop/mobile collapsible navigation, semantic
  controls, keyboard navigation and lazy-loaded feature views.
- Flow and Logs actions on each recorded user turn, including failed turns.
- React Flow graphs built from actual instrumented span IDs and parent links,
  measured timelines, selectable tool/HTTP inspection and redacted JSON export.
- Structured browser/API/CLI/model/tool/Go/provider logs with W3C trace correlation,
  service/level/trace/time filters, bounded paging and redacted exports.
- Live fetch/SSE identity and operation starts/completions, with bounded workers,
  queue overflow reporting and safe reconnect/recovery guidance.
- Recharts dashboard of retained measurements: counts, success/error rate, active
  turns, p50/p95 latency, model/tool operations and nullable reported token totals.
- Actual agent/Go liveness probes. Gemini health and costs are explicitly unavailable;
  the console never fabricates model reasoning, logs, metrics or execution paths.

## Architecture

One repository, three modular applications. React owns presentation; Python owns
conversation state, bounded manual function calling, validation and tool dispatch;
Go owns deterministic provider retrieval and normalization. CLI and FastAPI share
copy-on-write conversation execution with rollback on failure. Approved tools are
`get_current_weather` and `convert_currency`; arbitrary execution is disallowed.

[System diagram](docs/diagrams/architecture.mmd) ·
[Turn sequence](docs/diagrams/rest-api-sequence.mmd) ·
[Execution tracing](docs/diagrams/execution-tracing.mmd) ·
[Frontend modules](docs/diagrams/frontend-modules.mmd)

```text
frontend/   React + TypeScript + Vite + Tailwind, Lucide, React Flow, Recharts
agent/      Python/FastAPI, Gemini SDK, HTTPX, Pydantic, pytest, Ruff, uv
backend/    Go standard-library HTTP server, Open-Meteo and Frankfurter clients
```

No database, microservices, MCP, LangGraph, RAG, multi-agent runtime or external
telemetry stack is introduced for this console.

## Local development and CLI

Use the Go version in backend/go.mod, Python 3.12+, uv and Node 22.12+.
Run each command from its service directory in separate terminals:

```sh
# backend/
LISTEN_ADDR=127.0.0.1:8090 go run ./cmd/server

# agent/ — configure GEMINI_API_KEY and GEMINI_MODEL in the server environment
uv sync --locked
BACKEND_BASE_URL=http://127.0.0.1:8090 uv run uvicorn app.api:app --host 127.0.0.1 --port 8010 --workers 1

# frontend/
npm ci
npm run dev
```

The Vite proxy defaults to agent port 8010; AGENT_API_URL overrides it. The Go
server defaults to 127.0.0.1:8080; LISTEN_ADDR supports other addresses. Cloud
system ports can conflict with 8080, so development instructions use 8090.

From agent/, `uv run python -m app.main` runs the CLI. `history`, `reset` and
`exit` retain their existing behavior. Python loads agent/.env when run from that
directory; root .env is Compose configuration. Never put the key in frontend code.
Use a model available to your account; gemini-3.5-flash-lite was verified locally.

## APIs and limits

See [Go service contracts](backend/README.md), [agent API contracts](docs/agent-rest-api.md) and
[observability/retention semantics](docs/observability.md).

Go provides GET `/health`, `/api/v1/locations`, `/api/v1/weather` and
`/api/v1/currency`. It normalizes Open-Meteo and Frankfurter responses, validates
inputs, bounds HTTP requests and preserves attribution and data timestamps.

Sessions: at most 32 per process, 50 recorded turns each, 30-minute idle TTL and
4,000 message characters. Per-session serialization has a five-second lock wait.
Manual model execution has a three-tool-invocation budget; SDK automatic execution
is disabled. Requests use bounded timeouts and one model attempt. Browser GETs
retry at most once on transport failure; chat POSTs never retry automatically.

Diagnostics: 256 traces, 128 operations each, 30-minute retention, 512 access events,
four live worker slots and a 256-frame queue. Missing/partial data is explicit.
Metrics describe retained operations, not lifetime traffic. Nested durations overlap;
provider spans measure time to response headers. Reasoning and raw provider SDK
payloads are never exposed. The JSON inspector uses allowlisted redaction.

Everything is process-local and lost on restart. Session deletion removes its
retained trace records. A disconnected browser can leave a completed server turn;
refresh history before resubmitting. This is a local single-user development tool,
without authentication or durable ownership isolation. Do not publish it publicly.

## Verification and implementation history

```sh
# backend/
go test ./...
go vet ./...

# agent/
uv run python -m pytest -q
uv run ruff check .
uv run ruff format --check .

# frontend/
npm run check

# repository root, against a running Compose stack
python scripts/verify-compose.py --live
```

[Engineering rules](AGENTS.md) · [Acceptance checklist](docs/implementation-checklist.md) ·
[Milestone history and actual verification](PROGRESS.md) ·
[Console design and boundaries](docs/developer-console.md)
