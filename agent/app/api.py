"""Local FastAPI adapter. Run with one Uvicorn worker."""

from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from time import perf_counter
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Query, Request, Response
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
from app.metrics import service_health, summarize
from app.sessions import ApiError, SessionStore
from app.streaming import StreamRunner, install_streaming
from app.turn import Conversation


def _store(request: Request) -> SessionStore:
    return request.app.state.sessions


Store = Annotated[SessionStore, Depends(_store)]


def _error(status: int, body: ErrorResponse) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=body.model_dump(mode="json"),
        headers={"X-Trace-ID": body.trace_id} if body.trace_id else {},
    )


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
        with StreamRunner() as runner:
            app.state.runs = runner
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
                try:
                    yield
                finally:
                    runner.pool.shutdown(wait=True, cancel_futures=True)

    app = FastAPI(title="Agentic Data Orchestrator", version="0.1.0", lifespan=lifespan)

    @app.middleware("http")
    async def unexpected_error(request: Request, call_next):
        start = perf_counter()
        started_at = datetime.now(UTC).isoformat()
        try:
            response = await call_next(request)
            route = request.scope.get("route")
            try:
                request_id = str(UUID(request.headers.get("X-Request-ID", "")))
            except ValueError:
                request_id = None
            request.app.state.sessions.execution.http_event(
                {
                    "service": "agent",
                    "request_id": request_id,
                    "operation": "http.request",
                    "route": getattr(route, "path", "unknown"),
                    "status_code": response.status_code,
                    "trace_id": response.headers.get("X-Trace-ID"),
                    "duration_ms": round((perf_counter() - start) * 1000, 3),
                    "started_at": started_at,
                    "level": "ERROR" if response.status_code >= 400 else "INFO",
                }
            )
            response.headers["Cache-Control"] = "no-store"
            return response
        except Exception:  # noqa: BLE001 — sanitise errors at the adapter boundary
            # Avoid returning or logging raw exception text or request payloads.
            request.app.state.sessions.execution.http_event(
                {
                    "service": "agent",
                    "operation": "http.request",
                    "status_code": 500,
                    "trace_id": None,
                    "level": "ERROR",
                    "started_at": started_at,
                    "duration_ms": round((perf_counter() - start) * 1000, 3),
                    "route": "unknown",
                }
            )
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
    def chat(request: ChatRequest, store: Store, response: Response) -> ChatResponse:
        # Sync routes run in FastAPI's worker pool, not on the event loop.
        result = store.chat(request)
        response.headers["X-Trace-ID"] = result.trace_id
        return result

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

    @app.get("/api/traces/{trace_id}")
    def trace(trace_id: str, store: Store):
        events = store.execution.get(trace_id)
        if events is None:
            raise ApiError(404, "TRACE_NOT_FOUND", "Trace unavailable or expired.")
        return {"trace_id": trace_id, "spans": events, "truncated": len(events) >= 128}

    @app.get("/api/logs")
    def logs(
        store: Store,
        trace_id: str = "",
        service: str = "",
        level: str = "",
        since: datetime | None = None,
        offset: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=200),
    ):
        rows = [
            e
            for e in store.execution.logs()
            if (not trace_id or e["trace_id"] == trace_id)
            and (not service or e["service"] == service)
            and (not level or e["level"] == level)
        ]
        if since is not None:
            cutoff = since.replace(tzinfo=UTC) if since.tzinfo is None else since
            rows = [
                e for e in rows if datetime.fromisoformat(e["started_at"]) >= cutoff
            ]
        rows.sort(key=lambda e: e["started_at"], reverse=True)
        return {
            "total": len(rows),
            "items": [
                {k: v for k, v in e.items() if k != "attributes"}
                for e in rows[offset : offset + limit]
            ],
        }

    @app.get("/api/metrics")
    def metrics(store: Store):
        return summarize(store.execution)

    @app.get("/api/services/health")
    def services():
        return service_health()

    install_streaming(app)
    return app


app = create_app()
