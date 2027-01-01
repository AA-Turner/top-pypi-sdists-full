"""Stateless request and response conversion for a Messages upstream."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any

from model_proxy.protocols.usage import counts, total
from model_proxy.protocols import input_content, openai_chat, openai_responses, output_format
from model_proxy.types.endpoint import ModelEndpoint


_LIMIT = 8 * 1024 * 1024
_CHAT_FIELDS = {"model", "messages", "max_tokens", "max_completion_tokens", "stream", "stream_options",
                "temperature", "top_p", "stop", "tools", "tool_choice", "parallel_tool_calls", "n", "response_format"}
_FINISH = {"end_turn": "stop", "stop_sequence": "stop", "max_tokens": "length", "tool_use": "tool_calls"}


def _object(value: Any) -> dict:
    if not isinstance(value, dict):
        raise ValueError("Expected an object.")
    return value


def _string(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("Expected a string.")
    return value


def request_body(payload: dict, endpoint: ModelEndpoint) -> dict:
    if endpoint == ModelEndpoint.RESPONSES:
        return _responses_request(payload)
    return _chat_request(payload)


def _chat_request(payload: dict) -> dict:
    openai_chat.request_body(payload)
    if set(payload) - _CHAT_FIELDS or type(payload.get("n", 1)) is not int or payload.get("n", 1) != 1:
        raise ValueError("Unsupported Chat request field or multiple choices.")
    if "stream_options" in payload:
        options = _object(payload["stream_options"])
        if set(options) != {"include_usage"} or not isinstance(options["include_usage"], bool):
            raise ValueError("Expected a boolean stream_options.include_usage.")
    if "max_tokens" in payload and "max_completion_tokens" in payload:
        raise ValueError("Conflicting token limits.")
    result: dict[str, Any] = {"messages": []}
    if "max_tokens" in payload or "max_completion_tokens" in payload:
        result["max_tokens"] = payload.get("max_completion_tokens", payload.get("max_tokens"))
    system = []
    for index, message in enumerate(payload["messages"]):
        path = f"messages[{index}].content"
        role = message.get("role")
        if role in {"system", "developer"}:
            if result["messages"] or system or role == "developer":
                raise ValueError("Instruction order or developer role cannot be preserved.")
            system.append(input_content.from_openai(message.get("content"), role, ModelEndpoint.CHAT_COMPLETIONS,
                                                     ModelEndpoint.MESSAGES, path))
        else:
            result["messages"].append(_chat_message(message, path))
    if system:
        result["system"] = "\n".join(system)
    _chat_options(payload, result)
    return result


def _chat_message(message: dict, path: str) -> dict:
    role = message.get("role")
    if role in ("user", "tool"):
        allowed = {"role", "content", "tool_call_id"} if role == "tool" else {"role", "content"}
        if set(message) - allowed:
            raise ValueError("Unsupported Chat message field.")
        content = input_content.from_openai(message.get("content"), role, ModelEndpoint.CHAT_COMPLETIONS,
                                            ModelEndpoint.MESSAGES, path)
        if role == "tool":
            content = [{"type": "tool_result", "tool_use_id": _string(message.get("tool_call_id")),
                        "content": content}]
        return {"role": "user", "content": content}
    if role != "assistant" or set(message) - {"role", "content", "tool_calls"}:
        raise ValueError("Unsupported Chat message field or role.")
    blocks = []
    if message.get("content") is not None:
        text = input_content.from_openai(message["content"], role, ModelEndpoint.CHAT_COMPLETIONS,
                                         ModelEndpoint.MESSAGES, path)
        blocks.append({"type": "text", "text": text})
    for call in message.get("tool_calls", []):
        call = _object(call)
        if set(call) - {"id", "type", "function"} or call.get("type") != "function":
            raise ValueError("Only function tool calls are supported.")
        function = _object(call.get("function"))
        if set(function) != {"name", "arguments"}:
            raise ValueError("Invalid function tool call.")
        arguments = json.loads(_string(function["arguments"]))
        if not isinstance(arguments, dict):
            raise ValueError("Function arguments must be an object.")
        blocks.append({"type": "tool_use", "id": _string(call.get("id")),
                       "name": _string(function["name"]), "input": arguments})
    return {"role": "assistant", "content": blocks}


def _chat_options(payload: dict, result: dict) -> None:
    for name in ("model", "stream", "temperature", "top_p"):
        if name in payload:
            result[name] = payload[name]
    if "stop" in payload:
        stop = payload["stop"]
        result["stop_sequences"] = [stop] if isinstance(stop, str) else stop
    if "tools" in payload:
        result["tools"] = [_chat_tool(tool) for tool in payload["tools"]]
    if "tool_choice" in payload:
        result["tool_choice"] = _chat_tool_choice(payload["tool_choice"])
    if "parallel_tool_calls" in payload:
        if not isinstance(payload["parallel_tool_calls"], bool):
            raise ValueError("parallel_tool_calls must be a boolean.")
        result.setdefault("tool_choice", {"type": "auto"})["disable_parallel_tool_use"] = (
            not payload["parallel_tool_calls"])
    result.update(output_format.to_messages(output_format.from_chat(payload.get("response_format"))))


def _chat_tool(tool: dict) -> dict:
    tool = _object(tool)
    if set(tool) != {"type", "function"} or tool["type"] != "function":
        raise ValueError("Only function tools are supported.")
    function = _object(tool["function"])
    if set(function) - {"name", "description", "parameters", "strict"}:
        raise ValueError("Unsupported function tool field.")
    if function.get("strict", False) is not False:
        raise ValueError("Strict function tool schema cannot be preserved.")
    return {"input_schema" if key == "parameters" else key: value
            for key, value in function.items() if key != "strict"}


def _chat_tool_choice(choice: Any) -> dict:
    if isinstance(choice, dict):
        if set(choice) != {"type", "function"} or choice["type"] != "function":
            raise ValueError("Unsupported tool choice.")
        function = _object(choice["function"])
        if set(function) != {"name"}:
            raise ValueError("Unsupported tool choice.")
        return {"type": "tool", "name": _string(function["name"])}
    mapping = {"auto": {"type": "auto"}, "none": {"type": "none"},
               "required": {"type": "any"}}
    if choice not in mapping:
        raise ValueError("Unsupported tool choice.")
    return mapping[choice]


def _responses_request(payload: dict) -> dict:
    openai_responses.request_options(payload)
    items = openai_responses.input_items(payload["input"], ModelEndpoint.MESSAGES)
    if "instructions" in payload and any(item.get("role") in {"system", "developer"} for item in items):
        raise ValueError("Multiple instruction sources cannot be ordered.")
    result: dict[str, Any] = {"messages": []}
    if "max_output_tokens" in payload:
        result["max_tokens"] = payload["max_output_tokens"]
    system = [payload["instructions"]] if "instructions" in payload else []
    _responses_items(items, result, system)
    if system:
        result["system"] = "\n".join(system)
    _responses_options(payload, result)
    return result


def _responses_items(items: list[dict], result: dict, system: list[str]) -> None:
    for item in items:
        kind = item.get("type", "message")
        if kind == "message":
            if "id" in item:
                raise ValueError("Message item id cannot be preserved.")
            role = item["role"]
            if role in {"system", "developer"}:
                if role == "developer" or result["messages"] or system:
                    raise ValueError("Instruction order or developer role cannot be preserved.")
                system.append(item["content"])
            else:
                result["messages"].append({"role": role, "content": item["content"]})
        elif kind == "function_call":
            if "id" in item:
                raise ValueError("Function item id cannot be preserved.")
            arguments = json.loads(item["arguments"])
            result["messages"].append({"role": "assistant", "content": [{"type": "tool_use",
                "id": item["call_id"], "name": item["name"], "input": _object(arguments)}]})
        else:
            result["messages"].append({"role": "user", "content": [{"type": "tool_result",
                "tool_use_id": item["call_id"], "content": item["output"]}]})


def _responses_options(payload: dict, result: dict) -> None:
    if "tools" in payload:
        if any(tool.get("strict", False) is not False for tool in payload["tools"]):
            raise ValueError("Strict function tool schema cannot be preserved.")
        result["tools"] = [{"input_schema" if key == "parameters" else key: value
                            for key, value in tool.items() if key not in {"type", "strict"}}
                           for tool in payload["tools"]]
    if "tool_choice" in payload:
        choice = payload["tool_choice"]
        result["tool_choice"] = (_chat_tool_choice(choice) if isinstance(choice, str) else
                                 {"type": "tool", "name": choice["name"]})
    if "parallel_tool_calls" in payload:
        if not isinstance(payload["parallel_tool_calls"], bool):
            raise ValueError("parallel_tool_calls must be a boolean.")
        result.setdefault("tool_choice", {"type": "auto"})["disable_parallel_tool_use"] = (
            not payload["parallel_tool_calls"])
    for name in ("model", "stream", "temperature", "top_p"):
        if name in payload:
            result[name] = payload[name]
    result.update(output_format.to_messages(output_format.from_responses(payload.get("text"))))


def _usage(value: Any) -> dict:
    return counts(value, "input_tokens", "output_tokens")


def response_body(payload: dict, endpoint: ModelEndpoint, *, created_at: float | None = None,
                  responses_options: dict | None = None) -> dict:
    _object(payload)
    if payload.get("type") != "message" or payload.get("role") != "assistant":
        raise ValueError("Invalid Messages response.")
    reason = payload.get("stop_reason")
    if reason not in _FINISH:
        raise ValueError("Unsupported Messages stop reason.")
    content = payload.get("content")
    if not isinstance(content, list):
        raise ValueError("Invalid Messages content.")
    _string(payload.get("id"))
    _string(payload.get("model"))
    usage = _usage(payload.get("usage"))
    if endpoint == ModelEndpoint.CHAT_COMPLETIONS:
        text, tools = _response_content(content)
        return _chat_response(payload, text, tools, usage)
    return _responses_response(payload, content, usage, created_at=created_at,
                               responses_options=responses_options)


def _response_content(content: list) -> tuple[list[str], list[dict]]:
    text, tools = [], []
    for block in content:
        block = _object(block)
        if block.get("type") == "text" and set(block) == {"type", "text"}:
            text.append(_string(block["text"]))
        elif block.get("type") == "tool_use" and set(block) == {"type", "id", "name", "input"}:
            tools.append({"id": _string(block["id"]), "name": _string(block["name"]),
                          "arguments": json.dumps(_object(block["input"]), ensure_ascii=False)})
        else:
            raise ValueError("Unsupported Messages content block.")
    return text, tools


def _chat_response(payload: dict, text: list[str], tools: list[dict], usage: dict) -> dict:
    message = {"role": "assistant", "content": "".join(text) if text else None}
    if tools:
        message["tool_calls"] = [{"id": tool["id"], "type": "function",
                                  "function": {"name": tool["name"], "arguments": tool["arguments"]}}
                                 for tool in tools]
    return {"id": payload["id"], "object": "chat.completion", "created": 0,
            "model": payload["model"], "choices": [{"index": 0, "message": message,
            "finish_reason": _FINISH[payload["stop_reason"]]}], "usage": {
            "prompt_tokens": usage["input_tokens"], "completion_tokens": usage["output_tokens"],
            "total_tokens": total(*usage.values())}}


def _responses_envelope(payload: dict, status: str, output: list[dict],
                        usage: dict | None, created_at: float | None,
                        responses_options: dict | None) -> dict:
    options = responses_options or {}
    return {"id": payload["id"], "object": "response",
            "created_at": time.time() if created_at is None else created_at,
            "status": status, "error": None,
            "incomplete_details": {"reason": "max_output_tokens"} if status == "incomplete" else None,
            "model": payload["model"], "output": output,
            "parallel_tool_calls": options.get("parallel_tool_calls", True),
            "tool_choice": options.get("tool_choice", "auto"), "tools": options.get("tools", []),
            **({"text": options["text"]} if "text" in options else {}),
            "usage": None if usage is None else {
                **usage, "total_tokens": total(*usage.values()),
                "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
                "output_tokens_details": {"reasoning_tokens": 0}}}


def _responses_response(payload: dict, content: list[dict], usage: dict,
                        *, created_at: float | None, responses_options: dict | None) -> dict:
    reason = payload["stop_reason"]
    output = []
    for index, block in enumerate(content):
        text, tools = _response_content([block])
        if text:
            output.append({"id": f"msg_{payload['id']}_{index}", "type": "message", "status": "completed",
                           "role": "assistant", "content": [{"type": "output_text", "text": text[0],
                                                              "annotations": []}]})
        if tools:
            if reason == "max_tokens":
                raise ValueError("Truncated function call cannot be represented.")
            tool = tools[0]
            output.append({"id": f"fc_{payload['id']}_{index}", "type": "function_call", "status": "completed",
                           "call_id": tool["id"], "name": tool["name"], "arguments": tool["arguments"]})
    incomplete = reason == "max_tokens"
    return _responses_envelope(payload, "incomplete" if incomplete else "completed",
                               output, usage, created_at, responses_options)


@dataclass
class Stream:
    """Validate Messages SSE for cross-protocol conversion with bounded content."""

    message: dict | None = None
    blocks: dict[int, dict] = field(default_factory=dict)
    active: set[int] = field(default_factory=set)
    usage: dict | None = None
    reason: str | None = None
    stopped: bool = False
    size: int = 0
    sequence: int = 0
    created_at: float | None = None
    responses_options: dict | None = None
    chat_include_usage: bool = True

    @property
    def _started_message(self) -> dict:
        """Output encoding follows the existing message_start validation."""
        assert self.message is not None
        return self.message

    def accept(self, event: str | None, payload: dict) -> tuple[str, dict]:
        kind = payload.get("type")
        if kind != event or self.stopped:
            raise ValueError("Invalid Messages event name or order.")
        if kind == "message_start":
            self._start(payload)
        elif kind == "content_block_start":
            self._block_start(payload)
        elif kind == "content_block_delta":
            self._block_delta(payload)
        elif kind == "content_block_stop":
            self._block_stop(payload)
        elif kind == "message_delta":
            self._message_delta(payload)
        elif kind == "message_stop":
            if self.message is None or self.reason is None or self.active:
                raise ValueError("Incomplete Messages stream.")
            self.stopped = True
        elif kind != "ping":
            raise ValueError("Unsupported Messages event.")
        return kind, payload

    def _start(self, payload: dict) -> None:
        if self.message is not None or self.blocks:
            raise ValueError("Duplicate message_start.")
        message = _object(payload.get("message"))
        if message.get("type") != "message" or message.get("role") != "assistant":
            raise ValueError("Invalid Messages start.")
        _string(message.get("id"))
        _string(message.get("model"))
        self.message = message
        self.usage = _usage(message.get("usage"))
        self.created_at = time.time()

    def _block_start(self, payload: dict) -> None:
        index = payload.get("index")
        block = _object(payload.get("content_block"))
        if self.message is None or self.reason is not None or type(index) is not int or index != len(self.blocks):
            raise ValueError("Invalid Messages content block start.")
        if block.get("type") == "text" and set(block) == {"type", "text"}:
            block = {"type": "text", "text": _string(block["text"])}
        elif block.get("type") == "tool_use" and set(block) == {"type", "id", "name", "input"}:
            if block["input"] != {}:
                raise ValueError("Tool input must begin empty in a stream.")
            block = {"type": "tool_use", "id": _string(block["id"]),
                     "name": _string(block["name"]), "partial_json": ""}
        else:
            raise ValueError("Unsupported Messages stream block.")
        self.size += len(json.dumps(block, ensure_ascii=False))
        if self.size > _LIMIT:
            raise ValueError("Messages stream content exceeds limit.")
        self.blocks[index] = block
        self.active.add(index)

    def _block_delta(self, payload: dict) -> None:
        index = payload.get("index")
        delta = _object(payload.get("delta"))
        if index not in self.active or self.reason is not None:
            raise ValueError("Delta for inactive content block.")
        block = self.blocks[index]
        if block["type"] == "text" and delta.get("type") == "text_delta" and set(delta) == {"type", "text"}:
            block["text"] += _string(delta["text"])
        elif (block["type"] == "tool_use" and delta.get("type") == "input_json_delta"
              and set(delta) == {"type", "partial_json"}):
            block["partial_json"] += _string(delta["partial_json"])
        else:
            raise ValueError("Unsupported Messages stream delta.")
        self.size += len(json.dumps(delta, ensure_ascii=False))
        if self.size > _LIMIT:
            raise ValueError("Messages stream content exceeds limit.")

    def _block_stop(self, payload: dict) -> None:
        index = payload.get("index")
        if index not in self.active:
            raise ValueError("Stop for inactive content block.")
        self.active.remove(index)
        block = self.blocks[index]
        if block["type"] == "tool_use":
            arguments = json.loads(block.pop("partial_json") or "{}")
            block["input"] = _object(arguments)

    def _message_delta(self, payload: dict) -> None:
        if self.message is None or self.active or self.reason is not None:
            raise ValueError("Invalid Messages message_delta order.")
        delta = _object(payload.get("delta"))
        self.reason = delta.get("stop_reason")
        if self.reason not in _FINISH:
            raise ValueError("Unsupported Messages stop reason.")
        observed = _usage(payload.get("usage"))
        assert self.usage is not None  # _start initializes usage with the message.
        self.usage.update({key: value for key, value in observed.items() if value is not None})

    def complete(self) -> dict:
        if not self.stopped or self.message is None or self.reason is None:
            raise ValueError("Upstream Messages stream is incomplete.")
        return {**self.message, "content": list(self.blocks.values()),
                "stop_reason": self.reason, "usage": self.usage}

    def output(self, kind: str, payload: dict, endpoint: ModelEndpoint) -> list[dict | str]:
        """Encode a validated event in the caller's protocol."""
        if endpoint == ModelEndpoint.CHAT_COMPLETIONS:
            return self._chat_output(kind, payload)
        return self._responses_output(kind, payload)

    def _chat_chunk(self, delta: dict, finish: str | None = None, usage: dict | None = None) -> dict:
        result = {"id": self._started_message["id"], "object": "chat.completion.chunk", "created": 0,
                  "model": self._started_message["model"], "choices": [{"index": 0, "delta": delta,
                  "finish_reason": finish}]}
        if usage is not None:
            result["usage"] = {"prompt_tokens": usage["input_tokens"],
                               "completion_tokens": usage["output_tokens"],
                               "total_tokens": total(*usage.values())}
        return result

    def _chat_output(self, kind: str, payload: dict) -> list[dict | str]:
        if kind == "message_start":
            return [self._chat_chunk({"role": "assistant"})]
        if kind == "content_block_start":
            block = self.blocks[payload["index"]]
            if block["type"] == "tool_use":
                return [self._chat_chunk({"tool_calls": [{"index": self._tool_index(payload["index"]),
                    "id": block["id"],
                    "type": "function", "function": {"name": block["name"], "arguments": ""}}]})]
            return [self._chat_chunk({"content": block["text"]})] if block["text"] else []
        if kind == "content_block_delta":
            delta = payload["delta"]
            if delta["type"] == "text_delta":
                return [self._chat_chunk({"content": delta["text"]})]
            return [self._chat_chunk({"tool_calls": [{"index": self._tool_index(payload["index"]),
                "function": {"arguments": delta["partial_json"]}}]})]
        if kind == "message_stop":
            assert self.reason is not None  # accept validates the terminal event.
            finish = self._chat_chunk({}, _FINISH[self.reason])
            if not self.chat_include_usage:
                return [finish]
            usage = self._chat_chunk({}, usage=self.usage)
            usage["choices"] = []
            return [finish, usage]
        return []

    def _tool_index(self, block_index: int) -> int:
        return sum(block["type"] == "tool_use" for index, block in self.blocks.items()
                   if index < block_index)

    def _response_event(self, kind: str, **fields) -> dict:
        self.sequence += 1
        return {"type": kind, "sequence_number": self.sequence, **fields}

    def _responses_output(self, kind: str, payload: dict) -> list[dict | str]:
        if kind == "message_start":
            response = _responses_envelope(self._started_message, "in_progress", [], None, self.created_at,
                                           self.responses_options)
            return [self._response_event("response.created", response=response)]
        if kind == "content_block_start":
            index = payload["index"]
            block = self.blocks[index]
            if block["type"] == "text":
                item = {"id": f"msg_{self._started_message['id']}_{index}", "type": "message", "status": "in_progress",
                        "role": "assistant", "content": []}
                outputs: list[dict | str] = [
                    self._response_event("response.output_item.added", output_index=index, item=item),
                           self._response_event("response.content_part.added", item_id=item["id"],
                                                output_index=index, content_index=0,
                                                part={"type": "output_text", "text": "", "annotations": []})]
                if block["text"]:
                    outputs.append(self._response_event("response.output_text.delta", item_id=item["id"],
                                                        output_index=index, content_index=0, delta=block["text"]))
                return outputs
            item = {"id": f"fc_{self._started_message['id']}_{index}", "type": "function_call", "status": "in_progress",
                    "call_id": block["id"], "name": block["name"], "arguments": ""}
            return [self._response_event("response.output_item.added", output_index=index, item=item)]
        if kind == "content_block_delta":
            index = payload["index"]
            block = self.blocks[index]
            delta = payload["delta"]
            if block["type"] == "text":
                return [self._response_event("response.output_text.delta",
                    item_id=f"msg_{self._started_message['id']}_{index}",
                    output_index=index, content_index=0, delta=delta["text"])]
            return [self._response_event("response.function_call_arguments.delta",
                item_id=f"fc_{self._started_message['id']}_{index}", output_index=index, delta=delta["partial_json"])]
        if kind == "content_block_stop":
            index = payload["index"]
            block = self.blocks[index]
            if block["type"] != "text":
                return []  # The later stop_reason can still mark a closed tool block as truncated.
            item_id = f"msg_{self._started_message['id']}_{index}"
            part = {"type": "output_text", "text": block["text"], "annotations": []}
            item = {"id": item_id, "type": "message", "status": "completed", "role": "assistant",
                    "content": [part]}
            return [self._response_event("response.output_text.done", item_id=item_id,
                output_index=index, content_index=0, text=block["text"]),
                self._response_event("response.content_part.done", item_id=item_id,
                output_index=index, content_index=0, part=part),
                self._response_event("response.output_item.done", output_index=index, item=item)]
        if kind == "message_stop":
            response = response_body(self.complete(), ModelEndpoint.RESPONSES,
                                     created_at=self.created_at, responses_options=self.responses_options)
            outputs = []
            for index, item in enumerate(response["output"]):
                if item["type"] == "function_call":
                    outputs.extend([
                        self._response_event("response.function_call_arguments.done", item_id=item["id"],
                                             output_index=index, arguments=item["arguments"]),
                        self._response_event("response.output_item.done", output_index=index, item=item),
                    ])
            outputs.append(self._response_event("response.incomplete" if response["status"] == "incomplete"
                                                else "response.completed", response=response))
            return outputs
        return []
