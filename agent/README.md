# Python agent

Python owns isolated conversation history, manual Gemini tool orchestration,
validation, structured turn results and local diagnostics. The CLI and FastAPI
share `Conversation.run`: copy committed history, run a bounded working chat,
commit only success and discard failed mutations. The provider client is reused.

## Configuration and start

From this directory:

```sh
uv sync --locked
uv run python -m app.main
# or HTTP, one worker only:
uv run uvicorn app.api:app --host 127.0.0.1 --port 8010 --workers 1
```

Set GEMINI_API_KEY and an available GEMINI_MODEL in server environment or agent/.env.
The model configured for local verification was gemini-3.5-flash-lite. Set
BACKEND_BASE_URL=http://127.0.0.1:8090 when running Go on an alternate local port.
In Compose the agent uses http://backend:8080 and receives the key exclusively.
Root .env configures Compose, not this directory's standalone process.

CLI commands: history, reset, exit. EOF/Ctrl+C exit cleanly. The CLI prints reported
usage/tool metrics and latency; shared execution also emits safe structured logs.
No conversation state persists across restart.

## Modules

- app/llm/client.py: provider configuration and bounded manual function loop.
- app/turn.py: provider-independent contracts and copy-on-write conversation state.
- app/sessions.py: bounded in-memory sessions, serialization, expiry and turn records.
- app/api.py: HTTP schemas, errors, lifecycle and resource routes.
- app/streaming.py: bounded worker/queue fetch-SSE adapter; no new agent framework.
- app/observability.py: trace scope, redaction, actual operations and bounded retention.
- app/metrics.py: measurements derived only from retained records and health probes.
- tools/: approved registry, signature/argument checks and deterministic Go requests.

Tools validate model arguments, call only approved backend routes, validate JSON
and return structured results. Weather ambiguity requires explicit selection;
currency codes/amounts are checked. SDK automatic tool execution is disabled.
The three-invocation budget includes invalid/failed accepted requests. Oversized
batches are rejected and a tool-disabled final response is requested.

## API, events and security

[API guide](../docs/agent-rest-api.md) · [Observability](../docs/observability.md)

Health is liveness, not a provider availability promise. Errors never expose raw
provider exceptions, request bodies or credentials. A stream disconnect does not
cancel or replay a turn; recover through history. One worker only: state is bounded,
process-local, unauthenticated and intended for local development.

```sh
uv run python -m pytest -q
uv run ruff check .
uv run ruff format --check .
```

Use uv.lock for reproducible dependencies. After intentional dependency changes,
export requirements with `uv export --locked --no-dev --no-hashes --no-emit-project
--output-file requirements.txt`. Do not upgrade unrelated packages.
