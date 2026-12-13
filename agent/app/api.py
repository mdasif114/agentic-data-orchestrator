"""Local FastAPI adapter. Run with one Uvicorn worker."""

from collections.abc import Callable
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.contracts import (
    ChatRequest,
    ChatResponse,
    ErrorResponse,
    SessionDetail,
    SessionSummary,
)
from app.sessions import ApiError, SessionStore
from app.turn import Conversation


def _store(request: Request) -> SessionStore:
    return request.app.state.sessions


Store = Annotated[SessionStore, Depends(_store)]


def _error(status: int, body: ErrorResponse) -> JSONResponse:
    return JSONResponse(status_code=status, content=body.model_dump(mode="json"))


def create_app(
    session_factory: Callable[[], Conversation] | None = None,
    *,
    max_sessions: int = 32,
    idle_ttl: float = 1800,
    max_turns: int = 50,
) -> FastAPI:
    def make_store(factory: Callable[[], Conversation]) -> SessionStore:
        return SessionStore(
            factory, max_sessions=max_sessions, idle_ttl=idle_ttl, max_turns=max_turns
        )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if session_factory is not None:
            app.state.sessions = make_store(session_factory)
            yield
            return

        # The provider client lives for the process; chats are session-specific.
        # Lazy import also allows API contract tests without provider credentials.
        from app.llm.client import create_chat, create_client, generate_response

        with create_client() as client:

            def factory() -> Conversation:
                return Conversation(
                    lambda history: create_chat(client, history=history),
                    generate_response,
                )

            app.state.sessions = make_store(factory)
            yield

    app = FastAPI(title="Agentic Data Orchestrator", version="0.1.0", lifespan=lifespan)

    @app.middleware("http")
    async def unexpected_error(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception:  # noqa: BLE001 — sanitise errors at the adapter boundary
            # Avoid returning or logging raw exception text or request payloads.
            return _error(
                500, ErrorResponse(code="INTERNAL_ERROR", message="Unexpected error.")
            )

    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError):
        return _error(exc.status, exc.body)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return _error(
            422,
            ErrorResponse(code="INVALID_REQUEST", message="Invalid request fields."),
        )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return _error(
            exc.status_code,
            ErrorResponse(code="HTTP_ERROR", message="Request could not be completed."),
        )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post(
        "/api/chat",
        response_model=ChatResponse,
        responses={
            status: {"model": ErrorResponse}
            for status in (404, 409, 422, 429, 500, 502, 504)
        },
    )
    def chat(request: ChatRequest, store: Store) -> ChatResponse:
        # Sync routes run in FastAPI's worker pool, not on the event loop.
        return store.chat(request)

    @app.get("/api/sessions", response_model=list[SessionSummary])
    def sessions(store: Store) -> list[SessionSummary]:
        return store.list()

    @app.get(
        "/api/sessions/{session_id}",
        response_model=SessionDetail,
        responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    )
    def session(session_id: UUID, store: Store) -> SessionDetail:
        return store.detail(session_id)

    @app.delete(
        "/api/sessions/{session_id}",
        status_code=204,
        responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    )
    def delete(session_id: UUID, store: Store) -> Response:
        store.delete(session_id)
        return Response(status_code=204)

    return app


app = create_app()
