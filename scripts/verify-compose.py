"""Proxy smoke checks. --live/--events explicitly spend real model-backed turns."""

import argparse
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://127.0.0.1:3000")
parser.add_argument("--live", action="store_true")
parser.add_argument("--events", action="store_true", help="Spend an additional live currency turn and inspect correlated events")
args = parser.parse_args()


def fetch(path, method="GET", body=None):
    data = None if body is None else json.dumps(body).encode()
    request = Request(args.url + path, data=data, method=method)
    if body is not None:
        request.add_header("Content-Type", "application/json")
    with urlopen(request, timeout=100) as response:
        return response.status, response.read()


assert fetch("/healthz")[0] == 200
assert b"<html" in fetch("/chat/unknown")[1]
assert isinstance(json.loads(fetch("/api/sessions")[1]), list)
try:
    fetch("/api/chat", "POST", {"message": " "})
    raise AssertionError("Invalid chat accepted")
except HTTPError as error:
    assert error.code == 422
    assert json.load(error)["code"] == "INVALID_REQUEST"
if args.live:
    try:
        result = json.loads(fetch("/api/chat", "POST", {"message": "Say hello briefly."})[1])
    except HTTPError as error:
        failure = json.load(error)
        if failure.get("session_id"):
            fetch("/api/sessions/" + failure["session_id"], "DELETE")
        raise RuntimeError("Live chat failed: " + str(error.code)) from None
    session_id = result["session_id"]
    try:
        assert result["trace_id"] and result["message"]
        assert json.loads(fetch("/api/sessions/" + session_id)[1])["turns"]
    finally:
        assert fetch("/api/sessions/" + session_id, "DELETE")[0] == 204
print("PASS Compose proxy, SPA deep link, sessions and validation" + (", live chat/history/delete" if args.live else ""))

# Live event verification is a separate explicit opt-in provider turn.

if args.events:
    request = Request(args.url + "/api/chat/events", data=json.dumps({"message":"Convert 10 USD to EUR using current reference rates."}).encode(), method="POST", headers={"Content-Type":"application/json"})
    identity = None
    result = None
    started = set()
    completed = set()
    try:
        with urlopen(request, timeout=180) as response:
            assert response.headers["Content-Type"].startswith("text/event-stream")
            for raw in response:
                line = raw.decode()
                if not line.startswith("data: "):
                    continue
                event = json.loads(line[6:])
                if event["type"] == "identity":
                    identity = event
                elif event["type"] == "span.started":
                    assert event["span"]["duration_ms"] is None
                    started.add(event["span"]["span_id"])
                elif event["type"] == "span.completed":
                    completed.add(event["span"]["span_id"])
                elif event["type"] == "result":
                    result = event["result"]
                elif event["type"] in ("gap", "error"):
                    raise AssertionError("Live event execution incomplete")
        assert identity and result and started and started <= completed
        assert identity["trace_id"] == result["trace_id"]
        trace = json.loads(fetch("/api/traces/" + result["trace_id"])[1])
        operations = {s["operation"] for s in trace["spans"]}
        assert {"turn","model.generate","tool.dispatch","tool.validate","tool.execute","http.backend","http.server","http.provider_headers"} <= operations
        assert not trace.get("truncated")
        spans = trace["spans"]
        assert all(s["parent_span_id"] is None or any(p["span_id"] == s["parent_span_id"] for p in spans) for s in spans)
        metrics = json.loads(fetch("/api/metrics")[1])
        assert metrics["count"] >= 1 and metrics["active"] >= 0 and metrics["cost"] is None
        assert any(s["trace_id"] == result["trace_id"] for s in metrics["samples"])
        assert json.loads(fetch("/api/services/health")[1])["backend"] == "healthy"
        logs = json.loads(fetch("/api/logs?trace_id=" + result["trace_id"])[1])
        assert logs["total"] >= len(spans)
        print("PASS live SSE, real Gemini/tool/Go/provider correlation, trace parentage, logs, metrics and health")
    finally:
        if identity:
            fetch("/api/sessions/" + identity["session_id"], "DELETE")
