"""Explicit Messages <-> Chat Completions mappings."""

from __future__ import annotations

import base64
import json

from model_proxy.protocols.usage import counts, merge
from model_proxy.protocols import input_content, openai_chat, output_format
from model_proxy.protocols.sse import encode


def _keys(value: object, allowed: set[str]) -> None:
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValueError("Unsupported Messages field or content feature.")


def _string(value, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string.")
    return value


def _text(content, *, allow_cache_control: bool = False) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        raise ValueError("Expected text or text content blocks.")
    parts = []
    for block in content:
        allowed = {"type", "text", "cache_control"} if allow_cache_control else {"type", "text"}
        _keys(block, allowed)
        if block.get("type") != "text":
            raise ValueError("Only text content is supported here.")
        if "cache_control" in block and not isinstance(block["cache_control"], dict):
            raise ValueError("cache_control must be an object.")
        parts.append(_string(block.get("text"), "text"))
    return "".join(parts)


def _assistant(content: list) -> dict:
    result = {"role": "assistant", "content": None}
    text, reasoning, calls = [], [], []
    for block in content:
        if not isinstance(block, dict):
            raise ValueError("Content blocks must be objects.")
        kind = block.get("type")
        if kind == "text":
            text.append(_text([block], allow_cache_control=True))
        elif kind == "thinking":
            _keys(block, {"type", "thinking", "signature"})
            # Claude may replay unsigned converted reasoning with an empty signature.
            if "signature" in block and _string(block["signature"], "signature") != "":
                raise ValueError("Signed thinking cannot be converted to Chat.")
            reasoning.append(_string(block.get("thinking"), "thinking"))
        elif kind == "tool_use":
            _keys(block, {"type", "id", "name", "input", "cache_control"})
            if "cache_control" in block and not isinstance(block["cache_control"], dict):
                raise ValueError("cache_control must be an object.")
            if not isinstance(block.get("input"), dict):
                raise ValueError("tool_use.input must be an object.")
            calls.append({
                "id": _string(block.get("id"), "tool_use.id"),
                "type": "function",
                "function": {"name": _string(block.get("name"), "tool_use.name"),
                             "arguments": json.dumps(block["input"], ensure_ascii=False)},
            })
        else:
            raise ValueError("Unsupported assistant content block.")
    if text:
        result["content"] = "".join(text)
    if reasoning:
        result["reasoning_content"] = "".join(reasoning)
    if calls:
        result["tool_calls"] = calls
    return result


def media_data_url(block: dict) -> str:
    """Return a Messages image URL or encode an inline image or PDF as a data URL."""
    is_pdf = block.get("type") == "document"
    _keys(block, {"type", "source"} if is_pdf else {"type", "source", "cache_control"})
    if "cache_control" in block and not isinstance(block["cache_control"], dict):
        raise ValueError("cache_control must be an object.")
    source = block.get("source")
    if not is_pdf and isinstance(source, dict) and source.get("type") == "url":
        _keys(source, {"type", "url"})
        try:
            return input_content.remote_url(source.get("url"))
        except ValueError as exc:
            raise ValueError(f"image.source.url: {exc}") from exc
    _keys(source, {"type", "media_type", "data"})
    assert isinstance(source, dict)  # Established by _keys.
    media_type = source.get("media_type")
    if source.get("type") != "base64":
        raise ValueError("Expected a base64 media source.")
    data = _string(source.get("data"), "source.data")
    if is_pdf:
        if media_type != "application/pdf" or not base64.b64decode(data, validate=True).startswith(b"%PDF-"):
            raise ValueError("Document data must contain a PDF.")
    else:
        try:
            input_content.validate_image_data(media_type, data)
        except ValueError as exc:
            raise ValueError(f"image.source.media_type or image.source.data: {exc}") from exc
    return f"data:{media_type};base64,{data}"


def _request_content(content, *, allow_cache_control: bool = False):
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        raise ValueError("Expected text, image or PDF content blocks.")
    parts = []
    for block in content:
        kind = block.get("type") if isinstance(block, dict) else None
        if kind == "document":
            parts.append({"type": "file", "file": {
                "filename": "document.pdf", "file_data": media_data_url(block)}})
        elif kind == "image":
            parts.append({"type": "image_url", "image_url": {"url": media_data_url(block)}})
        else:
            parts.append({"type": "text", "text": _text([block], allow_cache_control=allow_cache_control)})
    if all(part["type"] == "text" for part in parts):
        return "".join(part["text"] for part in parts)
    return parts


def _tool_result(block: dict) -> tuple[dict, list]:
    _keys(block, {"type", "tool_use_id", "content", "is_error", "cache_control"})
    if block.get("type") != "tool_result" or type(block.get("is_error", False)) is not bool:
        raise ValueError("Unsupported tool result or user content block.")
    if "cache_control" in block and not isinstance(block["cache_control"], dict):
        raise ValueError("cache_control must be an object.")
    result = _request_content(block.get("content", ""))
    call_id = _string(block.get("tool_use_id"), "tool_use_id")
    prefix = "Tool execution failed:\n" if block.get("is_error", False) else ""
    message = {"role": "tool", "tool_call_id": call_id}
    if isinstance(result, str):
        return {**message, "content": prefix + result}, []

    files = [part for part in result if part["type"] == "file"]
    attachments = []
    if files:
        # The Chat file attachment path is separate from image tool content.
        description = f"PDF tool result for tool_call_id {call_id}"
        heading = {"type": "text", "text": prefix + description + ":"}
        if not any(part["type"] == "image_url" for part in result):
            return {**message, "content": prefix + description + " is attached in the following user message."}, [
                heading, *result]
        attachments = [heading, *files]
        result = [part for part in result if part["type"] != "file"]
    if prefix:
        result.insert(0, {"type": "text", "text": prefix})
    return {**message, "content": result}, attachments


def _user(content: list) -> list[dict]:
    messages, user_blocks, attachments = [], [], []
    for block in content:
        if not isinstance(block, dict):
            raise ValueError("Content blocks must be objects.")
        if block.get("type") in ("text", "image", "document"):
            user_blocks.append(block)
            continue
        if user_blocks:
            messages.append({"role": "user", "content": _request_content(user_blocks, allow_cache_control=True)})
            user_blocks = []
        result, parts = _tool_result(block)
        messages.append(result)
        attachments.extend(parts)
    if attachments:
        messages.append({"role": "user", "content": attachments})
    if user_blocks or not messages:
        messages.append({"role": "user", "content": _request_content(user_blocks, allow_cache_control=True)})
    return messages


def _append_user_messages(messages: list, converted: list, pending: list) -> None:
    for message in converted:
        after_tool = messages and messages[-1]["role"] == "tool"
        if message["role"] == "user" and (pending or (after_tool and isinstance(message["content"], list))):
            pending.append(message)
        else:
            messages.append(message)


def _messages(payload: dict) -> list[dict]:
    messages, pending = [], []
    if "system" in payload:
        messages.append({"role": "system", "content": _text(payload["system"], allow_cache_control=True)})
    for message in payload["messages"]:
        allowed = {"role", "content"}
        if isinstance(message, dict) and message.get("role") == "system":
            allowed.add("output_config")
        _keys(message, allowed)
        role, content = message.get("role"), message.get("content")
        if role != "user" and pending:
            messages.extend(pending)
            pending = []
        if role == "system":
            messages.append({"role": "system", "content": _text(content, allow_cache_control=True)})
            continue
        if role not in {"user", "assistant"}:
            raise ValueError("Messages role must be user, assistant or system.")
        if isinstance(content, str):
            converted = [{"role": role, "content": content}]
        elif isinstance(content, list):
            converted = [_assistant(content)] if role == "assistant" else _user(content)
        else:
            raise ValueError("Message content must be text or content blocks.")
        if role == "user":
            _append_user_messages(messages, converted, pending)
        else:
            messages.extend(converted)
    messages.extend(pending)
    return messages


def _tools(value) -> list[dict]:
    if not isinstance(value, list):
        raise ValueError("tools must be an array.")
    tools = []
    for tool in value:
        _keys(tool, {"name", "description", "input_schema"})
        function = {"parameters" if key == "input_schema" else key: value for key, value in tool.items()}
        tools.append({"type": "function", "function": function})
    return tools


def _tool_choice(value: dict) -> dict:
    _keys(value, {"type", "name", "disable_parallel_tool_use"})
    kind = value.get("type")
    if kind == "tool":
        choice = {"type": "function", "function": {"name": _string(value.get("name"), "tool name")}}
    elif kind in {"auto", "any", "none"} and "name" not in value:
        choice = "required" if kind == "any" else kind
    else:
        raise ValueError("Unsupported tool_choice.")
    result = {"tool_choice": choice}
    if "disable_parallel_tool_use" in value:
        if not isinstance(value["disable_parallel_tool_use"], bool):
            raise ValueError("disable_parallel_tool_use must be a boolean.")
        result["parallel_tool_calls"] = not value["disable_parallel_tool_use"]
    return result


def _output_effort(config: dict, *, top_level: bool) -> str | None:
    _keys(config, {"effort", "format"} if top_level else {"effort"})
    return config.get("effort")


def _request_options(payload: dict) -> dict:
    for field in ("metadata", "context_management"):
        if field in payload and not isinstance(payload[field], dict):
            raise ValueError(f"{field} must be an object.")
    if "thinking" in payload:
        thinking = payload["thinking"]
        _keys(thinking, {"type", "display"})
        if (thinking.get("type") not in {"adaptive", "disabled"}
                or thinking.get("display") not in (None, "omitted")
                or (thinking["type"] == "disabled" and "display" in thinking)):
            raise ValueError("Unsupported thinking configuration for Chat.")
    effort = _output_effort(payload["output_config"], top_level=True) if "output_config" in payload else None
    pending = effort
    for message in payload["messages"]:
        if message["role"] == "system" and "output_config" in message:
            override = _output_effort(message["output_config"], top_level=False)
            if override is not None:
                pending = override
        elif message["role"] == "user":
            effort = pending
    if payload.get("thinking", {}).get("type") == "disabled":
        effort = "none"
    result = {"reasoning_effort": effort} if effort is not None else {}
    if (format_ := output_format.from_messages(payload.get("output_config", {}).get("format"))) is not None:
        result["response_format"] = output_format.to_chat(format_)
    return result


def request_body(payload: dict) -> dict:
    _keys(payload, {"model", "messages", "max_tokens", "system", "stream", "temperature", "top_p",
                    "stop_sequences", "tools", "tool_choice", "metadata", "context_management",
                    "thinking", "output_config"})
    openai_chat.request_body(payload)
    result = {key: payload[key] for key in ("model", "stream", "temperature", "top_p")
              if key in payload}
    if "max_tokens" in payload:
        result["max_completion_tokens"] = payload["max_tokens"]
    result["messages"] = _messages(payload)
    if "stop_sequences" in payload:
        result["stop"] = payload["stop_sequences"]
    if "tools" in payload:
        result["tools"] = _tools(payload["tools"])
    if "tool_choice" in payload:
        result.update(_tool_choice(payload["tool_choice"]))
    result.update(_request_options(payload))
    return result


def usage(value) -> dict:
    parsed = counts(value, "prompt_tokens", "completion_tokens")
    return {"input_tokens": parsed["prompt_tokens"], "output_tokens": parsed["completion_tokens"]}


def stop_reason(value) -> str:
    mapping = {"stop": "end_turn", "end_turn": "end_turn", "length": "max_tokens", "tool_calls": "tool_use"}
    if not isinstance(value, str) or value not in mapping:
        raise ValueError("Unsupported upstream finish reason.")
    return mapping[value]


def tool_content(call: dict) -> dict:
    _keys(call, {"id", "type", "function", "index"})
    if call.get("type", "function") != "function" or not isinstance(call.get("function"), dict):
        raise ValueError("Unsupported upstream tool call.")
    function = call["function"]
    _keys(function, {"name", "arguments"})
    arguments = json.loads(_string(function.get("arguments"), "tool arguments"))
    json.dumps(arguments, allow_nan=False)
    if not isinstance(arguments, dict):
        raise ValueError("Upstream tool arguments must be an object.")
    return {"type": "tool_use", "id": _string(call.get("id"), "tool id"),
            "name": _string(function.get("name"), "tool name"), "input": arguments}


def _content(message: dict) -> list[dict]:
    _keys(message, {"role", "content", "reasoning_content", "reasoning", "reasoning_details", "tool_calls", "refusal"})
    if message.get("role") != "assistant" or message.get("refusal"):
        raise ValueError("Unsupported upstream message.")
    content = []
    reasoning = openai_chat.reasoning_text(message)
    if reasoning is not None:
        value = _string(reasoning, "reasoning")
        # Chat has no opaque thinking carrier. Keep the text for client replay,
        # even when Messages requested display=omitted; never invent a signature.
        content.append({"type": "thinking", "thinking": value})
    if message.get("content") is not None:
        content.append({"type": "text", "text": _string(message["content"], "content")})
    calls = message.get("tool_calls")
    calls = [] if calls in (None, "") else calls
    if not isinstance(calls, list):
        raise ValueError("Invalid upstream tool calls.")
    content.extend(tool_content(call) for call in calls)
    return content


def response_body(payload: dict) -> dict:
    openai_chat.response_body(payload)
    if len(payload["choices"]) != 1:
        raise ValueError("Messages requires one upstream choice.")
    choice = payload["choices"][0]
    content = _content(choice["message"])
    reason = stop_reason(choice.get("finish_reason"))
    # Some Chat providers terminate valid tool calls with a normal stop.
    if reason == "end_turn" and any(block["type"] == "tool_use" for block in content):
        reason = "tool_use"
    return {"id": _string(payload.get("id"), "id"), "type": "message", "role": "assistant",
            "model": _string(payload.get("model"), "model"),
            "content": content, "stop_reason": reason, "stop_sequence": None,
            "usage": usage(payload.get("usage"))}


class Stream:
    """Request-local translation; buffer tools until their complete identity is known."""

    def __init__(self) -> None:
        self.started = False
        self.active: str | None = None
        self.index = -1
        self.tools: dict[int, dict] = {}
        self.tokens = usage(None)
        self.reason: str | None = None
        self.tool_size = 0

    def accept(self, payload: dict) -> list[bytes]:
        events = []
        if not self.started:
            message = {"id": _string(payload.get("id"), "id"), "model": _string(payload.get("model"), "model"),
                       "type": "message", "role": "assistant", "content": [], "stop_reason": None,
                       "stop_sequence": None, "usage": usage(payload.get("usage"))}
            events.append(encode({"type": "message_start", "message": message}, "message_start"))
            self.started = True
        if payload.get("usage") is not None:
            self.tokens = merge(self.tokens, usage(payload["usage"]))
        choices = payload["choices"]
        if not choices:
            return events
        if len(choices) != 1 or choices[0]["index"] != 0:
            raise ValueError("Messages requires one upstream choice.")
        choice = choices[0]
        events.extend(self._delta(choice["delta"]))
        if choice.get("finish_reason") is not None:
            self.reason = stop_reason(choice["finish_reason"])
        return events

    def _delta(self, delta: dict) -> list[bytes]:
        _keys(delta, {"role", "content", "reasoning_content", "reasoning", "reasoning_details",
                      "tool_calls", "refusal"})
        if delta.get("refusal") or delta.get("role") not in (None, "", "assistant"):
            raise ValueError("Unsupported upstream delta.")
        events = []
        for value, kind in ((openai_chat.reasoning_text(delta), "thinking"), (delta.get("content"), "text")):
            if value is not None:
                value = _string(value, kind)
                # Providers may send both fields on every delta, with the unused
                # one empty. Empty fragments must not close the active block.
                if value:
                    events.extend(self._text(kind, value))
        calls = delta.get("tool_calls") or []
        if not isinstance(calls, list):
            raise ValueError("Invalid upstream tool deltas.")
        for call in calls:
            self._tool(call)
        return events

    def _tool(self, call: dict) -> None:
        _keys(call, {"index", "id", "type", "function"})
        self.tool_size += len(json.dumps(call, ensure_ascii=False))
        if self.tool_size > 8 * 1024 * 1024:
            raise ValueError("Upstream tool content exceeds the supported size.")
        if type(call.get("index")) is not int or call["index"] < 0 or call.get("type", "function") != "function":
            raise ValueError("Invalid upstream tool index or type.")
        target = self.tools.setdefault(call["index"], {"id": "", "type": "function",
                                                     "function": {"name": "", "arguments": ""}})
        if call.get("id") is not None:
            target["id"] += _string(call["id"], "tool id")
        function = call.get("function") or {}
        _keys(function, {"name", "arguments"})
        for field in ("name", "arguments"):
            if function.get(field) is not None:
                fragment = _string(function[field], field)
                target["function"][field] += fragment

    def _close(self) -> list[bytes]:
        if self.active is None:
            return []
        self.active = None
        return [encode({"type": "content_block_stop", "index": self.index}, "content_block_stop")]

    def _text(self, kind: str, value: str) -> list[bytes]:
        events = []
        if self.active != kind:
            events.extend(self._close())
            self.index += 1
            self.active = kind
            events.append(encode({"type": "content_block_start", "index": self.index,
                                  "content_block": {"type": kind, kind: ""}}, "content_block_start"))
        events.append(encode({"type": "content_block_delta", "index": self.index,
                              "delta": {"type": f"{kind}_delta", kind: value}}, "content_block_delta"))
        return events

    def finish(self) -> list[bytes]:
        if not self.started or self.reason is None:
            raise ValueError("Incomplete upstream Messages stream.")
        # Validate every tool before emitting any terminal success events.
        blocks = [tool_content(call) for _, call in sorted(self.tools.items())]
        reason = "tool_use" if blocks and self.reason == "end_turn" else self.reason
        events = self._close()
        for block in blocks:
            self.index += 1
            arguments = json.dumps(block["input"], ensure_ascii=False)
            events.extend([
                encode({"type": "content_block_start", "index": self.index,
                        "content_block": {**block, "input": {}}}, "content_block_start"),
                encode({"type": "content_block_delta", "index": self.index,
                        "delta": {"type": "input_json_delta", "partial_json": arguments}}, "content_block_delta"),
                encode({"type": "content_block_stop", "index": self.index}, "content_block_stop"),
            ])
        events.extend([
            encode({"type": "message_delta", "delta": {"stop_reason": reason, "stop_sequence": None},
                    "usage": self.tokens}, "message_delta"),
            encode({"type": "message_stop"}, "message_stop"),
        ])
        return events
