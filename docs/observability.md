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
