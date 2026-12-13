# Agentic AI Developer Console

The developer-console roadmap is implemented in one repository with independent
Go, Python and React applications. Modules within each application remain a
modular monolith; there is one static frontend build and one agent worker.

## Sage & Calm Minimalism

| Token | Value | Use |
| --- | --- | --- |
| Sage | #87A98C | Accent |
| Forest | #355E48 | Controls, emphasis and graphs |
| Soft mint | #E3EDE3 | Selected surfaces |
| Warm ivory | #F7F8F3 | Background |
| Charcoal | #26352D | Text |
| Muted olive | #65756A | Secondary palette |

Inter, JetBrains Mono and Lucide are used with React/TypeScript/Vite/Tailwind.
Responsive navigation collapses on desktop/mobile. Semantic controls, visible
focus, keyboard navigation and status text supplement color. Automated WCAG A/AA
checks and desktop/mobile Chromium checks are part of local acceptance; they are
not a guarantee of complete accessibility certification.

## Features and boundaries

- Chat: actual server sessions/history, Markdown, final/failed turns, metrics,
  per-message Flow/Logs links, pending live execution, safe errors and deletion.
- Conversations: load/submit/delete/recovery state, separate from presentation.
- Execution Explorer: actual React Flow span hierarchy, measured timeline,
  selectable operation details, redacted request/response JSON and export.
- Architecture: selection of recorded turns; the static boundary note is labelled
  as a reference and never presented as an observed execution.
- System Logs: retained structured agent/backend/access records, server filters
  by service/level/trace/time, bounded paging and redacted export. Browser console
  and container stdout remain separate operational sources.
- Dashboard: retained measured counts, success/errors, active turns, p50/p95,
  model/tool usage, nullable reported tokens, Recharts latency samples and real
  liveness probes. No invented provider health or costs.

App composes feature entry points and lazy routes. Features import shared UI,
contracts/clients/hooks/theme and their own internals, never another feature's
internals. Shared graph/log/inspector components do not own business execution.

FastAPI owns transport/session boundaries; Python owns orchestration and tool
validation; Go owns deterministic external data; React owns presentation. The
terminal CLI remains an adapter to the same conversation core. Only server-side
Python owns the Gemini key. General chat/clarification can skip all tools; location
ambiguity can execute geocoding without weather. Graphs show only recorded spans.

## Startup, telemetry and acceptance

[Local startup](local-startup.md) · [API](agent-rest-api.md) ·
[Observability](observability.md) · [Checklist](implementation-checklist.md) ·
[Progress and measured verification](../PROGRESS.md)

Docker Compose starts frontend/nginx, Python and Go with health dependencies and
private service networking. Live fetch SSE reports actual starts/completions with
bounded workers/queues; clients never automatically retry submissions. Diagnostic
state is bounded and disappears on expiry/deletion/restart. Native W3C tracing
correlates actual Python/Go operations without introducing a telemetry service.
No MCP, LangGraph, RAG, persistent database, multi-agent runtime, microservices or
paid-provider probe is part of this console. Those are outside the current scope.
