"""Deterministic, position-preserving message conversion before sending and capture.

This layer never repairs tool order or assistant turns. Model-template capability
and token parity are deployment checks, not inferred from model names here.
"""

from copy import deepcopy
import hashlib
import json

from model_proxy.types.endpoint import ModelEndpoint
from model_proxy.types.message_policy import AdjacentUser, LateSystem


def _parts(message, path):
    extra = set(message) - {"role", "content"}
    if extra:
        raise ValueError(f"message_policy cannot rewrite {path}.{sorted(extra)[0]}")
    value = message.get("content")
    if isinstance(value, str):
        return [{"type": "text", "text": value}]
    if not isinstance(value, list):
        raise ValueError(f"message_policy requires text or content blocks at {path}.content")
    for index, part in enumerate(value):
        location = f"{path}.content[{index}]"
        if not isinstance(part, dict):
            raise ValueError(f"message_policy requires an object at {location}")
        if part.get("type") == "image_url" and message["role"] == "user":
            image = part.get("image_url")
            if (not isinstance(image, dict) or not isinstance(image.get("url"), str) or not image["url"]
                    or set(image) - {"url", "detail"}):
                raise ValueError(f"message_policy requires a Chat image at {location}.image_url")
            extra = set(part) - {"type", "image_url"}
        elif part.get("type") == "text" and isinstance(part.get("text"), str):
            extra = set(part) - {"type", "text"}
        else:
            raise ValueError(f"message_policy cannot rewrite {location}")
        if extra:
            raise ValueError(f"message_policy cannot rewrite {location}.{sorted(extra)[0]}")
    return value


def validate_source(body, endpoint, policy):
    """Check native late-system fields before a codec could discard their semantics."""
    if endpoint != ModelEndpoint.MESSAGES or policy.late_system != LateSystem.TO_USER_REMINDER:
        return
    messages = body.get("messages")
    if not isinstance(messages, list):  # The codec validates the protocol envelope.
        return
    for index, item in enumerate(messages):
        if isinstance(item, dict) and item.get("role") == "system" and (index > 0 or "system" in body):
            # In particular, output_config must not be lifted to request scope
            # before a positional system instruction is converted to plain text.
            extra = set(item) - {"role", "content"}
            if extra:
                raise ValueError(f"message_policy cannot rewrite messages[{index}].{sorted(extra)[0]}")


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _rewrite(message, index, policy):
    entry = {"input_index": index, "operation": "preserve"}
    if index > 0 and message.get("role") == "system" and policy.late_system == LateSystem.TO_USER_REMINDER:
        text = "".join(part["text"] for part in _parts(message, f"messages[{index}]"))
        escaped = text.replace("<system-reminder>", "&lt;system-reminder>").replace(
            "</system-reminder>", "&lt;/system-reminder>")
        prefix, suffix = "<system-reminder>\n", "\n</system-reminder>"
        message = {"role": "user", "content": prefix + escaped + suffix}
        entry.update(operation="system_reminder", source_characters=len(text),
                     body_range=[len(prefix), len(prefix) + len(escaped)], escaped_boundaries=escaped != text)
    return message, entry


def _merge_users(messages, mapping):
    # Decide the representation for the entire run, including any text-only prefix.
    chunks = [_parts(message, f"messages[{entry['input_index']}]")
              for message, entry in zip(messages, mapping, strict=True)]
    mixed = any(part["type"] == "image_url" for chunk in chunks for part in chunk)
    parts = []
    offset = 0
    for index, (chunk, entry) in enumerate(zip(chunks, mapping, strict=True)):
        if index:
            entry.update(merged=True, separator_range=[offset, offset + 2])
            parts.append({"type": "text", "text": "\n\n"})
            offset += 2
        if mixed:
            entry["part_range"] = [len(parts), len(parts) + len(chunk)]
        if "body_range" in entry:
            entry["body_range"] = [offset + position for position in entry["body_range"]]
        end = offset + sum(len(part["text"]) for part in chunk if part["type"] == "text")
        entry["content_range"] = [offset, end]
        offset = end
        parts.extend(chunk)
    return {"role": "user", "content": parts if mixed else "".join(part["text"] for part in parts)}


def apply_policy(body, policy):
    """Return an independent outgoing body and audit, or the untouched identity path."""
    if not policy.active:
        return body, None
    messages = body.get("messages")
    if not isinstance(messages, list) or any(not isinstance(m, dict) for m in messages):
        raise ValueError("message_policy requires a messages array of objects")
    outgoing = deepcopy(body)
    rewritten, mapping = [], []
    for index, original in enumerate(outgoing["messages"]):
        message, entry = _rewrite(original, index, policy)
        if isinstance(message.get("content"), str):
            entry["content_range"] = [0, len(message["content"])]
        rewritten.append(message)
        mapping.append(entry)

    output = []
    start = 0
    while start < len(rewritten):
        end = start + 1
        message = rewritten[start]
        if policy.adjacent_user == AdjacentUser.MERGE_TEXT and message.get("role") == "user":
            while end < len(rewritten) and rewritten[end].get("role") == "user":
                end += 1
            if end > start + 1:
                message = _merge_users(rewritten[start:end], mapping[start:end])
        for entry in mapping[start:end]:
            entry["output_index"] = len(output)
        output.append(message)
        start = end
    outgoing["messages"] = output
    audit = {**policy.resolved(), "policy_sha256": policy.fingerprint, "changed": output != messages,
             "input_messages_sha256": _hash(messages), "output_messages_sha256": _hash(output), "mapping": mapping}
    return outgoing, audit
