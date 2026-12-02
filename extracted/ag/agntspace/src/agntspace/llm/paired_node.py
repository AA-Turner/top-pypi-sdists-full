"""LLM provider over the existing authenticated paired-machine channel."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from typing import Any

from agntspace.llm.attribution import InferenceAttribution, current_requested_target
from agntspace.llm.base import LLMError, LLMProvider, LLMResponse, Message, StreamChunk, ToolCall


def parse_paired_target(target_id: str) -> tuple[str, str, str] | None:
    if not target_id.startswith("node:"):
        return None
    parts = target_id.split(":", 3)
    if len(parts) != 4 or not all(parts[1:]):
        return None
    return parts[1], parts[2], parts[3]


def _messages(messages: list[Message], system: str | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if system:
        out.append({"role": "system", "content": system})
    for message in messages:
        if not isinstance(message.content, str):
            raise LLMError(
                "This paired inference node supports text messages only for this model.",
                provider="paired-node",
            )
        item: dict[str, Any] = {"role": message.role, "content": message.content}
        if message.tool_call_id:
            item["tool_call_id"] = message.tool_call_id
        out.append(item)
    return out


class PairedNodeProvider(LLMProvider):
    """Execute inference on a joined machine without exposing a public API."""

    def __init__(self, machine_service: Any) -> None:
        self._machines = machine_service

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
        del fallback_models
        return await self._complete(
            messages,
            tools=[],
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
            model=model,
            response_schema=response_schema,
        )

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
        del fallback_models
        return await self._complete(
            messages,
            tools=tools,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
            model=model,
            response_schema=None,
        )

    async def _complete(
        self,
        messages: list[Message],
        *,
        tools: list[dict],
        system: str | None,
        max_tokens: int,
        temperature: float,
        model: str | None,
        response_schema: dict | None,
    ) -> LLMResponse:
        target_id = current_requested_target()
        parsed = parse_paired_target(target_id)
        if parsed is None:
            raise LLMError("The paired inference target is no longer selected.", provider="paired-node")
        machine_id, provider, target_model = parsed
        if provider != "ollama":
            raise LLMError("This paired inference provider is not supported.", provider="paired-node")
        if model and model not in {target_model, f"ollama/{target_model}"}:
            raise LLMError(
                "An auxiliary call requested a different model, so AgntSpace refused to leave the selected inference node.",
                provider="paired-node",
                model=model,
            )
        machine = await self._machines.get(machine_id)
        if not machine.get("online"):
            raise LLMError(
                f"Inference node {machine.get('name') or machine_id} is offline. Bring its machine agent online or select another model.",
                provider="paired-node",
                model=target_model,
                retryable=True,
            )
        inference = machine.get("inference") if isinstance(machine.get("inference"), dict) else {}
        if target_model not in (inference.get("models") or []):
            raise LLMError(
                f"{target_model} is not installed on inference node {machine.get('name') or machine_id}. Install it there explicitly or select another model.",
                provider="paired-node",
                model=target_model,
            )
        secret = {
            "messages_json": json.dumps(_messages(messages, system), ensure_ascii=False, separators=(",", ":")),
            "tools_json": json.dumps(tools, ensure_ascii=False, separators=(",", ":")),
        }
        payload: dict[str, Any] = {
            "model": target_model,
            "max_tokens": max(1, min(int(max_tokens), 32768)),
            "temperature": max(0.0, min(float(temperature), 2.0)),
        }
        if response_schema:
            secret["response_schema_json"] = json.dumps(response_schema, separators=(",", ":"))
        job = await self._machines.enqueue(
            machine_id,
            "inference",
            payload,
            summary=f"Inference with {target_model}",
            requested_by="llm-routing",
            secret=secret,
        )
        try:
            done = await self._machines.wait_for_job(job["id"], timeout_seconds=300)
        except TimeoutError as exc:
            raise LLMError(
                "The paired inference node did not finish before the time limit.",
                provider="paired-node",
                model=target_model,
                original=exc,
                retryable=True,
            ) from exc
        if done["status"] != "succeeded":
            reason = done.get("error") or f"paired inference ended as {done['status']}"
            raise LLMError(str(reason), provider="paired-node", model=target_model, retryable=done["status"] == "lost")
        try:
            body = json.loads(done.get("output") or "{}")
        except ValueError as exc:
            raise LLMError("The paired inference node returned a malformed result.", provider="paired-node", model=target_model, original=exc) from exc
        if body.get("schema_version") != 1:
            raise LLMError("The paired inference node uses an incompatible result protocol.", provider="paired-node", model=target_model)
        tool_calls: list[ToolCall] = []
        for item in body.get("tool_calls") or []:
            function = item.get("function") if isinstance(item, dict) else None
            if not isinstance(function, dict) or not function.get("name"):
                continue
            arguments = function.get("arguments")
            tool_calls.append(ToolCall(
                id=str(item.get("id") or uuid.uuid4().hex),
                name=str(function["name"]),
                input=arguments if isinstance(arguments, dict) else {},
            ))
        actual_model = str(body.get("model") or target_model)
        response = LLMResponse(
            content=str(body.get("content") or ""),
            model=f"ollama/{actual_model}",
            input_tokens=max(0, int(body.get("input_tokens") or 0)),
            output_tokens=max(0, int(body.get("output_tokens") or 0)),
            provider_cost=0.0,
            stop_reason=str(body.get("stop_reason") or "stop"),
            tool_calls=tool_calls,
        )
        call_id = uuid.uuid4().hex
        response.attribution = InferenceAttribution(
            requested_target_id=target_id,
            requested_model=target_model,
            actual_target_id=f"node:{machine_id}:ollama:{actual_model}",
            actual_model=response.model,
            billing_mode="api" if actual_model.endswith(":cloud") else "free",
            execution_location="cloud" if actual_model.endswith(":cloud") else "remote_node",
            runtime_id="paired-machine-agent",
            account_ref=machine_id,
            call_id=call_id,
            attempt_id=job["id"],
        ).normalized()
        return response

    async def stream(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        response = await self.complete(
            messages,
            system=system,
            max_tokens=max_tokens,
            temperature=temperature,
            model=model,
            fallback_models=fallback_models,
        )
        if response.content:
            yield StreamChunk(delta=response.content)
        yield StreamChunk(delta="", done=True, response=response)


__all__ = ["PairedNodeProvider", "parse_paired_target"]
