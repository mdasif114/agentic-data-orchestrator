"""Bounded, process-local session storage and per-turn trace summaries."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import Lock
from time import monotonic, perf_counter
from uuid import UUID, uuid4

from app.contracts import (
    ChatRequest,
    ChatResponse,
    ErrorResponse,
    SessionDetail,
    SessionSummary,
    TurnRecord,
)
from app.observability import ExecutionStore, operation, recording
from app.trace import TraceContext, trace_scope
from app.turn import Conversation, TurnFailure, elapsed_ms


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, **context):
        super().__init__(message)
        self.status = status
        self.body = ErrorResponse(code=code, message=message, **context)


@contextmanager
def bounded_lock(lock, timeout):
    if not lock.acquire(timeout=timeout):
        raise ApiError(
            429, "SESSION_BUSY", "Session is busy. Check history before retrying."
        )
    try:
        yield
    finally:
        lock.release()


@dataclass
class Session:
    session_id: UUID
    conversation: Conversation
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    touched: float = 0.0
    pins: int = 0
    lock: Lock = field(default_factory=Lock)
    turns: list[TurnRecord] = field(default_factory=list)

    def summary(self) -> SessionSummary:
        return SessionSummary(
            session_id=self.session_id,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )


class SessionStore:
    def __init__(
        self,
        factory: Callable[[], Conversation],
        *,
        max_sessions: int = 32,
        idle_ttl: float = 1800,
        max_turns: int = 50,
        clock: Callable[[], float] = monotonic,
        lock_timeout: float = 5,
    ):
        if max_sessions < 1 or idle_ttl <= 0 or max_turns < 1:
            raise ValueError("Session limits must be positive.")
        self.execution = ExecutionStore()
        self._lock_timeout = lock_timeout
        self._factory = factory
        self._max_sessions = max_sessions
        self._idle_ttl = idle_ttl
        self._max_turns = max_turns
        self._clock = clock
        self._sessions: dict[UUID, Session] = {}
        self._lock = Lock()

    def _prune(self) -> None:
        """Called only with the registry lock held."""
        now = self._clock()
        expired = [
            key
            for key, session in self._sessions.items()
            if session.pins == 0 and now - session.touched >= self._idle_ttl
        ]
        for key in expired:
            del self._sessions[key]
            self.execution.delete_session(key)

    @staticmethod
    def _missing() -> ApiError:
        return ApiError(404, "SESSION_NOT_FOUND", "Session not found or expired.")

    @contextmanager
    def access(self, session_id: UUID | None) -> Iterator[Session]:
        # Reserve a reference while holding the registry lock, then release it
        # before waiting on a session. Never wait for a session under this lock.
        with self._lock:
            self._prune()
            if session_id is None:
                if len(self._sessions) >= self._max_sessions:
                    raise ApiError(
                        429, "SESSION_LIMIT", "Delete a session or wait for expiry."
                    )
                session = Session(uuid4(), self._factory(), touched=self._clock())
                self._sessions[session.session_id] = session
            else:
                session = self._sessions.get(session_id)
                if session is None:
                    raise self._missing()
            session.pins += 1

        try:
            with bounded_lock(session.lock, self._lock_timeout):
                with self._lock:
                    # A queued operation must not resurrect a deleted session.
                    if self._sessions.get(session.session_id) is not session:
                        raise self._missing()
                try:
                    yield session
                finally:
                    with self._lock:
                        session.touched = self._clock()
        finally:
            with self._lock:
                session.pins -= 1

    def list(self) -> list[SessionSummary]:
        with self._lock:
            self._prune()
            return [session.summary() for session in self._sessions.values()]

    def detail(self, session_id: UUID) -> SessionDetail:
        with self.access(session_id) as session:
            return SessionDetail(
                **session.summary().model_dump(),
                turns=[turn.model_copy(deep=True) for turn in session.turns],
            )

    def delete(self, session_id: UUID) -> None:
        with self.access(session_id) as session, self._lock:
            del self._sessions[session.session_id]
            self.execution.delete_session(session.session_id)

    def chat(self, request: ChatRequest, observer=None) -> ChatResponse:
        with self.access(request.session_id) as session:
            if len(session.turns) >= self._max_turns:
                raise ApiError(
                    409,
                    "TURN_LIMIT",
                    "This session is full. Start a new session.",
                    session_id=session.session_id,
                )
            context = TraceContext(
                session_id=session.session_id,
                message_id=uuid4(),
                trace_id=uuid4().hex,
            )
            ids = context.model_dump()
            started_at = datetime.now(UTC)
            start = perf_counter()
            try:
                with (
                    trace_scope(context),
                    recording(self.execution, observer),
                    operation("turn", code_location="app.sessions:chat"),
                ):
                    if observer:
                        observer(
                            {"type": "identity", **context.model_dump(mode="json")}
                        )
                    result = session.conversation.run(request.message)
            except TurnFailure as exc:
                error = ApiError(exc.status, exc.code, str(exc), **ids)
                session.turns.append(
                    TurnRecord(
                        **ids,
                        prompt=request.message,
                        status="error",
                        started_at=started_at,
                        duration_ms=elapsed_ms(start),
                        error=error.body,
                    )
                )
                with self._lock:
                    session.updated_at = datetime.now(UTC)
                raise error from None

            session.turns.append(
                TurnRecord(
                    **ids,
                    prompt=request.message,
                    message=result.message,
                    status="success",
                    started_at=started_at,
                    duration_ms=result.metadata.duration_ms,
                    metadata=result.metadata,
                )
            )
            with self._lock:
                session.updated_at = datetime.now(UTC)
            return ChatResponse(**ids, **result.model_dump())
