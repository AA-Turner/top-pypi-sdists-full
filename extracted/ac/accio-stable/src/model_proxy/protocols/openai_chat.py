"""Validation and nullable delta handling for cross-protocol Chat conversion."""

from __future__ import annotations

import json
from time import monotonic

from model_proxy.protocols.sse import Decoder, IncompleteSSE


TAIL_TIMEOUT_SECONDS = 10.0


class Tail:
    """Bound statistics draining only after every observed choice has finished.

    This is deliberately separate from conversion validation: native Chat keeps
    its opaque fields/order, but recovery must never hide an unfinished choice.
    Caller cancellation and the outer request deadline remain authoritative.
    """

    def __init__(self) -> None:
        self.seen: set[int] = set()
        self.finished: set[int] = set()
        self.deadline: float | None = None
        self.recoverable = True

    @property
    def complete(self) -> bool:
        return self.recoverable and bool(self.seen) and self.seen == self.finished

    def observe(self, payload: dict) -> None:
        choices = payload.get("choices", [])
        if not isinstance(choices, list):
            self.recoverable = False
        for choice in choices if isinstance(choices, list) else []:
            if not isinstance(choice, dict) or type(choice.get("index")) is not int or choice["index"] < 0:
                # Native payloads remain transparent. Without a valid index we
                # cannot prove all choices finished, so require a real [DONE].
                self.recoverable = False
                continue
            index = choice["index"]
            self.seen.add(index)
            if isinstance(choice.get("finish_reason"), str) and choice["finish_reason"]:
                self.finished.add(index)
            else:
                self.finished.discard(index)
        if not self.complete:
            self.deadline = None
        elif self.deadline is None:
            self.deadline = monotonic() + TAIL_TIMEOUT_SECONDS


def incomplete_usage_frame(raw: bytes) -> bool:
    """Recognize only an unterminated usage-only envelope; never repair JSON."""
    try:
        events = Decoder().feed(raw + b"\n\n", final=True)
    except (ValueError, UnicodeError):
        return False
    if len(events) != 1 or events[0].event is not None or events[0].data is None:
        return False
    rest = events[0].data.lstrip()
    if not rest.startswith("{"):
        return False
    rest, fields = rest[1:].lstrip(), {}
    decoder = json.JSONDecoder()
    while rest:
        try:
            key, end = decoder.raw_decode(rest)
        except ValueError:
            return False
        rest = rest[end:].lstrip()
        if not isinstance(key, str) or key == "error" or not rest.startswith(":"):
            return False
        rest = rest[1:].lstrip()
        try:
            value, end = decoder.raw_decode(rest)
        except ValueError:
            return key == "usage" and fields.get("choices") == [] and rest.startswith("{")
        fields[key] = value
        rest = rest[end:].lstrip()
        if not rest:
            return fields.get("choices") == [] and isinstance(fields.get("usage"), dict)
        if not rest.startswith(","):
            return False
        rest = rest[1:].lstrip()
    return False


def request_body(payload: dict) -> dict:
    if not isinstance(payload.get("messages"), list):
        raise ValueError("messages must be an array.")
    if any(not isinstance(message, dict) for message in payload["messages"]):
        raise ValueError("Each message must be an object.")
    if "stream" in payload and not isinstance(payload["stream"], bool):
        raise ValueError("stream must be a boolean.")
    return dict(payload)


def response_body(payload: dict) -> dict:
    if not isinstance(payload, dict) or payload.get("error") not in (None, ""):
        raise ValueError("Invalid upstream chat completion.")
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("Invalid upstream choices.")
    for choice in choices:
        if not isinstance(choice, dict) or not isinstance(choice.get("message"), dict):
            raise ValueError("Invalid upstream message.")
        if type(choice.get("index")) is not int or choice["index"] < 0:
            raise ValueError("Invalid upstream choice index.")
        if not isinstance(choice.get("finish_reason"), str) or not choice["finish_reason"]:
            raise ValueError("Missing upstream finish reason.")
        if choice["message"].get("role") != "assistant":
            raise ValueError("Invalid upstream message role.")
    if len({choice["index"] for choice in choices}) != len(choices):
        raise ValueError("Duplicate upstream choice.")
    return payload


def empty_response(payload: dict) -> bool:
    """Recognize completed empty Chat output without validating opaque native extensions."""
    choices = payload.get("choices")
    return isinstance(choices, list) and bool(choices) and all(
        isinstance(choice, dict) and isinstance(choice.get("finish_reason"), str)
        and choice["finish_reason"] in {"stop", "length", "tool_calls", "end_turn"}
        and isinstance(choice.get("message"), dict) and choice["message"].get("role") == "assistant"
        and _empty_message(choice["message"]) for choice in choices)


def _empty_message(message: dict) -> bool:
    fields = {"content", "refusal", "reasoning_content", "reasoning", "reasoning_details"}
    if set(message) - (fields | {"role", "tool_calls"}):
        return False
    if any(message.get(key) not in (None, "", []) for key in fields):
        return False
    calls = message.get("tool_calls")
    if calls in (None, ""):
        return True
    if not isinstance(calls, list):
        return False
    for call in calls:
        if (not isinstance(call, dict) or set(call) - {"id", "index", "type", "function"}
                or call.get("type", "function") != "function"):
            return False
        function = call.get("function")
        if (not isinstance(function, dict) or set(function) - {"name", "arguments"}
                or any(function.get(key) not in (None, "") for key in ("name", "arguments"))):
            return False
    return True


def reasoning_text(message: dict) -> str | None:
    """Read plaintext reasoning without duplicating OpenRouter's text details.

    Encrypted or signed details cannot be represented by a plaintext block and
    must still fail conversion; native forwarding never calls this helper.
    """
    texts = [message[key] for key in ("reasoning_content", "reasoning")
             if message.get(key) is not None]
    if any(not isinstance(text, str) for text in texts):
        raise ValueError("Invalid upstream reasoning text.")
    details = message.get("reasoning_details")
    if details is not None:
        if not isinstance(details, list):
            raise ValueError("Invalid upstream reasoning details.")
        parts = []
        for detail in details:
            if (not isinstance(detail, dict) or set(detail) - {"type", "text", "format", "index", "id"}
                    or detail.get("type") != "reasoning.text" or not isinstance(detail.get("text"), str)):
                raise ValueError("Unsupported upstream reasoning details.")
            parts.append(detail["text"])
        if parts:
            texts.append("".join(parts))
    nonempty = [text for text in texts if text]
    if len(set(nonempty)) > 1:
        raise ValueError("Conflicting upstream reasoning text.")
    return nonempty[0] if nonempty else "" if texts else None


class Stream:
    """Track choice termination before cross-protocol completion."""

    def __init__(self) -> None:
        self.finished: set[int] = set()
        self.seen: set[int] = set()

    def accept(self, payload: dict) -> None:
        if not isinstance(payload, dict) or payload.get("error") not in (None, ""):
            raise ValueError("Upstream stream error.")
        choices = payload.get("choices")
        if not isinstance(choices, list):
            raise ValueError("Invalid upstream stream choices.")
        for choice in choices:
            if not isinstance(choice, dict) or type(choice.get("index")) is not int or choice["index"] < 0:
                raise ValueError("Invalid upstream stream choice.")
            index = choice["index"]
            if index in self.finished or not isinstance(choice.get("delta"), dict):
                raise ValueError("Invalid upstream stream ordering.")
            self.seen.add(index)
            if choice.get("finish_reason") is not None:
                if not isinstance(choice["finish_reason"], str) or not choice["finish_reason"]:
                    raise ValueError("Invalid upstream finish reason.")
                self.finished.add(index)

    def finish(self) -> None:
        if not self.seen or self.seen != self.finished:
            raise IncompleteSSE("Upstream stream ended without finishing all choices.")


def conversion_chunk(payload: dict) -> dict:
    """Normalize absent optional deltas only on the conversion path."""
    if not isinstance(payload, dict) or not isinstance(payload.get("choices"), list):
        return payload
    result = dict(payload)
    result["choices"] = []
    for choice in payload["choices"]:
        if not isinstance(choice, dict):
            result["choices"].append(choice)
            continue
        choice = dict(choice)
        if choice.get("delta") in (None, ""):
            choice["delta"] = {}
        if choice.get("finish_reason") == "":
            choice["finish_reason"] = None
        result["choices"].append(choice)
    return result
