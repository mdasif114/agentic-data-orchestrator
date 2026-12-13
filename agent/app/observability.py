"""Bounded local execution telemetry. Payloads are allowlisted, never raw SDK data."""

import json
import logging
import math
import re
from collections import OrderedDict, deque
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from datetime import UTC, datetime
from threading import RLock
from time import monotonic, perf_counter
from uuid import uuid4

from app.trace import current_trace

logger = logging.getLogger("agent.execution")
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.setLevel(logging.INFO)
logger.propagate = False
_sink = ContextVar("execution_sink", default=None)
_observer = ContextVar("execution_observer", default=None)
_parent = ContextVar("execution_parent", default=None)
_sensitive = re.compile(
    r"key|secret|password|authorization|cookie|prompt|message|reasoning", re.IGNORECASE
)
# Only operational tool/provider fields may cross the inspector boundary.
_fields = {
    "name",
    "city",
    "lat",
    "lon",
    "code",
    "country",
    "location_id",
    "from_currency",
    "to_currency",
    "amount",
    "success",
    "error",
    "status_code",
    "data",
    "location",
    "weather",
    "id",
    "country_code",
    "latitude",
    "longitude",
    "temperature_celsius",
    "humidity_percent",
    "wind_speed_kmh",
    "weather_condition",
    "weather_code",
    "source",
    "source_url",
    "rate_date",
    "retrieved_at",
    "exchange_rate",
    "converted_amount",
    "from",
    "to",
    "candidates",
    "region",
    "timezone",
    "request",
    "response",
    "model",
    "model_calls",
    "tool_calls",
    "input_tokens",
    "output_tokens",
    "thinking_tokens",
    "route",
    "code_location",
    "backend_spans",
}


def redact(value, depth=0, budget=None):
    budget = [128] if budget is None else budget
    budget[0] -= 1
    if depth > 5 or budget[0] < 0:
        return "[truncated]"
    if isinstance(value, dict):
        return {
            str(k)[:64]: redact(v, depth + 1, budget)
            if k in _fields and not _sensitive.search(str(k))
            else "[redacted]"
            for k, v in list(value.items())[:32]
        }
    if isinstance(value, list):
        return [redact(v, depth + 1, budget) for v in value[:10]]
    if isinstance(value, str):
        from app.config import settings

        key = settings.gemini_api_key
        if key and key.get_secret_value() and key.get_secret_value() in value:
            return "[redacted]"
        if re.search(r"(?i)bearer\s|AIza[\w-]+|[\w.+-]+@[\w.-]+\.[a-z]+", value):
            return "[redacted]"
        return value[:256]
    if isinstance(value, float) and not math.isfinite(value):
        return "[invalid number]"
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return "[unavailable]"


class ExecutionStore:
    def __init__(self, capacity=256, ttl=1800, clock=monotonic):
        if capacity < 1 or ttl <= 0:
            raise ValueError("Retention limits must be positive")
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self.lock = RLock()
        self.traces = OrderedDict()
        self.http_events = deque(maxlen=512)
        self.active = 0

    def _prune(self):
        for key in list(self.traces):
            if self.traces[key][0] < self.clock() - self.ttl:
                del self.traces[key]

    def add(self, event):
        with self.lock:
            self._prune()
            key = event["trace_id"]
            if key not in self.traces:
                if len(self.traces) >= self.capacity:
                    self.traces.popitem(last=False)
                self.traces[key] = (self.clock(), [])
            records = self.traces[key][1]
            if len(records) < 128:
                records.append(deepcopy(event))
        # Stdout carries only safe operational identifiers, never payloads.
        logger.info(json.dumps({k: v for k, v in event.items() if k != "attributes"}))

    def get(self, trace_id):
        with self.lock:
            self._prune()
            item = self.traces.get(trace_id)
            return deepcopy(item[1]) if item else None

    def http_event(self, event):
        with self.lock:
            self.http_events.append((self.clock(), event))
        logger.info(json.dumps(event))

    def logs(self):
        with self.lock:
            self._prune()
            return deepcopy(
                [e for _, records in self.traces.values() for e in records]
                + [e for at, e in self.http_events if at >= self.clock() - self.ttl]
            )

    def delete_session(self, session_id):
        with self.lock:
            removed = set()
            for key in list(self.traces):
                if any(e["session_id"] == str(session_id) for e in self.traces[key][1]):
                    removed.add(key)
                    del self.traces[key]
            self.http_events = deque(
                (
                    (at, e)
                    for at, e in self.http_events
                    if e.get("trace_id") not in removed
                ),
                maxlen=512,
            )


@contextmanager
def recording(store, observer=None):
    token = _sink.set(store)
    callback = _observer.set(observer)
    with store.lock:
        store.active += 1
    try:
        yield
    finally:
        _sink.reset(token)
        _observer.reset(callback)
        with store.lock:
            store.active -= 1


@contextmanager
def operation(operation_name, **attributes):
    context, store = current_trace(), _sink.get()
    span = {"attributes": attributes, "status": "success"}
    if context is None or store is None:
        yield span
        return
    span.update(context.model_dump(mode="json"))
    span.update(
        span_id=uuid4().hex[:16],
        parent_span_id=_parent.get(),
        operation=operation_name,
        service="agent",
        started_at=datetime.now(UTC).isoformat(),
    )
    observer = _observer.get()
    if observer:
        observer(
            {
                "type": "span.started",
                "span": {
                    **span,
                    "status": "running",
                    "level": "INFO",
                    "duration_ms": None,
                    "attributes": redact(attributes),
                },
            }
        )
    token = _parent.set(span["span_id"])
    start = perf_counter()
    try:
        yield span
    except Exception as error:
        span["status"] = "error"
        code = getattr(error, "code", None)
        span["attributes"]["error"] = (
            code
            if isinstance(code, str)
            and code in {"UPSTREAM_TIMEOUT", "UPSTREAM_FAILURE"}
            else "OPERATION_FAILED"
        )
        raise
    except BaseException:
        span["status"] = "error"
        span["attributes"]["error"] = "INTERRUPTED"
        raise
    finally:
        _parent.reset(token)
        span["duration_ms"] = round((perf_counter() - start) * 1000, 3)
        span["level"] = "ERROR" if span["status"] == "error" else "INFO"
        span["attributes"] = redact(span["attributes"])
        store.add(span)
        if observer:
            observer({"type": "span.completed", "span": span})


def backend_get(client, path, **kwargs):
    with operation(
        "http.backend",
        route=path,
        code_location="app.observability:backend_get",
        request=kwargs.get("params", {}),
        response="Unavailable (request failed)",
    ) as span:
        context = current_trace()
        headers = (
            {}
            if context is None or "span_id" not in span
            else {"traceparent": f"00-{context.trace_id}-{span['span_id']}-01"}
        )
        response = client.get(path, headers=headers, **kwargs)
        span["attributes"]["status_code"] = response.status_code
        try:
            span["attributes"]["response"] = response.json()
        except ValueError:
            span["attributes"]["response"] = "Unavailable (non-JSON response)"
        if response.status_code >= 400:
            span["status"] = "error"
        # Go returns a bounded correlated server measurement, not an inferred hop.
        raw = response.headers.get("X-Execution-Span", "")
        if not raw or len(raw) >= 4096:
            span["attributes"]["backend_spans"] = "Unavailable (not instrumented)"
        if raw and len(raw) < 4096 and context and _sink.get():
            try:
                events = json.loads(raw)
                if not isinstance(events, list):
                    raise TypeError("Invalid backend spans")
                for event in events[:9]:
                    if (
                        event["trace_id"] == context.trace_id
                        and re.fullmatch(r"[0-9a-f]{16}", event["span_id"])
                        and isinstance(event["duration_ms"], (int, float))
                        and 0 <= event["duration_ms"] <= 60000
                        and event["status"] in ("success", "error")
                        and event["operation"]
                        in ("http.server", "http.provider_headers")
                    ):
                        parent = (
                            span["span_id"]
                            if event["operation"] == "http.server"
                            else event["parent_span_id"]
                        )
                        event = {
                            **context.model_dump(mode="json"),
                            "span_id": event["span_id"],
                            "parent_span_id": parent,
                            "operation": event["operation"],
                            "service": "backend",
                            "status": event["status"],
                            "duration_ms": event["duration_ms"],
                            "started_at": str(event.get("started_at", ""))[:40],
                            "level": "ERROR" if event["status"] == "error" else "INFO",
                            "attributes": {
                                "route": path
                                if event["operation"] == "http.server"
                                else (
                                    event.get("route")
                                    if event.get("route")
                                    in {
                                        "api.frankfurter.dev",
                                        "api.open-meteo.com",
                                        "geocoding-api.open-meteo.com",
                                    }
                                    else "external provider (headers)"
                                )
                            },
                        }
                        _sink.get().add(event)
                        if _observer.get():
                            _observer.get()({"type": "span.completed", "span": event})
            except (ValueError, KeyError, TypeError):
                span["attributes"]["backend_spans"] = "unavailable"
        return response
