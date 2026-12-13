# Local execution observability

Every completed or failed turn records actual nested operations: the model SDK
request, tool dispatch, argument validation, accepted tool execution, Python HTTP,
Go handler and provider HTTP-to-headers measurement. Budget rejections are separate
operations. General chat has no invented tool/backend/provider nodes. CLI turns
use the same instrumentation. API/session/health/validation routes emit safe access
records; browser HTTP start/completion/failure records use console JSON and the
server trace ID when available. Before a turn exists, trace ID is explicitly null.

Python emits JSON operation records; Go server uses slog JSON. Provider query
strings and bodies are never logged. W3C traceparent crosses Python→Go. The Go
response carries bounded actual span measurements in X-Execution-Span, which the
agent validates and joins to the trace. There is no separate collector service,
Docker socket, database or OpenTelemetry backend. This is native W3C correlation,
not a claim of OTLP export or internal instrumentation of the hosted Gemini model.

`GET /api/traces/{trace_id}` returns retained spans. `GET /api/logs` supports
trace_id, service, level, offset and limit (1–200). Access records omit payloads;
trace inspection uses an explicit field allowlist, depth/list/string limits and
credential redaction. Prompts, final response text, reasoning, credentials,
unknown fields and authorization headers are excluded. Application chat/history
still displays the user's own conversation; inspector redaction is separate.

Retention: 256 traces, 128 operations per trace, 30 minutes from first record,
plus 512 API access records. Old traces expire or are evicted. Session deletion
removes its retained traces and associated access records. Nothing survives
restart. These are local single-user diagnostics, not an authenticated multi-user
monitoring product. Missing/expired traces return 404, never reconstructed paths.
Nested durations overlap; never add them to estimate total turn latency.

Verification: Python tests cover parentage/errors/reset, allowlisted redaction,
retention, deletion, filters and real HTTP header handling with MockTransport;
Go tests exercise correlation and provider-query exclusion. A live Gemini currency
turn verified model/tool/Python HTTP/Go/provider spans and parent links end to end.

The explorer now uses React Flow to display recorded parent/child spans, a
chronological timeline and selectable redacted tool/HTTP attributes. Missing
parents do not create synthetic nodes. Architecture uses the same recorded data;
its static system-boundary note is labelled as design reference. The Logs page
filters service, severity, trace and UTC-normalized time on the server, paginates
bounded records, and exports only the redacted selected page. Browser request IDs
are validated as UUIDs for access-log correlation before a trace ID exists.

## Live submission and measured dashboards

`POST /api/chat/events` accepts the same message/session request as `/api/chat`
and returns SSE over fetch. Frames contain actual identity, `span.started`,
`span.completed`, then a result or sanitized error. Running durations are null,
not invented. Four worker slots and a 256-frame queue bound live work; saturation
returns 429 before creating a session. Queue overflow emits `gap`. Session-lock
waits are limited to five seconds. A disconnected browser does not cancel the
server turn or automatically retry it; refresh session history before resubmitting.
The ordinary synchronous endpoint and CLI remain supported. No token/reasoning
stream is exposed. Heartbeats keep the proxy connection alive during quiet work.

`GET /api/metrics` calculates count, success/error rate, nearest-rank p50/p95,
active turns, model/tool operations and nullable reported token totals from retained
operations. Deletion, TTL, capacity eviction and restart remove measurements.
They are not lifetime request counts. The dashboard polls metrics every five
seconds and health every fifteen seconds without overlapping polls. Recharts
plots measured turn samples. Missing token values invalidate their aggregate;
empty percentile windows and costs are unavailable. `/api/services/health` probes
Go liveness with a two-second timeout; Gemini is explicitly not probed.

Client request IDs correlate console transport events with API access logs. The
stream also exposes the server trace ID before completion. API access duration
measures response-header availability (not total SSE duration); the root turn span
measures execution. Provider HTTP spans measure time to headers, not body parsing.

`tool.validate` measures registry signature binding; semantic argument checks
remain inside the approved tool and appear in its structured error outcome.
HTTP JSON inspection records the actual allowlisted request parameters and
response. Missing code locations or excluded payloads are labelled explicitly.
Model prompts/reasoning are never captured. Interrupted operations are errors,
not successful calls, and unusual exception metadata cannot mask the real failure.
Dashboard charts order the newest 100 completed samples by actual start time;
aggregates cover all retained measurements.
