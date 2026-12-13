"""Metrics calculated exclusively from retained measured operations."""

import math
from collections import Counter
from datetime import UTC, datetime

import httpx

from app.config import settings


def summarize(store):
    records = [e for e in store.logs() if "span_id" in e]
    turns = [e for e in records if e["operation"] == "turn"]
    models = [e for e in records if e["operation"] == "model.generate"]
    durations = sorted(e["duration_ms"] for e in turns)

    def percentile(q):
        return (
            durations[max(0, math.ceil(len(durations) * q) - 1)] if durations else None
        )

    usage = {}
    for key in ("input_tokens", "thinking_tokens", "output_tokens"):
        values = [e["attributes"].get(key) for e in models]
        usage[key] = (
            sum(values) if values and all(isinstance(v, int) for v in values) else None
        )
    success = sum(e["status"] == "success" for e in turns)
    with store.lock:
        active = store.active
    return {
        "scope": "retained process-local traces",
        "count": len(turns),
        "success": success,
        "errors": len(turns) - success,
        "active": active,
        "success_rate": success / len(turns) if turns else None,
        "p50_ms": percentile(0.5),
        "p95_ms": percentile(0.95),
        "model_calls": len(models),
        "tool_calls": sum(e["operation"] == "tool.execute" for e in records),
        "tool_errors": sum(
            e["operation"] == "tool.execute" and e["status"] == "error" for e in records
        ),
        "usage": usage,
        "cost": None,
        "models": dict(
            Counter(e["attributes"].get("model", "unavailable") for e in models)
        ),
        "samples": [
            {
                "trace_id": e["trace_id"],
                "started_at": e["started_at"],
                "duration_ms": e["duration_ms"],
                "status": e["status"],
            }
            for e in sorted(turns, key=lambda event: event["started_at"])[-100:]
        ],
    }


def service_health():
    backend = "unavailable"
    try:
        with httpx.Client(timeout=2) as client:
            response = client.get(
                str(settings.backend_base_url).rstrip("/") + "/health"
            )
            if response.is_success and response.json() == {"status": "ok"}:
                backend = "healthy"
    except (httpx.RequestError, ValueError):
        pass
    return {
        "checked_at": datetime.now(UTC).isoformat(),
        "agent": "healthy",
        "backend": backend,
        "gemini": "not probed",
        "cost": None,
    }
