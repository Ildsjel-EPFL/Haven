import asyncio
import logging
import threading
import time
import weakref
from _thread import LockType
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress

from fastapi import Body, FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from langchain_core.messages import HumanMessage

from utils.graph import graph
from utils.classes import ChatRequest, ChatResponse

SESSION_IDLE_TTL_SECONDS = 30 * 60
SESSION_CLEANUP_INTERVAL_SECONDS = 60

logger = logging.getLogger(__name__)
_session_activity_guard = threading.Lock()
_session_last_activity: dict[str, float] = {}
_session_locks: weakref.WeakValueDictionary[str, LockType] = (
    weakref.WeakValueDictionary()
)


def _session_lock(session_id: str) -> LockType:
    with _session_activity_guard:
        lock = _session_locks.get(session_id)
        if lock is None:
            lock = threading.Lock()
            _session_locks[session_id] = lock
        _session_last_activity[session_id] = time.monotonic()
        return lock


def _touch_session(session_id: str) -> None:
    with _session_activity_guard:
        _session_last_activity[session_id] = time.monotonic()


def _delete_session_thread(session_id: str) -> None:
    checkpointer = graph.checkpointer
    if checkpointer is None:
        raise RuntimeError("The chat graph has no checkpointer.")
    checkpointer.delete_thread(session_id)


def _expire_inactive_sessions(now: float | None = None) -> int:
    current_time = time.monotonic() if now is None else now
    with _session_activity_guard:
        expired_candidates = [
            session_id
            for session_id, last_activity in _session_last_activity.items()
            if current_time - last_activity >= SESSION_IDLE_TTL_SECONDS
        ]

    expired_count = 0
    for session_id in expired_candidates:
        with _session_activity_guard:
            lock = _session_locks.get(session_id)
            if lock is None:
                lock = threading.Lock()
                _session_locks[session_id] = lock

        with lock:
            with _session_activity_guard:
                last_activity = _session_last_activity.get(session_id)
                if (
                    last_activity is None
                    or current_time - last_activity < SESSION_IDLE_TTL_SECONDS
                ):
                    continue

            try:
                _delete_session_thread(session_id)
            except Exception:
                logger.exception("Unable to expire an inactive chat session")
                continue

            with _session_activity_guard:
                if _session_last_activity.get(session_id) == last_activity:
                    _session_last_activity.pop(session_id, None)
                    expired_count += 1

    return expired_count


async def _run_session_cleanup() -> None:
    while True:
        await asyncio.sleep(SESSION_CLEANUP_INTERVAL_SECONDS)
        await asyncio.to_thread(_expire_inactive_sessions)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    cleanup_task = asyncio.create_task(_run_session_cleanup())
    try:
        yield
    finally:
        cleanup_task.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup_task


app = FastAPI(lifespan=lifespan)

SUPPORTED_LANGUAGES = {
    "fr": "français",
    "de": "allemand",
    "it": "italien",
    "en": "anglais",
    "es": "espagnol",
    "pt": "portugais",
    "sq": "albanais",
    "tr": "turc",
    "ar": "arabe",
    "bs": "bosnien",
    "hr": "croate",
    "sr-Latn": "serbe en alphabet latin",
    "sr-Cyrl": "serbe en alphabet cyrillique",
}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["POST"],
    allow_headers=["*"],
)

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    language = request.language if request.language in SUPPORTED_LANGUAGES else "fr"
    with _session_lock(request.session_id):
        result = graph.invoke(
            {
                "messages": [HumanMessage(content=request.message)],
                "language": SUPPORTED_LANGUAGES[language],
            },
            config={
                "configurable": {
                    "thread_id": request.session_id,
                }
            },
        )
        _touch_session(request.session_id)

    return ChatResponse(
        response=result.get("response", "Aucune réponse générée.")
    )


@app.post("/chat/cleanup", status_code=204)
def cleanup_chat_session(
    session_id: str = Body(
        ..., min_length=1, max_length=128, media_type="text/plain"
    ),
) -> Response:
    with _session_lock(session_id):
        _delete_session_thread(session_id)
        with _session_activity_guard:
            _session_last_activity.pop(session_id, None)
    return Response(status_code=204)