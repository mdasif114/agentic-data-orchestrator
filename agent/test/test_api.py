"""Exercise the API without Gemini credentials or real backend requests."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api import create_app
from app.contracts import ChatRequest
from app.sessions import ApiError, SessionStore
from app.trace import current_trace
from app.turn import Conversation, TurnMetadata, TurnResult


class FakeChat:
    def __init__(self, history):
        self.history = history

    def get_history(self, curated=True):
        return self.history


def fake_generate(chat, prompt):
    previous = list(chat.history)
    chat.history.append(prompt)
    if prompt == "fail":
        # Simulate a provider mutating the chat before raising an error.
        raise RuntimeError("private-provider-secret")
    if prompt == "timeout":
        raise httpx.ReadTimeout("private-provider-secret")
    text = "|".join([*previous, prompt])
    return TurnResult(
        message=text,
        metadata=TurnMetadata(
            model="fake-model",
            duration_ms=0,
            input_tokens=7,
            model_calls=1,
            tool_calls=0,
            tool_budget=3,
        ),
    )


def factory():
    return Conversation(FakeChat, fake_generate)


@pytest.fixture
def client():
    with TestClient(create_app(factory)) as test_client:
        yield test_client


def send(client, message, session_id=None):
    return client.post("/api/chat", json={"message": message, "session_id": session_id})


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_and_session_isolation(client):
    first = send(client, "Asif").json()
    second = send(client, "name?", first["session_id"]).json()
    other = send(client, "name?").json()
    assert second["message"] == "Asif|name?"
    assert other["message"] == "name?"
    assert first["session_id"] != other["session_id"]
    assert first["message_id"] != second["message_id"]
    assert first["trace_id"] != second["trace_id"]
    assert len(first["trace_id"]) == 32
    assert int(first["trace_id"], 16) != 0
    assert UUID(first["message_id"])
    assert first["metadata"]["model_calls"] == 1
    assert first["metadata"]["thinking_tokens"] is None
    assert first["metadata"]["duration_ms"] >= 0


def test_list_detail_delete(client):
    turn = send(client, "Hello").json()
    sid = turn["session_id"]
    assert client.get("/api/sessions").json()[0]["session_id"] == sid
    detail = client.get(f"/api/sessions/{sid}").json()
    assert detail["turns"][0]["trace_id"] == turn["trace_id"]
    assert detail["turns"][0]["message_id"] == turn["message_id"]
    assert detail["turns"][0]["prompt"] == "Hello"
    assert client.delete(f"/api/sessions/{sid}").status_code == 204
    assert client.get("/api/sessions").json() == []
    assert send(client, "again", sid).status_code == 404
    assert client.get(f"/api/sessions/{sid}").status_code == 404
    assert client.delete(f"/api/sessions/{sid}").status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"message": " "},
        {"message": "x" * 4001},
        {"message": 123},
        {"message": "Hi", "session_id": "bad"},
        {"message": "Hi", "extra": "secret-input"},
    ],
)
def test_invalid_input(client, payload):
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_REQUEST"
    assert response.json()["trace_id"] is None
    assert "secret-input" not in response.text
    assert client.get("/api/sessions").json() == []


def test_invalid_json_and_unknown_session(client):
    response = client.post(
        "/api/chat", content="{broken", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 422
    assert response.json()["code"] == "INVALID_REQUEST"
    response = send(client, "Hi", str(uuid4()))
    assert response.status_code == 404
    assert response.json()["code"] == "SESSION_NOT_FOUND"
    assert client.get("/api/sessions/bad").status_code == 422


@pytest.mark.parametrize(
    "prompt,status,code",
    [("fail", 502, "UPSTREAM_FAILURE"), ("timeout", 504, "UPSTREAM_TIMEOUT")],
)
def test_failure_is_sanitised_recorded_and_rolled_back(client, prompt, status, code):
    first = send(client, "Asif").json()
    sid = first["session_id"]
    response = send(client, prompt, sid)
    assert response.status_code == status
    error = response.json()
    assert error["code"] == code
    assert error["session_id"] == sid
    assert error["trace_id"]
    assert "private-provider-secret" not in response.text
    detail = client.get(f"/api/sessions/{sid}").json()
    failed = detail["turns"][-1]
    assert failed["status"] == "error"
    assert failed["message_id"] == error["message_id"]
    assert failed["trace_id"] == error["trace_id"]
    assert failed["metadata"] is None
    assert "private-provider-secret" not in str(detail)
    assert send(client, "next", sid).json()["message"] == "Asif|next"


def test_failed_first_turn_is_retrievable(client):
    response = send(client, "fail")
    assert response.status_code == 502
    error = response.json()
    assert (
        client.get(f"/api/sessions/{error['session_id']}").json()["turns"][0][
            "trace_id"
        ]
        == error["trace_id"]
    )


def test_session_and_turn_limits():
    with TestClient(create_app(factory, max_sessions=1, max_turns=1)) as client:
        first = send(client, "first").json()
        assert send(client, "other").status_code == 429
        response = send(client, "next", first["session_id"])
        assert response.status_code == 409
        assert response.json()["code"] == "TURN_LIMIT"
        assert response.json()["trace_id"] is None
        assert client.delete(f"/api/sessions/{first['session_id']}").status_code == 204
        assert send(client, "other").status_code == 200


def test_idle_expiry():
    clock = SimpleNamespace(now=0.0)
    store = SessionStore(factory, idle_ttl=10, clock=lambda: clock.now)
    result = store.chat(ChatRequest(message="hello"))
    clock.now = 9
    assert len(store.list()) == 1
    clock.now = 10
    assert store.list() == []
    with pytest.raises(ApiError) as error:
        store.chat(ChatRequest(session_id=result.session_id, message="again"))
    assert error.value.status == 404


def test_concurrent_turns_same_session_and_other_session():
    entered = Event()
    release = Event()
    second_attempt = Event()

    def generate(chat, prompt):
        if prompt == "slow":
            entered.set()
            assert release.wait(5)
        if prompt == "second":
            # This must run only after the first turn commits.
            assert "slow" in chat.history
        return fake_generate(chat, prompt)

    store = SessionStore(lambda: Conversation(FakeChat, generate))
    sid = store.chat(ChatRequest(message="initial")).session_id

    def second_turn():
        second_attempt.set()
        return store.chat(ChatRequest(session_id=sid, message="second"))

    with ThreadPoolExecutor(max_workers=3) as pool:
        first = pool.submit(store.chat, ChatRequest(session_id=sid, message="slow"))
        try:
            assert entered.wait(5)
            second = pool.submit(second_turn)
            assert second_attempt.wait(5)
            other = pool.submit(store.chat, ChatRequest(message="independent"))
            assert other.result(timeout=3).message == "independent"
            assert not second.done()
        finally:
            release.set()
        assert first.result(timeout=5).message == "initial|slow"
        assert second.result(timeout=5).message == "initial|slow|second"


def test_delete_serializes_with_active_turn():
    entered = Event()
    release = Event()
    deleting = Event()

    def generate(chat, prompt):
        if prompt == "slow":
            entered.set()
            assert release.wait(5)
        return fake_generate(chat, prompt)

    store = SessionStore(lambda: Conversation(FakeChat, generate))
    sid = store.chat(ChatRequest(message="first")).session_id

    def delete():
        deleting.set()
        store.delete(sid)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(store.chat, ChatRequest(session_id=sid, message="slow"))
        try:
            assert entered.wait(5)
            deletion = pool.submit(delete)
            assert deleting.wait(5)
            assert not deletion.done()
        finally:
            release.set()
        assert first.result(timeout=5).message == "first|slow"
        deletion.result(timeout=5)
    assert store.list() == []
    with pytest.raises(ApiError):
        store.detail(sid)


def test_trace_context_is_local_and_reset_on_success_and_failure():
    captured = []

    def generate(chat, prompt):
        captured.append(current_trace())
        return fake_generate(chat, prompt)

    store = SessionStore(lambda: Conversation(FakeChat, generate))
    first = store.chat(ChatRequest(message="hello"))
    assert current_trace() is None
    assert captured[0].trace_id == first.trace_id
    assert captured[0].message_id == first.message_id
    assert captured[0].session_id == first.session_id
    with pytest.raises(ApiError) as error:
        store.chat(ChatRequest(session_id=first.session_id, message="fail"))
    assert captured[1].trace_id == error.value.body.trace_id
    assert current_trace() is None
