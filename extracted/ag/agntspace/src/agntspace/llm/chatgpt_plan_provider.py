"""Native AgntSpace inference through an explicitly shared ChatGPT plan.

This is deliberately separate from both API-key OpenAI inference and the
Codex vendor runtime.  It implements the constrained Sign in with ChatGPT
Responses route: every request is streamed, is not stored by the provider,
and uses only the credential record created by AgntSpace's own SIWC flow.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from agntspace.agent_execution.siwc import RESOURCE, TOKEN_ENDPOINT, TOKEN_SERVICE
from agntspace.llm.base import LLMError, LLMProvider, LLMResponse, Message, StreamChunk, ToolCall

RESPONSES_ENDPOINT = "https://api.openai.com/v1/responses"


class ChatGPTPlanProvider(LLMProvider):
    """Responses adapter for the user's own eligible ChatGPT allowance."""

    billing_mode = "subscription"
    execution_location = "cloud"

    def __init__(
        self,
        credential_store: object,
        *,
        model: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._credentials = credential_store
        self._model = model.removeprefix("openai/")
        self._transport = transport
        self._healthy = True
        self._last_error = ""

    @property
    def model_name(self) -> str:
        return f"openai/{self._model}"

    @property
    def healthy(self) -> bool:
        return self._healthy

    @property
    def last_error(self) -> str:
        return self._last_error

    def _record(self) -> dict[str, Any]:
        self._credentials.refresh_if_changed()
        record = self._credentials.get(TOKEN_SERVICE) or {}
        scopes = set(record.get("scopes") or [])
        if record.get("auth_mode") != "siwc" or not record.get("access_token"):
            raise LLMError(
                "Connect ChatGPT in My models before using this target.",
                provider="openai-chatgpt-plan",
                model=self.model_name,
                provider_wide=True,
            )
        if "chatgpt.tokens.use.direct" not in scopes:
            raise LLMError(
                "ChatGPT plan usage was not granted for AgntSpace.",
                provider="openai-chatgpt-plan",
                model=self.model_name,
                provider_wide=True,
            )
        return record

    @staticmethod
    def _expired(record: dict[str, Any]) -> bool:
        try:
            expires = datetime.fromisoformat(str(record.get("expires_at") or ""))
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=UTC)
            return expires <= datetime.now(UTC) + timedelta(seconds=60)
        except (TypeError, ValueError):
            return False

    async def _token(self) -> str:
        record = self._record()
        if self._expired(record):
            record = await self._refresh(record)
        return str(record["access_token"])

    async def _refresh(self, record: dict[str, Any]) -> dict[str, Any]:
        client_id = str(record.get("client_id") or "")
        refresh_token = str(record.get("refresh_token") or "")
        if not client_id or not refresh_token:
            raise LLMError(
                "ChatGPT access expired. Reconnect it in My models.",
                provider="openai-chatgpt-plan",
                model=self.model_name,
                provider_wide=True,
            )
        try:
            async with httpx.AsyncClient(timeout=30, transport=self._transport) as client:
                response = await client.post(
                    TOKEN_ENDPOINT,
                    data={
                        "grant_type": "refresh_token",
                        "client_id": client_id,
                        "refresh_token": refresh_token,
                        "resource": RESOURCE,
                    },
                )
                response.raise_for_status()
                replacement = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise LLMError(
                "ChatGPT access could not be refreshed. Reconnect it in My models.",
                provider="openai-chatgpt-plan",
                model=self.model_name,
                original=exc,
                provider_wide=True,
            ) from exc
        scopes = set(str(replacement.get("scope") or "").split()) or set(
            record.get("scopes") or []
        )
        if "chatgpt.tokens.use.direct" not in scopes:
            raise LLMError(
                "ChatGPT plan usage is no longer authorized for AgntSpace.",
                provider="openai-chatgpt-plan",
                model=self.model_name,
                provider_wide=True,
            )
        if not replacement.get("access_token") or not replacement.get("refresh_token"):
            raise LLMError(
                "ChatGPT returned an incomplete refreshed session.",
                provider="openai-chatgpt-plan",
                model=self.model_name,
                provider_wide=True,
            )
        now = datetime.now(UTC)
        updated = {
            **record,
            "access_token": str(replacement["access_token"]),
            "refresh_token": str(replacement["refresh_token"]),
            "scopes": sorted(scopes),
            "saved_at": now.isoformat(),
            "expires_at": (
                now + timedelta(seconds=int(replacement.get("expires_in") or 3600))
            ).isoformat(),
        }
        if replacement.get("id_token"):
            updated["id_token"] = str(replacement["id_token"])
        self._credentials.set(TOKEN_SERVICE, updated)
        return updated

    @staticmethod
    def _input(messages: list[Message]) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for message in messages:
            if message.role == "tool" and message.tool_call_id:
                items.append({
                    "type": "function_call_output",
                    "call_id": message.tool_call_id,
                    "output": message.content if isinstance(message.content, str) else json.dumps(message.content),
                })
                continue
            if message.role == "assistant" and isinstance(message.content, dict):
                content = message.content
                text = content.get("content")
                if text:
                    items.append({"role": "assistant", "content": str(text)})
                for call in content.get("tool_calls") or []:
                    fn = call.get("function") or {}
                    items.append({
                        "type": "function_call",
                        "call_id": str(call.get("id") or ""),
                        "name": str(fn.get("name") or ""),
                        "arguments": str(fn.get("arguments") or "{}"),
                    })
                continue
            content = message.content
            if isinstance(content, list):
                converted: list[dict[str, Any]] = []
                for part in content:
                    if not isinstance(part, dict):
                        converted.append({"type": "input_text", "text": str(part)})
                    elif part.get("type") in {"text", "input_text"}:
                        converted.append({"type": "input_text", "text": str(part.get("text") or "")})
                    elif part.get("type") == "image_url":
                        image = part.get("image_url") or {}
                        converted.append({"type": "input_image", "image_url": str(image.get("url") or "")})
                content = converted
            items.append({"role": message.role, "content": content})
        return items

    @staticmethod
    def _tools(tools: list[dict]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for tool in tools:
            fn = tool.get("function") if isinstance(tool, dict) else None
            if not isinstance(fn, dict) or not fn.get("name"):
                continue
            row: dict[str, Any] = {
                "type": "function",
                "name": str(fn["name"]),
                "parameters": fn.get("parameters") or {"type": "object", "properties": {}},
                "strict": False,
            }
            if fn.get("description"):
                row["description"] = str(fn["description"])
            out.append(row)
        return out

    @staticmethod
    def _error(event: dict[str, Any]) -> tuple[str, bool, bool]:
        response = event.get("response") if isinstance(event.get("response"), dict) else {}
        error = response.get("error") if isinstance(response.get("error"), dict) else {}
        code = str(error.get("code") or event.get("type") or "subscription_response_failed")
        retryable = code in {
            "subscription_sharing_usage_unavailable",
            "subscription_sharing_user_unavailable",
        }
        provider_wide = code in {
            "subscription_sharing_user_not_eligible",
            "subscription_sharing_usage_limit_exceeded",
            "subscription_sharing_invalid_user",
            "chatpass_v2_scope_not_authorized",
            "chatpass_v2_invalid_authorization_context",
        }
        return code, retryable, provider_wide

    @staticmethod
    def _completed_response(payload: dict[str, Any], model: str) -> LLMResponse:
        text: list[str] = []
        calls: list[ToolCall] = []
        raw_calls: list[dict[str, Any]] = []
        for item in payload.get("output") or []:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "message":
                for part in item.get("content") or []:
                    if isinstance(part, dict) and part.get("type") == "output_text":
                        text.append(str(part.get("text") or ""))
            elif item.get("type") == "function_call":
                raw = str(item.get("arguments") or "{}")
                try:
                    parsed = json.loads(raw)
                    if not isinstance(parsed, dict):
                        parsed = {"value": parsed}
                except json.JSONDecodeError as exc:
                    from agntspace.llm.base import unparseable_arguments
                    parsed = unparseable_arguments(raw, str(exc))
                call_id = str(item.get("call_id") or item.get("id") or "")
                name = str(item.get("name") or "")
                calls.append(ToolCall(id=call_id, name=name, input=parsed))
                raw_calls.append({
                    "id": call_id,
                    "type": "function",
                    "function": {"name": name, "arguments": raw},
                })
        usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
        content = "".join(text)
        return LLMResponse(
            content=content,
            model=f"openai/{str(payload.get('model') or model).removeprefix('openai/')}",
            input_tokens=int(usage.get("input_tokens") or 0),
            output_tokens=int(usage.get("output_tokens") or 0),
            provider_cost=None,
            stop_reason="tool_use" if calls else "stop",
            tool_calls=calls,
            raw_content={"role": "assistant", "content": content or None, "tool_calls": raw_calls} if raw_calls else content,
        )

    def _stream_request(
        self,
        messages: list[Message],
        *,
        system: str | None,
        model: str | None,
        tools: list[dict] | None,
    ) -> AsyncIterator[StreamChunk]:
        async def run() -> AsyncIterator[StreamChunk]:
            token = await self._token()
            selected = (model or self._model).removeprefix("openai/")
            body: dict[str, Any] = {
                "model": selected,
                "input": self._input(messages),
                "store": False,
                "stream": True,
            }
            if system:
                body["instructions"] = system.replace("\x00\x00__AGNT_STABLE_VOLATILE_BOUNDARY__\x00\x00", "")
            converted_tools = self._tools(tools or [])
            if converted_tools:
                body["tools"] = converted_tools
            completed: dict[str, Any] | None = None
            request_id = ""
            try:
                async with httpx.AsyncClient(timeout=180, transport=self._transport) as client:
                    async with client.stream(
                        "POST",
                        RESPONSES_ENDPOINT,
                        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                        json=body,
                    ) as response:
                        request_id = str(response.headers.get("x-request-id") or "")
                        if not response.is_success:
                            raw = await response.aread()
                            try:
                                detail = json.loads(raw).get("detail") or json.loads(raw).get("error", {}).get("code")
                            except (json.JSONDecodeError, AttributeError):
                                detail = ""
                            raise LLMError(
                                str(detail or f"ChatGPT plan request failed ({response.status_code})."),
                                provider="openai-chatgpt-plan",
                                model=f"openai/{selected}",
                                retryable=response.status_code >= 500,
                                provider_wide=response.status_code in {401, 403, 429},
                            )
                        async for line in response.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            raw = line[5:].strip()
                            if not raw or raw == "[DONE]":
                                continue
                            event = json.loads(raw)
                            event_type = str(event.get("type") or "")
                            if event_type == "response.output_text.delta":
                                yield StreamChunk(delta=str(event.get("delta") or ""))
                            elif event_type in {"response.failed", "response.incomplete"}:
                                reason, retryable, provider_wide = self._error(event)
                                raise LLMError(
                                    reason,
                                    provider="openai-chatgpt-plan",
                                    model=f"openai/{selected}",
                                    retryable=retryable,
                                    provider_wide=provider_wide,
                                )
                            elif event_type == "response.completed":
                                completed = event.get("response") or {}
            except LLMError:
                self._healthy = False
                raise
            except (httpx.HTTPError, json.JSONDecodeError) as exc:
                self._healthy = False
                self._last_error = f"subscription_transport_error:{request_id}"
                raise LLMError(
                    "ChatGPT plan inference was interrupted.",
                    provider="openai-chatgpt-plan",
                    model=f"openai/{selected}",
                    original=exc,
                    retryable=True,
                ) from exc
            if completed is None:
                self._healthy = False
                raise LLMError(
                    "ChatGPT plan stream ended before completion.",
                    provider="openai-chatgpt-plan",
                    model=f"openai/{selected}",
                    retryable=True,
                )
            self._healthy = True
            self._last_error = ""
            yield StreamChunk(
                delta="",
                done=True,
                response=self._completed_response(completed, selected),
            )

        return run()

    def stream(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        return self._stream_request(messages, system=system, model=model, tools=None)

    def stream_with_tools(
        self,
        messages: list[Message],
        tools: list[dict],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        return self._stream_request(messages, system=system, model=model, tools=tools)

    async def complete(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        response_schema: dict | None = None,
        fallback_models: list[str] | None = None,
    ) -> LLMResponse:
        terminal: LLMResponse | None = None
        async for chunk in self.stream(messages, system=system, model=model):
            if chunk.response is not None:
                terminal = chunk.response
        if terminal is None:  # pragma: no cover - stream enforces terminal response
            raise RuntimeError("ChatGPT plan response missing")
        return terminal

    async def complete_with_tools(
        self,
        messages: list[Message],
        tools: list[dict],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> LLMResponse:
        terminal: LLMResponse | None = None
        async for chunk in self.stream_with_tools(messages, tools, system=system, model=model):
            if chunk.response is not None:
                terminal = chunk.response
        if terminal is None:  # pragma: no cover
            raise RuntimeError("ChatGPT plan response missing")
        return terminal
