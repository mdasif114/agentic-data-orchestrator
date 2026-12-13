# Engineering guide

## Architecture and ownership

Keep one repository with `backend/` (Go), `agent/` (Python) and `frontend/`
(React/TypeScript). Each application is a modular monolith.
Go owns deterministic provider integration; Python owns orchestration, validation,
sessions and model calls; React owns presentation. The CLI and HTTP adapters use
the same conversation service. Keep business logic independent of transports.
Preserve the existing backend routes, tools, bounded loop and terminal commands.
Do not add MCP, LangGraph, RAG, persistent databases, multiple agents or
microservices during the developer console implementation.

## Coding conventions

Use idiomatic Go, Python and TypeScript with explicit contracts and small modules.
Use standard libraries and existing dependencies where practical. Do not upgrade
unrelated dependencies. Commit reproducible lockfiles. Keep credentials exclusively
on the server; never log prompts, credentials, authorization headers or raw provider
errors. Use allowlisted diagnostic attributes and redact inspection payloads.
Preserve unknown metrics as unavailable. Graphs must derive from recorded events.
Use timeouts and bounded retries; never retry a chat submission blindly.
Serialize turns per session; failed turns must not commit conversation history.

Frontend features belong in separate chat, conversations, architecture, execution,
logs and dashboard modules. Shared UI, hooks, types, clients and theme belong outside
features. Use the Sage palette in docs/developer-console.md; support keyboard
navigation, semantic controls, readable contrast and responsive layouts.

## Implementation workflow

1. Inspect Git status and remote revision, preserve existing edits, read code and
   documentation before changing behavior.
2. Maintain docs/implementation-checklist.md from observed repository state.
3. Follow the roadmap in order. Complete tests and acceptance checks before the
   next milestone. Record blocked checks honestly; mocks do not verify providers.
4. Test significant modules, failure paths, concurrency and session isolation.
5. Update README.md, PROGRESS.md, service guides and Mermaid diagrams alongside
   each milestone. Separate implemented, verified and planned capabilities.
6. Make descriptive incremental commits. Never commit secrets or build artifacts.

## Verification commands

From `agent/`:

```sh
uv sync --locked
uv run python -m pytest -v
uv run ruff check .
uv run ruff format --check .
uv export --locked --no-dev --no-hashes --no-emit-project --output-file requirements.txt
```

From `backend/`, with the Go toolchain declared in go.mod:

```sh
go test ./...
go vet ./...
```

From `frontend/`:

```sh
npm ci
npm run check
```

Compose checks: `docker compose up --build -d --wait`,
`python scripts/verify-compose.py` (add `--live` for one model-backed turn), and
`docker compose ps`. Do not claim a build or end-to-end startup passed without running it.

## Acceptance criteria

The API milestone requires passing locked Python tests/lint/format, Go regression
tests, real service chat/clarification/weather/currency checks, session lifecycle,
trace IDs, structured errors, and CLI history/reset/rollback. See
`docs/agent-rest-api.md`. Keep the API local and single-worker.
The console uses real REST/SSE operations. Runtime fixtures must not be added.
Continue feature-by-feature: review/test on a feature branch, merge to main, then
branch from updated main for the next feature when the user has authorized merges.

Later milestones require tested UI session isolation and API failure handling,
server-only Gemini credentials, healthy Compose networking, actual correlated
execution events, bounded retention and measured dashboards. Never fabricate data
or mark unverified functionality complete.
