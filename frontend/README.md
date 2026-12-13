# React Developer Console

React/TypeScript/Vite/Tailwind, Sage palette, Inter/JetBrains Mono and Lucide icons.
The browser now calls FastAPI; there are no runtime fixture conversations or metrics.

```sh
npm ci
npm run dev
npm run check
```

Open http://localhost:3000. Start the agent separately on 8010, or set
AGENT_API_URL for Vite's same-origin `/api` proxy. No CORS wildcard is needed.
For a Cloud preview, set `__VITE_ADDITIONAL_SERVER_ALLOWED_HOSTS` to its exact
hostname and run with `--host 0.0.0.0`. This does not grant portal permissions.

Features own their internals and import shared code only. App composes feature
entry points; the boundary guard checks relative imports. Conversations owns
session loading/submission/deletion, shared/api owns HTTP validation/timeouts.

Chat supports server history, isolated sessions, Markdown (raw HTML disabled),
nullable metrics, per-turn Flow/Logs links, delete/new chat and responsive navigation.
GET transport failures retry once. POST never retries: after a connection loss,
refresh history before submitting again, because the server may have completed it.
The UI serializes submissions; the API still serializes each session independently.
Server sessions expire and vanish on restart; there is no browser/database persistence.

Routes: /chat, /chat/:sessionId, /explorer/:messageId?tab=overview|flow|logs|json,
/architecture, /logs and /dashboard. Explorer and monitoring are summary-only until
instrumentation lands. Service health and unavailable operation details are labelled.

Tests cover API contract rejection, bounded retries, error privacy, submission,
history hydration, deletion, navigation and nullable metrics. Run `npm run check`
for boundaries, TypeScript, unit/component tests and production build. Browser
smoke checks supplement tests; no complete accessibility certification is claimed.

The production Docker image serves the static build with unprivileged nginx,
SPA fallback and same-origin API proxy. It receives no provider credentials.
See ../docs/local-startup.md for Compose startup and limits.

Execution Explorer and Architecture use actual retained spans through React Flow.
Select a graph node or timeline row for allowlisted, redacted tool/HTTP data.
System Logs reads actual retained API/agent/backend events with service, level,
trace and time filters, bounded paging and JSON export. Browser HTTP records use
safe console JSON; container stdout remains available through Docker logs.

Chat uses bounded fetch/SSE (`POST /api/chat/events`) to display real running and
completed operations before the final answer. Unknown running durations stay
unavailable; dropped events are identified. A disconnection can leave a completed
server turn—refresh history, never blindly resubmit. The Dashboard reads measured
retained-operation aggregates and Recharts samples, with explicit missing usage,
cost and provider-health states. Metrics/health polls never overlap.
