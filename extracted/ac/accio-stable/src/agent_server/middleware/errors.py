"""Common HTTP exception mapping for Agent Server APIs."""

from __future__ import annotations

import traceback

from typing import Any, Mapping, Optional
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from model_proxy.diagnostics import sanitize, secret_values

from agent_server.types.errors import ApiError, ErrorCode


def _error_payload(
    request: Request,
    code: str,
    message: str,
    details: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    # Serialization only redacts known credentials; it does not reinterpret domain errors.
    from agent_server.app import AgentServerContext
    context = AgentServerContext.get_context()
    sources = [request.headers, request.query_params]
    for runtime in context.sessions.values():
        sources.extend((runtime.harness.config, runtime.model_proxy.config.provider))
    secrets = (*getattr(request.state, "diagnostic_secrets", ()), *secret_values(*sources))
    return sanitize({
        "request_id": getattr(request.state, "request_id", "req-%s" % uuid4().hex),
        "error": code,
        "message": message,
        "details": details,
    }, secrets)


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    """Serialize domain API errors with the common response envelope."""
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder(
            _error_payload(request, exc.code, exc.message, exc.details)
        ),
    )


async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Map FastAPI request validation failures to request_error."""
    errors = [
        {key: value for key, value in error.items() if key != "input"}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=400,
        content=jsonable_encoder(
            _error_payload(
                request,
                "request_error",
                "Invalid request.",
                # Pydantic's default error entries include the rejected input.
                # Omitting it prevents provider credentials and Harness env
                # values from being reflected by the API.
                {"errors": errors},
            )
        ),
    )


async def http_error_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """Serialize framework HTTP errors with the common response envelope."""
    code = "not_found" if exc.status_code == 404 else "request_error"
    message = exc.detail if isinstance(exc.detail, str) else "HTTP request failed."
    return JSONResponse(
        status_code=exc.status_code,
        content=jsonable_encoder(_error_payload(request, code, message)),
        headers=exc.headers,
    )


async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """Keep unexpected HTTP failures diagnosable without changing their 500 status."""
    payload = _error_payload(request, ErrorCode.BACKEND_ERROR.value,
                             "HTTP request failed (%s): %s" % (type(exc).__name__, exc), {
        "component": "agent_server", "operation": request.url.path,
        "exception_type": type(exc).__name__, "exception_message": str(exc),
        "traceback": "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
    })
    return JSONResponse(status_code=500, content=jsonable_encoder(payload),
                        headers={"X-Request-ID": payload["request_id"]})


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception-to-HTTP response mappings."""
    app.add_exception_handler(Exception, internal_error_handler)
    app.exception_handler(ApiError)(api_error_handler)
    app.exception_handler(RequestValidationError)(validation_error_handler)
    app.exception_handler(StarletteHTTPException)(http_error_handler)
