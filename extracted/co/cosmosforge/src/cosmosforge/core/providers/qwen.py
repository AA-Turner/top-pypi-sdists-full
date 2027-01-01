"""Managed Qwen Chat Completions endpoint for Harbor rollouts."""

import hmac
import os
import ssl
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from starlette.requests import Request

QWEN_MODEL = "qwen4-35b"
QWEN_UPSTREAM_MODEL = "Qwen/Qwen4-35B-A3B-FP8"
QWEN_KEY = "QWEN_API_KEY"
# Leave space for tool results, compaction, and output below the 1,048,576-token limit.
QWEN_CLAUDE_ENV = {"CLAUDE_CODE_AUTO_COMPACT_WINDOW": "900000",
                   "CLAUDE_CODE_MAX_OUTPUT_TOKENS": "32000"}


def _qwen_tls(ca_pem):
    context = ssl.create_default_context()
    if ca_pem:
        context.load_verify_locations(cadata=ca_pem)
    return context


def qwen_settings():
    if not os.environ.get(QWEN_KEY, "").strip():
        raise ValueError(f"{QWEN_KEY} is required for {QWEN_MODEL}; request was not queued")
    base = os.environ.get("COSMOSFORGE_QWEN_BASE_URL", "").rstrip("/")
    parsed = urlsplit(base)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or parsed.password is not None or parsed.query or parsed.fragment
            or not parsed.path.endswith("/v1")):
        raise ValueError("COSMOSFORGE_QWEN_BASE_URL must be an HTTPS URL ending in /v1")
    ca_pem = None
    if path := os.environ.get("COSMOSFORGE_QWEN_CA_FILE"):
        try:
            ca_pem = Path(path).read_text()
            if not ca_pem.strip():
                raise ValueError("empty CA bundle")
            _qwen_tls(ca_pem)
        except (OSError, ValueError) as exc:
            raise ValueError("COSMOSFORGE_QWEN_CA_FILE must contain a valid PEM CA bundle") from exc
    return {"upstream_base": base, "ca_pem": ca_pem}


def qwen_app(key, *, client_key, upstream_base, ca_pem, send, anthropic=False, record_usage=None):
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import JSONResponse, Response, StreamingResponse

    if anthropic:
        # Kubernetes embeds the converter in the standalone bridge script.
        if 'messages_to_chat' in globals():
            convert, convert_response, convert_events = (
                globals()['messages_to_chat'], globals()['chat_to_message'], globals()['chat_to_events'])
        else:
            from cosmosforge.core.providers.anthropic.messages import (
                messages_to_chat, chat_to_message, chat_to_events,
            )
            convert, convert_response, convert_events = messages_to_chat, chat_to_message, chat_to_events
    tls = _qwen_tls(ca_pem)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.post("/v1/messages" if anthropic else "/v1/chat/completions")
    async def completions(request: Request):
        token = (request.headers.get("x-api-key", "") if anthropic else "") or request.headers.get("authorization", "").removeprefix("Bearer ")
        if not hmac.compare_digest(token.encode(), client_key.encode()):
            raise HTTPException(status_code=401, detail="invalid bridge token")
        payload = await request.json()
        if not isinstance(payload, dict) or payload.get("model") != QWEN_MODEL:
            raise HTTPException(status_code=422, detail="unsupported model")
        if anthropic:
            try:
                payload = convert(payload)
            except (KeyError, TypeError, ValueError) as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        payload.update(model=QWEN_UPSTREAM_MODEL, chat_template_kwargs={"enable_thinking": False})
        connection = httpx.AsyncClient(verify=tls, timeout=httpx.Timeout(120, read=None))
        try:
            upstream = await send(
                connection, f"{upstream_base}/chat/completions", payload=payload,
                headers={"Authorization": f"Bearer {key}"})
            media_type = upstream.headers.get("content-type")
            if not payload.get("stream") or upstream.is_error:
                body = await upstream.aread()
                await upstream.aclose()
                await connection.aclose()
                if anthropic and not upstream.is_error:
                    import json

                    data = json.loads(body)
                    if record_usage and data.get("usage"):
                        record_usage(data["usage"])
                    return JSONResponse(convert_response(data, QWEN_MODEL))
                return Response(body, status_code=upstream.status_code, media_type=media_type)
        except BaseException:
            await connection.aclose()
            raise

        async def events():
            try:
                stream = (convert_events(upstream, QWEN_MODEL, record_usage=record_usage)
                          if anthropic else upstream.aiter_bytes())
                async for chunk in stream:
                    yield chunk
            finally:
                await upstream.aclose()
                await connection.aclose()

        return StreamingResponse(events(), status_code=upstream.status_code,
                                 media_type="text/event-stream" if anthropic else media_type)

    return app
