"""Read SFT trajectories and serialize or load native session history."""

import base64
from dataclasses import dataclass
import json
from pathlib import Path
from uuid import uuid4

from agent_server.harnesses.attachments import matches_image_header
from agent_server.types.trajectory import FinishReason, message_finish_reason
from model_proxy.protocols.input_content import remote_url
from model_proxy.types.protocol import LLMCallProtocol


def _history_path(workspace: Path, filename: str) -> Path:
    relative = Path(filename)
    path = (workspace / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(workspace.resolve()):
        raise ValueError("load_trajectory.path must be inside the agent workspace")
    if not path.is_file():
        raise ValueError("load_trajectory.path must be a regular file")
    return path


def _read_segment(workspace: Path, filename: str) -> list[dict]:
    with _history_path(workspace, filename).open(encoding="utf-8") as stream:
        rows = (line for line in stream if line.strip())
        first = next(rows, None)
        if first is None or next(rows, None) is not None:
            raise ValueError("load_trajectory.path must contain one SFT segment")
    segment = json.loads(first)
    json.dumps(segment, allow_nan=False)
    if not isinstance(segment, dict) or not isinstance(segment.get("metadata"), dict):
        raise ValueError("history requires SFT metadata")
    meta = segment["metadata"]
    if meta.get("segment_type") != "main" or meta.get("finish_status") != "completed":
        raise ValueError("history must be a completed main-agent segment")
    messages = segment.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("history requires a nonempty messages array")
    return messages


def content_blocks(content: str | list[dict]) -> list[dict]:
    """View validated SFT user or tool content as ordered blocks."""
    return [{"type": "text", "text": content}] if isinstance(content, str) else content


def inline_image(url: str) -> tuple[str, str] | None:
    """Return MIME and original Base64 payload, or None for a remote reference."""
    if not url.startswith("data:"):
        return None
    header, _, encoded = url.partition(";base64,")
    mime = header[5:]
    if mime == "image/gif":
        raise ValueError("Cannot restore image/gif history. Use image/png, image/jpeg or image/webp.")
    if mime not in ("image/png", "image/jpeg", "image/webp") or not encoded:
        raise ValueError("invalid historical inline image type or data")
    return mime, encoded


def _validate_image_url(url: str) -> None:
    inline = inline_image(url)
    if inline is None:
        remote_url(url)
        return
    mime, encoded = inline
    if not matches_image_header(mime.removeprefix("image/"), base64.b64decode(encoded, validate=True)):
        raise ValueError("historical image header does not match its MIME type")


def _validate_content(role: str, content: object) -> None:
    if isinstance(content, str):
        return
    if role not in ("user", "tool") or not isinstance(content, list) or not content:
        raise ValueError(f"invalid historical {role} content")
    for block in content:
        match block:
            case {"type": "text", "text": str()}:
                continue
            case {"type": "image_url", "image_url": {"url": str(url)}}:
                _validate_image_url(url)
            case _:
                raise ValueError(f"invalid historical {role} content block")


def _message(message: dict, pending: set[str], seen: set[str]) -> dict | None:
    role = message.get("role")
    if role not in ("user", "assistant", "tool") or (pending and role != "tool"):
        raise ValueError("invalid role or incomplete historical tool exchange")
    if role != "assistant" and any(key in message for key in ("tool_calls", "reasoning_content")):
        raise ValueError("invalid historical assistant fields")
    if role != "tool" and "tool_call_id" in message:
        raise ValueError("invalid historical tool result")
    if message.get("reasoning_content") is not None and not isinstance(message["reasoning_content"], str):
        raise ValueError("expected text historical reasoning")
    item = {"role": role}
    if message.get("reasoning_content"):
        item["reasoning_content"] = message["reasoning_content"]
    if message.get("content") is not None:
        _validate_content(role, message["content"])
        item["content"] = message["content"]
    if role == "assistant" and "tool_calls" in message:
        calls = message["tool_calls"]
        if not isinstance(calls, list):
            raise ValueError("historical tool_calls must be an array")
        item["tool_calls"] = [_tool_call(call, pending, seen) for call in calls]
    if role == "tool":
        identity = message.get("tool_call_id")
        if not isinstance(identity, str) or identity not in pending:
            raise ValueError("unmatched historical tool result")
        pending.remove(identity)
        item["tool_call_id"] = identity
    if role == "assistant" and message.get("reasoning_content") and not (item.get("content") or item.get("tool_calls")):
        return None
    has_content = bool(item.get("content", "").strip()) if role == "assistant" else "content" in item
    if not has_content and not item.get("tool_calls"):
        raise ValueError("empty historical message")
    return item


def _tool_call(call: dict, pending: set[str], seen: set[str]) -> dict:
    if not isinstance(call, dict):
        raise ValueError("invalid historical function call")
    identity, name, args = call.get("call_id"), call.get("name"), call.get("arguments")
    if not isinstance(identity, str) or not identity or identity in seen:
        raise ValueError("missing or duplicate historical tool call ID")
    if not isinstance(name, str) or not name or not isinstance(args, dict):
        raise ValueError("invalid historical function call")
    pending.add(identity)
    seen.add(identity)
    return {"type": "function", "id": identity, "function": {"name": name, "arguments": args}}


def _validate_final_generation(messages: list[dict]) -> None:
    # Rollout completion does not establish that the last generation completed.
    # Check trailing reasoning before filtering it, then the actual answer.
    for message in reversed(messages):
        if not isinstance(message, dict) or message.get("role") == "system":
            continue
        if message.get("role") != "assistant":
            break
        reason = message_finish_reason(message)
        if reason not in (FinishReason.STOP, FinishReason.STOP_SEQUENCE, FinishReason.UNKNOWN):
            raise ValueError(f"invalid final historical generation: {reason.value}")
        if message.get("content") or message.get("tool_calls") or not message.get("reasoning_content"):
            break


def read_history(workspace: Path, filename: str) -> list[dict]:
    """Validate paired tools and retain conversation content with active system replacement."""
    history = []
    pending, seen = set(), set()
    messages = _read_segment(workspace, filename)
    _validate_final_generation(messages)
    for message in messages:
        if not isinstance(message, dict):
            raise ValueError("historical message must be an object")
        if message.get("role") == "system":
            if not isinstance(message.get("content"), str):
                raise ValueError("expected text historical system instructions")
            if any(key in message for key in ("tool_calls", "reasoning_content", "tool_call_id")):
                raise ValueError("invalid historical system fields")
            continue
        item = _message(message, pending, seen)
        if item is not None:
            history.append(item)
    # A Harness may emit paired plugin preload calls before the first user message.
    first_user = next((i for i, m in enumerate(history) if m["role"] == "user"), None)
    if (first_user is None or any(m["role"] == "assistant" and not m.get("tool_calls")
                                  for m in history[:first_user]) or history[-1]["role"] != "assistant"
            or not history[-1].get("content") or pending):
        raise ValueError("history requires a user turn and its final assistant answer")
    return history


class LoadedTrajectory:
    """Own validated history with Session-local tool identities."""

    def __init__(self, workspace: Path, filename: str, upstream: LLMCallProtocol) -> None:
        self._history = read_history(workspace, filename)
        namespace = uuid4().hex
        identities = {}
        for message in self._history:
            # SFT text cannot reconstruct signed Messages blocks or opaque Responses state.
            if upstream != LLMCallProtocol.OPENAI_CHAT_COMPLETIONS:
                message.pop("reasoning_content", None)
            for call in message.get("tool_calls", []):
                identity = call["id"]
                call["id"] = identities[identity] = f"traj_{namespace}_{len(identities)}"
            if message["role"] == "tool":
                message["tool_call_id"] = identities[message["tool_call_id"]]

    @property
    def messages(self) -> list[dict]:
        """Normalized messages with object-valued tool arguments for native import."""
        return self._history


@dataclass(frozen=True)
class NativeHistory:
    """Versioned envelope for unmodified UTF-8 files owned by the Harness."""

    version: str
    history: dict

    @classmethod
    def read(cls, workspace: Path, filename: str, harness_id: str) -> "NativeHistory":
        data = json.loads(_history_path(workspace, filename).read_text(encoding="utf-8"))
        json.dumps(data, allow_nan=False)
        if not isinstance(data, dict) or data.get("schema_version") != "2.0.0":
            raise ValueError("Unsupported native history schema")
        if data.get("harness_id") != harness_id:
            raise ValueError("Native history belongs to another Harness")
        version, history = data.get("harness_version"), data.get("history")
        if not isinstance(version, str) or not version or not isinstance(history, dict):
            raise ValueError("Invalid native history version or payload")
        return cls(version, history)

    def write(self, path: Path, harness_id: str) -> None:
        with path.open("x", encoding="utf-8") as stream:
            path.chmod(0o600)
            json.dump({"schema_version": "2.0.0", "harness_id": harness_id, "harness_version": self.version,
                       "history": self.history}, stream, ensure_ascii=False, allow_nan=False)
