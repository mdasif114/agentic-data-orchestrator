import json

from fastapi.testclient import TestClient

from app.api import create_app
from app.metrics import summarize
from app.observability import ExecutionStore
from test.test_api import factory


def frames(response):
    return [
        json.loads(line[6:])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def test_stream_identity_actual_spans_result_and_metrics():
    with TestClient(create_app(factory)) as client:
        response = client.post("/api/chat/events", json={"message": "hello"})
        events = frames(response)
        assert response.headers["content-type"].startswith("text/event-stream")
        assert [e["type"] for e in events] == [
            "span.started",
            "identity",
            "span.completed",
            "result",
        ]
        assert events[0]["span"]["duration_ms"] is None
        result = events[-1]["result"]
        assert events[1]["trace_id"] == result["trace_id"]
        assert events[2]["span"]["status"] == "success"
        metrics = client.get("/api/metrics").json()
        assert metrics["count"] == 1 and metrics["success"] == 1
        assert metrics["active"] == 0 and metrics["cost"] is None
        assert metrics["usage"]["input_tokens"] is None
        client.delete("/api/sessions/" + result["session_id"])
        assert client.get("/api/metrics").json()["count"] == 0


def test_stream_errors_are_sanitized_and_recorded():
    with TestClient(create_app(factory)) as client:
        events = frames(client.post("/api/chat/events", json={"message": "fail"}))
        assert events[-1]["type"] == "error"
        assert events[-1]["error"]["code"] == "UPSTREAM_FAILURE"
        assert "private-provider-secret" not in json.dumps(events)
        assert events[-2]["span"]["status"] == "error"
        assert events[-2]["span"]["attributes"]["error"] == "UPSTREAM_FAILURE"
        assert client.get("/api/metrics").json()["errors"] == 1


def test_live_capacity_rejects_without_creating_a_session():
    with TestClient(create_app(factory)) as client:
        slots = client.app.state.runs.slots
        for _ in range(4):
            assert slots.acquire(blocking=False)
        try:
            response = client.post("/api/chat/events", json={"message": "hello"})
            assert response.status_code == 429
            assert client.get("/api/sessions").json() == []
        finally:
            for _ in range(4):
                slots.release()


def test_metrics_percentiles_unknown_usage_and_no_invented_cost():
    store = ExecutionStore()
    for i, duration in enumerate([10, 20, 30]):
        store.add(
            {
                "trace_id": str(i),
                "span_id": str(i),
                "operation": "turn",
                "status": "success" if i < 2 else "error",
                "duration_ms": duration,
                "attributes": {},
                "started_at": f"2026-12-13T00:00:0{2 - i}Z",
            }
        )
    data = summarize(store)
    assert data["p50_ms"] == 20 and data["p95_ms"] == 30
    assert [s["trace_id"] for s in data["samples"]] == ["2", "1", "0"]
    assert data["success_rate"] == 2 / 3 and data["cost"] is None
    assert summarize(ExecutionStore())["p50_ms"] is None


def test_queued_session_access_is_bounded():
    import pytest

    from app.contracts import ChatRequest
    from app.sessions import ApiError, SessionStore

    store = SessionStore(factory, lock_timeout=0.01)
    sid = store.chat(ChatRequest(message="hello")).session_id
    with store.access(sid), pytest.raises(ApiError) as error:
        store.detail(sid)
    assert error.value.body.code == "SESSION_BUSY"


def test_health_checks_do_not_fabricate_provider_readiness(monkeypatch):
    import httpx

    from app.metrics import service_health

    def fail(*args, **kwargs):
        raise httpx.ConnectError("private-network-details")

    monkeypatch.setattr("app.metrics.httpx.Client.get", fail)
    health = service_health()
    assert health["backend"] == "unavailable"
    assert health["gemini"] == "not probed"
    assert "private-network-details" not in str(health)
