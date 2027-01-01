"""Loss-aware message projection for the three model protocols.

Unsupported state is rejected explicitly. Never flatten images, opaque reasoning,
unknown tool kinds or unresolved server-side conversation state into fake text.
"""

from copy import deepcopy
import json

from jsonschema import Draft202012Validator

from agent_server.types.trajectory import Unrepresentable
from model_proxy.protocols.anthropic_messages import media_data_url
from model_proxy.protocols.openai_chat import reasoning_text
from model_proxy.telemetry_payload import request_input
from model_proxy.types.protocol import LLMCallProtocol


_PREFIX_OPTIONS = {
    "tool_choice", "parallel_tool_calls", "max_tool_calls",
    "response_format", "structured_outputs", "text", "verbosity", "modalities", "audio",
    "stop", "stop_sequences", "stop_token_ids",
    "reasoning_effort", "thinking_budget", "reasoning", "thinking", "output_config",
    "truncation", "context_management",
    "chat_template", "chat_template_kwargs", "add_generation_prompt", "continue_final_message",
    "add_special_tokens", "provider", "models",
}
_ASSISTANT_FIELDS = {"reasoning_content": 0, "_reasoning_summary": 0, "content": 1, "tool_calls": 2}


def prefix_options(body, protocol):
    """Compare known input-rendering, routing, and generation constraints."""
    result = {key: value for key, value in body.items() if key in _PREFIX_OPTIONS and value is not None}
    if protocol == LLMCallProtocol.OPENAI_CHAT_COMPLETIONS:
        if result.get("tool_choice") == ("auto" if body.get("tools") else "none"):
            result.pop("tool_choice")
        if result.get("parallel_tool_calls") is True:
            result.pop("parallel_tool_calls")
    if protocol == LLMCallProtocol.OPENAI_RESPONSES:
        for key, fields in (("reasoning", {"effort", "summary", "generate_summary", "context"}),
                            ("text", {"verbosity"})):
            if isinstance(result.get(key), dict):
                result[key] = {field: value for field, value in result[key].items()
                               if value is not None or field not in fields}
    return result


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Unrepresentable("duplicate tool argument key")
        result[key] = value
    return result


def arguments(value):
    if isinstance(value, str):
        try:
            value = json.loads(value, object_pairs_hook=_unique_object)
        except (ValueError, TypeError) as exc:
            raise Unrepresentable("invalid tool arguments") from exc
    if not isinstance(value, dict):
        raise Unrepresentable("tool arguments must be an object")
    try:
        json.dumps(value, allow_nan=False)
    except (ValueError, TypeError) as exc:
        raise Unrepresentable("invalid tool arguments") from exc
    return value


def _text(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list) and all(isinstance(part, dict) and part.get("type") in
                                     {"text", "input_text", "output_text"} and isinstance(part.get("text"), str)
                                     for part in value):
        return "".join(part["text"] for part in value)
    raise Unrepresentable("non-text content")


def _content(value):
    """Normalize ordered visual input without substituting text for the image."""
    kinds = {"image_url", "input_image", "image"}
    if not isinstance(value, list) or not any(
        isinstance(part, dict) and part.get("type") in kinds for part in value
    ):
        return _text(value)
    result = []
    for part in value:
        if not isinstance(part, dict):
            raise Unrepresentable("invalid visual content block")
        kind = part.get("type")
        if kind in {"text", "input_text", "output_text"} and isinstance(part.get("text"), str):
            result.append({**part, "type": "text"})
            continue
        if kind == "image":
            source = part.get("source")
            if isinstance(source, dict) and source.get("type") == "url":
                image = source.get("url")
            else:
                image = media_data_url(part)
            target = {key: entry for key, entry in part.items() if key not in {"type", "source"}}
        elif kind in {"image_url", "input_image"} and not part.get("file_id"):
            image = part.get("image_url")
            target = {key: entry for key, entry in part.items() if key not in {"type", "image_url", "file_id"}}
        else:
            raise Unrepresentable("unsupported visual content block")
        if isinstance(image, str):
            image = {"url": image}
        if not isinstance(image, dict) or not isinstance(image.get("url"), str) or not image["url"]:
            raise Unrepresentable("image URL or inline data is missing")
        result.append({**target, "type": "image_url", "image_url": image})
    return result


def _tool(call_id, name, value):
    if not isinstance(call_id, str) or not call_id or not isinstance(name, str) or not name:
        raise Unrepresentable("tool identity is missing")
    return {"call_id": call_id, "name": name, "arguments": arguments(value)}


def _response_item(item):
    kind = item.get("type")
    if kind == "function_call":
        return {"role": "assistant", "tool_calls": [
            _tool(item.get("call_id"), item.get("name"), item.get("arguments"))], "mask": 0}
    if kind == "function_call_output":
        return {"role": "tool", "tool_call_id": item.get("call_id"),
                "content": _content(item.get("output")), "mask": 0}
    if kind == "reasoning":
        encrypted = item.get("encrypted_content")
        if encrypted is not None and not isinstance(encrypted, str):
            raise Unrepresentable("invalid encrypted reasoning state")
        plaintext = item.get("text")
        if plaintext is not None and not isinstance(plaintext, str):
            raise Unrepresentable("unsupported reasoning content")
        if plaintext and item.get("content"):
            raise Unrepresentable("multiple reasoning representations")
        projected = {"role": "assistant", "mask": 0}
        for source, block_type, target in (("content", "reasoning_text", "reasoning_content"),
                                           ("summary", "summary_text", "_reasoning_summary")):
            parts = item.get(source)
            if parts is None:
                continue
            if not isinstance(parts, list) or any(part.get("type") != block_type for part in parts):
                raise Unrepresentable("unsupported reasoning content")
            if text := "".join(part["text"] for part in parts):
                projected[target] = text
        if plaintext:
            projected["reasoning_content"] = plaintext
        if encrypted:
            projected["_reasoning_state"] = encrypted
        return projected if len(projected) > 2 else {}
    return None


def _assistant_blocks(target, blocks, *, summarized_thinking):
    phase = 0
    for index, block in enumerate(blocks):
        kind = block.get("type")
        rank = {"thinking": 0, "redacted_thinking": 0, "text": 1, "output_text": 1, "tool_use": 2}.get(kind)
        if rank is None or rank < phase or (kind != "thinking" and block.get("signature")):
            raise Unrepresentable("assistant block order or opaque state cannot be projected")
        phase = rank
        if kind in {"text", "output_text"}:
            target["content"] = target.get("content", "") + _text([block])
        elif kind == "thinking":
            field = "_reasoning_summary" if summarized_thinking else "reasoning_content"
            target[field] = target.get(field, "") + block["thinking"]
            if block.get("signature"):
                target.setdefault("_reasoning_state", []).append([index, {"signature": block["signature"]}])
        elif kind == "redacted_thinking":
            if not isinstance(block.get("data"), str) or not block["data"]:
                raise Unrepresentable("invalid redacted thinking block")
            target.setdefault("_reasoning_state", []).append([index, block])
        else:
            target.setdefault("tool_calls", []).append(
                _tool(block.get("id"), block.get("name"), block.get("input")))


def _user_blocks(blocks):
    result = []
    for part in blocks:
        if part.get("type") == "tool_result":
            result.append({"role": "tool", "content": _content(part.get("content", "")),
                           "tool_call_id": part.get("tool_use_id"), "mask": 0})
        elif part.get("type") in {"text", "image"}:
            result.append({"role": "user", "content": _content([part]), "mask": 0})
        else:
            raise Unrepresentable("unsupported user content block")
    return result


def _assistant(item, *, summarized_thinking):
    value = item.get("content")
    target = {"role": "assistant", "mask": 0}
    if isinstance(value, list):
        _assistant_blocks(target, value, summarized_thinking=summarized_thinking)
    elif value is not None:
        target["content"] = _text(value)
    _chat_reasoning(item, target)
    if item.get("tool_calls"):
        if target.get("tool_calls"):
            raise Unrepresentable("multiple tool representations")
        target["tool_calls"] = []
        for call in item["tool_calls"]:
            if call.get("type", "function") != "function":
                raise Unrepresentable("unsupported tool kind")
            function = call.get("function", {})
            target["tool_calls"].append(_tool(call.get("id"), function.get("name"), function.get("arguments")))
    # Missing, null and empty assistant text are equivalent on tool/reasoning replay.
    # Keep nonempty text exact so context edits still split segments.
    target = {key: value for key, value in target.items() if key not in _ASSISTANT_FIELDS or value != ""}
    return [target] if any(target.get(key) for key in (*_ASSISTANT_FIELDS, "_reasoning_state")) else []


def _chat_reasoning(item, target):
    details = item.get("reasoning_details")
    if details is not None and not isinstance(details, list):
        raise Unrepresentable("invalid Chat reasoning details")
    plaintext = []
    for index, detail in enumerate(details or []):
        kind = detail.get("type")
        if kind == "reasoning.text":
            plaintext.append({key: value for key, value in detail.items() if key != "signature"})
        elif kind == "reasoning.summary":
            target["_reasoning_summary"] = target.get("_reasoning_summary", "") + detail["summary"]
        elif kind != "reasoning.encrypted" or not isinstance(detail.get("data"), str) or not detail["data"]:
            raise Unrepresentable("unsupported Chat reasoning detail")
        if kind == "reasoning.encrypted" or detail.get("signature"):
            state = {key: value for key, value in detail.items() if key != "index"}
            target.setdefault("_reasoning_state", []).append([detail.get("index", index), state])
    aliases = {key: item[key] for key in ("reasoning_content", "reasoning") if key in item}
    # Some gateways mirror the detailed summary into a legacy plaintext alias.
    aliases = {key: text for key, text in aliases.items() if not text or text != target.get("_reasoning_summary")}
    reasoning = reasoning_text({**aliases, "reasoning_details": plaintext})
    if reasoning:
        if target.get("reasoning_content") and target["reasoning_content"] != reasoning:
            raise Unrepresentable("conflicting reasoning representations")
        target["reasoning_content"] = reasoning


def _message(item, *, summarized_thinking):
    role, value = item.get("role"), item.get("content")
    if role not in {"system", "developer", "user", "assistant", "tool"}:
        raise Unrepresentable("unsupported message role")
    if any(item.get(key) for key in ("refusal", "audio", "name", "function_call")):
        raise Unrepresentable("unsupported message fields")
    if role == "assistant":
        return _assistant(item, summarized_thinking=summarized_thinking)
    if reasoning_text(item) is not None or item.get("tool_calls"):
        raise Unrepresentable("invalid non-assistant message fields")
    if role == "user" and isinstance(value, list) and any(p.get("type") == "tool_result" for p in value):
        return _user_blocks(value)
    target = {"role": role, "content": _text(value) if role in {"system", "developer"} else _content(value), "mask": 0}
    if role == "developer":
        # Segment 1.1 has a single instruction role. Keep native role identity for matching.
        target.update(role="system", _source_role="developer")
    if role == "tool":
        target["tool_call_id"] = item.get("tool_call_id")
    return [target]


def messages(items, *, summarized_thinking):
    result = []
    for item in items:
        if not isinstance(item, dict):
            raise Unrepresentable("invalid message")
        native = _response_item(item)
        if native is None:
            if item.get("type", "message") != "message":
                raise Unrepresentable("unsupported response item")
            projected = _message(item, summarized_thinking=summarized_thinking)
        elif native:
            projected = [native]
        else:
            continue
        phase = item.get("phase")
        if phase is not None:
            if phase not in {"commentary", "final_answer"} or any(m["role"] != "assistant" for m in projected):
                raise Unrepresentable("unsupported assistant phase")
            for message in projected:
                message["_phase"] = phase
        result.extend(projected)
    return result


def tools_snapshot(body):
    result = []
    for item in body.get("tools") or []:
        if item.get("type", "function") != "function":
            raise Unrepresentable("unsupported tool definition")
        tool = item.get("function", item)
        result.append({"name": tool.get("name"), "description": tool.get("description", ""),
                       "input_schema": tool.get("parameters", tool.get("input_schema", {}))})
    return result


def _tool_validators(definitions):
    available = {}
    for tool in definitions:
        name, schema = tool["name"], tool["input_schema"]
        if not isinstance(name, str) or not name or not isinstance(tool["description"], str):
            raise Unrepresentable("invalid tool definition")
        if name in available:
            raise Unrepresentable("duplicate tool definitions")
        try:
            Draft202012Validator.check_schema(schema)
            available[name] = Draft202012Validator(schema)
        except Exception as exc:
            raise Unrepresentable("invalid tool schema") from exc
    return available


def validate_tools(history, definitions):
    available = _tool_validators(definitions)
    calls, resolved = set(), set()
    for message in history:
        for tool in message.get("tool_calls", []):
            if tool["call_id"] in calls:
                raise Unrepresentable("duplicate tool call identity")
            calls.add(tool["call_id"])
            if message["mask"]:
                validator = available.get(tool["name"])
                if validator is None:
                    raise Unrepresentable("target tool has no current definition")
                try:
                    # Never resolve external references or access the network during capture.
                    if any(not ref.startswith("#") for ref in _references(validator.schema)):
                        raise Unrepresentable("external tool schema reference")
                    validator.validate(tool["arguments"])
                except Exception as exc:
                    raise Unrepresentable("target tool arguments fail schema validation") from exc
        if message["role"] == "tool":
            identity = message.get("tool_call_id")
            if identity not in calls or identity in resolved:
                raise Unrepresentable("unresolved tool result")
            resolved.add(identity)


def _references(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "$ref":
                yield child
            else:
                yield from _references(child)
    elif isinstance(value, list):
        for child in value:
            yield from _references(child)


def normalize(call, capture, *, response_prefix=None):
    body = dict(call.request_messages)
    if body.get("conversation") or body.get("prompt") or (body.get("previous_response_id") and response_prefix is None):
        raise Unrepresentable("context_unresolved")
    if response_prefix is not None:
        body.pop("instructions", None)
    choices = body.get("n", 1)
    if choices is None and call.context.protocol == LLMCallProtocol.OPENAI_CHAT_COMPLETIONS:
        choices = 1
    if type(choices) is not int or choices != 1:
        raise Unrepresentable("multiple choices")
    phases = {item.get("phase") for item in capture.output if item.get("phase") is not None}
    if len(phases) > 1:
        raise Unrepresentable("incompatible assistant phases")
    summarized = _explicit_thinking_summary(body)
    return (deepcopy(response_prefix or []) + messages(request_input(body) or [], summarized_thinking=summarized),
            messages(capture.output, summarized_thinking=summarized), tools_snapshot(body), capture.model)


def _explicit_thinking_summary(body):
    thinking = body.get("thinking")
    return isinstance(thinking, dict) and thinking.get("display") == "summarized"


def _audit_assistant_reasoning(item, path, omissions, summaries, *, summarized_thinking):
    blocks = item.get("content")
    if isinstance(blocks, list):
        for position, block in enumerate(blocks):
            if block.get("type") == "thinking":
                if summarized_thinking and block.get("thinking"):
                    summaries.append(f"{path}.content[{position}].thinking")
                if block.get("signature"):
                    omissions.append(f"{path}.content[{position}].signature")
            elif block.get("type") == "redacted_thinking":
                omissions.append(f"{path}.content[{position}].data")
    for position, detail in enumerate(item.get("reasoning_details") or []):
        if detail.get("type") == "reasoning.summary" and detail.get("summary"):
            summaries.append(f"{path}.reasoning_details[{position}].summary")
        if detail.get("type") == "reasoning.encrypted":
            omissions.append(f"{path}.reasoning_details[{position}].data")
        if detail.get("signature"):
            omissions.append(f"{path}.reasoning_details[{position}].signature")


def reasoning_audit(call, capture):
    """Locate omitted native state and source summaries without copying their values."""
    omissions, summaries = [], []
    body = dict(call.request_messages)
    summarized = _explicit_thinking_summary(body)
    for label, items in (("request", request_input(body)), ("output", capture.output)):
        for index, item in enumerate(items or []):
            if not isinstance(item, dict):
                continue
            path = f"{label}[{index}]"
            if item.get("type") == "reasoning":
                if item.get("encrypted_content"):
                    omissions.append(f"{path}.encrypted_content")
                if item.get("summary"):
                    summaries.append(f"{path}.summary")
            elif item.get("role") == "assistant":
                _audit_assistant_reasoning(item, path, omissions, summaries, summarized_thinking=summarized)
    return {**({"projection_omissions": omissions} if omissions else {}),
            **({"reasoning_summary_sources": summaries} if summaries else {})}


def generation_message(output):
    """Fold one observed generation in reasoning → text → tools order without inventing turns."""
    target, phase = {"role": "assistant", "mask": 0}, 0
    for message in output:
        if message["role"] != "assistant":
            raise Unrepresentable("non-assistant generation")
        for key, rank in _ASSISTANT_FIELDS.items():
            if message.get(key):
                if rank < phase:
                    raise Unrepresentable("generation order cannot be projected")
                phase = rank
                target[key] = target.get(key, [] if key == "tool_calls" else "") + message[key]
    return [target] if len(target) > 2 else []


def public_messages(items, *, summary_as_cot):
    """Project native history and generation into the existing Segment message fields."""
    published = []
    for item in items:
        message = {key: value for key, value in item.items() if not key.startswith("_")}
        if message["role"] == "assistant":
            if summary_as_cot and item.get("_reasoning_summary"):
                message.setdefault("reasoning_content", item["_reasoning_summary"])
            if not any(message.get(key) for key in _ASSISTANT_FIELDS):
                continue
        published.append(message)
    return published


def canonical(value):
    """Only object key order is immaterial; whitespace, types and arrays are exact."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def message_content(items):
    """Content used for exact replay matching, independent of supervision metadata."""
    return [{key: deepcopy(value) for key, value in item.items() if key not in {"mask", "finish_reason"}}
            for item in items]
