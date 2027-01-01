"""Bounded, process-local reasoning history for clients of Responses."""

from collections import OrderedDict
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json
from secrets import token_urlsafe


_MAX_HISTORY_BYTES = 64 * 1024 * 1024
_MAX_HISTORY_ITEMS = 8192
_PREFIX = "stable-responses-v1:"


class ReasoningHistory:
    """One proxy owns the history across Turns. References are opaque capabilities."""

    def __init__(self) -> None:
        self.entries: OrderedDict[str, tuple[str, dict, int]] = OrderedDict()
        self.size = 0

    def bind(self, model: str, *, scope_id: str | None = None) -> "ReasoningReplay":
        continuation = MessagesContinuation(scope_id) if scope_id else None
        return ReasoningReplay(self, model, continuation)

    def bind_chat(self, model: str, route: tuple) -> "ChatReasoningReplay":
        return ChatReasoningReplay(self.bind(model), route)


@dataclass(frozen=True)
class ReasoningReplay:
    history: ReasoningHistory
    model: str
    continuation: "MessagesContinuation | None" = None

    @staticmethod
    def reference() -> str:
        return _PREFIX + token_urlsafe(24)

    def restore(self, reference: str) -> dict:
        entry = self.history.entries.get(reference)
        if entry is None or entry[0] != self.model:
            raise ValueError("Unknown or expired Responses reasoning reference for this model.")
        return deepcopy(entry[1])

    def publish(self, items: dict[str, dict]) -> None:
        entries = {
            ref: (self.model, deepcopy(item), len(json.dumps(item, ensure_ascii=False).encode("utf-8")))
            for ref, item in items.items()
        }
        size = sum(entry[2] for entry in entries.values())
        if size > _MAX_HISTORY_BYTES or len(entries) > _MAX_HISTORY_ITEMS:
            raise ValueError("Responses reasoning exceeds the replay history capacity.")
        history = self.history
        for ref in entries:
            if previous := history.entries.pop(ref, None):
                history.size -= previous[2]
        while (history.size + size > _MAX_HISTORY_BYTES
               or len(history.entries) + len(entries) > _MAX_HISTORY_ITEMS):
            _, (_, _, evicted_bytes) = history.entries.popitem(last=False)
            history.size -= evicted_bytes
        history.entries.update(entries)
        history.size += size

    def remember(self, key: str, snapshot: dict) -> None:
        existing = self.history.entries.get(key)
        if existing is not None:
            if existing[1] == snapshot:
                return
            snapshot = {"ambiguous": True}
        self.publish({key: snapshot})


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON object key.")
    return result


def _input_identity(item):
    if item["type"] == "function_call":
        try:
            value = json.loads(item.get("arguments"), object_pairs_hook=_object)
            if isinstance(value, dict):
                return {**item, "arguments": json.dumps(value, sort_keys=True, allow_nan=False)}
        except (ValueError, TypeError, RecursionError):
            # An invalid historical argument can only match the same wire value.
            pass
    return item


def _encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def _extend_prefix(prefix, value):
    data = _encoded(value)
    prefix.update(len(data).to_bytes(8, "big"))
    prefix.update(data)


def has_replayable_reasoning(item):
    return item["type"] == "reasoning" and bool(item.get("encrypted_content") or item.get("content"))


class MessagesContinuation:
    """Identify stored Responses by the unmodified effective Messages history."""

    def __init__(self, scope_id: str) -> None:
        self.scope_id = scope_id
        self.prefix = None
        self.previous_id = None

    @staticmethod
    def _extend(prefix, item):
        _extend_prefix(prefix, _input_identity(item))
        return "messages:" + prefix.hexdigest()

    @staticmethod
    def _output_items(output):
        for item in output:
            if item["type"] == "message":
                for part in item["content"]:
                    yield {"type": "message", "role": "assistant", "content": part["text"]}
            elif item["type"] == "function_call":
                yield {key: item[key] for key in ("type", "call_id", "name", "arguments")}
            elif has_replayable_reasoning(item):
                yield item

    def prepare(self, replay: ReasoningReplay, body: dict, route: tuple) -> dict:
        options = {key: value for key, value in body.items() if key not in {"input", "stream"}}
        prefix = sha256(_encoded([self.scope_id, route, options]))
        items = body["input"]
        start = 0
        for index, item in enumerate(items, 1):
            key = self._extend(prefix, item)
            # Only user inputs and tool results can follow the matched endpoint.
            if item["type"] != "function_call_output" and item.get("role") != "user":
                self.previous_id = None
            if index < len(items) and (entry := replay.history.entries.get(key)):
                start, self.previous_id = index, entry[1].get("response_id")
        self.prefix = prefix
        if self.previous_id is None:
            return body
        return {**body, "input": items[start:], "previous_response_id": self.previous_id}

    def publish(self, replay: ReasoningReplay, response: dict) -> None:
        if self.previous_id and response.get("previous_response_id") != self.previous_id:
            raise ValueError("Responses continuation did not confirm the requested previous_response_id.")
        if self.prefix is None or response["status"] != "completed" or response.get("store") is not True:
            return
        prefix, key = self.prefix.copy(), None
        for item in self._output_items(response["output"]):
            key = self._extend(prefix, item)
        if key is not None:
            replay.remember(key, {"response_id": response["id"]})


class ChatReasoningReplay:
    """Match the complete visible prefix in the proxy-local Chat exchange."""

    def __init__(self, replay: ReasoningReplay, route: tuple) -> None:
        self.replay = replay
        self.prefix = sha256(_encoded([replay.model, route]))

    def include_tools(self, tools: list[dict]) -> None:
        _extend_prefix(self.prefix, tools)

    @staticmethod
    def _extend(prefix, items):
        visible = [_input_identity(item) for item in items
                   if item.get("role") != "assistant" or item.get("content") != ""]
        if not visible:
            return False
        # One record per Chat message. Splitting text and tools across separate
        # assistant messages changes the prefix even if the flattened items match.
        _extend_prefix(prefix, visible)
        return True

    def input(self, items: list[dict], *, assistant: bool) -> list[dict]:
        visible = self._extend(self.prefix, items)
        if visible and assistant and (entry := self.replay.history.entries.get("chat:" + self.prefix.hexdigest())):
            if entry[1].get("ambiguous"):
                raise ValueError("Ambiguous Responses reasoning for this Chat history.")
            if "output" in entry[1]:
                return deepcopy(entry[1]["output"])
        return items

    def publish(self, visible: list[dict], output: list[dict]) -> None:
        prefix = self.prefix.copy()
        snapshot = {"output": output} if any(map(has_replayable_reasoning, output)) else {}
        if not self._extend(prefix, visible):
            if snapshot:
                raise ValueError("Responses reasoning has no visible Chat history to replay.")
            return
        self.replay.remember("chat:" + prefix.hexdigest(), snapshot)
