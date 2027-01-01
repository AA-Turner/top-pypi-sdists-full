"""Best-effort presentation of model payloads, never protocol validation."""

from copy import deepcopy
import json

from model_proxy.protocols.openai_chat import reasoning_text


def request_input(body):
    if not isinstance(body, dict):
        return None
    messages = body.get("messages", body.get("input", []))
    instruction = body.get("system", body.get("instructions"))
    if instruction is not None:
        messages = [{"role": "system", "content": instruction}, *(
            messages if isinstance(messages, list) else [{"role": "user", "content": messages}])]
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    return messages


def response_output(body):
    if not isinstance(body, dict):
        return body
    if isinstance(body.get("choices"), list):
        return [choice.get("message", choice) for choice in body["choices"] if isinstance(choice, dict)]
    if "output" in body:
        return body["output"]
    if "content" in body:
        return [{"role": "assistant", "content": body["content"]}]
    return body


class ResponseCapture:
    """Assemble observed responses, including partial output on cancellation."""

    def __init__(self):
        self.events = []
        self.streaming = False
        self.model = None

    def observe(self, payload, streaming):
        self.streaming = streaming
        if isinstance(payload, dict):
            response = payload.get("response", payload.get("message", payload))
            if isinstance(response, dict) and isinstance(response.get("model"), str):
                self.model = response["model"]
        encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()
        self.events.append(json.loads(encoded))

    def result(self, *, strict_reasoning=False):
        if not self.events:
            return None
        if not self.streaming:
            return response_output(self.events[-1])
        first = self.events[0]
        if "choices" in first:
            return _chat_output(self.events, strict_reasoning)
        if first.get("type", "").startswith("response."):
            return _responses_output(self.events)
        return _messages_output(self.events)


def _captured_reasoning(delta, strict):
    try:
        return reasoning_text(delta)
    except ValueError:
        if strict:
            raise
        return delta.get("reasoning_content") or delta.get("reasoning")


def _chat_output(events, strict_reasoning):
    choices = {}
    for event in events:
        for choice in event.get("choices") or []:
            index = choice.get("index", 0)
            target = choices.setdefault(index, {"role": "assistant", "content": ""})
            delta = choice.get("delta") or choice.get("message") or {}
            for key in ("content", "refusal"):
                if isinstance(delta.get(key), str):
                    target[key] = target.get(key, "") + delta[key]
            reasoning = _captured_reasoning(delta, strict_reasoning)
            if isinstance(reasoning, str):
                target["reasoning_content"] = target.get("reasoning_content", "") + reasoning
            for call in delta.get("tool_calls") or []:
                calls = target.setdefault("tool_calls", {})
                tool = calls.setdefault(call.get("index", 0), {"type": "function", "function": {}})
                if isinstance(call.get("id"), str) and call["id"]:
                    tool["id"] = tool.get("id", "") + call["id"]
                for key, value in (call.get("function") or {}).items():
                    if isinstance(value, str):
                        tool["function"][key] = tool["function"].get(key, "") + value
    for target in choices.values():
        if "tool_calls" in target:
            tools = target["tool_calls"]
            target["tool_calls"] = ([tools[index] for index in sorted(tools)]
                                    if all(type(index) is int for index in tools) else list(tools.values()))
    return list(choices.values())


def _messages_output(events):
    blocks = {}
    for event in events:
        kind, index = event.get("type"), event.get("index", 0)
        if kind == "message_start":
            blocks.update(enumerate(deepcopy(event.get("message", {}).get("content", []))))
        elif kind == "content_block_start":
            blocks[index] = deepcopy(event["content_block"])
        elif kind == "content_block_delta":
            delta = event.get("delta", {})
            block = blocks.setdefault(index, {})
            for key in ("text", "thinking", "signature", "partial_json"):
                if isinstance(delta.get(key), str):
                    block[key] = block.get(key, "") + delta[key]
    for block in blocks.values():
        if "partial_json" in block:
            raw = block.pop("partial_json")
            try:
                block["input"] = json.loads(raw)
            except ValueError:
                block["input"] = raw
    return [{"role": "assistant", "content": list(blocks.values())}]


def _responses_output(events):
    items = {}
    for event in events:
        kind = event.get("type", "")
        if kind in {"response.completed", "response.incomplete"}:
            return response_output(event["response"])
        index = event.get("output_index", 0)
        if kind in {"response.output_item.added", "response.output_item.done"}:
            items[index] = deepcopy(event["item"])
        elif kind == "response.output_text.delta":
            item = items.setdefault(index, {"type": "message", "role": "assistant", "content": []})
            content = item.setdefault("content", [])
            part = event.get("content_index", 0)
            while len(content) <= part:
                content.append({"type": "output_text", "text": ""})
            content[part]["text"] += event.get("delta", "")
        elif kind == "response.function_call_arguments.delta":
            item = items.setdefault(index, {"type": "function_call", "arguments": ""})
            item["arguments"] = item.get("arguments", "") + event.get("delta", "")
        elif kind in {"response.reasoning_text.delta", "response.reasoning_summary_text.delta"}:
            item = items.setdefault(index, {"type": "reasoning", "text": ""})
            item["text"] = item.get("text", "") + event.get("delta", "")
    return list(items.values())
