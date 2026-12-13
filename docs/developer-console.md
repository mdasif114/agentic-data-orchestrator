# Agentic AI Developer Console

Status: REST API merged, automated checks pass; local live Gemini acceptance passed; see [REST API guide](agent-rest-api.md). Demo-only modular React foundation verified with tests, build and browser smoke; see [frontend guide](../frontend/README.md). No Compose configuration or distributed observability store exists yet.

## Goal

Build a local chat application that makes agentic AI engineering visible end to end. Preserve the existing Go and Python implementations and CLI. Keep infrastructure minimal and introduce features in small, testable milestones.

## Sage & Calm Minimalism

| Token | Value | Use |
| --- | --- | --- |
| Sage | #87A98C | Accent and diagram highlights |
| Forest sage | #355E48 | Primary controls and strong emphasis |
| Soft mint | #E3EDE3 | Selected surfaces |
| Warm ivory | #F7F8F3 | Background |
| Charcoal | #26352D | Main text |
| Muted olive | #65756A | Secondary text |

Use Inter and JetBrains Mono (logs and JSON), Lucide React icons, React + TypeScript + Vite, Tailwind CSS, React Flow for interactive graphs, and Recharts for metrics when needed. Support keyboard navigation, accessible contrast, status icons/text rather than colour alone, responsive collapsible panes and eventually dark mode. Verify contrast before finalising the palette. Keep dense technical information behind progressive disclosure.

## Product layout

| Section | Purpose |
| --- | --- |
| Chat | Conversations, Markdown responses, new chat, loading/errors, model, latency, token and tool counters |
| Execution Explorer | Inspect a specific user turn: overview, architecture, timeline, logs, LLM, tools, network, JSON, errors and metrics |
| Architecture | Static system diagram plus dynamic executed paths and selectable nodes |
| System Logs | Filter structured events by service, level, time and trace; copy/export sanitised records |
| Dashboard | Request counts, success/error rate, latency percentiles, tool/model usage, service health, configured cost estimates |

Each user message has Flow and Logs actions linked to its own trace, including failed turns. Open an inspector alongside chat or on a dedicated page; preserve the selected conversation and turn. Use actual recorded operations rather than a fixed animation. General chat and clarification may skip all tools; ambiguous weather may call geocoding but skip weather. Multiple model invocations and tool branches must be distinguishable. Show actual tool name, arguments, validation, results, HTTP routes/statuses, timestamps, durations, source/provider and known code location. Replay recorded events without re-execution. Never show private model reasoning, credentials, raw authorization headers or unredacted sensitive payloads.

## Architecture and ownership

* React renders chat and trace data; never contains Gemini credentials or calls the LLM directly.
* FastAPI provides the browser boundary and session ownership; the CLI remains an adapter to the same core service.
* Python owns conversation history, bounded model/tool loop, argument validation and response assembly.
* Go owns deterministic API data retrieval and validation: locations, current weather, currency.
* Gemini interprets language and requests tools. Python decides whether and how to execute allowlisted tools.
* Docker Compose eventually manages frontend (3000), agent (8000), and backend (8080 internally). Browser requests can use a frontend reverse proxy; no need to publish Go publicly. Go currently listens on 127.0.0.1:8080, so make its listen address configurable during containerisation. Set BACKEND_BASE_URL to http://backend:8080 in Compose. Keep Gemini credentials server-side via local environment. Start with `docker compose up --build -d` only after Compose exists; Docker Desktop and internet access are required.

[Current architecture](diagrams/architecture.mmd) · [Target architecture](diagrams/target-architecture.mmd) · [Current workflow](diagrams/agent-workflow.mmd) · [Planned browser sequence](diagrams/rest-api-sequence.mmd)

## Previous milestone: Agent REST API, Structured Responses and Trace Context

This is a merged implementation, not an accepted feature until all checks below pass. See [implementation and verification](agent-rest-api.md).

### Scope

1. Introduce typed turn result and usage metrics; remove metric printing from the core loop and retain equivalent CLI output. Preserve manual tool calling, batch rejection, call IDs and three-invocation budget.
2. Extract turn execution with snapshot/rollback so CLI and HTTP share behaviour. Reuse Gemini client with an explicit lifecycle.
3. Add FastAPI and Pydantic HTTP contracts using uv. Keep one process with bounded, expiring in-memory sessions; each session owns its chat history. Serialize turns and deletion per session; avoid blocking the event loop with the synchronous SDK. Reject unknown session IDs explicitly. No persistent database or distributed session store yet.
4. Generate server-side session/message/trace IDs and record per-turn outcome and timing. Return trace IDs on errors where a turn was created. Detailed distributed spans, central logs and SSE come later; do not pretend initial IDs are full distributed traces.
5. Use predictable error contracts, bounded input and session limits, local-only access by default, and CORS restricted to the known development origin if needed. No public deployment without authentication, ownership checks, rate limits and data retention controls.
6. Add mocked API/session tests and preserve existing unit tests.

### Proposed initial HTTP contracts

| Method | Route | Meaning |
| --- | --- | --- |
| GET | /health | Agent process health |
| POST | /api/chat | Create session when session_id is null or continue existing session |
| GET | /api/sessions | List local active sessions |
| GET | /api/sessions/{id} | Conversation history and associated message/trace IDs |
| DELETE | /api/sessions/{id} | Delete session and reset context |

Routes are design contracts subject to implementation review. The previous chat-history/reset route proposal is consolidated into session resources to avoid duplicate endpoints.

Example chat request:

```json
{"session_id": null, "message": "What is the weather in Dublin, Ireland?"}
```

Illustrative response (not captured from live execution):

```json
{
  "session_id": "session_uuid",
  "message_id": "turn_uuid",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "message": "Weather summary from the agent.",
  "metadata": {
    "model": "configured-model",
    "duration_ms": 1420,
    "input_tokens": 420,
    "thinking_tokens": 0,
    "output_tokens": 66,
    "model_calls": 2,
    "tool_calls": 1,
    "tool_budget": 3
  }
}
```

Token totals are aggregated over reported model responses; use null or an explicit completeness indicator for unavailable usage, rather than inventing counts. Error shape: code, message and trace_id when applicable. Distinguish invalid requests, missing sessions, upstream failure and timeout; do not return raw stack traces.

### Acceptance criteria

* Existing CLI still supports chat, reset, history, metrics and rollback.
* HTTP creates and continues conversations, lists and deletes sessions.
* Separate sessions cannot leak context; overlapping turns cannot corrupt history.
* General chat, clarification, weather and currency use the existing bounded loop.
* Failed turns restore prior context and return sanitised errors.
* Metrics and identifiers are returned structurally; no API keys in output or logs.
* API tests mock provider calls, cover failure, invalid input, session isolation and deletion.
* Run `uv run python -m pytest -v`, `uv run ruff check .`, `uv run ruff format --check .` from agent/ and `go test ./...` from backend/. Report actual outcomes.

## Current frontend foundation and later milestones

The React frontend is a modular monolith with one build and five independent features. App owns route composition and the demo workspace; shared code owns generic components and API-shaped contracts. Features cannot depend directly on one another. Each feature owns its styles. See [module diagram](diagrams/frontend-modules.mmd) and [frontend acceptance checklist](../frontend/README.md).

The first release is intentionally demo-only and has no real REST client, no distributed logs and no live execution graph. React Flow and Recharts are deferred until their data and interaction requirements are available. The project owner authorised UI foundation work independently of the unverified API gate; both milestones must pass their respective checks before live integration.

| Order | Milestone | Outcome |
| --- | --- | --- |
| 2 | React UI foundation (current) | Theme, routes, demo chat and inspector; verification pending |
| 3 | Interactive chat | Real REST calls, history, errors and trace links |
| 4 | Docker Compose | Single command startup, health checks and local networking |
| 5 | Structured observability | Python logging, Go slog, W3C Trace Context and OpenTelemetry |
| 6 | Execution Explorer | Per-turn actual graph, logs, payload inspector and waterfall |
| 7 | Live events and dashboard | SSE, node status and measured metrics |
| 8 | Advanced capabilities | MCP, LangGraph, RAG, human approval, evaluation and recovery |

### Trace design (planned)

Use session_id for conversation, message_id for a user turn, trace_id for a request execution, and span_id / parent_span_id for operation hierarchy. Propagate W3C traceparent across Python and Go HTTP requests. Instrument model calls, tool validation/execution, HTTP requests and external provider calls. Use timestamps and monotonic durations; parent and child spans can overlap, so do not sum nested durations as total latency.

Events include service, component, operation, status, timestamp, duration, identifiers and allowlisted attributes. Buffer logs/traces locally with size and retention limits; an explicit local ingestion/collector mechanism is needed for Go events to reach the console. Do not mount the Docker socket just to read logs. Missing instrumentation must show as unavailable, not fabricated. Later consider Jaeger, Prometheus and Grafana only when justified.

### Future observability API

| Method | Route |
| --- | --- |
| GET | /api/traces/{id} |
| GET | /api/traces/{id}/logs |
| GET | /api/traces/{id}/events (SSE) |
| GET | /api/logs |
| GET | /api/metrics |
| GET | /api/services/health |
| GET | /api/tools |

Use scoped access, bounded retention, pagination, sanitisation and trace export. Live events need a way to receive the trace ID before completion (for example a streaming submission or separate start endpoint); decide when implementing SSE. The initial synchronous API exposes completed results only.

## Handoff

In a new chat, ask: **Verify the REST API and modular React UI foundation, then start interactive chat integration. Check the latest repository and follow docs/developer-console.md and frontend/README.md.**

Do not start live API integration, Docker or advanced frameworks until the backend and demo UI acceptance criteria have been verified.

## Current increment: real REST client

The fixture workspace has been removed. Chat and conversations use the existing
FastAPI endpoints through a same-origin Vite proxy. GET retries are bounded to one
retry on transport failure; POST submissions never retry automatically. Read
frontend/README.md for ports, session lifetime and uncertainty handling. The
observability/explorer milestones still follow container startup.
