"""Smoke check the public proxy only. Optional --live spends one Gemini request."""

import argparse
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://127.0.0.1:3000")
parser.add_argument("--live", action="store_true")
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
