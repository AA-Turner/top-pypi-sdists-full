from __future__ import annotations

from contextlib import asynccontextmanager
from http.cookiejar import CookieJar, DefaultCookiePolicy
from typing import AsyncGenerator

import httpx2
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.routing import Route

from model_proxy.api.v1.health import router as health_router
from model_proxy.api.v1.router import ACCIO_WORK_CHAT_PATH, router as v1_router
from model_proxy.hooks import ModelProxyHooks
from model_proxy.network import create_http_client
from model_proxy.types.config import ModelProxyConfig
from model_proxy.errors import ProxyError
from model_proxy.diagnostics import format_traceback, sanitize, secret_values
from model_proxy.types.reports import ExceptionDiagnostic
from model_proxy.types.errors import ErrorCode
from model_proxy.types.protocol import LLMCallProtocol
from model_proxy.types.state import ProxyState
from model_proxy.proxy import ModelProxy
from model_proxy.telemetry_run import RunExporter


class _RejectUpstreamCookies(DefaultCookiePolicy):
    """A pooled transport must not share upstream session state between callers."""

    def set_ok(self, cookie, request):
        return False


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Own the shared upstream client for the ASGI application lifetime."""
    state: ProxyState = app.state.proxy_state
    client = create_http_client(
        timeout=httpx2.Timeout(app.state.proxy_config.provider.request_timeout_seconds,
                               connect=10, write=30, pool=10),
        cookies=CookieJar(policy=_RejectUpstreamCookies()),
        follow_redirects=False,
    )
    if app.state.proxy_config.scoped:
        app.state.proxy = ModelProxy(app.state.proxy_config, client, app.state.proxy_hooks, app.state.artifacts)
    else:
        from model_proxy.core import BaseModelProxy
        app.state.proxy = BaseModelProxy(app.state.proxy_config, client, app.state.artifacts)
    try:
        if app.state.proxy_config.langfuse is not None:
            app.state.proxy.telemetry = RunExporter(app.state.proxy_config, app.state.proxy.artifacts)
            await app.state.proxy.telemetry.start()
        state.ready = True
        yield
    finally:
        state.shutting_down = True
        state.ready = False
        await app.state.proxy.close()


def create_app(
    config: ModelProxyConfig,
    hooks: ModelProxyHooks | None = None,
    artifacts=None,
) -> FastAPI:
    config.validate()
    app = FastAPI(title="Accio Model Proxy", version="0.1.0", lifespan=lifespan)
    app.state.proxy_config = config
    app.state.artifacts = artifacts
    app.state.proxy_state = ProxyState()
    app.state.proxy_hooks = hooks or ModelProxyHooks()

    @app.exception_handler(HTTPException)
    async def http_error_handler(_request, exc):
        code = ErrorCode.REQUEST_ERROR if exc.status_code < 500 else ErrorCode.BACKEND_ERROR
        response = ProxyError(code, str(exc.detail), status=exc.status_code).response()
        response.headers.update(exc.headers or {})
        return response

    @app.exception_handler(Exception)
    async def internal_error_handler(request, exc):
        secrets = secret_values(config.provider, request.headers, request.query_params)
        return ProxyError(ErrorCode.BACKEND_ERROR, "Internal Server Error", status=500,
                          diagnostics=ExceptionDiagnostic(
                              "model_proxy", request.url.path, type(exc).__name__,
                              sanitize(str(exc), secrets),
                              sanitize(format_traceback(exc), secrets),
                          )).response()

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request, exc: RequestValidationError) -> JSONResponse:
        payload = ProxyError(ErrorCode.REQUEST_ERROR, "Request validation failed.").payload()
        payload["error"]["details"] = {"errors": exc.errors()}
        return JSONResponse(payload, status_code=400)

    app.include_router(health_router)
    if config.client_protocol is None:
        app.include_router(v1_router)
    else:
        path = config.client_protocol.path_suffix
        paths = {path, path.removeprefix("/v1")}
        if config.client_protocol is LLMCallProtocol.OPENAI_CHAT_COMPLETIONS:
            paths.add(ACCIO_WORK_CHAT_PATH)
        for route in v1_router.routes:
            if isinstance(route, Route) and route.path in paths:
                app.router.routes.append(route)
    return app
