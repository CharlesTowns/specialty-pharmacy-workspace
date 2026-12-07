"""Optional restricted Render entry point for the fictional CMSC 495 demo.

Separate from backend.app.main so ordinary API tests and local development remain
unchanged. Not suitable as production healthcare authentication.
"""

from __future__ import annotations

import base64
import hmac
import os
import threading
import time
from collections import deque
from pathlib import Path

from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from backend.app.main import app as api_app

_ROOT = Path(__file__).resolve().parents[1]
_FRONTEND_DIST = _ROOT / "frontend" / "dist"
_frontend = StaticFiles(directory=str(_FRONTEND_DIST), html=True, check_dir=False)
_limit_lock = threading.Lock()
_ai_request_times: deque[float] = deque()


def _credentials() -> tuple[str, str]:
    username = os.environ.get("PHARMACY_DEMO_USER", "")
    password = os.environ.get("PHARMACY_DEMO_PASSWORD", "")
    if not username or not password:
        raise RuntimeError(
            "PHARMACY_DEMO_USER and PHARMACY_DEMO_PASSWORD are required for "
            "the hosted demo. Never set them in the repository."
        )
    return username, password


def _is_authorized(header: str | None) -> bool:
    if not header or not header.startswith("Basic "):
        return False
    username, password = _credentials()
    expected = "Basic " + base64.b64encode(
        f"{username}:{password}".encode("utf-8")
    ).decode("ascii")
    # ASGI headers are decoded as Latin-1. Compare bytes so malformed non-ASCII
    # Authorization headers are rejected rather than causing a server error.
    return hmac.compare_digest(header.encode("latin-1"), expected.encode("ascii"))


def _allow_ai_request() -> bool:
    """Single-process global budget; not a distributed rate limiter."""
    raw_limit = os.environ.get("PHARMACY_DEMO_AI_PER_MINUTE", "8")
    try:
        limit = int(raw_limit)
    except ValueError as exc:
        raise RuntimeError("PHARMACY_DEMO_AI_PER_MINUTE must be an integer") from exc
    if not 1 <= limit <= 120:
        raise RuntimeError("PHARMACY_DEMO_AI_PER_MINUTE must be between 1 and 120")

    now = time.monotonic()
    with _limit_lock:
        while _ai_request_times and now - _ai_request_times[0] >= 60:
            _ai_request_times.popleft()
        if len(_ai_request_times) >= limit:
            return False
        _ai_request_times.append(now)
        return True


def _header(scope, name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return value.decode("latin1")
    return None


def _configured() -> bool:
    required = ("PHARMACY_DEMO_USER", "PHARMACY_DEMO_PASSWORD", "GROQ_API_KEY")
    try:
        limit = int(os.environ.get("PHARMACY_DEMO_AI_PER_MINUTE", "8"))
    except ValueError:
        return False
    return (
        os.environ.get("PHARMACY_DATA_BACKEND") == "fixtures"
        and all(os.environ.get(key, "").strip() for key in required)
        and ":" not in os.environ.get("PHARMACY_DEMO_USER", "")
        and 1 <= limit <= 120
        and (_FRONTEND_DIST / "index.html").is_file()
    )


async def app(scope, receive, send):
    """ASGI app: health check, HTTPS Basic Auth gate, API, then React assets."""
    if scope["type"] == "lifespan":
        return await api_app(scope, receive, send)
    if scope["type"] != "http":
        return await api_app(scope, receive, send)

    path = scope.get("path", "")
    method = scope.get("method", "GET")
    ready = _configured()
    original_send = send

    async def no_store(message):
        if message["type"] == "http.response.start":
            headers = [
                (key, value) for key, value in message.get("headers", [])
                if key.lower() != b"cache-control"
            ]
            message = {**message, "headers": headers + [(b"cache-control", b"no-store")]}
        await original_send(message)

    send = no_store
    if path == "/healthz" and method == "GET":
        return await JSONResponse(
            {"status": "ok" if ready else "not_ready"},
            status_code=200 if ready else 503,
        )(scope, receive, send)
    if not ready:
        return await Response("Demo is not configured.", status_code=503)(
            scope, receive, send
        )

    if not _is_authorized(_header(scope, b"authorization")):
        return await Response(
            "Credentials required.",
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="Pharmacy Demo"'},
        )(scope, receive, send)

    # Keep the demo read-only even if future backend routes support writes.
    if method not in ("GET", "HEAD") and not (
        path == "/api/v1/librarian/query" and method == "POST"
    ):
        return await Response("Method not allowed for demo.", status_code=405)(
            scope, receive, send
        )

    if path == "/api/v1/librarian/query" and method == "POST":
        if not _allow_ai_request():
            return await JSONResponse(
                {"detail": "Demo AI request limit reached. Please retry later."},
                status_code=429,
                headers={"Retry-After": "60"},
            )(scope, receive, send)

    if path.startswith("/api/") or path in ("/docs", "/openapi.json", "/redoc"):
        return await api_app(scope, receive, send)

    return await _frontend(scope, receive, send)
