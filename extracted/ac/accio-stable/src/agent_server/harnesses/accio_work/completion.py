"""Assemble a streaming Chat completion before delivering it to Work."""

import json

from model_proxy.errors import embedded_error
from model_proxy.protocols.openai_chat import reasoning_text
from model_proxy.protocols.sse import Decoder
from model_proxy.protocols.usage import counts, merge, total


class ChatCompletion:
    """Collect one choice and its indexed tool-call fragments."""

    def __init__(self):
        self.decoder = Decoder()
        self.finish_reason = None
        self.done = False
        self.usage = None
        self.content = []
        self.reasoning = []
        self.calls = {}

    def feed(self, chunk: bytes, *, final: bool = False) -> None:
        for event in self.decoder.feed(chunk, final=final):
            if event.event == "error":
                raise ValueError("Model Proxy sent a streaming error")
            if self.done or event.event not in (None, "", "message") or event.data is None:
                continue
            if event.data == "[DONE]":
                self.done = True
            else:
                self._accept(json.loads(event.data))

    def _accept(self, payload: dict) -> None:
        if not isinstance(payload, dict) or embedded_error(payload, native=True) is not None:
            raise ValueError("Model Proxy sent a streaming error")
        if payload.get("type") == "ping":
            return
        if payload.get("usage") is not None:
            observed = counts(payload["usage"], "prompt_tokens", "completion_tokens", "total_tokens")
            self.usage = merge(self.usage, observed)
        for choice in payload.get("choices", ()):
            self._accept_choice(choice)

    def _accept_choice(self, choice: dict) -> None:
        if type(choice["index"]) is not int or choice["index"] != 0 or self.finish_reason is not None:
            raise ValueError("Model Proxy sent an unexpected choice")
        delta = choice.get("delta")
        if delta not in (None, ""):
            if text := delta.get("content"):
                self.content.append(text)
            if reasoning := reasoning_text(delta):
                self.reasoning.append(reasoning)
            for call in delta.get("tool_calls") or ():
                self._accept_tool(call)
        finish = choice.get("finish_reason")
        if finish not in (None, ""):
            if not isinstance(finish, str):
                raise ValueError("Model Proxy sent an invalid finish reason")
            self.finish_reason = finish

    def _accept_tool(self, call: dict) -> None:
        index = call["index"]
        if type(index) is not int or index < 0 or call.get("type", "function") != "function":
            raise ValueError("Model Proxy sent an invalid tool index")
        tool = self.calls.setdefault(index, {"id": "", "type": "function",
                                             "function": {"name": "", "arguments": ""}})
        tool["id"] += call.get("id") or ""
        function = call.get("function") or {}
        for field in ("name", "arguments"):
            tool["function"][field] += function.get(field) or ""

    def result(self) -> dict:
        if self.finish_reason is None:
            raise ValueError("Model Proxy stream ended before the choice finished")
        message = {"role": "assistant", "content": "".join(self.content) or None}
        if self.reasoning:
            message["reasoning_content"] = "".join(self.reasoning)
        if self.calls:
            message["tool_calls"] = [self.calls[index] for index in sorted(self.calls)]
        usage = dict(self.usage or {})
        if usage.get("total_tokens") is None:
            usage["total_tokens"] = total(usage.get("prompt_tokens"), usage.get("completion_tokens"))
        return {"choices": [{"index": 0, "message": message, "finish_reason": self.finish_reason}],
                "usage": {name: count for name, count in usage.items() if count is not None}}
