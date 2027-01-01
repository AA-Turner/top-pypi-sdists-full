"""Stateless cross-protocol requests and bounded Responses SSE conversion."""

from __future__ import annotations

import json
from collections.abc import Iterator
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from model_proxy.protocols.usage import counts
from model_proxy.protocols import anthropic_messages, input_content, openai_chat, output_format
from model_proxy.protocols.responses_reasoning import ChatReasoningReplay, ReasoningReplay, has_replayable_reasoning
from model_proxy.types.endpoint import ModelEndpoint


_LIMIT = 8 * 1024 * 1024
_CHAT_FIELDS = {"model", "messages", "stream", "stream_options", "tools", "tool_choice",
                "parallel_tool_calls", "max_tokens", "max_completion_tokens", "temperature", "top_p",
                "reasoning_effort", "n", "response_format"}
_MESSAGE_FIELDS = {"model", "messages", "system", "max_tokens", "stream", "temperature", "top_p",
                   "tools", "tool_choice", "thinking", "output_config", "metadata", "context_management"}


def _keys(value: Any, allowed: set[str]) -> dict:
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValueError("Unsupported Responses field or content.")
    return value


def _string(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("Expected a string.")
    return value


def _identifier(value: Any) -> str:
    if not _string(value):
        raise ValueError("Expected a nonempty identifier.")
    return value


def _arguments(value: Any) -> str:
    arguments = _string(value)
    parsed = json.loads(arguments)
    json.dumps(parsed, allow_nan=False)
    if not isinstance(parsed, dict):
        raise ValueError("Function arguments must be a JSON object.")
    return arguments


def _count(value: Any) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("Expected a nonnegative integer.")
    return value


def _phase(value: Any) -> None:
    if value is not None and (not isinstance(value, str) or value not in {"commentary", "final_answer"}):
        raise ValueError("Unsupported assistant message phase.")


def _text_parts(value: Any, kind: str) -> None:
    if isinstance(value, str):
        return
    if not isinstance(value, list):
        raise ValueError("Expected text content.")
    for part in value:
        allowed = {"type", "text", "annotations", "logprobs"} if kind == "output_text" else {"type", "text"}
        _keys(part, allowed)
        if part.get("type") != kind:
            raise ValueError("Unsupported text part.")
        _string(part.get("text"))
        for key in ("annotations", "logprobs"):
            if key == "logprobs" and part.get(key) is None:
                continue
            if key in part and not isinstance(part[key], list):
                raise ValueError("Invalid text part metadata.")


def request_body(payload: dict, endpoint: ModelEndpoint, *,
                 replay: ReasoningReplay | ChatReasoningReplay | None = None) -> dict:
    if endpoint == ModelEndpoint.MESSAGES:
        converted = _messages_request(payload, replay if isinstance(replay, ReasoningReplay) else None)
    else:
        converted = _chat_request(payload, replay if isinstance(replay, ChatReasoningReplay) else None)
    return {**converted, "store": False}


def _chat_request(payload: dict, replay: ChatReasoningReplay | None = None) -> dict:
    _keys(payload, _CHAT_FIELDS)
    openai_chat.request_body(payload)
    if type(payload.get("n", 1)) is not int or payload.get("n", 1) != 1:
        raise ValueError("Multiple outputs are unsupported.")
    result = {key: deepcopy(payload[key]) for key in ("model", "stream", "temperature", "top_p",
                                                    "parallel_tool_calls") if key in payload}
    if "stream_options" in payload:
        options = _keys(payload["stream_options"], {"include_usage"})
        if "include_usage" in options and type(options["include_usage"]) is not bool:
            raise ValueError("Invalid stream_options.")
    if "max_tokens" in payload and "max_completion_tokens" in payload:
        raise ValueError("Conflicting token limits.")
    if "max_tokens" in payload or "max_completion_tokens" in payload:
        result["max_output_tokens"] = payload.get("max_completion_tokens", payload.get("max_tokens"))
    if "reasoning_effort" in payload:
        result["reasoning"] = {"effort": payload["reasoning_effort"]}
    _chat_tools(payload, result)
    if (format_ := output_format.from_chat(payload.get("response_format"))) is not None:
        result["text"] = {"format": format_}
    if replay:
        replay.include_tools(result.get("tools", []))
    result["input"] = []
    for index, message in enumerate(payload["messages"]):
        items = _chat_message(message, f"messages[{index}].content")
        result["input"].extend(replay.input(items, assistant=message["role"] == "assistant") if replay else items)
    return result


def _chat_tools(payload: dict, result: dict) -> None:
    if "tools" in payload:
        if not isinstance(payload["tools"], list):
            raise ValueError("tools must be an array.")
        result["tools"] = []
        for tool in payload["tools"]:
            _keys(tool, {"type", "function"})
            if tool.get("type") != "function":
                raise ValueError("Only function tools are supported.")
            function = _keys(tool.get("function"), {"name", "description", "parameters", "strict"})
            result["tools"].append({"type": "function", "strict": False, **function})
    if "tool_choice" in payload:
        choice = payload["tool_choice"]
        if isinstance(choice, dict):
            _keys(choice, {"type", "function"})
            if choice.get("type") != "function":
                raise ValueError("Only function tool choice is supported.")
            function = _keys(choice.get("function"), {"name"})
            choice = {"type": "function", "name": function.get("name")}
        result["tool_choice"] = choice


def _chat_message(message: dict, path: str) -> list[dict]:
    # Some Chat clients include this extension even with reasoning disabled.
    # Only an empty assistant value is lossless to omit; nonempty reasoning
    # remains unsupported by this cross-protocol conversion.
    if message.get("role") == "assistant" and message.get("reasoning_content") in (None, ""):
        message = {key: value for key, value in message.items() if key != "reasoning_content"}
    _keys(message, {"role", "content", "tool_calls", "tool_call_id"})
    role = message.get("role")
    if role == "tool":
        if "tool_calls" in message:
            raise ValueError("Unsupported tool result field.")
        content = input_content.from_openai(message.get("content"), role, ModelEndpoint.CHAT_COMPLETIONS,
                                            ModelEndpoint.RESPONSES, path)
        return [{"type": "function_call_output", "call_id": message.get("tool_call_id"), "output": content}]
    if role not in {"system", "developer", "user", "assistant"} or "tool_call_id" in message:
        raise ValueError("Unsupported Chat message.")
    result = []
    if message.get("content") is not None:
        content = input_content.from_openai(message["content"], role, ModelEndpoint.CHAT_COMPLETIONS,
                                            ModelEndpoint.RESPONSES, path)
        result.append({"type": "message", "role": role, "content": content})
    if "tool_calls" in message:
        if role != "assistant" or not isinstance(message["tool_calls"], list):
            raise ValueError("Invalid tool calls.")
        for call in message["tool_calls"]:
            _keys(call, {"id", "type", "function"})
            if call.get("type") != "function":
                raise ValueError("Only function calls are supported.")
            function = _keys(call.get("function"), {"name", "arguments"})
            result.append({"type": "function_call", "call_id": call.get("id"), **function})
    return result


def _messages_request(payload: dict, replay: ReasoningReplay | None) -> dict:
    _keys(payload, _MESSAGE_FIELDS)
    openai_chat.request_body(payload)
    result = {key: deepcopy(payload[key]) for key in ("model", "stream", "temperature", "top_p") if key in payload}
    if "max_tokens" in payload:
        result["max_output_tokens"] = payload["max_tokens"]
    result["input"] = []
    if "system" in payload:
        result["input"].extend(_messages_content(payload["system"], "system"))
    for message in payload["messages"]:
        _keys(message, {"role", "content", "output_config"} if message.get("role") == "system"
              else {"role", "content"})
        if message.get("role") not in {"system", "user", "assistant"}:
            raise ValueError("Unsupported Messages role.")
        result["input"].extend(_messages_content(message.get("content"), message["role"], replay))
    _messages_options(payload, result)
    return result


def _messages_content(value: Any, role: str, replay: ReasoningReplay | None = None) -> list[dict]:
    if isinstance(value, str):
        return [{"type": "message", "role": role, "content": value}]
    blocks = _messages_blocks(value)
    if role == "user":
        return _messages_user(blocks)
    return [_messages_block(block, role, replay) for block in blocks]


def _messages_user(blocks: Iterator[dict]) -> list[dict]:
    items, parts = [], []
    for block in blocks:
        if block.get("type") == "tool_result":
            if parts:
                items.append(_messages_user_item(parts))
                parts = []
            items.append(_messages_block(block, "user"))
        else:
            parts.append(_messages_input_part(block))
    if parts:
        items.append(_messages_user_item(parts))
    return items


def _messages_user_item(parts: list[dict]) -> dict:
    content = parts[0]["text"] if len(parts) == 1 and parts[0]["type"] == "input_text" else parts
    return {"type": "message", "role": "user", "content": content}


def _messages_blocks(value: Any) -> Iterator[dict]:
    if not isinstance(value, list):
        raise ValueError("Expected Messages content blocks.")
    for block in value:
        if not isinstance(block, dict):
            raise ValueError("Expected a content block.")
        if "cache_control" in block:
            if not isinstance(block["cache_control"], dict):
                raise ValueError("cache_control must be an object.")
            block = dict(block)
            del block["cache_control"]
        yield block


def _messages_input_part(block: dict) -> dict:
    kind = block.get("type")
    if kind == "text":
        _keys(block, {"type", "text"})
        return {"type": "input_text", "text": _string(block.get("text"))}
    if kind == "image":
        return {"type": "input_image", "image_url": anthropic_messages.media_data_url(block), "detail": "auto"}
    if kind == "document":
        return {"type": "input_file", "filename": "document.pdf", "file_data": anthropic_messages.media_data_url(block)}
    raise ValueError("Expected a text, image or PDF content block.")


def _messages_block(block: dict, role: str, replay: ReasoningReplay | None = None) -> dict:
    kind = block.get("type")
    if kind == "redacted_thinking" and role == "assistant" and replay is not None:
        _keys(block, {"type", "data"})
        return replay.restore(_string(block.get("data")))
    if kind == "text":
        part = _messages_input_part(block)
        return {"type": "message", "role": role, "content": part["text"]}
    if kind == "tool_use" and role == "assistant":
        _keys(block, {"type", "id", "name", "input"})
        if not isinstance(block.get("input"), dict):
            raise ValueError("Tool input must be an object.")
        return {"type": "function_call", "call_id": block.get("id"), "name": block.get("name"),
                "arguments": json.dumps(block["input"], ensure_ascii=False, allow_nan=False)}
    if kind == "tool_result" and role == "user":
        _keys(block, {"type", "tool_use_id", "content", "is_error"})
        if type(block.get("is_error", False)) is not bool:
            raise ValueError("is_error must be boolean.")
        return {"type": "function_call_output", "call_id": block.get("tool_use_id"),
                "output": _messages_tool_output(block)}
    raise ValueError("Unsupported Messages block or reasoning state.")


def _messages_tool_output(block: dict) -> str | list[dict]:
    prefix = "Tool execution failed:\n" if block.get("is_error") else ""
    content = block.get("content", "")
    if isinstance(content, str):
        return prefix + content
    parts = [_messages_input_part(part) for part in _messages_blocks(content)]
    if all(part["type"] == "input_text" for part in parts):
        return prefix + "".join(part["text"] for part in parts)
    if prefix:
        parts.insert(0, {"type": "input_text", "text": prefix})
    return parts


def _messages_options(payload: dict, result: dict) -> None:
    for name in ("metadata", "context_management"):
        if name in payload and not isinstance(payload[name], dict):
            raise ValueError("Auxiliary Messages fields must be objects.")
    _messages_reasoning(payload, result)
    if (format_ := output_format.from_messages(payload.get("output_config", {}).get("format"))) is not None:
        result["text"] = {"format": format_}
    _messages_tools(payload, result)


def _messages_reasoning(payload: dict, result: dict) -> None:
    thinking = None
    if "thinking" in payload:
        value = _keys(payload["thinking"], {"type", "display"})
        thinking = value.get("type")
        if (thinking not in ("adaptive", "disabled") or value.get("display") not in (None, "omitted")
                or (thinking == "disabled" and "display" in value)):
            raise ValueError("Unsupported thinking configuration.")
    config = _keys(payload.get("output_config", {}), {"effort", "format"})
    effort = config.get("effort")
    pending = effort
    for message in payload["messages"]:
        if "output_config" in message:
            override = _keys(message["output_config"], {"effort"}).get("effort")
            if override is not None:
                pending = override
        elif message["role"] == "user":
            effort = pending
    if thinking == "disabled":
        result["reasoning"] = {"effort": "none"}
    elif effort is not None:
        result["reasoning"] = {"effort": effort}


def _messages_tools(payload: dict, result: dict) -> None:
    if "tools" in payload:
        if not isinstance(payload["tools"], list):
            raise ValueError("tools must be an array.")
        result["tools"] = []
        for tool in payload["tools"]:
            _keys(tool, {"name", "description", "input_schema"})
            converted = {"type": "function", "name": tool.get("name"),
                         "parameters": tool.get("input_schema"), "strict": False}
            if "description" in tool:
                converted["description"] = tool["description"]
            result["tools"].append(converted)
    if "tool_choice" in payload:
        _messages_tool_choice(payload["tool_choice"], result)


def _messages_tool_choice(value: Any, result: dict) -> None:
    value = _keys(value, {"type", "name", "disable_parallel_tool_use"})
    kind = value.get("type")
    if kind == "tool":
        result["tool_choice"] = {"type": "function", "name": value.get("name")}
    elif kind in {"auto", "any", "none"} and "name" not in value:
        result["tool_choice"] = "required" if kind == "any" else kind
    else:
        raise ValueError("Unsupported Messages tool choice.")
    if "disable_parallel_tool_use" in value:
        if type(value["disable_parallel_tool_use"]) is not bool:
            raise ValueError("disable_parallel_tool_use must be boolean.")
        result["parallel_tool_calls"] = not value["disable_parallel_tool_use"]


def _usage(value: Any) -> dict | None:
    if value is None or value == "":
        return None
    if not isinstance(value, dict):
        raise ValueError("Invalid Responses usage.")
    parsed = counts(value, "input_tokens", "output_tokens", "total_tokens")
    for name in ("input_tokens_details", "output_tokens_details"):
        if name in value and value[name] is not None:
            if not isinstance(value[name], dict):
                raise ValueError("Invalid usage details.")
            for count in value[name].values():
                counts({"count": count}, "count")
    return parsed


def _output_item(item: Any, *, partial: bool = False, replay: bool = False, terminal: bool = True) -> dict:
    if not isinstance(item, dict):
        raise ValueError("Invalid output item.")
    _identifier(item.get("id"))
    kind = item.get("type")
    if kind == "message":
        _keys(item, {"id", "type", "status", "role", "content", "phase"})
        if item.get("role") != "assistant" or not isinstance(item.get("content"), list):
            raise ValueError("Invalid output message.")
        _phase(item.get("phase"))
        _text_parts(item["content"], "output_text")
        if any(part.get("annotations") or part.get("logprobs") for part in item["content"]):
            raise ValueError("Output annotations cannot be converted.")
    elif kind == "function_call":
        _keys(item, {"id", "type", "status", "call_id", "name", "arguments"})
        _identifier(item.get("call_id"))
        _identifier(item.get("name"))
        # Some providers omit the empty buffer only at tool start, not at done.
        item = {"arguments": "", **item} if partial else item
        _string(item.get("arguments")) if partial else _arguments(item.get("arguments"))
    elif kind == "reasoning":
        _output_reasoning(item, terminal=terminal, replay=replay)
    else:
        raise ValueError("Unsupported output item.")
    status = item.get("status", "in_progress" if partial else "completed")
    if kind == "reasoning" and status is None:
        return item
    if status not in ({"in_progress", "completed", "incomplete"} if partial else {"completed", "incomplete"}):
        raise ValueError("Invalid output item status.")
    if kind == "function_call" and not partial and status != "completed":
        raise ValueError("Incomplete function call cannot be executed.")
    return item


def _output_reasoning(item: dict, *, terminal: bool, replay: bool) -> None:
    _keys(item, {"id", "type", "status", "summary", "encrypted_content", "content"})
    if item.get("content") is not None:
        if not isinstance(item["content"], list):
            raise ValueError("Invalid reasoning content.")
        _text_parts(item["content"], "reasoning_text")
    summary = item.get("summary")
    if not isinstance(summary, list):
        raise ValueError("Invalid reasoning summary.")
    for part in summary:
        _keys(part, {"type", "text"})
        if part.get("type") != "summary_text":
            raise ValueError("Unsupported reasoning summary part.")
        _string(part.get("text"))
    encrypted = item.get("encrypted_content")
    if encrypted is not None:
        _identifier(encrypted)
    has_summary = any(part["text"] for part in summary)
    has_state = has_replayable_reasoning(item)
    if (has_summary or has_state) and not replay:
        raise ValueError("Reasoning state cannot be converted.")
    if replay and terminal and has_summary and not has_state:
        raise ValueError("Responses reasoning summary has no replayable state.")


def validate_response(payload: dict, *, replay: bool = False) -> dict:
    if not isinstance(payload, dict) or payload.get("object") != "response":
        raise ValueError("Invalid Responses response.")
    _identifier(payload.get("id"))
    _identifier(payload.get("model"))
    _count(payload.get("created_at"))
    if payload.get("status") not in {"completed", "incomplete"} or payload.get("error") is not None:
        raise ValueError("Responses generation did not complete.")
    if payload["status"] == "incomplete":
        details = _keys(payload.get("incomplete_details"), {"reason"})
        if details.get("reason") != "max_output_tokens":
            raise ValueError("Unsupported incomplete reason.")
    if not isinstance(payload.get("output"), list):
        raise ValueError("Invalid Responses output.")
    for item in payload["output"]:
        _output_item(item, replay=replay)
        if payload["status"] == "completed" and item.get("status") == "incomplete":
            raise ValueError("Completed responses cannot contain incomplete output items.")
        if payload["status"] == "incomplete" and item["type"] == "function_call":
            raise ValueError("Truncated tool responses cannot be executed.")
    ids = [item["id"] for item in payload["output"]]
    calls = [item["call_id"] for item in payload["output"] if item["type"] == "function_call"]
    if len(set(ids)) != len(ids) or len(set(calls)) != len(calls):
        raise ValueError("Duplicate output identity.")
    _usage(payload.get("usage"))
    return payload


def finish_reason(payload: dict) -> str:
    return ("length" if payload["status"] == "incomplete" else
            "tool_calls" if any(item["type"] == "function_call" for item in payload["output"]) else "stop")


def chat_usage(payload: dict) -> dict | None:
    usage = _usage(payload.get("usage"))
    return None if usage is None else {"prompt_tokens": usage["input_tokens"],
                                      "completion_tokens": usage["output_tokens"],
                                      "total_tokens": usage["total_tokens"]}


def _messages_usage(payload: dict) -> dict:
    usage = _usage(payload.get("usage")) or {}
    return {"input_tokens": usage.get("input_tokens"), "output_tokens": usage.get("output_tokens")}


def _reasoning_block(ref: str) -> dict:
    return {"type": "redacted_thinking", "data": ref}


def response_body(payload: dict, endpoint: ModelEndpoint, *,
                  replay: ReasoningReplay | ChatReasoningReplay | None = None) -> dict:
    validate_response(payload, replay=replay is not None)
    if endpoint == ModelEndpoint.MESSAGES:
        content, reasoning = [], {}
        for item in payload["output"]:
            if item["type"] == "message":
                content.extend({"type": "text", "text": part["text"]} for part in item["content"])
            elif item["type"] == "function_call":
                content.append({"type": "tool_use", "id": item["call_id"], "name": item["name"],
                                "input": json.loads(item["arguments"])})
            elif isinstance(replay, ReasoningReplay) and has_replayable_reasoning(item):
                ref = replay.reference()
                reasoning[ref] = item
                content.append(_reasoning_block(ref))
        if isinstance(replay, ReasoningReplay):
            if replay.continuation is not None:
                replay.continuation.publish(replay, payload)
            if reasoning:
                replay.publish(reasoning)
        return {"id": payload["id"], "type": "message", "role": "assistant", "model": payload["model"],
                "content": content, "stop_reason": {"length": "max_tokens", "tool_calls": "tool_use",
                                                     "stop": "end_turn"}[finish_reason(payload)],
                "stop_sequence": None, "usage": _messages_usage(payload)}
    return _chat_response(payload, replay if isinstance(replay, ChatReasoningReplay) else None)


def _chat_response(payload: dict, replay: ChatReasoningReplay | None) -> dict:
    texts, calls = [], []
    saw_call = False
    for item in payload["output"]:
        if item["type"] == "message":
            if saw_call and item["content"]:
                raise ValueError("Chat cannot preserve text following function calls.")
            texts.extend(part["text"] for part in item["content"])
        elif item["type"] == "function_call":
            saw_call = True
            calls.append({"id": item["call_id"], "type": "function", "function": {
                "name": item["name"], "arguments": item["arguments"]}})
    message = {"role": "assistant", "content": "".join(texts) if texts else None}
    if calls:
        message["tool_calls"] = calls
    if replay is not None and payload["status"] == "completed":
        replay.publish(_chat_message(message, "output"), payload["output"])
    return {"id": payload["id"], "object": "chat.completion", "model": payload["model"],
            "created": payload["created_at"], "choices": [{"index": 0, "message": message,
                    "finish_reason": finish_reason(payload)}], "usage": chat_usage(payload)}


@dataclass
class Stream:
    """Track source item identity and deltas; only response terminal events succeed."""

    endpoint: ModelEndpoint
    replay: ReasoningReplay | ChatReasoningReplay | None = None
    response: dict | None = None
    items: dict[int, dict] = field(default_factory=dict)
    parts: dict[tuple[int, int], dict] = field(default_factory=dict)
    item_done: set[int] = field(default_factory=set)
    part_done: set[tuple[int, int]] = field(default_factory=set)
    value_done: set[tuple[int, int]] = field(default_factory=set)
    size: int = 0
    sequence: int = -1
    stopped: bool = False
    blocks: dict[tuple[int, int], int] = field(default_factory=dict)
    pending: list[dict] = field(default_factory=list)
    reasoning: dict[str, int] = field(default_factory=dict)
    deferred: list[dict] = field(default_factory=list)

    @property
    def _active_response(self) -> dict:
        """Validated response.created/terminal events own the encoding state."""
        assert self.response is not None
        return self.response

    def _budget(self, value: Any) -> None:
        self.size += len(json.dumps(value, ensure_ascii=False))
        if self.size > _LIMIT:
            raise ValueError("Responses stream exceeds the supported size.")

    def accept(self, event: str | None, payload: dict) -> list[dict]:
        if (not isinstance(payload, dict) or not isinstance(payload.get("type"), str)
                or event is not None and payload["type"] != event or self.stopped):
            raise ValueError("Invalid Responses event name or order.")
        if "sequence_number" in payload:
            sequence = _count(payload["sequence_number"])
            if sequence <= self.sequence:
                raise ValueError("Invalid Responses event sequence.")
            self.sequence = sequence
        kind = payload["type"]
        if kind == "response.created":
            self._start(payload)
        elif kind == "response.in_progress":
            self._progress(payload)
        elif kind in {"response.completed", "response.incomplete"}:
            self._terminal(payload)
        elif kind in {"response.output_item.added", "response.output_item.done"}:
            self._item(kind, payload)
        elif kind in {"response.content_part.added", "response.content_part.done",
                      "response.output_text.delta", "response.output_text.done",
                      "response.reasoning_text.delta", "response.reasoning_text.done"}:
            self._text(kind, payload)
        elif kind in {"response.function_call_arguments.delta", "response.function_call_arguments.done"}:
            self._function(kind, payload)
        elif kind in {"response.reasoning_summary_part.added", "response.reasoning_summary_part.done",
                      "response.reasoning_summary_text.delta", "response.reasoning_summary_text.done"}:
            self._summary(kind, payload)
        else:
            raise ValueError("Unsupported Responses stream event.")
        if self.endpoint == ModelEndpoint.CHAT_COMPLETIONS:
            return self._delivery(self._chat_output(kind, payload), payload)
        return self._messages_event(kind, payload)

    def _messages_event(self, kind: str, payload: dict) -> list[dict]:
        if self.stopped:
            outputs = self._flush_deferred(len(self.items))
            if isinstance(self.replay, ReasoningReplay) and self.reasoning:
                self.replay.publish({ref: self._active_response["output"][index]
                                     for ref, index in self.reasoning.items()})
            return outputs + self._delivery(self._messages_output(kind, payload), payload)

        if self.replay is None:
            return self._delivery(self._messages_output(kind, payload), payload)
        reasoning_done = kind == "response.output_item.done" and payload["item"]["type"] == "reasoning"
        # A reasoning item can acquire its ciphertext at the terminal snapshot.
        # Hold later blocks until its position in the Messages response is known.
        waiting = next((index for index, item in self.items.items()
                        if item["type"] == "reasoning"
                        and (index not in self.item_done or not has_replayable_reasoning(item))), len(self.items))
        if payload.get("output_index", -1) > waiting or (
            reasoning_done and not has_replayable_reasoning(payload["item"])
        ):
            self._budget(payload)
            self.deferred.append(payload)
            return []
        outputs = self._delivery(self._messages_output(kind, payload), payload)
        if reasoning_done:
            outputs.extend(self._flush_deferred(waiting))
        return outputs

    def _flush_deferred(self, waiting: int) -> list[dict]:
        outputs = []
        deferred, self.deferred = self.deferred, []
        for event in sorted(deferred, key=lambda event: event["output_index"]):
            index = event["output_index"]
            if index >= waiting:
                self.deferred.append(event)
                continue
            kind = event["type"]
            if self.stopped and kind == "response.output_item.done":
                event = {**event, "item": self._active_response["output"][index]}
            outputs.extend(self._delivery(self._messages_output(kind, event), event))
        return outputs

    def _delivery(self, outputs: list[dict], payload: dict) -> list[dict]:
        # Hold the original event order after the first executable-tool boundary.
        # EOF, error or an invalid final snapshot discards the bounded pending queue.
        if self.stopped:
            outputs = self.pending + outputs
            self.pending = []
            return outputs
        barrier_event = ("response.output_item.added" if self.endpoint == ModelEndpoint.CHAT_COMPLETIONS
                         else "response.output_item.done")
        barrier = payload["type"] == barrier_event and payload["item"]["type"] == "function_call"
        if self.pending or barrier:
            self._budget(payload)
            self.pending.extend(outputs)
            return []
        return outputs

    def _start(self, payload: dict) -> None:
        if self.response is not None:
            raise ValueError("Duplicate response start.")
        response = payload.get("response")
        if not isinstance(response, dict) or response.get("object") != "response" or response.get("output") != []:
            raise ValueError("Invalid response start.")
        _identifier(response.get("id"))
        _identifier(response.get("model"))
        _count(response.get("created_at"))
        if response.get("status") not in {"queued", "in_progress"} or response.get("error") is not None:
            raise ValueError("Invalid response start status.")
        self.response = deepcopy(response)

    def _identity(self, response: Any) -> dict:
        if self.response is None or not isinstance(response, dict) or any(
            response.get(key) != self._active_response[key] for key in ("id", "model", "created_at")
        ):
            raise ValueError("Responses stream identity changed.")
        return response

    def _progress(self, payload: dict) -> None:
        response = self._identity(payload.get("response"))
        if (response.get("status") != "in_progress" or response.get("error") is not None
                or response.get("output") != []):
            raise ValueError("Invalid response progress.")

    def _item(self, kind: str, payload: dict) -> None:
        index = _count(payload.get("output_index"))
        item = payload.get("item")
        item = _output_item(item, partial=kind.endswith("added"), replay=self.replay is not None, terminal=False)
        if self.response is None or index in self.item_done:
            raise ValueError("Invalid output item ordering.")
        if kind.endswith("added"):
            if index != len(self.items) or any(existing["id"] == item["id"] for existing in self.items.values()):
                raise ValueError("Duplicate or unordered output item.")
            if item["type"] == "message" and item["content"] or item["type"] == "function_call" and item["arguments"]:
                raise ValueError("Output items must start empty.")
            self._budget(item)
            self.items[index] = deepcopy(item)
            return
        expected = self.items.get(index)
        if expected is None or any(item.get(key) != expected.get(key) for key in ("id", "type", "call_id", "name")):
            raise ValueError("Output item identity changed.")
        if item["type"] == "message":
            # The start event can classify text before a tool call is known.
            # Item-done and the terminal snapshot own the final classification.
            if expected.get("phase") is not None and item.get("phase") is None:
                raise ValueError("Output message phase was lost.")
            self._check_content_done(index, item)
        elif item["type"] == "function_call":
            if (index, -1) not in self.value_done or item["arguments"] != expected["arguments"]:
                raise ValueError("Incomplete function arguments.")
        else:
            self._check_reasoning_done(index, item, expected)
        self.items[index] = deepcopy(item)
        self.item_done.add(index)

    def _check_reasoning_done(self, index: int, item: dict, expected: dict) -> None:
        if item["summary"] != expected["summary"]:
            raise ValueError("Reasoning summary changed.")
        if any((index, -2 - part) not in self.part_done for part in range(len(item["summary"]))):
            raise ValueError("Incomplete reasoning summary.")
        self._check_content_done(index, item)
        self._budget(item)

    def _check_content_done(self, index: int, item: dict) -> None:
        content = [part for (output, _), part in self.parts.items() if output == index]
        unfinished = any(key not in self.part_done for key in self.parts if key[0] == index)
        if (item.get("content") or []) != content or unfinished:
            raise ValueError("Incomplete output text item.")

    def _target(self, payload: dict, kind: str) -> tuple[int, dict]:
        index = _count(payload.get("output_index"))
        item = self.items.get(index)
        if item is None or index in self.item_done or item["type"] != kind or payload.get("item_id") != item["id"]:
            raise ValueError("Invalid stream item identity.")
        return index, item

    def _text(self, kind: str, payload: dict) -> None:
        item = self.items.get(payload.get("output_index"), {})
        reasoning = item.get("type") == "reasoning"
        if reasoning and self.replay is None:
            raise ValueError("Visible reasoning requires a replayable client.")
        index, _ = self._target(payload, "reasoning" if reasoning else "message")
        key = (index, _count(payload.get("content_index")))
        if kind == "response.content_part.added":
            part = payload.get("part")
            _text_parts([part], "reasoning_text" if reasoning else "output_text")
            assert isinstance(part, dict)
            if key in self.parts or key[1] != sum(output == index for output, _ in self.parts) or part["text"]:
                raise ValueError("Invalid content part start.")
            self._budget(part)
            self.parts[key] = deepcopy(part)
        elif key not in self.parts or key in self.part_done:
            raise ValueError("Invalid content part ordering.")
        elif kind == ("response.reasoning_text.delta" if reasoning else "response.output_text.delta"):
            if key in self.value_done:
                raise ValueError("Text delta after done.")
            delta = _string(payload.get("delta"))
            self._budget(delta)
            self.parts[key]["text"] += delta
        elif kind == ("response.reasoning_text.done" if reasoning else "response.output_text.done"):
            if key in self.value_done or payload.get("text") != self.parts[key]["text"]:
                raise ValueError("Text does not match deltas.")
            self.value_done.add(key)
        elif (kind != "response.content_part.done" or key not in self.value_done
              or payload.get("part") != self.parts[key]):
            raise ValueError("Incomplete content part.")
        else:
            self.part_done.add(key)

    def _function(self, kind: str, payload: dict) -> None:
        index, item = self._target(payload, "function_call")
        key = (index, -1)
        if key in self.value_done:
            raise ValueError("Function delta after done.")
        if kind.endswith("delta"):
            delta = _string(payload.get("delta"))
            self._budget(delta)
            item["arguments"] += delta
        else:
            if _arguments(payload.get("arguments")) != item["arguments"]:
                raise ValueError("Function arguments do not match deltas.")
            self.value_done.add(key)

    def _summary(self, kind: str, payload: dict) -> None:
        index, item = self._target(payload, "reasoning")
        summary_index = _count(payload.get("summary_index"))
        key = (index, -2 - summary_index)
        if key in self.part_done:
            raise ValueError("Reasoning summary after done.")
        if kind.endswith("part.added"):
            part = _keys(payload.get("part"), {"type", "text"})
            if summary_index != len(item["summary"]) or part.get("type") != "summary_text" or part.get("text") != "":
                raise ValueError("Invalid reasoning summary start.")
            self._budget(part)
            item["summary"].append(deepcopy(part))
        elif summary_index >= len(item["summary"]):
            raise ValueError("Unknown reasoning summary part.")
        elif kind.endswith("text.delta"):
            if key in self.value_done:
                raise ValueError("Reasoning delta after done.")
            delta = _string(payload.get("delta"))
            if delta and self.replay is None:
                raise ValueError("Reasoning summary cannot be converted.")
            self._budget(delta)
            item["summary"][summary_index]["text"] += delta
        elif kind.endswith("text.done"):
            if key in self.value_done or payload.get("text") != item["summary"][summary_index]["text"]:
                raise ValueError("Reasoning text changed.")
            self.value_done.add(key)
        elif key not in self.value_done or payload.get("part") != item["summary"][summary_index]:
            raise ValueError("Reasoning summary changed.")
        else:
            self.part_done.add(key)

    def _terminal(self, payload: dict) -> None:
        response = self._identity(payload.get("response"))
        validate_response(response, replay=self.replay is not None)
        if payload["type"] != "response." + response["status"] or len(self.items) != len(self.item_done):
            raise ValueError("Invalid or premature terminal response.")
        if not all(self._same_final_item(seen, final)
                   for seen, final in zip(self.items.values(), response["output"], strict=False)
                   ) or len(response["output"]) != len(self.items):
            raise ValueError("Final output does not match stream items.")
        if self.endpoint == ModelEndpoint.CHAT_COMPLETIONS:
            _chat_response(response, self.replay if isinstance(self.replay, ChatReasoningReplay) else None)
        elif isinstance(self.replay, ReasoningReplay) and self.replay.continuation is not None:
            self.replay.continuation.publish(self.replay, response)
        self.response = response
        self.stopped = True

    def _same_final_item(self, seen: dict, final: dict) -> bool:
        # The terminal snapshot owns the ciphertext. All other fields must agree.
        if self.replay is not None and seen["type"] == "reasoning" and final.get("encrypted_content") is not None:
            return {**seen, "encrypted_content": final["encrypted_content"]} == final
        return seen == final

    def _chunk(self, delta: dict, reason: str | None = None, usage: dict | None = None) -> dict:
        return {"id": self._active_response["id"], "object": "chat.completion.chunk",
                "model": self._active_response["model"],
                "created": self._active_response["created_at"], "choices": [{"index": 0, "delta": delta,
                  "finish_reason": reason}], "usage": usage}

    def _chat_output(self, kind: str, payload: dict) -> list[dict]:
        if kind == "response.created":
            return [self._chunk({"role": "assistant", "content": ""})]
        if kind == "response.output_text.delta":
            if any(item["type"] == "function_call" for item in self.items.values()):
                raise ValueError("Chat cannot preserve text after function calls.")
            return [self._chunk({"content": payload["delta"]})]
        if kind == "response.output_item.added" and payload["item"]["type"] == "function_call":
            item = payload["item"]
            return [self._chunk({"tool_calls": [{"index": self._call_index(payload["output_index"]),
                "id": item["call_id"], "type": "function", "function": {"name": item["name"], "arguments": ""}}]})]
        if kind == "response.function_call_arguments.delta":
            return [self._chunk({"tool_calls": [{"index": self._call_index(payload["output_index"]),
                                                 "function": {"arguments": payload["delta"]}}]})]
        if self.stopped:
            return [self._chunk({}, finish_reason(self._active_response), chat_usage(self._active_response))]
        return []

    def _call_index(self, index: int) -> int:
        return sum(item["type"] == "function_call" for output, item in self.items.items() if output < index)

    def _messages_output(self, kind: str, payload: dict) -> list[dict]:
        if kind == "response.created":
            return [{"type": "message_start", "message": {"id": self._active_response["id"], "type": "message",
                "role": "assistant", "model": self._active_response["model"], "content": [], "stop_reason": None,
                "stop_sequence": None, "usage": {"input_tokens": None, "output_tokens": None}}}]
        if kind in {"response.content_part.added", "response.content_part.done"} and (
            self.items[payload["output_index"]]["type"] == "reasoning"
        ):
            return []
        if kind == "response.content_part.added":
            key = (payload["output_index"], payload["content_index"])
            self.blocks[key] = len(self.blocks)
            return [{"type": "content_block_start", "index": self.blocks[key],
                     "content_block": {"type": "text", "text": ""}}]
        if kind == "response.output_item.added" and payload["item"]["type"] == "function_call":
            key = (payload["output_index"], -1)
            self.blocks[key] = len(self.blocks)
            item = payload["item"]
            return [{"type": "content_block_start", "index": self.blocks[key], "content_block": {
                "type": "tool_use", "id": item["call_id"], "name": item["name"], "input": {}}}]
        if kind in {"response.output_text.delta", "response.function_call_arguments.delta"}:
            text = kind == "response.output_text.delta"
            key = (payload["output_index"], payload["content_index"] if text else -1)
            delta = {"type": "text_delta", "text": payload["delta"]} if text else {
                "type": "input_json_delta", "partial_json": payload["delta"]}
            return [{"type": "content_block_delta", "index": self.blocks[key], "delta": delta}]
        if kind == "response.content_part.done":
            key = (payload["output_index"], payload["content_index"])
            return [{"type": "content_block_stop", "index": self.blocks[key]}]
        if kind == "response.output_item.done" and payload["item"]["type"] == "function_call":
            return [{"type": "content_block_stop", "index": self.blocks[(payload["output_index"], -1)]}]
        if kind == "response.output_item.done" and isinstance(self.replay, ReasoningReplay):
            item = payload["item"]
            if has_replayable_reasoning(item):
                index = len(self.blocks)
                self.blocks[(payload["output_index"], -1)] = index
                ref = self.replay.reference()
                self.reasoning[ref] = payload["output_index"]
                return [{"type": "content_block_start", "index": index, "content_block": _reasoning_block(ref)},
                        {"type": "content_block_stop", "index": index}]
        if kind in {"response.completed", "response.incomplete"}:
            reason = {"length": "max_tokens", "tool_calls": "tool_use",
                      "stop": "end_turn"}[finish_reason(self._active_response)]
            return [{"type": "message_delta", "delta": {"stop_reason": reason, "stop_sequence": None},
                     "usage": _messages_usage(self._active_response)}, {"type": "message_stop"}]
        return []
