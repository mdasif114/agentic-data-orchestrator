# Agent REST API

Run one worker on loopback (default development instructions use 8010). The browser
calls through the frontend same-origin proxy; it never receives Gemini credentials.

| Method | Route | Meaning |
| --- | --- | --- |
| GET | /health | Agent process liveness |
| POST | /api/chat | Create/continue a session, synchronous final JSON |
| POST | /api/chat/events | Same execution, live fetch SSE then final result/error |
| GET | /api/sessions | Active local sessions |
| GET | /api/sessions/{UUID} | Turn history including failed turn/trace IDs |
| DELETE | /api/sessions/{UUID} | Delete context and retained diagnostics |
| GET | /api/traces/{trace_id} | Actual retained spans; truncation flag |
| GET | /api/logs | Service/level/trace/since/offset/limit filters |
| GET | /api/metrics | Retained-operation aggregates and measured samples |
| GET | /api/services/health | Agent/Go liveness, Gemini explicitly not probed |

Chat request: `{"session_id":null,"message":"Your question"}`. Omit/null session_id
creates a session; an existing UUID continues it. Blank, oversized, malformed or
unknown fields return 422 with safe INVALID_REQUEST. Unknown/expired sessions are
404, a full conversation 409, capacity or busy-session exhaustion 429. Provider
failure/timeout returns 502/504 for synchronous requests. Unexpected errors are
sanitized 500. Errors have code, message and nullable session/message/trace IDs.

A successful result includes session_id, message_id, trace_id, final message and
metadata: configured model, duration_ms, nullable input/thinking/output tokens,
model_calls, tool_calls, tool_budget and named tool outcomes. Token totals remain
null if any contributing response lacks them. The server generates identities;
they are not authentication credentials or ownership claims.

SSE returns actual identity/span.started/span.completed frames and a final result
or error frame. After headers have been sent, execution errors are frames rather
than an HTTP status change. Running durations are null. Heartbeats carry no fake
operations. Four live slots and a 256-event queue bound work; overflow is explicit.
A disconnect does not cancel the underlying request or trigger a retry. History
is the recovery source. The browser has a bounded 180-second stream timeout.

Limits: 32 sessions, 50 turns each, 4,000 message characters, 30-minute idle TTL,
five-second lock waits, one process. Failed turns discard working model history
but retain a sanitized failure record. Active sessions are pinned against expiry.
The SDK/model and backend clients use bounded timeouts; the model attempt count
is one. Go's deterministic handlers/clients retain their own timeout validation.

Swagger is available at /docs on the agent service. No CORS wildcard, persistence,
authentication, multi-tenant ownership, rate-limit service or database is claimed.
Compose publishes only the loopback frontend; nginx limits request bodies to 16 KiB.
Direct standalone agent input limits are schema limits, not a production body limit.

See [observability](observability.md) for redaction, timestamp/duration semantics,
bounded retention, deletion and unavailable information. Acceptance uses mocked
failure/concurrency tests plus real Gemini general chat/clarification/weather/
currency and CLI checks; provider availability is not guaranteed by a test run.
