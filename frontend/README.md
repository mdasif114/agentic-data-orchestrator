# React Developer Console

React/TypeScript/Vite/Tailwind, Sage palette, Inter/JetBrains Mono, Lucide,
React Flow and Recharts. The browser uses FastAPI; there are no runtime fixture
conversations, metrics, logs or paths.

```sh
npm ci
npm run dev
npm run check
```

Open http://localhost:3000. Start the agent separately on 8010, or set
AGENT_API_URL for Vite's same-origin `/api` proxy. No CORS wildcard is needed.
For a configured Cloud preview, set `__VITE_ADDITIONAL_SERVER_ALLOWED_HOSTS` to its
exact hostname and run with `--host 0.0.0.0`. This does not grant portal permissions.
The Docker image serves the static build with unprivileged nginx, SPA fallback
and same-origin API proxy. It receives no provider credentials.

## Modules

Features own their internals and import shared code only. App composes feature
entry points and lazy routes. Conversations owns state and session recovery;
shared/api owns validation, bounded HTTP, stream decoding and safe transport logs.
Shared telemetry owns contracts, graph layout, inspector and log presentation.
Chat, conversations, architecture, explorer, logs and dashboard remain separate.

## Behavior

Chat supports server history, isolated sessions, Markdown (raw HTML disabled),
nullable metrics, per-turn Flow/Logs links, delete/new chat, responsive navigation
and actual pending execution events. Successful sends clear the composer; failed
prompts remain available for correction. The UI serializes submissions while the
API independently serializes each session. GET transport errors retry once. Chat
POSTs never retry: after a connection loss, refresh history before resubmitting.

Fetch SSE (`POST /api/chat/events`) exposes early IDs and actual operation
starts/completions. Running duration stays unavailable; dropped live events are
identified. Closing the browser does not cancel server work. Server sessions
expire and vanish on restart; there is no browser/database persistence.

Routes: /chat, /chat/:sessionId, /explorer/:messageId?tab=overview|flow|logs|json,
/architecture, /logs and /dashboard. Flow and Logs actions target the same turn,
including failures. React Flow graphs use recorded span IDs/parents only, with
selectable tool/HTTP attributes, measured timeline and redacted JSON export.
Architecture has the same dynamic data plus a labelled static boundary reference.

System Logs reads actual retained API/agent/backend events with service, level,
trace/time filters, bounded paging and export. Browser console emits safe JSON
transport records; container stdout remains a separate source through Docker logs.
The dashboard polls measured retained-operation aggregates and Recharts samples,
with explicit missing usage, costs and provider health. Polls do not overlap.

## Verification

`npm run check` runs boundaries, TypeScript, unit/component tests and production
build. Tests cover contracts, retries, safe failures, session hydration/deletion,
SSE partial-frame decoding, graph layout, inspector states and measured dashboard
states. Chromium live Gemini/tool, mobile/desktop, keyboard and axe WCAG A/AA
checks supplement the suite. Automated checks are not complete certification.
See ../PROGRESS.md for exact recorded outcomes and ../docs/observability.md for
retention, redaction and duration semantics.
