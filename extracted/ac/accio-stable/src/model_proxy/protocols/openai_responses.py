"""Stateless Responses conversion for a Chat Completions upstream."""

from __future__ import annotations

import json
import math
from typing import Any

from model_proxy.protocols import input_content, openai_chat, output_format
from model_proxy.protocols.usage import counts, merge, total
from model_proxy.protocols.sse import encode
from model_proxy.types.endpoint import ModelEndpoint


_REQUEST_FIELDS = {"model", "input", "instructions", "stream", "tools", "tool_choice",
                   "parallel_tool_calls", "max_output_tokens", "temperature", "top_p", "store", "text"}
_MAX_OUTPUT_CHARS = 8 * 1024 * 1024
_MAX_ARGUMENT_NESTING = 1000


def _keys(value, allowed: set[str]) -> None:
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValueError("Unsupported Responses field or content feature.")


def _string(value, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string.")
    return value


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Upstream function arguments must contain finite numbers.")
    return number


def _completed_arguments(value: Any) -> str:
    arguments = _string(value, "arguments")
    try:
        decoded = json.loads(arguments, object_pairs_hook=tuple,
                             parse_float=_finite_float, parse_constant=_finite_float)
    except RecursionError as exc:
        raise ValueError("Upstream function arguments exceed the JSON nesting limit.") from exc
    if not isinstance(decoded, tuple):
        raise ValueError("Upstream function arguments must be a JSON object.")
    _validate_argument_nesting(decoded)
    return arguments


def _validate_argument_nesting(arguments: tuple) -> None:
    # Decoder recursion guards differ by Python version. Count open containers
    # explicitly, retaining only one iterator per level.
    # Objects retain all member pairs, including values of repeated keys.
    containers = [(value for _, value in arguments)]
    while containers:
        for value in containers[-1]:
            if isinstance(value, (tuple, list)):
                if len(containers) >= _MAX_ARGUMENT_NESTING:
                    raise ValueError("Upstream function arguments exceed the JSON nesting limit.")
                children = (item for _, item in value) if isinstance(value, tuple) else iter(value)
                containers.append(children)
                break
        else:
            containers.pop()


def input_items(value, target: ModelEndpoint) -> list[dict]:
    """Validate Responses items and map their content directly to the target protocol."""
    if isinstance(value, str):
        return [{"role": "user", "content": value}]
    if not isinstance(value, list):
        raise ValueError("input must be text or an array of items.")
    items = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise ValueError("input items must be objects.")
        kind = item.get("type", "message")
        if kind == "message":
            _keys(item, {"type", "role", "content", "id", "status"})
            if item.get("status", "completed") != "completed":
                raise ValueError("Incomplete messages are unsupported.")
            role = item.get("role")
            if role not in ("system", "developer", "user", "assistant"):
                raise ValueError("Unsupported message role.")
            content = input_content.from_openai(item.get("content"), role, ModelEndpoint.RESPONSES, target,
                                                 f"input[{index}].content")
            items.append({**item, "content": content})
        elif kind == "function_call":
            _keys(item, {"type", "call_id", "name", "arguments", "id", "status"})
            if item.get("status", "completed") != "completed":
                raise ValueError("Incomplete function calls are unsupported.")
            _string(item.get("call_id"), "call_id")
            items.append(item)
        elif kind == "function_call_output":
            _keys(item, {"type", "call_id", "output"})
            _string(item.get("call_id"), "call_id")
            output = input_content.from_openai(item.get("output"), "tool", ModelEndpoint.RESPONSES, target,
                                                f"input[{index}].output")
            items.append({**item, "output": output})
        else:
            raise ValueError("Unsupported input item.")
    return items


def _input(value) -> list[dict]:
    messages = []
    for item in input_items(value, ModelEndpoint.CHAT_COMPLETIONS):
        kind = item.get("type", "message")
        if kind == "message":
            messages.append({"role": item["role"], "content": item["content"]})
        elif kind == "function_call":
            call = {"id": item["call_id"], "type": "function",
                    "function": {key: item[key] for key in ("name", "arguments") if key in item}}
            if messages and messages[-1].get("role") == "assistant" and messages[-1].get("content") is None:
                messages[-1]["tool_calls"].append(call)
            else:
                messages.append({"role": "assistant", "content": None, "tool_calls": [call]})
        else:
            messages.append({"role": "tool", "tool_call_id": item["call_id"], "content": item["output"]})
    return messages


def _tools(value) -> list[dict]:
    if not isinstance(value, list):
        raise ValueError("tools must be an array.")
    result = []
    for tool in value:
        _keys(tool, {"type", "name", "description", "parameters", "strict"})
        if tool.get("type") != "function":
            raise ValueError("Only function tools are supported.")
        function = {key: tool[key] for key in ("name", "description", "parameters", "strict") if key in tool}
        result.append({"type": "function", "function": function})
    return result


def request_body(payload: dict) -> dict:
    body = request_options(payload)
    body["messages"] = _input(payload["input"])
    if "instructions" in payload:
        body["messages"].insert(0, {"role": "system", "content": payload["instructions"]})
    return body


def request_options(payload: dict) -> dict:
    _keys(payload, _REQUEST_FIELDS)
    if "input" not in payload:
        raise ValueError("input is required.")
    if payload.get("store", False) is not False:
        raise ValueError("Stored responses are unsupported.")
    if payload.get("instructions") is not None:
        _string(payload["instructions"], "instructions")
    body = _request_tools(payload)
    for name in ("stream", "parallel_tool_calls"):
        if name in payload:
            if name == "stream" and not isinstance(payload[name], bool):
                raise ValueError(f"{name} must be a boolean.")
            body[name] = payload[name]
    if "max_output_tokens" in payload:
        body["max_completion_tokens"] = payload["max_output_tokens"]
    for name in ("model", "temperature", "top_p"):
        if name in payload:
            body[name] = payload[name]
    if (format_ := output_format.from_responses(payload.get("text"))) is not None:
        body["response_format"] = output_format.to_chat(format_)
    return body


def _request_tools(payload: dict) -> dict:
    result = {}
    if "tools" in payload:
        result["tools"] = _tools(payload["tools"])
    if "tool_choice" in payload:
        choice = payload["tool_choice"]
        if isinstance(choice, dict):
            _keys(choice, {"type", "name"})
            if choice.get("type") != "function":
                raise ValueError("Only named function tool choice is supported.")
            choice = {"type": "function", "function": {"name": _string(choice.get("name"), "name")}}
        result["tool_choice"] = choice
    return result


def _usage(value) -> dict | None:
    if value is None or value == "":
        return None
    parsed = counts(value, "prompt_tokens", "completion_tokens", "total_tokens")
    prompt, completion = parsed["prompt_tokens"], parsed["completion_tokens"]
    return {"input_tokens": prompt, "output_tokens": completion,
            "total_tokens": parsed["total_tokens"] if parsed["total_tokens"] is not None else total(prompt, completion)}


def _response(response_id: str, model: str, created: int | None, output: list[dict],
              finish_reason: str, usage: dict | None, *, text: dict | None = None) -> dict:
    if finish_reason not in {"stop", "tool_calls", "length"}:
        raise ValueError("Unsupported upstream finish reason.")
    status = "incomplete" if finish_reason == "length" else "completed"
    return {"id": response_id, "object": "response", "created_at": created,
            "status": status, "error": None,
            "incomplete_details": {"reason": "max_output_tokens"} if status == "incomplete" else None,
            "model": model, "output": output, "usage": usage, **({"text": text} if text else {})}


def _output(message: dict, response_id: str, finish_reason: str) -> list[dict]:
    if (set(message) - {"role", "content", "tool_calls", "refusal", "reasoning", "reasoning_content",
                       "reasoning_details"} or message.get("refusal")):
        raise ValueError("Unsupported upstream assistant content.")
    output = []
    status = "incomplete" if finish_reason == "length" else "completed"
    reasoning = openai_chat.reasoning_text(message)
    if reasoning:
        output.append({"id": f"rs_{response_id}", "type": "reasoning", "status": status,
                       "summary": [], "content": [{"type": "reasoning_text", "text": reasoning}]})
    content = message.get("content")
    if content is not None:
        if not isinstance(content, str):
            raise ValueError("Unsupported upstream content.")
        output.append({"id": f"msg_{response_id}", "type": "message", "status": status,
                       "role": "assistant", "content": [{"type": "output_text", "text": content,
                                                           "annotations": []}]})
    calls = message.get("tool_calls")
    calls = [] if calls in (None, "") else calls
    if not isinstance(calls, list):
        raise ValueError("Invalid upstream tool calls.")
    if calls and finish_reason == "length":
        raise ValueError("Truncated function call cannot be represented.")
    for call in calls:
        if not isinstance(call, dict) or call.get("type") != "function" or not isinstance(call.get("function"), dict):
            raise ValueError("Invalid upstream tool call.")
        function = call["function"]
        output.append({"id": f"fc_{response_id}_{len(output)}", "type": "function_call", "status": "completed",
                       "call_id": _string(call.get("id"), "call id"),
                       "name": _string(function.get("name"), "function name"),
                       "arguments": _completed_arguments(function.get("arguments"))})
    return output


def response_body(payload: dict, *, text: dict | None = None) -> dict:
    choices = payload["choices"]
    if len(choices) != 1 or choices[0]["index"] != 0:
        raise ValueError("Responses requires one upstream choice.")
    response_id = _string(payload.get("id"), "response id")
    model = _string(payload.get("model"), "model")
    created = payload.get("created")
    if created is not None and type(created) is not int:
        raise ValueError("Invalid upstream created time.")
    choice = choices[0]
    return _response(response_id, model, created, _output(choice["message"], response_id,
                                                         choice["finish_reason"]),
                     choice["finish_reason"], _usage(payload.get("usage")), text=text)


class Stream:
    """Incrementally expose text/tool deltas, retaining bounded final output."""

    def __init__(self, *, text: dict | None = None) -> None:
        self.response_id: str | None = None
        self.model: str | None = None
        self.created: int | None = None
        self.output: list[dict] = []
        self._tools: dict[int, dict] = {}
        self._texts: dict[str, str] = {}
        self._indices: dict[str, int] = {}
        self._finish_reason: str | None = None
        self._usage: dict | None = None
        self._sequence = 0
        self._text_config = text

    def _event(self, kind: str, **fields) -> bytes:
        self._sequence += 1
        return encode({"type": kind, "sequence_number": self._sequence, **fields}, kind)

    def accept(self, payload: dict) -> list[bytes]:
        self._usage = merge(self._usage, _usage(payload.get("usage")))
        choices = payload["choices"]
        if not choices:
            return []
        if len(choices) != 1 or choices[0]["index"] != 0:
            raise ValueError("Responses requires one upstream choice.")
        if self.response_id is None:
            self.response_id = _string(payload.get("id"), "response id")
            self.model = _string(payload.get("model"), "model")
            self.created = payload.get("created")
            if self.created is not None and type(self.created) is not int:
                raise ValueError("Invalid upstream created time.")
            created_response = _response(self.response_id, self.model, self.created, [], "stop", None,
                                         text=self._text_config)
            created_response["status"] = "in_progress"
            outputs = [self._event("response.created", response=created_response)]
        else:
            if payload.get("id") != self.response_id or payload.get("model") != self.model:
                raise ValueError("Upstream stream identity changed.")
            outputs = []
        choice = choices[0]
        delta = choice["delta"]
        if (set(delta) - {"role", "content", "tool_calls", "refusal", "reasoning", "reasoning_content",
                         "reasoning_details"} or delta.get("refusal")):
            raise ValueError("Unsupported upstream delta.")
        if delta.get("role") not in (None, "", "assistant"):
            raise ValueError("Invalid upstream role.")
        for kind, text in (("reasoning_text", openai_chat.reasoning_text(delta)),
                           ("output_text", delta.get("content"))):
            if text is not None:
                outputs.extend(self._accept_text(kind, _string(text, kind)))
        self._accept_tools(delta)
        if choice.get("finish_reason") is not None:
            self._finish_reason = choice["finish_reason"]
        return outputs

    def _accept_text(self, kind: str, text: str) -> list[bytes]:
        outputs = []
        if kind not in self._indices:
            item: dict[str, Any] = ({"id": f"rs_{self.response_id}", "type": "reasoning", "summary": []}
                    if kind == "reasoning_text" else
                    {"id": f"msg_{self.response_id}", "type": "message", "role": "assistant"})
            item.update(status="in_progress", content=[])
            self._indices[kind] = len(self.output)
            self._texts[kind] = ""
            self.output.append(item)
            index = self._indices[kind]
            outputs.append(self._event("response.output_item.added", output_index=index, item=item.copy()))
            outputs.append(self._event("response.content_part.added", item_id=item["id"], output_index=index,
                                       content_index=0, part=self._part(kind, "")))
        index = self._indices[kind]
        size = (sum(map(len, self._texts.values()))
                + sum(len(tool["arguments"]) for tool in self._tools.values()) + len(text))
        if size > _MAX_OUTPUT_CHARS:
            raise ValueError("Response text exceeds supported size.")
        self._texts[kind] += text
        outputs.append(self._event(f"response.{kind}.delta", item_id=self.output[index]["id"],
                                   output_index=index, content_index=0, delta=text))
        return outputs

    @staticmethod
    def _part(kind: str, text: str) -> dict:
        return {"type": kind, "text": text, **({"annotations": []} if kind == "output_text" else {})}

    def _accept_tools(self, delta: dict) -> None:
        calls = delta.get("tool_calls")
        calls = [] if calls in (None, "") else calls
        if not isinstance(calls, list):
            raise ValueError("Invalid upstream tool delta.")
        for call in calls:
            if not isinstance(call, dict) or type(call.get("index")) is not int or call["index"] < 0:
                raise ValueError("Invalid upstream tool index.")
            index = call["index"]
            if index not in self._tools:
                self._tools[index] = {"id": "", "name": "", "arguments": ""}
            target = self._tools[index]
            self._update_tool(target, call)

    def _update_tool(self, target: dict, call: dict) -> None:
        if "type" in call and call["type"] != "function":
            raise ValueError("Unsupported upstream tool type.")
        function = call.get("function") or {}
        if not isinstance(function, dict) or set(function) - {"name", "arguments"}:
            raise ValueError("Invalid upstream function delta.")
        if call.get("id") is not None:
            target["id"] += _string(call["id"], "call id")
        if function.get("name") is not None:
            target["name"] += _string(function["name"], "function name")
        if function.get("arguments") is None:
            return
        fragment = _string(function["arguments"], "arguments")
        size = (sum(map(len, self._texts.values()))
                + sum(len(tool["arguments"]) for tool in self._tools.values()) + len(fragment))
        if size > _MAX_OUTPUT_CHARS:
            raise ValueError("Function arguments exceed supported size.")
        target["arguments"] += fragment

    def _tool_item(self, call: dict, position: int) -> dict:
        return {"id": f"fc_{self.response_id}_{position}", "type": "function_call",
                "status": "completed", "call_id": call["id"], "name": call["name"],
                "arguments": _completed_arguments(call["arguments"])}

    def finish(self) -> list[bytes]:
        if self.response_id is None or self.model is None or self._finish_reason is None:
            raise ValueError("Incomplete upstream response.")
        outputs = []
        for kind, index in self._indices.items():
            item = self.output[index]
            item["content"] = [self._part(kind, self._texts[kind])]
            item["status"] = "incomplete" if self._finish_reason == "length" else "completed"
            outputs.append(self._event(f"response.{kind}.done", item_id=item["id"], output_index=index,
                                       content_index=0, text=self._texts[kind]))
            outputs.append(self._event("response.content_part.done", item_id=item["id"], output_index=index,
                                       content_index=0, part=item["content"][0]))
            outputs.append(self._event("response.output_item.done", output_index=index, item=item))
        for index in sorted(self._tools):
            call = self._tools[index]
            if not call["id"] or not call["name"]:
                raise ValueError("Incomplete upstream function call.")
            if self._finish_reason == "length":
                raise ValueError("Truncated function call cannot be represented.")
            position = len(self.output)
            item = self._tool_item(call, position)
            self.output.append(item)
            outputs.append(self._event("response.output_item.added", output_index=position,
                                       item={**item, "status": "in_progress", "arguments": ""}))
            outputs.append(self._event("response.function_call_arguments.delta", item_id=item["id"],
                                       output_index=position, delta=item["arguments"]))
            outputs.append(self._event("response.function_call_arguments.done", item_id=item["id"],
                                       output_index=position, arguments=item["arguments"]))
            outputs.append(self._event("response.output_item.done", output_index=position, item=item))
        response = _response(self.response_id, self.model, self.created, self.output,
                             self._finish_reason, self._usage, text=self._text_config)
        kind = "response.incomplete" if response["status"] == "incomplete" else "response.completed"
        outputs.append(self._event(kind, response=response))
        return outputs
