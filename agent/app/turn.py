"""Shared, transport-independent turn contracts and conversation state."""

from collections.abc import Callable
from copy import deepcopy
from time import perf_counter
from typing import Any, Literal

import httpx
from pydantic import BaseModel, Field

try:
    # The locked Gemini SDK also uses httpx2 as a transport.
    from httpx2 import TimeoutException as SDKTimeoutException
except ImportError:
    SDKTimeoutException = httpx.TimeoutException


class ToolSummary(BaseModel):
    name: str
    status: Literal["success", "error", "rejected"]


class TurnMetadata(BaseModel):
    model: str
    duration_ms: int = Field(ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    thinking_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    model_calls: int = Field(ge=0)
    tool_calls: int = Field(ge=0)
    tool_budget: int = Field(ge=0)
    tools: list[ToolSummary] = Field(default_factory=list)


class TurnResult(BaseModel):
    message: str
    metadata: TurnMetadata


class TurnFailure(RuntimeError):
    """A safe error that may cross the HTTP or CLI boundary."""

    def __init__(self, code: str, message: str, status: int):
        super().__init__(message)
        self.code = code
        self.status = status


def _is_timeout(exc: Exception) -> bool:
    return isinstance(
        exc, (TimeoutError, httpx.TimeoutException, SDKTimeoutException)
    ) or getattr(exc, "code", None) in (408, 504)


def elapsed_ms(start: float) -> int:
    return round((perf_counter() - start) * 1000)


class Conversation:
    """Own one conversation; publish new history only after a successful turn.

    Callers must serialize access to a Conversation. The CLI is single-threaded;
    the HTTP session store provides the per-session lock.
    """

    def __init__(
        self,
        chat_factory: Callable[[list[Any]], Any],
        generate: Callable[[Any, str], TurnResult],
    ):
        self._chat_factory = chat_factory
        self._generate = generate
        self._history: list[Any] = []

    def run(self, prompt: str) -> TurnResult:
        start = perf_counter()
        try:
            # Never give an in-flight SDK chat our committed history objects.
            chat = self._chat_factory(deepcopy(self._history))
            result = self._generate(chat, prompt)
            next_history = deepcopy(chat.get_history(curated=True))
            metadata = result.metadata.model_copy(
                update={"duration_ms": elapsed_ms(start)}
            )
            result = result.model_copy(update={"metadata": metadata})
        except Exception as exc:  # noqa: BLE001 — roll back and sanitise SDK failures
            # No exception text, prompt or provider response enters the error.
            if _is_timeout(exc):
                raise TurnFailure(
                    "UPSTREAM_TIMEOUT", "The model request timed out.", 504
                ) from None
            raise TurnFailure(
                "UPSTREAM_FAILURE", "The agent could not complete the request.", 502
            ) from None

        self._history = next_history
        return result

    def history(self) -> list[Any]:
        return deepcopy(self._history)

    def reset(self) -> None:
        self._history = []
