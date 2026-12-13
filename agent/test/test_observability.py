import json
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.observability import ExecutionStore, backend_get, operation, recording, redact
from app.trace import TraceContext, trace_scope
from test.test_api import factory


def test_trace_parentage_error_and_reset():
    store = ExecutionStore()
    context = TraceContext(session_id=uuid4(), message_id=uuid4(), trace_id=uuid4().hex)
    with trace_scope(context), recording(store), operation("turn") as parent:  # noqa: SIM117
        with pytest.raises(RuntimeError), operation("model.generate"):
            raise RuntimeError("private-secret")
    events = store.get(context.trace_id)
    assert events[0]["parent_span_id"] == parent["span_id"]
    assert events[0]["status"] == "error"
    assert "private-secret" not in json.dumps(events)
    assert events[1]["parent_span_id"] is None


def test_retention_and_session_deletion():
    now = [0]
    store = ExecutionStore(capacity=1, ttl=10, clock=lambda: now[0])
    store.add({"trace_id": "one", "session_id": "s"})
    store.add({"trace_id": "two", "session_id": "s"})
    assert store.get("one") is None
    store.delete_session("s")
    assert store.logs() == []
    store.add({"trace_id": "three", "session_id": "s"})
    now[0] = 11
    assert store.get("three") is None


def test_redaction_is_allowlisted_and_bounded():
    result = redact(
        {
            "request": {"city": "Dublin", "api_key": "secret", "unknown": "private"},
            "message": "private",
        }
    )
    assert result["request"]["city"] == "Dublin"
    assert "private" not in json.dumps(result) and "secret" not in json.dumps(result)
    assert redact("Bearer private") == "[redacted]"


def test_http_traceparent_and_real_server_measurement():
    store = ExecutionStore()
    context = TraceContext(session_id=uuid4(), message_id=uuid4(), trace_id=uuid4().hex)

    def handler(request):
        traceparent = request.headers["traceparent"]
        assert traceparent.split("-")[1] == context.trace_id
        return httpx.Response(
            200,
            json={},
            headers={
                "X-Execution-Span": json.dumps(
                    [
                        {
                            "trace_id": context.trace_id,
                            "span_id": "b" * 16,
                            "parent_span_id": traceparent.split("-")[2],
                            "operation": "http.server",
                            "status": "success",
                            "duration_ms": 1,
                            "started_at": "2026-12-13T00:00:00Z",
                        }
                    ]
                )
            },
        )

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        trace_scope(context),
        recording(store),
    ):
        backend_get(client, "http://backend/api/v1/weather")
    events = store.get(context.trace_id)
    assert len(events) == 2 and events[0]["service"] == "backend"


def test_trace_api_cleanup_and_log_filters():
    with TestClient(create_app(factory)) as client:
        result = client.post("/api/chat", json={"message": "hello"}).json()
        tid = result["trace_id"]
        assert (
            client.get("/api/traces/" + tid).json()["spans"][0]["operation"] == "turn"
        )
        assert client.get("/api/logs", params={"trace_id": tid}).json()["total"] == 2
        assert client.get("/api/logs", params={"level": "ERROR"}).json()["total"] == 0
        assert client.get("/api/logs?limit=201").status_code == 422
        client.delete("/api/sessions/" + result["session_id"])
        assert client.get("/api/traces/" + tid).status_code == 404


def test_nonfinite_diagnostics_stay_json_serializable():
    assert redact(float("nan")) == "[invalid number]"
    json.dumps(redact({"request": {"amount": float("inf")}}), allow_nan=False)


def test_unexpected_adapter_failure_is_safe_and_logged():
    def broken_factory():
        raise RuntimeError("private-adapter-secret")

    with TestClient(create_app(broken_factory)) as client:
        response = client.post("/api/chat", json={"message": "hello"})
        assert response.status_code == 500
        assert "private-adapter-secret" not in response.text
        rows = client.get("/api/logs?level=ERROR").json()["items"]
        assert len(rows) == 1 and rows[0]["status_code"] == 500
        assert rows[0]["trace_id"] is None and rows[0]["duration_ms"] >= 0


def test_interrupted_operations_never_report_success():
    store = ExecutionStore()
    context = TraceContext(session_id=uuid4(), message_id=uuid4(), trace_id=uuid4().hex)
    with (
        pytest.raises(KeyboardInterrupt),
        trace_scope(context),
        recording(store),
        operation("cli.turn"),
    ):
        raise KeyboardInterrupt("private-interrupt-message")
    event = store.get(context.trace_id)[0]
    assert event["status"] == "error" and event["attributes"]["error"] == "INTERRUPTED"
    assert "private-interrupt-message" not in json.dumps(event)


def test_unusual_exception_metadata_never_masks_the_original_error():
    class ProviderFailure(Exception):
        def __init__(self, message):
            super().__init__(message)
            self.code = {}

    store = ExecutionStore()
    context = TraceContext(session_id=uuid4(), message_id=uuid4(), trace_id=uuid4().hex)
    with (
        pytest.raises(ProviderFailure),
        trace_scope(context),
        recording(store),
        operation("model.generate"),
    ):
        raise ProviderFailure("private-error")
    assert store.get(context.trace_id)[0]["attributes"]["error"] == "OPERATION_FAILED"


@pytest.mark.parametrize("header", ["", "broken-json", "x" * 5000])
def test_missing_or_invalid_backend_telemetry_never_changes_the_result(header):
    store = ExecutionStore()
    context = TraceContext(session_id=uuid4(), message_id=uuid4(), trace_id=uuid4().hex)
    with (
        httpx.Client(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(
                    200, json={}, headers={"X-Execution-Span": header}
                )
            )
        ) as client,
        trace_scope(context),
        recording(store),
    ):
        assert backend_get(client, "http://backend/health").status_code == 200
    assert (
        "unavailable"
        in store.get(context.trace_id)[0]["attributes"]["backend_spans"].lower()
    )
