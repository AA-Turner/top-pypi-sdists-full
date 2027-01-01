"""Temporary Responses API bridge for Codex against Metto's chat endpoint."""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import socket
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

import httpx
from starlette.requests import Request

if TYPE_CHECKING:
    from fastapi import FastAPI

_LOG = logging.getLogger(__name__)
_MODEL = "kimi-k3.1-pro"
_UPSTREAM = "https://metto-api.com/v1"
_EMPTY_ASSISTANT_ERROR = "with role 'assistant' must not be empty"
_RETRY_STATUSES = {408, 429, 500, 502, 503, 504, 529}
_MAX_RETRIES = 6
_MAX_PAUSED_FALLBACK_RETRIES = 2


async def _send_with_retries(client, url, *, headers, payload, provider="Kimi",
                             retry_paused_fallback=False):
    """Retry transient failures before exposing any response bytes to the agent."""
    paused_fallback_retries = 0
    for attempt in range(_MAX_RETRIES + 1):
        response = None
        try:
            response = await client.send(client.build_request(
                "POST", url, headers=headers, json=payload), stream=True)
            if attempt == _MAX_RETRIES:
                return response
            reason = str(response.status_code)
            if response.status_code not in _RETRY_STATUSES:
                if not (retry_paused_fallback and response.status_code == 400
                        and paused_fallback_retries < _MAX_PAUSED_FALLBACK_RETRIES):
                    return response
                error = (await response.aread()).lower()
                if not all(marker in error for marker in (
                    b"error doing the fallback: litellm.serviceunavailableerror",
                    b"is currently paused and cannot accept requests",
                )):
                    return response
                paused_fallback_retries += 1
                reason = "HTTP 400 with a paused upstream fallback"
        except httpx.TransportError as exc:
            if response is not None:
                await response.aclose()
            if attempt == _MAX_RETRIES:
                raise
            reason = type(exc).__name__
        else:
            await response.aclose()
        _LOG.warning("%s inference retry %d/%d after %s; waiting 3 seconds",
                     provider, attempt + 1, _MAX_RETRIES, reason)
        await asyncio.sleep(3)


def kimi_provider_settings() -> tuple[str, str, str]:
    """Resolve an operator-selected provider without exposing credentials."""
    base = os.environ.get("COSMOSFORGE_KIMI_BASE_URL")
    configured = os.environ.get("COSMOSFORGE_KIMI_CONFIG")
    path = Path(configured or Path(os.environ.get("COSMOSFORGE_ROOT", "/data/cosmosforge"))
                / "kimi-provider.json")
    provider = "bingxing" if base else "metto"
    if configured or path.exists():
        data = json.loads(path.read_text())
        if (not isinstance(data, dict) or set(data) - {"provider", "bingxing_base_url"}
                or data.get("provider") not in {"metto", "bingxing"}):
            raise ValueError("Kimi config requires provider 'metto' or 'bingxing'")
        provider = data["provider"]
        base = data.get("bingxing_base_url", base)
    if provider == "metto":
        return "METTO_KIMI_API_KEY", _UPSTREAM, _MODEL
    from urllib.parse import urlsplit

    if not isinstance(base, str) or not base.strip():
        raise ValueError("Bingxing requires bingxing_base_url or COSMOSFORGE_KIMI_BASE_URL")
    parsed = urlsplit(base)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise ValueError("Bingxing base URL must be an HTTP(S) URL without credentials or query")
    base = base.rstrip("/")
    return "BINGXING_KIMI_API_KEY", base if base.endswith("/v1") else base + "/v1", "Kimi-K3.1-Pro"


def kimi_settings() -> tuple[str, str, str]:
    settings = kimi_provider_settings()
    key_name = settings[0]
    if not os.environ.get(key_name, "").strip():
        raise ValueError(f"{key_name} is required for kimi-k3.1-pro")
    return settings


def _text_from_blocks(blocks: list[dict]) -> str:
    parts = []
    for block in blocks:
        kind = block.get("type")
        if kind == "text" and block.get("text"):
            parts.append(block["text"])
        elif kind == "tool_use":
            parts.append(f"Tool call {block.get('name', '')} ({block.get('id', '')}): "
                         f"{json.dumps(block.get('input', {}), ensure_ascii=False)}")
        elif kind == "tool_result":
            content = block.get("content", "")
            if isinstance(content, list):
                content = _text_from_blocks(content)
            parts.append(f"Tool result ({block.get('tool_use_id', '')}): {content}")
    return "\n".join(parts)


def _flatten_completed_tools(payload: dict) -> dict:
    """Preserve tool history as text when Metto rejects its assistant conversion."""
    revised = dict(payload)
    messages = []
    for message in payload.get("messages", []):
        content = message.get("content")
        if not isinstance(content, list):
            messages.append(message)
            continue
        if message.get("role") == "assistant" and (
            not content or any(block.get("type") == "tool_use" for block in content
                               if isinstance(block, dict))
        ):
            messages.append({**message, "content": [{"type": "text", "text":
                _text_from_blocks(content) or "Tool call completed."}]})
        elif message.get("role") == "user" and any(
            block.get("type") == "tool_result" for block in content if isinstance(block, dict)
        ):
            messages.append({**message, "content": [{"type": "text", "text":
                _text_from_blocks(content) or "Tool result received."}]})
        else:
            messages.append(message)
    revised["messages"] = messages
    return revised


def _claude_app(api_key: str, *, client_key: str | None = None,
                upstream_base: str = _UPSTREAM, upstream_model: str = _MODEL) -> FastAPI:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import Response, StreamingResponse

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.post("/v1/messages")
    async def messages(request: Request):
        provided = request.headers.get("x-api-key") or request.headers.get(
            "authorization", "").removeprefix("Bearer ")
        if not hmac.compare_digest(provided, client_key or api_key):
            raise HTTPException(status_code=401, detail="invalid API key")
        payload = await request.json()
        if payload.get("model") == _MODEL or upstream_model in {"deepseek-flash", "DeepSeek-V4.1-Flash-1214", "DeepSeek-V4.1-Flash-1214-YC"}:
            payload["model"] = upstream_model
        headers = {key: value for key, value in request.headers.items()
                   if key.lower() not in {"host", "content-length", "connection",
                                          "authorization", "x-api-key", "accept-encoding"}}
        headers["x-api-key"] = api_key
        client = httpx.AsyncClient(timeout=httpx.Timeout(connect=30, read=None,
                                                         write=120, pool=30))
        try:
            for attempt in range(2):
                upstream = await _send_with_retries(
                    client, f"{upstream_base}/messages", headers=headers, payload=payload,
                    provider=upstream_model, retry_paused_fallback=upstream_model == "Kimi-K3.1-Pro")
                if upstream.status_code == 400 and attempt == 0:
                    error = await upstream.aread()
                    await upstream.aclose()
                    if _EMPTY_ASSISTANT_ERROR in error.decode(errors="replace"):
                        revised = _flatten_completed_tools(payload)
                        if revised != payload:
                            payload = revised
                            _LOG.warning("Retrying Metto request with textual tool history")
                            continue
                    await client.aclose()
                    return Response(error, status_code=400,
                                    media_type=upstream.headers.get("content-type"))
                if upstream.status_code >= 400 or not payload.get("stream"):
                    body = await upstream.aread()
                    await upstream.aclose()
                    await client.aclose()
                    return Response(body, status_code=upstream.status_code,
                                    media_type=upstream.headers.get("content-type"))

                async def events(response=upstream, connection=client):
                    try:
                        async for chunk in response.aiter_bytes():
                            yield chunk
                    finally:
                        await response.aclose()
                        await connection.aclose()

                return StreamingResponse(events(), media_type=upstream.headers.get("content-type"))
        except BaseException:
            await client.aclose()
            raise
        await client.aclose()

    return app


def _app(api_key: str, *, client_key: str | None = None,
         upstream_base: str = _UPSTREAM, upstream_model: str = _MODEL) -> FastAPI:
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import Response, StreamingResponse

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.post("/v1/responses")
    async def responses(request: Request):
        token = request.headers.get("authorization", "").removeprefix("Bearer ")
        if not hmac.compare_digest(token, client_key or api_key):
            raise HTTPException(status_code=401, detail="invalid API key")
        payload = await request.json()
        if payload.pop("model", None) != _MODEL:
            raise HTTPException(status_code=422, detail="unsupported model")
        stream = payload.get("stream", False)
        if upstream_model != _MODEL:
            connection = httpx.AsyncClient(timeout=httpx.Timeout(120, read=None))
            try:
                upstream = await _send_with_retries(
                    connection, f"{upstream_base}/responses", payload={**payload, "model": upstream_model},
                    headers={"Authorization": f"Bearer {api_key}"}, retry_paused_fallback=True)
                media_type = upstream.headers.get("content-type")
                if not stream or upstream.is_error:
                    body = await upstream.aread()
                    await upstream.aclose()
                    await connection.aclose()
                    return Response(body, status_code=upstream.status_code, media_type=media_type)
            except BaseException:
                await connection.aclose()
                raise

            async def native_events():
                try:
                    async for chunk in upstream.aiter_bytes():
                        yield chunk
                finally:
                    await upstream.aclose()
                    await connection.aclose()

            return StreamingResponse(native_events(), status_code=upstream.status_code,
                                     media_type=media_type)

        import litellm

        try:
            response = await litellm.aresponses(
                model=f"openai/{upstream_model}", api_base=upstream_base, api_key=api_key,
                use_chat_completions_api=True, **payload)
        except Exception as exc:
            _LOG.exception("Metto Responses bridge failed")
            raise HTTPException(status_code=502, detail=str(exc)) from exc
        if not stream:
            return response.model_dump(exclude_none=True)

        async def events():
            async for event in response:
                data = (event.model_dump(mode="json", exclude_none=True) if hasattr(event, "model_dump")
                        else event)
                event_type = data["type"]
                yield f"event: {getattr(event_type, 'value', event_type)}\ndata: {json.dumps(data)}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(events(), media_type="text/event-stream")

    return app


@contextmanager
def metto_proxy(anthropic: bool = False, *, unix_socket=None) -> Iterator[str]:
    key_name, upstream_base, upstream_model = kimi_settings()
    factory = _claude_app if anthropic else _app
    host = os.environ.get("COSMOSFORGE_KIMI_PROXY_HOST", "172.17.0.1")
    app = factory(os.environ[key_name], upstream_base=upstream_base, upstream_model=upstream_model)
    with serve_bridge(app, host, unix_socket=unix_socket) as url:
        yield url + ("" if anthropic else "/v1")


@contextmanager
def serve_bridge(app: FastAPI, host: str, *, unix_socket=None) -> Iterator[str]:
    listener = socket.socket(socket.AF_UNIX if unix_socket else socket.AF_INET)
    try:
        if unix_socket:
            from cosmosforge.core.environment.networking.offline_model import URL
            listener.bind(str(unix_socket))
            # The socket is mounted into the relay as a file. Its host parent
            # directory is private to the worker.
            os.chmod(unix_socket, 0o666)
            url = URL
        else:
            listener.bind((host, 0))
            port = listener.getsockname()[1]
            address = f"[{host}]" if ":" in host else host
            url = f"http://{address}:{port}"
        listener.listen(128)
        import uvicorn

        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]},
                                  daemon=True)
        thread.start()
        for _ in range(100):
            if server.started:
                break
            if not thread.is_alive():
                raise RuntimeError("Model bridge failed to start")
            time.sleep(0.05)
        else:
            raise RuntimeError("Model bridge did not start")
        yield url
    finally:
        if "server" in locals():
            server.should_exit = True
        if "thread" in locals() and thread.is_alive():
            thread.join(timeout=5)
        listener.close()
