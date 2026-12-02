"""Global error handling middleware.

Catches unhandled exceptions in API routes, logs them to both
Python logging and the persistent ErrorLogger, and returns
consistent JSON error responses.
"""

from __future__ import annotations

import json
import logging
import time

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from agntspace.api.ui_static import UI_REBUILD_HEADER
from agntspace.infra.error_log_forwarder import RECORDED_ATTR

log = logging.getLogger(__name__)

# Cap on how much of a 5xx response body we read to extract diagnostic
# detail. JSON error bodies are typically <2KB; reading more than this
# would slow streaming-error scenarios for no log value. Bytes are
# read up to this limit, parsed if possible, then the FULL original
# body is replayed to the client unchanged.
_MAX_ERROR_BODY_BYTES: int = 16 * 1024  # arch:deterministic — diagnostic cap

# Cap on the formatted detail snippet inserted into the persistent log
# message. The full body is kept inline if shorter; longer messages
# get truncated with a marker so error_logs rows stay scannable.
_MAX_DETAIL_SNIPPET_CHARS: int = 1024  # arch:deterministic — log-row cap


def _format_error_detail(body_bytes: bytes) -> str:
    """Turn a 5xx response body into a human-readable diagnostic snippet.

    JSON shapes we recognize:
      * ``{"detail": "..."}``                      → "..."
      * ``{"detail": {"error": "X", "message": "Y"}}`` → "X: Y"
      * ``{"detail": {"error": "X", ...}}``        → "X: <json blob>"
      * any other JSON                              → compact JSON dump
      * non-JSON bytes                              → text decode (errors=replace)

    Always returns a non-empty string (best-effort). Caller appends to
    the log message; failures here MUST NOT block the 5xx response.
    """
    if not body_bytes:
        return ""
    try:
        text = body_bytes.decode("utf-8", errors="replace")
    except Exception:
        text = "<undecodable body>"

    try:
        payload = json.loads(text)
    except Exception:
        return text[:_MAX_DETAIL_SNIPPET_CHARS]

    if not isinstance(payload, dict):
        return text[:_MAX_DETAIL_SNIPPET_CHARS]

    detail = payload.get("detail")
    if isinstance(detail, str):
        return detail[:_MAX_DETAIL_SNIPPET_CHARS]
    if isinstance(detail, dict):
        error_code = detail.get("error")
        message = detail.get("message")
        if error_code and message:
            return f"{error_code}: {message}"[:_MAX_DETAIL_SNIPPET_CHARS]
        if error_code:
            extras = {k: v for k, v in detail.items() if k != "error"}
            if extras:
                try:
                    return f"{error_code}: {json.dumps(extras)[:_MAX_DETAIL_SNIPPET_CHARS - len(str(error_code)) - 2]}"
                except Exception:
                    return str(error_code)[:_MAX_DETAIL_SNIPPET_CHARS]
            return str(error_code)[:_MAX_DETAIL_SNIPPET_CHARS]

    # Fallback: compact JSON
    try:
        return json.dumps(payload)[:_MAX_DETAIL_SNIPPET_CHARS]
    except Exception:
        return text[:_MAX_DETAIL_SNIPPET_CHARS]


async def _read_response_body(response: Response) -> bytes:
    """Drain a Starlette response body into bytes WITHOUT losing it.

    BaseHTTPMiddleware wraps inner-app responses in a StreamingResponse
    whose body_iterator yields the buffered chunks once. We consume the
    iterator (with a hard byte cap) and the caller MUST replace the
    iterator before returning the response, or the client receives an
    empty body. Returns up to ``_MAX_ERROR_BODY_BYTES`` of raw bytes.

    Never raises — broken iterator → empty bytes → middleware logs
    the bare HTTP status as before.
    """
    chunks: list[bytes] = []
    total = 0
    try:
        async for chunk in response.body_iterator:
            if not isinstance(chunk, bytes | bytearray):
                # Pass-through for str chunks (rare; defensive).
                chunk = str(chunk).encode("utf-8", errors="replace")
            chunks.append(bytes(chunk))
            total += len(chunk)
            if total >= _MAX_ERROR_BODY_BYTES:
                break
    except Exception:
        # If draining failed mid-stream, return whatever we got.
        log.debug("Error draining 5xx response body", exc_info=True)
    return b"".join(chunks)


class ErrorMiddleware(BaseHTTPMiddleware):
    """Catches unhandled exceptions and logs them persistently."""

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.time()
        try:
            response = await call_next(request)
        except Exception as exc:
            duration_ms = int((time.time() - start) * 1000)
            path = request.url.path
            method = request.method

            # Log to Python logger (→ console + file)
            log.error(
                "Unhandled %s %s → %s: %s",
                method, path, type(exc).__name__, exc,
                exc_info=True,
                extra={
                    "method": method,
                    "path": path,
                    "status_code": 500,
                    "duration_ms": duration_ms,
                    # persisted below via log_exception — the log forwarder
                    # must not record it a second time
                    RECORDED_ATTR: True,
                },
            )

            # Log to persistent SQLite error log
            error_logger = getattr(request.app.state, "error_logger", None)
            if error_logger:
                try:
                    await error_logger.log_exception(
                        exc,
                        source=f"api:{path}",
                        request_method=method,
                        request_path=path,
                        status_code=500,
                    )
                except Exception:
                    log.debug("Failed to persist error log", exc_info=True)

            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error"},
            )

        # Log slow requests (>5s) as warnings
        duration_ms = int((time.time() - start) * 1000)
        if duration_ms > 5000 and request.url.path.startswith("/api/"):
            log.warning(
                "Slow request: %s %s took %dms (status %d)",
                request.method, request.url.path, duration_ms,
                response.status_code,
                extra={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )

        # Log 5xx responses that didn't throw (e.g., HTTPException(500)).
        # Exception: 503s marked as "UI mid-rebuild" (see api/ui_static.py) —
        # an expected, self-healing operational state; persisting it produced
        # one error-log row per asset per `npm run build` (the dominant class
        # in the 2026-08-25 log triage).
        if response.status_code >= 500 and not response.headers.get(
            UI_REBUILD_HEADER
        ):
            # Drain the response body so we can extract the structured
            # `detail` field (route handlers raising HTTPException(5xx,
            # detail={...}) lose all diagnostic information otherwise —
            # the persistent log row would carry just "HTTP 502 on
            # POST /path" with no clue what failed). After draining we
            # MUST rebuild the response with the buffered bytes or the
            # client receives an empty body.
            body_bytes = await _read_response_body(response)
            detail_snippet = _format_error_detail(body_bytes)
            base_msg = (
                f"HTTP {response.status_code} on "
                f"{request.method} {request.url.path}"
            )
            full_msg = (
                f"{base_msg} — {detail_snippet}" if detail_snippet else base_msg
            )

            error_logger = getattr(request.app.state, "error_logger", None)
            if error_logger:
                try:
                    await error_logger.log_error(
                        message=full_msg,
                        source=f"api:{request.url.path}",
                        request_method=request.method,
                        request_path=request.url.path,
                        status_code=response.status_code,
                    )
                except Exception:
                    pass

            # Rebuild the response with the buffered body so the client
            # still gets the original JSON detail. Preserve headers +
            # media_type so Content-Type / Content-Length stay correct.
            # NOTE: we lose Content-Length if larger than the read cap,
            # but Starlette will re-emit chunked transfer if needed.
            rebuilt = Response(
                content=body_bytes,
                status_code=response.status_code,
                headers=dict(response.headers),
                media_type=response.media_type,
            )
            # Headers must reflect ACTUAL content length we send back.
            # Drop the stale Content-Length so Starlette recomputes it.
            if "content-length" in {k.lower() for k in rebuilt.headers}:
                rebuilt.headers["content-length"] = str(len(body_bytes))
            return rebuilt

        return response
