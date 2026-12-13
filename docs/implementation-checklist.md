# Developer console implementation checklist

Original main baseline reviewed: `0f7c8a8` (`origin/main`), clean checkout on 2026-12-13.
Reviewed root and service documentation, diagram sources, backend handlers/clients,
Python adapters, conversation service, model loop, tools and tests.

## 1. REST API acceptance — local checks passed

- [x] Inspect latest remote revision and existing API/session implementation.
- [x] Run baseline Python suite: 69 passed.
- [x] Regenerate missing FastAPI/Uvicorn lock entries and requirements export;
      existing locked package versions unchanged.
- [x] Resolve lint/format failures and rerun locked Python checks.
- [x] Run Go regression suite using Go 1.27.4.
- [x] Exercise HTTP health and OpenAPI contracts over a running server.
- [x] Verify real Gemini general chat, clarification, weather and currency.
- [x] Verify live session lifecycle and CLI behavior with configured credentials.

Python: 69 passed; Ruff lint/format passed; Go 1.27.4: all packages passed
`go test ./...` and `go vet ./...`. Live Uvicorn health/OpenAPI/validation
smoke passed with a placeholder key and no model calls.

Live acceptance passed with the server-side configured model gemini-3.5-flash-lite:
general chat, memory/isolation, clarification, explicit Dublin selection/weather,
currency, session history/deletion, trace IDs and CLI history/reset/metrics/exit.
One transient currency failure returned a safe 502; fresh bounded checks passed.
See docs/agent-rest-api.md for the practical limits of this verification.

## Subsequent milestones

- [x] 2. Existing React/TypeScript/Vite demo foundation verified: lockfile,
      12 tests, typecheck, boundary guard, build and Chromium smoke checks.
- [ ] 3. Sage responsive theme and mobile navigation verified; full keyboard,
      accessibility audit and desktop sidebar collapse remain to complete.
- [x] 4. Real FastAPI chat, isolated sessions/history, Markdown, honest metrics,
      per-message Flow/Logs links and error handling.
- [x] 5. Compose single-command build/start, health checks, private service network,
      configurable binding and server-side credentials.
- [x] 6. Structured Python/Go logging, W3C propagation, actual spans, secret
      redaction, bounded local retention and explicit Go event ingestion.
- [x] 7. Event-derived React Flow architecture, timeline, tool and JSON inspection.
- [ ] 8. Live execution delivery and Recharts dashboards of measured metrics.

Each milestone requires significant-module tests, acceptance results, accurate
service docs and diagrams, and a descriptive incremental commit.

## Selected feature branch

The user selected `feature/react-developer-console` at `6e85b06`. It already
contains a modular React demo foundation. Preserve and verify that work before
real REST integration. Its fixture metrics are illustrative and must never be
reported as real monitoring. Root docs record the earlier owner-authorised
independent foundation work. No frontend packages were previously locked.

Headless Chromium and desktop/mobile screenshot review passed for the existing
demo foundation. This does not certify real monitoring or live browser chat.
