"""Loss-aware upstream capture for export, independent of wire forwarding validation."""

from copy import deepcopy
from dataclasses import dataclass, field
import json

from agent_server.types.trajectory import FinishReason, Unrepresentable
from model_proxy.protocols.openai_chat import reasoning_text
from model_proxy.protocols.sse import IncompleteSSE
from model_proxy.types.errors import ErrorCode
from model_proxy.types.protocol import LLMCallProtocol


def _index(value):
    if type(value) is not int or value < 0:
        raise Unrepresentable("invalid output index")
    return value


def _identity(target, source, keys):
    for key in keys:
        if source.get(key) is not None:
            if target.get(key) is not None and target[key] != source[key]:
                raise Unrepresentable("conflicting output identity")
            target[key] = source[key]


@dataclass
class CapturedResponse:
    output: list = field(default_factory=list)
    model: str | None = None
    reasons: set = field(default_factory=set)
    terminal: bool = False
    inconsistent: bool = False
    stop_details: list = field(default_factory=list)
    status: str | None = None
    response_id: str | None = None
    previous_response_id: str | None = None

    def reason(self, value):
        if isinstance(value, str):
            self.reasons.add(value)
        elif value is not None:
            self.inconsistent = True


def _chat_tools(calls, incoming, streaming):
    for position, call in enumerate(incoming or []):
        index = _index(call.get("index") if streaming else position)
        tool = calls.setdefault(index, {"function": {}})
        # Some Chat streams send an empty ID on subsequent argument chunks.
        _identity(tool, call, ("type",) if streaming and call.get("id") == "" else ("id", "type"))
        function = call.get("function", {})
        if streaming and function is None:
            continue
        for key in ("name", "arguments"):
            value = function.get(key)
            if value is not None:
                if not isinstance(value, str):
                    raise Unrepresentable("invalid tool delta")
                tool["function"][key] = tool["function"].get(key, "") + value


def _chat_details(details, incoming):
    if not isinstance(incoming, list):
        raise Unrepresentable("invalid Chat reasoning details")
    for position, part in enumerate(incoming):
        if (not isinstance(part, dict)
                or set(part) - {"type", "id", "index", "format", "signature", "text", "summary", "data"}):
            raise Unrepresentable("unsupported Chat reasoning detail fields")
        index = _index(part.get("index", position))
        detail = details.setdefault(index, {})
        _identity(detail, part, ("type", "id", "index", "format", "signature"))
        for key in ("text", "summary", "data"):
            value = part.get(key)
            if value is not None:
                if not isinstance(value, str):
                    raise Unrepresentable("invalid Chat reasoning detail delta")
                detail[key] = detail.get(key, "") + value


def _chat_delta(message, delta, result, details, *, streaming):
    role = delta.get("role", "assistant")
    if role != "assistant" and not (streaming and role in (None, "")):
        raise Unrepresentable("non-assistant generation")
    if any(delta.get(key) for key in ("refusal", "audio", "function_call", "name")):
        raise Unrepresentable("unsupported Chat output")
    reasoning = reasoning_text({key: delta[key] for key in ("reasoning", "reasoning_content") if key in delta})
    content = delta.get("content")
    if result.reasons and (content or reasoning or delta.get("tool_calls") or delta.get("reasoning_details")):
        result.inconsistent = True
    if delta.get("reasoning_details") is not None:
        _chat_details(details, delta["reasoning_details"])
    for key, value in (("content", content), ("reasoning_content", reasoning)):
        if value is not None:
            if not isinstance(value, str):
                raise Unrepresentable("non-text Chat output")
            message[key] = message.get(key, "") + value


def _chat(events, streaming, result):
    message, calls, identity, details = {"role": "assistant"}, {}, {}, {}
    observed = False
    for event in events:
        choices = event.get("choices")
        if not isinstance(choices, list):
            raise Unrepresentable("invalid Chat response")
        if len(choices) > 1:
            raise Unrepresentable("multiple choices")
        if not streaming or (choices and event.get("id") != ""):
            _identity(identity, event, ("id",))
        for choice in choices:
            if _index(choice.get("index")) != 0:
                raise Unrepresentable("multiple or unexpected choices")
            observed = True
            delta = choice.get("delta" if streaming else "message") or {}
            _chat_delta(message, delta, result, details, streaming=streaming)
            _chat_tools(calls, delta.get("tool_calls"), streaming)
            reason = choice.get("finish_reason")
            if not streaming or reason != "":
                result.reason(reason)
            if reason in ("stop", "end_turn"):
                result.stop_details.extend(value for key in ("stop_reason", "matched_stop")
                                           if (value := choice.get(key)) is not None
                                           and value is not False and value != "")
    if calls:
        message["tool_calls"] = [calls[index] for index in sorted(calls)]
    if details:
        message["reasoning_details"] = [details[index] for index in sorted(details)]
    result.terminal = bool(result.reasons)
    result.output = [message] if observed else []


def _messages_delta(blocks, active, event):
    index = _index(event.get("index"))
    if index not in active:
        raise Unrepresentable("delta outside content block")
    block, delta = blocks[index], event.get("delta", {})
    expected = {"text_delta": ("text", "text"), "thinking_delta": ("thinking", "thinking"),
                "signature_delta": ("thinking", "signature"), "input_json_delta": ("tool_use", "partial_json")}
    block_type, key = expected.get(delta.get("type"), (None, None))
    if block_type != block.get("type") or not isinstance(delta.get(key), str):
        raise Unrepresentable("unsupported content delta")
    block[key] = block.get(key, "") + delta[key]


def _messages_stream(events, result):
    blocks, active, stopped = {}, set(), False
    started = False
    for event in events:
        kind = event.get("type")
        result.inconsistent |= bool(result.reasons) and kind.startswith("content_block_")
        result.inconsistent |= stopped and kind != "ping"
        if not started and kind not in {"message_start", "ping", "error"}:
            raise Unrepresentable("event before message_start")
        if kind == "message_start":
            _message_start(event["message"], started)
            started = True
        elif kind == "content_block_start":
            index = _index(event.get("index"))
            if index != len(blocks):
                raise Unrepresentable("out-of-order content block")
            blocks[index] = deepcopy(event["content_block"])
            active.add(index)
        elif kind == "content_block_delta":
            _messages_delta(blocks, active, event)
        elif kind == "content_block_stop":
            index = _index(event.get("index"))
            result.inconsistent |= index not in active
            active.discard(index)
        elif kind == "message_delta":
            reason = event.get("delta", {}).get("stop_reason")
            if reason not in (None, ""):
                result.reason(reason)
                result.inconsistent |= bool(active)
        elif kind == "message_stop":
            result.terminal = True
            result.inconsistent |= bool(active) or not started
            stopped = True
        elif kind not in {"ping", "error"}:
            raise Unrepresentable("unsupported Messages event")
        elif kind == "error":
            result.inconsistent = True
    result.output = [{"role": "assistant", "content": _message_blocks(blocks, active)}]


def _message_start(message, started):
    if started or message.get("content") or message.get("role", "assistant") != "assistant":
        raise Unrepresentable("invalid message_start")


def _messages(events, streaming, result):
    if streaming:
        _messages_stream(events, result)
        return
    response = events[-1]
    if response.get("role", "assistant") != "assistant":
        raise Unrepresentable("non-assistant generation")
    result.output = [{"role": "assistant", "content": response.get("content", [])}]
    result.reason(response.get("stop_reason"))
    result.terminal = bool(result.reasons)


def _message_blocks(blocks, active):
    for index, block in blocks.items():
        if "partial_json" in block:
            if block.get("input"):
                raise Unrepresentable("conflicting tool input snapshots")
            # Keep raw JSON until the duplicate-key/finite-number validator runs.
            partial = block.pop("partial_json")
            block["input"] = partial if partial or index in active else "{}"
        elif index in active and block.get("type") == "tool_use" and block.get("input") == {}:
            raise Unrepresentable("tool input is only a start placeholder")
    return [blocks[i] for i in sorted(blocks)]


def _compatible(previous, current):
    """A terminal snapshot may extend partial text, but never erase observed content."""
    if isinstance(previous, dict):
        return isinstance(current, dict) and all(
            key in {"status", "annotations", "logprobs"} or _compatible(value, current.get(key))
            for key, value in previous.items())
    if isinstance(previous, list):
        return isinstance(current, list) and len(previous) <= len(current) and all(
            _compatible(a, b) for a, b in zip(previous, current))
    if isinstance(previous, str):
        return isinstance(current, str) and current.startswith(previous)
    return previous == current


def _response_item_copy(item):
    item = deepcopy(item)
    if item.get("type") == "reasoning":
        if item.get("content") is None:
            item["content"] = []
        if item.get("encrypted_content") in (None, ""):
            item.pop("encrypted_content", None)
    return item


def _without_encrypted_state(item):
    return {key: value for key, value in item.items() if key != "encrypted_content"}


def _response_snapshot(result, response, kind=None):
    status = response.get("status")
    if status is not None and not isinstance(status, str):
        result.inconsistent = True
        status = None
    if result.status is not None and status != result.status:
        result.inconsistent = True
    result.status = status
    if kind and status != kind.removeprefix("response."):
        result.inconsistent = True
    if status in {"completed", "incomplete", "failed", "cancelled"}:
        result.terminal = True
        result.response_id = response.get("id")
        result.previous_response_id = response.get("previous_response_id")
        details = response.get("incomplete_details")
        if status == "incomplete" and isinstance(details, dict):
            result.reason(details.get("reason", "incomplete"))
        else:
            result.inconsistent |= status == "incomplete" and details is not None
            result.reason(status)
    output = response.get("output", [])
    if not isinstance(output, list):
        raise Unrepresentable("invalid Responses output")
    if status == "completed" and (response.get("incomplete_details") is not None
            or response.get("error") is not None
            or any(item.get("status") not in (None, "completed") for item in output)):
        result.inconsistent = True
    return [_response_item_copy(item) for item in output]


def _response_delta(item, event):
    kind, delta = event["type"], event.get("delta")
    if not isinstance(delta, str):
        raise Unrepresentable("invalid Responses delta")
    if kind == "response.function_call_arguments.delta":
        if item.get("type") != "function_call":
            raise Unrepresentable("tool delta on non-tool item")
        item["arguments"] = item.get("arguments", "") + delta
        return
    reasoning = kind != "response.output_text.delta"
    if item.get("type") != ("reasoning" if reasoning else "message"):
        raise Unrepresentable("text delta on incompatible item")
    key, part_index = _part_location(event)
    parts = item.setdefault(key, [])
    if part_index > len(parts):
        raise Unrepresentable("missing content part")
    if part_index == len(parts):
        parts.append({"type": "summary_text" if key == "summary" else
                      "reasoning_text" if reasoning else "output_text", "text": ""})
    parts[part_index]["text"] = parts[part_index].get("text", "") + delta


def _part_location(event):
    summary = "summary" in event["type"]
    return ("summary" if summary else "content",
            _index(event.get("summary_index" if summary else "content_index")))


def _response_part(item, event):
    key, index = _part_location(event)
    parts = item.setdefault(key, [])
    if index != len(parts):
        raise Unrepresentable("duplicate content part")
    parts.append(deepcopy(event["part"]))


def _response_done(item, event):
    kind = event["type"]
    if kind == "response.function_call_arguments.done":
        if item.get("arguments") != event.get("arguments"):
            raise Unrepresentable("conflicting tool arguments snapshot")
        return
    key, index = _part_location(event)
    part = item[key][index]
    if "part.done" in kind:
        if not _compatible(part, event.get("part")) or not _compatible(event.get("part"), part):
            raise Unrepresentable("conflicting content snapshot")
    elif part.get("text") != event.get("text"):
        raise Unrepresentable("conflicting text snapshot")


def _response_terminal(items, done, output, result):
    for index, previous in items.items():
        if index >= len(output):
            raise Unrepresentable("terminal snapshot discards observed output")
        completed = output[index]
        if previous.get("type") == "message" and index not in done:
            previous = {key: value for key, value in previous.items() if key != "phase"}
        _identity(previous, completed, ("id", "type", "call_id", "name", "role", "phase"))
        if completed.get("type") == "reasoning" and completed.get("encrypted_content"):
            # The terminal snapshot owns the replay state. Visible content still must agree.
            previous, completed = _without_encrypted_state(previous), _without_encrypted_state(completed)
        if not _compatible(previous, completed):
            raise Unrepresentable("terminal snapshot discards observed output")
        if index in done and not _compatible(completed, previous):
            raise Unrepresentable("terminal snapshot changes completed item")
        if index in done and previous.get("status") not in (None, completed.get("status")):
            result.inconsistent = True


def _response_item(items, done, event, result):
    index = _index(event.get("output_index"))
    item = _response_item_copy(event["item"])
    previous = items.get(index, {})
    if event["type"].endswith(".added") and index in items:
        raise Unrepresentable("duplicate output item")
    if previous.get("type") == "message" and index not in done:
        previous = {key: value for key, value in previous.items() if key != "phase"}
    _identity(previous, item, ("id", "type", "call_id", "name", "role", "phase"))
    comparable = previous
    if item.get("type") == "reasoning" and index not in done:
        comparable = _without_encrypted_state(previous)
    if not _compatible(comparable, item):
        raise Unrepresentable("item snapshot discards observed output")
    if index in done:
        if not _compatible(item, previous):
            raise Unrepresentable("completed item changed")
        result.inconsistent |= item.get("status") != previous.get("status")
        return
    if event["type"].endswith(".done"):
        done.add(index)
    items[index] = item


def _response_body(items, done, closed_parts, event, result):
    kind = event["type"]
    if kind in {"response.output_item.added", "response.output_item.done"}:
        _response_item(items, done, event, result)
        return
    index = _index(event.get("output_index"))
    item = items[index]
    _identity(item, {"id": event.get("item_id")}, ("id",))
    location = (index, "arguments") if "function_call_arguments" in kind else (index, *_part_location(event))
    if kind in {"response.output_text.delta", "response.function_call_arguments.delta",
                "response.reasoning_text.delta", "response.reasoning_summary_text.delta"}:
        result.inconsistent |= index in done or location in closed_parts
        _response_delta(item, event)
    elif kind in {"response.content_part.added", "response.reasoning_summary_part.added"}:
        result.inconsistent |= index in done
        _response_part(item, event)
    elif kind in {"response.output_text.done", "response.function_call_arguments.done",
                  "response.reasoning_text.done", "response.reasoning_summary_text.done",
                  "response.content_part.done", "response.reasoning_summary_part.done"}:
        _response_done(item, event)
        closed_parts.add(location)
    else:
        raise Unrepresentable("unsupported Responses event")


def _responses_stream(events, result):
    sequence = [_index(event["sequence_number"]) for event in events if "sequence_number" in event]
    if any(previous >= current for previous, current in zip(sequence, sequence[1:])):
        raise Unrepresentable("out-of-order Responses events")
    items, done, terminal = {}, set(), None
    identity, closed_parts = {}, set()
    for event in events:
        kind = event.get("type", "")
        response = event.get("response", {})
        _identity(identity, response, ("id", "previous_response_id"))
        if kind in {"response.created", "response.in_progress", "response.queued"}:
            if response.get("output") or terminal is not None:
                raise Unrepresentable("unexpected nonterminal response snapshot")
            continue
        if kind in {"response.completed", "response.incomplete", "response.failed", "response.cancelled"}:
            output = _response_snapshot(result, response, kind)
            if terminal is not None and terminal != output:
                raise Unrepresentable("conflicting terminal output")
            _response_terminal(items, done, output, result)
            terminal = output
            continue
        if terminal is not None:
            raise Unrepresentable("output after terminal response")
        _response_body(items, done, closed_parts, event, result)
    result.output = terminal if terminal is not None else [items[i] for i in sorted(items)]


def _responses(events, streaming, result):
    if streaming:
        _responses_stream(events, result)
    else:
        result.output = _response_snapshot(result, events[-1])
    identities = [item["id"] for item in result.output if item.get("id") is not None]
    if any(not isinstance(value, str) or not value for value in identities) or len(set(identities)) != len(identities):
        raise Unrepresentable("invalid or duplicate Responses item identity")


def capture_response(call):
    result = CapturedResponse()
    protocol, streaming = call.context.protocol, call.context.streaming
    events = [deepcopy(event) if isinstance(event, dict) else event.model_dump(mode="json", exclude_unset=True)
              for event in call.response_messages]
    if not events:
        return result
    if not streaming and len(events) != 1:
        raise Unrepresentable("multiple response bodies")
    for event in events:
        if not isinstance(event, dict):
            raise Unrepresentable("invalid response event")
        json.dumps(event, allow_nan=False)
        if streaming and protocol == LLMCallProtocol.OPENAI_CHAT_COMPLETIONS and event.get("choices") == []:
            continue
        response = event.get("response", event.get("message", event))
        if isinstance(response, dict) and response.get("model"):
            if result.model and result.model != response["model"]:
                raise Unrepresentable("conflicting response model")
            result.model = response["model"]
    collectors = {LLMCallProtocol.OPENAI_CHAT_COMPLETIONS: _chat,
                  LLMCallProtocol.ANTHROPIC_MESSAGES: _messages, LLMCallProtocol.OPENAI_RESPONSES: _responses}
    collectors[protocol](events, streaming, result)
    return result


def _interruption(report):
    if any(error.code == ErrorCode.CONTEXT_OVERFLOW for error in report.errors):
        return FinishReason.CONTEXT_LIMIT
    if report.sse_interrupted or report.outcome in {"cancelled", "disconnected"} or any(error.code in {
            ErrorCode.BACKEND_TIMEOUT, ErrorCode.GENERATION_PREEMPTED} for error in report.errors):
        return FinishReason.INTERRUPTED
    for error in report.errors:
        diagnostic = error.diagnostics
        if diagnostic and (diagnostic.exception_type in {
                "ReadError", "ReadTimeout", "RemoteProtocolError", "ConnectError", "TimeoutError",
                IncompleteSSE.__name__} or
                any(text in diagnostic.exception_message for text in (
                    "stream ended without its terminal event", "stream is incomplete"))):
            return FinishReason.INTERRUPTED
    return FinishReason.UNKNOWN


def _chat_stop(call, capture):
    stops = call.request_messages.get("stop")
    if not (stops or call.request_messages.get("stop_token_ids") or capture.stop_details):
        return None
    stops = [stops] if isinstance(stops, str) else stops
    details = capture.stop_details
    matched = (isinstance(stops, list) and details and isinstance(details[0], str)
               and details[0] in stops and all(value == details[0] for value in details))
    return FinishReason.STOP_SEQUENCE if matched else FinishReason.UNKNOWN


def _complete_reason(call, capture, raw, has_tools):
    allowed = {LLMCallProtocol.OPENAI_CHAT_COMPLETIONS: {"stop", "end_turn", "tool_calls"},
               LLMCallProtocol.ANTHROPIC_MESSAGES: {"end_turn", "tool_use"},
               LLMCallProtocol.OPENAI_RESPONSES: {"completed"}}
    if raw not in allowed[call.context.protocol]:
        return FinishReason.UNKNOWN
    if (call.context.protocol == LLMCallProtocol.OPENAI_CHAT_COMPLETIONS
            and raw in {"stop", "end_turn"} and (external_stop := _chat_stop(call, capture)) is not None):
        return external_stop
    if raw in {"tool_calls", "tool_use"}:
        return FinishReason.TOOL_CALLS if has_tools else FinishReason.UNKNOWN
    if raw == "end_turn" and call.context.protocol == LLMCallProtocol.ANTHROPIC_MESSAGES:
        return FinishReason.UNKNOWN if has_tools else FinishReason.STOP
    return FinishReason.TOOL_CALLS if has_tools else FinishReason.STOP


def finish_reason(call, capture, report, has_tools):
    """Observed ending only; neither mask nor training eligibility is inferred here."""
    if capture.inconsistent or len(capture.reasons) > 1:
        return FinishReason.UNKNOWN
    raw = next(iter(capture.reasons), None)
    if report and report.finish_reasons and raw is not None:
        expected = capture.status or raw
        if report.finish_reasons != ((0, expected),):
            return FinishReason.UNKNOWN
    mapping = {"length": FinishReason.LENGTH, "max_tokens": FinishReason.LENGTH,
               "max_output_tokens": FinishReason.LENGTH, "model_context_window_exceeded": FinishReason.CONTEXT_LIMIT,
               "context_length_exceeded": FinishReason.CONTEXT_LIMIT, "context_limit": FinishReason.CONTEXT_LIMIT,
               "stop_sequence": FinishReason.STOP_SEQUENCE, "content_filter": FinishReason.CONTENT_FILTER,
               "refusal": FinishReason.REFUSAL, "pause_turn": FinishReason.PAUSE_TURN,
               "incomplete": FinishReason.INCOMPLETE}
    if raw in mapping:
        return mapping[raw]
    if capture.status == "incomplete":
        return FinishReason.INCOMPLETE
    if raw in {"failed", "cancelled"}:
        return FinishReason.INTERRUPTED
    if report is not None and not report.upstream_complete:
        return _interruption(report)
    if not report or not report.upstream_complete or not capture.terminal:
        return FinishReason.UNKNOWN
    return _complete_reason(call, capture, raw, has_tools)
