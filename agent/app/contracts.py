"""HTTP request and response models, separate from the SDK history."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.trace import TraceContext
from app.turn import TurnMetadata, TurnResult

MessageText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
]


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: UUID | None = None
    message: MessageText


class ChatResponse(TraceContext, TurnResult):
    pass


class ErrorResponse(BaseModel):
    code: str
    message: str
    session_id: UUID | None = None
    message_id: UUID | None = None
    trace_id: str | None = None


class TurnRecord(TraceContext):
    prompt: str
    message: str | None = None
    status: Literal["success", "error"]
    started_at: datetime
    duration_ms: int
    metadata: TurnMetadata | None = None
    error: ErrorResponse | None = None


class SessionSummary(BaseModel):
    session_id: UUID
    created_at: datetime
    updated_at: datetime


class SessionDetail(SessionSummary):
    turns: list[TurnRecord]
