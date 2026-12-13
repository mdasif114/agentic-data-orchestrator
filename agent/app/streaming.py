"""Bounded SSE submission adapter; disconnection never retries or duplicates work."""

import json
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Full, Queue
from threading import BoundedSemaphore, Event
from time import monotonic

from fastapi import Request
from fastapi.responses import StreamingResponse

from app.contracts import ChatRequest
from app.sessions import ApiError


class StreamRunner:
    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="chat-stream")
        self.slots = BoundedSemaphore(4)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.pool.shutdown(wait=True, cancel_futures=True)


def install_streaming(app):
    @app.post(
        "/api/chat/events",
        response_class=StreamingResponse,
        responses={
            200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}}
        },
    )
    def events(body: ChatRequest, request: Request):
        runner = request.app.state.runs
        if not runner.slots.acquire(blocking=False):
            raise ApiError(429, "RUN_CAPACITY", "All live execution slots are busy.")
        queue = Queue(maxsize=256)
        dropped = Event()

        def observe(event):
            try:
                queue.put_nowait(event)
            except Full:
                dropped.set()

        try:
            future = runner.pool.submit(request.app.state.sessions.chat, body, observe)
        except RuntimeError:
            runner.slots.release()
            raise ApiError(503, "SHUTTING_DOWN", "Service is shutting down.") from None
        future.add_done_callback(lambda _: runner.slots.release())

        def frame(event):
            return "data: " + json.dumps(event) + "\n\n"

        def stream():
            heartbeat = monotonic()
            while not future.done() or not queue.empty():
                try:
                    yield frame(queue.get(timeout=0.25))
                    heartbeat = monotonic()
                except Empty:
                    if monotonic() - heartbeat >= 10:
                        yield ": heartbeat\n\n"
                        heartbeat = monotonic()
            if dropped.is_set():
                yield frame(
                    {
                        "type": "gap",
                        "message": "Live events dropped; inspect retained trace.",
                    }
                )
            try:
                result = future.result()
            except ApiError as error:
                yield frame(
                    {"type": "error", "error": error.body.model_dump(mode="json")}
                )
            except Exception:  # noqa: BLE001 — no raw worker exceptions cross HTTP
                yield frame(
                    {
                        "type": "error",
                        "error": {
                            "code": "INTERNAL_ERROR",
                            "message": "Execution failed.",
                        },
                    }
                )
            else:
                yield frame(
                    {"type": "result", "result": result.model_dump(mode="json")}
                )

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )
