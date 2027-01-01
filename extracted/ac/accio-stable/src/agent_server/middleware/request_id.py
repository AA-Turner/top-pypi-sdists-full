"""Request ID validation, generation, and response propagation."""

from __future__ import annotations

import re
from typing import Awaitable, Callable
from uuid import uuid4

from fastapi import FastAPI, Request
from starlette.responses import Response


_REQUEST_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


async def request_id_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Attach a trusted request ID to request state and non-health responses."""
    supplied = request.headers.get("X-Request-ID", "")
    request.state.request_id = (
        supplied if _REQUEST_ID.fullmatch(supplied) else "req-%s" % uuid4().hex
    )
    response = await call_next(request)
    if request.url.path != "/health":
        response.headers["X-Request-ID"] = request.state.request_id
    return response


def register_request_id_middleware(app: FastAPI) -> None:
    """Register request ID handling on an application."""
    app.middleware("http")(request_id_middleware)
