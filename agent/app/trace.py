"""Request-local trace identity, without distributed tracing infrastructure."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TraceContext(BaseModel):
    model_config = ConfigDict(frozen=True)

    session_id: UUID
    message_id: UUID
    trace_id: str


_current: ContextVar[TraceContext | None] = ContextVar("agent_trace", default=None)


def current_trace() -> TraceContext | None:
    return _current.get()


@contextmanager
def trace_scope(context: TraceContext) -> Iterator[None]:
    token = _current.set(context)
    try:
        yield
    finally:
        _current.reset(token)
