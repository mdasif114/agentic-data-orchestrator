# Developer console acceptance checklist

Main baseline reviewed: 0f7c8a8. Each increment was reviewed/tested on its own
feature branch and merged to main before the next feature started.

- [x] REST API: locked dependencies, shared CLI/API conversation execution,
  isolated sessions, typed results, safe errors, trace identities and rollback.
- [x] React/TypeScript/Vite modular monolith with independent feature boundaries.
- [x] Sage & Calm responsive theme, reusable UI, Markdown, desktop/mobile sidebar,
  keyboard controls, visible focus and automated WCAG A/AA accessibility checks.
- [x] Real chat/history/sessions/deletion, actual nullable metrics and turn links.
- [x] Docker Compose, private service networking, health/startup dependencies,
  server-only credentials and the single-command startup path.
- [x] E2E structured logs, native W3C cross-service trace correlation, actual
  model/tool/HTTP/provider measurements, redaction and bounded retention.
- [x] Actual React Flow architecture, timeline, selectable tool/HTTP JSON,
  redacted export and filtered/paginated system logs.
- [x] Bounded fetch/SSE execution events, early IDs, explicit queue gaps and
  safe disconnect recovery; no automatic duplicate submissions.
- [x] Measured Recharts dashboard: retained counts, errors, active turns,
  percentiles, model/tool usage, nullable reported tokens and actual liveness.
- [x] Documentation and Mermaid diagrams describe current behavior.

Verification evidence and practical limitations are in PROGRESS.md and
local-startup.md. Automated accessibility checks are not full certification.
Provider availability is not guaranteed. Costs and Gemini health remain explicitly
unavailable; metrics are retained-window measurements, not lifetime totals.

Out of scope: public/multi-tenant deployment, authentication, durable storage,
OTLP export/collector infrastructure, MCP, LangGraph, RAG and multiple agents.
These are not unfinished console features and are not represented as implemented.
