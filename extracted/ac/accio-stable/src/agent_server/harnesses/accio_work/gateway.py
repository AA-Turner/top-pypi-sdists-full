"""Loopback protocol adapter for the native Accio Work CLI."""

from __future__ import annotations

import asyncio
import base64
import gzip
import hashlib
import hmac
import io
import json
import re
import secrets
import socket
import sys
import zlib
from collections.abc import AsyncIterator, Iterator
from contextlib import contextmanager, suppress
from http.cookiejar import CookieJar, DefaultCookiePolicy
from urllib.parse import urlsplit

import httpx
import uvicorn
from starlette.applications import Starlette
from starlette.background import BackgroundTask
from starlette.requests import ClientDisconnect, Request
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route

from agent_server.harnesses.accio_work.completion import ChatCompletion
from model_proxy.protocols.input_content import remote_url

_GENERATE = "api/adk/llm/generateContent"
_CONTROL = ("api/llm/config/v2", "api/auth/userinfo", "api/agent-info/create")
_HOP_HEADERS = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
                "te", "trailer", "transfer-encoding", "upgrade"}
_MAX_REQUEST_BYTES = 32 * 1024 * 1024
_SUBAGENT_KEY = re.compile(r"agent:(?P<parent>agent:.+?):sub:(?P<kind>[!-~]{1,512}):[0-9a-f]{8}")
# Work registers plugin agents as namespace:ID alongside unqualified built-in IDs.
_SUBAGENT_TYPE = re.compile(r"[a-z][a-z0-9_-]{0,63}|[^:]+:[^:]+")
_GENERATION_OPTIONS = {
    "temperature": "temperature",
    "topP": "top_p",
    "stopSequences": "stop",
    "toolChoice": "tool_choice",
    "responseFormat": "response_format",
}


class _RejectUpstreamCookies(DefaultCookiePolicy):
    """Keep business session state out of the shared model and business transport."""

    def set_ok(self, cookie, request):
        return False


class _GatewayServer(uvicorn.Server):
    @contextmanager
    def capture_signals(self) -> Iterator[None]:
        yield


def _field(body: dict, name: str, default=None):
    snake = re.sub(r"[A-Z]", lambda match: "_" + match[0].lower(), name)
    return body.get(name, body.get(snake, default))


def _identifier(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _json_string(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _tool_call(call: dict) -> dict:
    arguments = _json_string(_field(call, "argsJson", call.get("args", {})))
    json.loads(arguments)
    if not call["id"] or not call["name"]:
        raise ValueError("Work tool call requires an ID and a name")
    return {
        "id": call["id"],
        "type": "function",
        "function": {"name": call["name"], "arguments": arguments},
    }


def _tool_result(result: dict) -> dict:
    if not result["id"]:
        raise ValueError("Work tool result requires a call ID")
    return {
        "role": "tool",
        "tool_call_id": result["id"],
        "content": _json_string(_field(result, "responseJson", result.get("response", {}))),
    }


def _image_url(part: dict) -> str:
    inline = _field(part, "inlineData")
    file = _field(part, "fileData")
    if (inline is None) == (file is None):
        raise ValueError("Expected one Work image source")
    source = inline if inline is not None else file
    mime = _field(source, "mimeType")
    if mime is not None and mime not in ("image/png", "image/jpeg", "image/webp", "image/gif"):
        raise ValueError("Unsupported Work image type")
    if inline is not None:
        data = inline["data"]
        if not mime or not isinstance(data, str) or not data:
            raise ValueError("Missing Work image data or type")
        base64.b64decode(data, validate=True)
        return f"data:{mime};base64,{data}"
    return remote_url(_field(file, "fileUri"))


def _user_message(parts: list[dict]) -> dict:
    if all(part["type"] == "text" for part in parts):
        return {"role": "user", "content": "".join(part["text"] for part in parts)}
    return {"role": "user", "content": parts}


def _model_message(parts: list[dict]) -> dict | None:
    text, reasoning, calls = [], [], []
    for part in parts:
        if part.get("thought"):
            if "text" in part:
                reasoning.append(part["text"])
        elif "text" in part:
            text.append(part["text"])
        elif call := _field(part, "functionCall"):
            calls.append(_tool_call(call))
        else:
            raise ValueError("Unsupported Work model part")
    if not (text or reasoning or calls):
        return None
    message = {"role": "assistant", "content": "".join(text)}
    if reasoning:
        message["reasoning_content"] = "".join(reasoning)
    if calls:
        message["tool_calls"] = calls
    return message


def _content_messages(content: dict) -> Iterator[dict]:
    parts = content["parts"]
    if content["role"] == "model":
        if message := _model_message(parts):
            yield message
        return
    if content["role"] != "user":
        raise ValueError("Unsupported Work role")
    blocks = []
    for part in parts:
        if part.get("thought"):
            continue
        if "text" in part:
            blocks.append({"type": "text", "text": part["text"]})
        elif result := _field(part, "functionResponse"):
            if blocks:
                yield _user_message(blocks)
                blocks = []
            yield _tool_result(result)
        else:
            blocks.append({"type": "image_url", "image_url": {"url": _image_url(part)}})
    if blocks:
        yield _user_message(blocks)


def _chat_messages(contents: list[dict]) -> Iterator[dict]:
    # AW may append images or fallback text to a tool response. Chat Completions needs all
    # parallel tool results together before the next user message.
    attachments = []
    for content in contents:
        tool_result = False
        for message in _content_messages(content):
            if message["role"] == "tool":
                tool_result = True
                yield message
            elif tool_result:
                blocks = message["content"]
                if isinstance(blocks, str):
                    attachments.append({"type": "text", "text": blocks})
                else:
                    attachments.extend(blocks)
            else:
                if attachments:
                    yield _user_message(attachments)
                    attachments = []
                yield message
    if attachments:
        yield _user_message(attachments)


def _tool_spec(tool: dict) -> dict:
    parameters = _field(tool, "parametersJson", tool.get("parameters", {}))
    return {
        "type": "function",
        "function": {
            "name": tool["name"],
            "description": tool.get("description", ""),
            "parameters": json.loads(parameters) if isinstance(parameters, str) else parameters,
        },
    }


def _chat_request(body: dict, model_id: str) -> dict:
    messages = []
    if system := _field(body, "systemInstruction"):
        if not isinstance(system, str):
            raise ValueError("Work system instruction must be text")
        messages.append({"role": "system", "content": system})
    messages.extend(_chat_messages(body["contents"]))
    max_tokens = _field(body, "maxOutputTokens", 4096)
    if type(max_tokens) is not int or max_tokens <= 0:
        raise ValueError("Invalid Work output token limit")
    result = {"model": model_id, "messages": messages, "stream": True,
              "stream_options": {"include_usage": True}, "max_tokens": max_tokens}
    if tools := body.get("tools"):
        result["tools"] = [_tool_spec(tool) for tool in tools]
    for name, target in _GENERATION_OPTIONS.items():
        if (value := _field(body, name)) is not None:
            result[target] = json.loads(value) if isinstance(value, str) and value.startswith("{") else value
    return result


def _work_completion(body: dict) -> dict:
    choice = body["choices"][0]
    if choice.get("finish_reason") == "content_filter":
        raise ValueError("Model Proxy rejected the completion")
    message = choice["message"]
    parts = []
    if reasoning := message.get("reasoning_content"):
        parts.append({"text": reasoning, "thought": True})
    if content := message.get("content"):
        if not isinstance(content, str):
            raise ValueError("Model Proxy returned unsupported completion content")
        parts.append({"text": content})
    for call in message.get("tool_calls") or ():
        function = call["function"]
        arguments = function["arguments"]
        if (not call["id"] or not function["name"] or not isinstance(arguments, str) or not arguments):
            raise ValueError("Model Proxy returned an incomplete tool call")
        parts.append({"functionCall": {"id": call["id"], "name": function["name"], "argsJson": arguments}})
    if not parts and choice.get("finish_reason") not in {"length", "max_tokens"}:
        raise ValueError("Model Proxy returned an empty completion")
    usage = body.get("usage") or {}
    return {
        "content": {"role": "model", "parts": parts},
        "turnComplete": True,
        "partial": False,
        "finishReason": choice.get("finish_reason", "stop"),
        "usageMetadata": {
            "promptTokenCount": usage.get("prompt_tokens", 0),
            "candidatesTokenCount": usage.get("completion_tokens", 0),
            "totalTokenCount": usage.get("total_tokens", 0),
        },
        "rawResponseJson": json.dumps(body, ensure_ascii=False),
    }


async def _request_json(request: Request) -> dict:
    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > _MAX_REQUEST_BYTES:
            raise ValueError("Work request exceeds maximum size")
    encoding = request.headers.get("content-encoding", "identity")
    if encoding == "gzip":
        with gzip.GzipFile(fileobj=io.BytesIO(content)) as compressed:
            content = compressed.read(_MAX_REQUEST_BYTES + 1)
        if len(content) > _MAX_REQUEST_BYTES:
            raise ValueError("Work request exceeds maximum size")
    elif encoding != "identity":
        raise ValueError("Unsupported Work request encoding")
    body = json.loads(content)
    if not isinstance(body, dict):
        raise ValueError("Work request must be a JSON object")
    return body


def _work_error(status: int) -> dict:
    code = str(status)
    message = f"Model Proxy request failed (HTTP {status})"
    return {
        "errorCode": code,
        "errorMessage": message,
        "turnComplete": True,
        "rawResponseJson": json.dumps({"error": {"code": code, "message": message}}),
    }


def _business_origin(value: str | None) -> httpx.URL | None:
    if value is None:
        return None
    parsed = urlsplit(value)
    if (parsed.scheme not in ("http", "https") or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment
            or any(char.isspace() for char in value) or parsed.port == 0):
        raise ValueError("Accio Work business gateway must be an HTTP(S) origin")
    return httpx.URL(value)


def _forward_headers(headers) -> list[tuple[str, str]]:
    connection = {name.strip().lower() for name in headers.get("connection", "").split(",")}
    excluded = _HOP_HEADERS | connection | {"host", "content-length"}
    return [(name.decode("latin-1"), value.decode("latin-1"))
            for name, value in headers.raw if name.decode("latin-1").lower() not in excluded]


class AccioWorkGateway:
    """Translate one native Work agent's model traffic through Stable Model Proxy."""

    def __init__(self, proxy_url: str | None, model_id: str, *, business_url: str | None = None) -> None:
        self.token = secrets.token_urlsafe(32)
        self.model_id = model_id
        self.cli_model = "stable-" + _identifier(model_id)[:16]
        self.agent_id: str | None = None
        self._endpoint = f"{proxy_url}/v1/chat/completions" if proxy_url is not None else None
        self._business_url = _business_origin(business_url)
        self._app = Starlette(routes=[Route(
            "/{token}/{endpoint:path}", self._dispatch,
            methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        )])
        self._socket: socket.socket | None = None
        self._server: _GatewayServer | None = None
        self._server_task: asyncio.Task | None = None
        self._client: httpx.AsyncClient | None = None

    @property
    def url(self) -> str:
        if self._socket is None:
            raise RuntimeError("Work gateway is not listening")
        return f"http://127.0.0.1:{self._socket.getsockname()[1]}/{self.token}"

    async def start(self) -> None:
        if self._server_task is not None:
            return
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self._socket.bind(("127.0.0.1", 0))
            self._socket.listen(128)
            self._socket.setblocking(False)
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(None, connect=5), trust_env=False,
                cookies=CookieJar(policy=_RejectUpstreamCookies()),
            )
            self._server = _GatewayServer(uvicorn.Config(
                self._app, access_log=False, lifespan="off", ws="none",
                timeout_graceful_shutdown=2, log_level="warning",
            ))
            self._server_task = asyncio.create_task(self._server.serve(sockets=[self._socket]))
            async with asyncio.timeout(5):
                while not self._server.started:
                    if self._server_task.done():
                        await self._server_task
                        raise RuntimeError("Work gateway exited during startup")
                    await asyncio.sleep(0.01)
        except BaseException:
            await self.close()
            raise

    async def close(self) -> None:
        try:
            if self._server_task is not None and self._server is not None:
                self._server.should_exit = True
                try:
                    await asyncio.wait_for(asyncio.shield(self._server_task), 3)
                except TimeoutError:
                    self._server_task.cancel()
                    with suppress(asyncio.CancelledError):
                        await self._server_task
        finally:
            if self._socket is not None:
                self._socket.close()
            self._socket = None
            self._server_task = None
            self._server = None
            if self._client is not None:
                await self._client.aclose()
            self._client = None

    async def _dispatch(self, request: Request) -> Response:
        if not hmac.compare_digest(request.path_params["token"].encode(), self.token.encode()):
            return JSONResponse({"error": "Invalid Work gateway token"}, status_code=401)
        endpoint = request.path_params["endpoint"]
        local = endpoint in ((_GENERATE, "api/llm/config/v2") if self._business_url else (_GENERATE, *_CONTROL))
        if not local:
            if self._business_url is not None:
                response = await self._forward_business(request)
                if endpoint == "api/auth/userinfo":
                    print(json.dumps({"event": "accio_work_userinfo", "http_status": response.status_code}),
                          file=sys.stderr, flush=True)
                return response
            return JSONResponse({"error": "Unsupported Work gateway endpoint"}, status_code=404)
        if request.method != "POST":
            return JSONResponse({"error": "Work model controls require POST"}, status_code=405)
        try:
            body = await _request_json(request)
            token = body.get("token", _field(body, "accessToken"))
            if self._business_url is None and (endpoint != _GENERATE or token is not None) and (
                not isinstance(token, str) or not hmac.compare_digest(token.encode(), self.token.encode())
            ):
                return JSONResponse({"error": "Invalid Work gateway token"}, status_code=401)
            if endpoint == _GENERATE:
                return self._generate(body)
            return self._control(endpoint, body)
        except (AttributeError, ClientDisconnect, EOFError, KeyError, OSError, TypeError, ValueError, zlib.error):
            return JSONResponse({"error": "Invalid Work gateway request"}, status_code=400)

    async def _forward_business(self, request: Request) -> Response:
        assert self._business_url is not None and self._client is not None
        # Keep the caller's raw path/query, body and identity; the destination origin is fixed.
        raw_path = request.scope["raw_path"].lstrip(b"/").partition(b"/")[2]
        query = request.scope.get("query_string", b"")
        target = self._business_url.copy_with(raw_path=b"/" + raw_path + (b"?" + query if query else b""))
        try:
            outgoing = self._client.build_request(
                request.method, target, headers=_forward_headers(request.headers), content=request.stream(),
            )
            upstream = await self._client.send(outgoing, stream=True, follow_redirects=False)
        except httpx.HTTPError:
            return JSONResponse({"error": "Work business gateway request failed"}, status_code=502)
        response = StreamingResponse(
            self._business_body(upstream), status_code=upstream.status_code,
            background=BackgroundTask(upstream.aclose),
        )
        response.raw_headers = [(key.encode("latin-1"), value.encode("latin-1"))
                                for key, value in _forward_headers(upstream.headers)]
        return response

    @staticmethod
    async def _business_body(upstream: httpx.Response) -> AsyncIterator[bytes]:
        try:
            async for chunk in upstream.aiter_raw():
                yield chunk
        finally:
            await upstream.aclose()

    def _control(self, endpoint: str, body: dict) -> Response:
        if endpoint == "api/llm/config/v2":
            data = [{"provider": "accio", "providerDisplayName": "Stable", "modelList": [{
                "modelCode": self.cli_model, "modelName": self.model_id, "modelDisplayName": self.model_id,
                "contextWindow": 262144, "multimodal": True, "visible": True, "isDefault": True,
                "locked": False, "freeUse": True, "reasoningEfforts": [],
            }]}]
        elif endpoint == "api/auth/userinfo":
            data = {
                "userId": "stable-local", "accioId": "stable-local", "userName": "Stable",
                "mobileBound": True, "needBindMobile": False,
            }
        elif endpoint == "api/agent-info/create":
            if not _field(body, "agentId") or not body.get("type"):
                raise ValueError("Work agent registration requires an ID and a type")
            data = {}
        else:
            return JSONResponse({"error": "Unsupported Work gateway endpoint"}, status_code=404)
        return JSONResponse({"success": True, "data": data})

    def _generate(self, body: dict) -> Response:
        if self._endpoint is None:
            return JSONResponse({"error": "Work model is unavailable during Session setup"}, status_code=503)
        if body.get("model") != self.cli_model:
            return JSONResponse({"error": "Model is absent from the Work catalog"}, status_code=400)
        payload = _chat_request(body, self.model_id)
        headers = self._attribution(body)
        return StreamingResponse(
            self._events(payload, headers), media_type="text/event-stream",
            headers={"Cache-Control": "no-cache"},
        )

    def _attribution(self, body: dict) -> dict[str, str]:
        key = _field(body, "sessionKey")
        if self.agent_id is None or not isinstance(key, str):
            return {}
        prefix = f"agent:{self.agent_id}:main:"
        native_id = _field(body, "agentId")
        parent_id = _field(body, "parentAgentId")
        if native_id == self.agent_id and not parent_id and key.startswith(prefix) and ":sub:" not in key:
            return {"x-accio-work-agent-role": "main", "x-accio-work-agent-id": _identifier(key)}
        child = _SUBAGENT_KEY.fullmatch(key)
        if (child is not None and parent_id == self.agent_id and native_id == child["kind"]
                and child["parent"].startswith(prefix) and ":sub:" not in child["parent"]
                and _SUBAGENT_TYPE.fullmatch(native_id)):
            return {
                "x-accio-work-agent-role": "subagent",
                "x-accio-work-agent-id": _identifier(key),
                "x-accio-work-parent-agent-id": _identifier(child["parent"]),
                "x-accio-work-agent-type": child["kind"],
            }
        return {}

    async def _events(self, payload: dict, headers: dict[str, str]) -> AsyncIterator[str]:
        assert self._endpoint is not None
        task = asyncio.create_task(self._complete(payload, headers))
        try:
            while True:
                done, _ = await asyncio.wait({task}, timeout=10)
                if done:
                    break
                yield ": waiting for model\n\n"
            yield f"data: {json.dumps(task.result(), ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        finally:
            if not task.done():
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    async def _complete(self, payload: dict, headers: dict[str, str]) -> dict:
        assert self._endpoint is not None
        assert self._client is not None
        try:
            async with self._client.stream("POST", self._endpoint, json=payload, headers=headers) as response:
                response.raise_for_status()
                if response.headers.get("content-type", "").partition(";")[0].strip().lower() != "text/event-stream":
                    raise ValueError("Model Proxy response is not an event stream")
                completion = ChatCompletion()
                async for chunk in response.aiter_bytes():
                    completion.feed(chunk)
                completion.feed(b"", final=True)
                return _work_completion(completion.result())
        except httpx.HTTPStatusError as exc:
            return _work_error(exc.response.status_code)
        except (httpx.HTTPError, AttributeError, IndexError, KeyError, TypeError, ValueError):
            return _work_error(502)
