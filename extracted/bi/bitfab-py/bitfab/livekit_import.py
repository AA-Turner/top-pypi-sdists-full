from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Union

from bitfab.livekit_usage import ImportedUsage, cloud_usage, report_usage
from bitfab.tts_markup import strip_tts_markup
from bitfab.voice_turn import parse_json, turn_output

HANDOFF_MARKER = "__bitfabLiveKitHandoff"
TOOL_ERROR_MARKER = "__bitfabLiveKitToolError"
IMPORT_FORMAT_VERSION = 1
CallInputs = Callable[[Any], Union[Mapping[str, Any], None]]
CALL_INPUT_NAMES = (
    "job_metadata",
    "replay_userdata",
    "call_direction",
    "agent_expectations",
)
CALL_DIRECTIONS = ("inbound", "outbound")
ENDED_BY_CLOSE_REASON = {
    "CR_PARTICIPANT_DISCONNECTED": "user",
    "CR_ERROR": "error",
}
CLOUD_ROLES = {"ROLE_USER": "user", "ROLE_AGENT": "assistant"}
CLOUD_ITEM_KEYS = ("message", "toolCall", "toolResult", "agentHandoff", "configUpdate")
AGENT_IDENTITY_PREFIX = "agent-"
ENDED_BY_KEY = "ended_by"
ENDED_BY_VALUES = ("agent", "user", "error")
LEFT_FIRST_MARGIN_SECONDS = 1.0


@dataclass
class ImportedToolCall:
    name: str
    arguments: Any
    called_at: float | None
    output: Any = None
    error: str | None = None
    answered: bool = False
    answered_at: float | None = None

    def summary(self) -> dict[str, Any]:
        return {"name": self.name, "arguments": self.arguments}

    def recorded_result(self) -> Any:
        if self.error is not None:
            return {TOOL_ERROR_MARKER: self.error}
        return self.output


@dataclass
class ImportedTurn:
    user_text: str
    started_at: float | None
    messages: list[str] = field(default_factory=list)
    tool_calls: list[ImportedToolCall] = field(default_factory=list)
    interrupted: bool = False
    ended_at: float | None = None
    history_end: int = 0
    usage: list[dict[str, Any]] = field(default_factory=list)

    def output(self) -> dict[str, Any]:
        return turn_output(
            list(self.messages),
            [call.summary() for call in self.tool_calls],
            self.interrupted,
        )


@dataclass
class ImportedCall:
    job_id: str | None
    room_sid: str | None
    room_name: str | None
    agent_name: str | None
    ended_by: str | None
    started_at: float | None
    ended_at: float | None
    transcript: list[dict[str, str]]
    opening_tool_calls: list[ImportedToolCall]
    turns: list[ImportedTurn]
    history: list[dict[str, Any]] = field(default_factory=list)
    usage: list[dict[str, Any]] = field(default_factory=list)

    def history_before(self, turn: ImportedTurn) -> list[dict[str, Any]]:
        return [dict(item) for item in self.history[: turn.history_end]]

    @property
    def tool_calls(self) -> list[ImportedToolCall]:
        return [
            *self.opening_tool_calls,
            *(call for turn in self.turns for call in turn.tool_calls),
        ]


def _report_dict(report: Any) -> Any:
    to_dict = getattr(report, "to_dict", None)
    if callable(to_dict) and not isinstance(report, Mapping):
        return to_dict()
    return report


def call_inputs(
    inputs: CallInputs | None, report: Any, given: Mapping[str, Any]
) -> dict[str, Any]:
    if inputs is None:
        return dict(given)
    built = inputs(_report_dict(report))
    if built is None:
        return dict(given)
    if not isinstance(built, Mapping):
        raise ValueError(
            "inputs must return a dict with any of "
            f"{', '.join(CALL_INPUT_NAMES)}, or None, not {type(built).__name__}."
        )
    unknown = sorted(str(name) for name in built if name not in CALL_INPUT_NAMES)
    if unknown:
        raise ValueError(
            f"inputs returned {', '.join(unknown)}, which import_call does not take "
            f"per call. It takes {', '.join(CALL_INPUT_NAMES)}."
        )
    return {**given, **built}


def _chat_items(report: Any) -> list[Mapping[str, Any]]:
    history = report
    if isinstance(report, Mapping):
        history = report.get("chat_history", report.get("items"))
    if isinstance(history, Mapping):
        history = history.get("items")
    if not isinstance(history, Sequence) or isinstance(history, (str, bytes)):
        raise ValueError(
            "import_call needs a LiveKit session report (a dict with chat_history, "
            "as SessionReport.to_dict() writes it), its chat history items, or a "
            "LiveKit Cloud session transcript."
        )
    items = [item for item in history if isinstance(item, Mapping)]
    return [_chat_item(item) for item in items]


def _chat_item(item: Mapping[str, Any]) -> Mapping[str, Any]:
    if "type" in item or not any(key in item for key in CLOUD_ITEM_KEYS):
        return item
    at = cloud_timestamp(item.get("timestamp"))
    message = item.get("message")
    if isinstance(message, Mapping):
        return {
            "type": "message",
            "role": CLOUD_ROLES.get(str(message.get("role")), "system"),
            "content": [str(message.get("text") or "")],
            "interrupted": bool(message.get("interrupted")),
            "created_at": at,
        }
    call = item.get("toolCall")
    if isinstance(call, Mapping):
        return {
            "type": "function_call",
            "call_id": call.get("callId"),
            "name": call.get("name"),
            "arguments": call.get("arguments"),
            "created_at": at,
        }
    result = item.get("toolResult")
    if isinstance(result, Mapping):
        return {
            "type": "function_call_output",
            "call_id": result.get("callId"),
            "name": result.get("name"),
            "output": result.get("output"),
            "is_error": bool(result.get("isError")),
            "created_at": at,
        }
    handoff = item.get("agentHandoff")
    if isinstance(handoff, Mapping):
        return {
            "type": "agent_handoff",
            "new_agent_id": handoff.get("toAgentId"),
            "created_at": at,
        }
    return {"type": "agent_config_update", "created_at": at}


def cloud_timestamp(value: Any) -> float | None:
    if not isinstance(value, str) or not value:
        return None
    text = re.sub(r"(\.\d{6})\d+", r"\1", value.replace("Z", "+00:00"))
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:
        return None


def _participants(detail: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    participants = detail.get("participants")
    return [
        participant
        for participant in (participants if isinstance(participants, list) else [])
        if isinstance(participant, Mapping)
    ]


def _is_agent(participant: Mapping[str, Any]) -> bool:
    identity = str(participant.get("participantIdentity") or "")
    return identity.startswith(AGENT_IDENTITY_PREFIX)


def _left_at(participants: list[Mapping[str, Any]]) -> float | None:
    times = [
        at
        for at in (cloud_timestamp(person.get("leftAt")) for person in participants)
        if at is not None
    ]
    return min(times) if times else None


def cloud_ended_by(detail: Mapping[str, Any]) -> str | None:
    participants = _participants(detail)
    agent_left = _left_at([person for person in participants if _is_agent(person)])
    other_left = _left_at([person for person in participants if not _is_agent(person)])
    if agent_left is None or other_left is None:
        return None
    if other_left + LEFT_FIRST_MARGIN_SECONDS <= agent_left:
        return "user"
    if agent_left + LEFT_FIRST_MARGIN_SECONDS <= other_left:
        return "agent"
    return None


def _metric_attribute(metrics: Mapping[str, Any] | None, name: str) -> str | None:
    points = (metrics or {}).get("items")
    for point in points if isinstance(points, list) else []:
        attributes = point.get("attributes") if isinstance(point, Mapping) else None
        value = attributes.get(name) if isinstance(attributes, Mapping) else None
        if isinstance(value, str) and value:
            return value
    return None


def cloud_session_report(
    transcript: Mapping[str, Any],
    session: Mapping[str, Any],
    metrics: Mapping[str, Any] | None = None,
    token_metrics: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    detail = session.get("detail")
    detail = detail if isinstance(detail, Mapping) else {}
    summary = session.get("session")
    summary = summary if isinstance(summary, Mapping) else {}
    job_ids = [
        str(person.get("participantIdentity"))[len(AGENT_IDENTITY_PREFIX) :]
        for person in _participants(detail)
        if str(person.get("participantIdentity") or "").startswith(
            AGENT_IDENTITY_PREFIX + "AJ_"
        )
    ]
    return {
        "job_id": _metric_attribute(metrics, "job_id")
        or (job_ids[0] if job_ids else None),
        "agent_name": _metric_attribute(metrics, "lk.agent_name"),
        "room_id": detail.get("sessionId") or summary.get("sessionId"),
        "room": detail.get("roomName") or summary.get("roomName"),
        "started_at": cloud_timestamp(detail.get("startedAt")),
        "timestamp": cloud_timestamp(detail.get("endedAt") or summary.get("endedAt")),
        ENDED_BY_KEY: cloud_ended_by(detail),
        "chat_history": {"items": list(transcript.get("items") or [])},
        "usage": cloud_usage(token_metrics),
    }


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _timestamp(item: Mapping[str, Any]) -> float | None:
    value = item.get("created_at")
    return float(value) if isinstance(value, (int, float)) else None


def _message_text(item: Mapping[str, Any]) -> str:
    content = item.get("content")
    parts = [content] if isinstance(content, str) else content
    if not isinstance(parts, Sequence):
        return ""
    return "\n".join(part for part in parts if isinstance(part, str))


def _json_text(value: Any) -> str:
    if value is None:
        return ""
    return value if isinstance(value, str) else json.dumps(value, default=str)


def _history_item(item: Mapping[str, Any], **fields: Any) -> dict[str, Any]:
    item_id = _text(item.get("id"))
    return {**({"id": item_id} if item_id is not None else {}), **fields}


def _error_text(output: Any) -> str:
    text = output if isinstance(output, str) else json.dumps(output, default=str)
    return text or "The tool failed."


class _ReportReader:
    def __init__(self) -> None:
        self.transcript: list[dict[str, str]] = []
        self.opening_tool_calls: list[ImportedToolCall] = []
        self.turns: list[ImportedTurn] = []
        self.history: list[dict[str, Any]] = []
        self.calls_by_id: dict[str, ImportedToolCall] = {}
        self.last_answered: ImportedToolCall | None = None
        self.last_at: float | None = None

    def _current_calls(self) -> list[ImportedToolCall]:
        return self.turns[-1].tool_calls if self.turns else self.opening_tool_calls

    def read(self, item: Mapping[str, Any]) -> None:
        at = _timestamp(item)
        if at is not None:
            self.last_at = at if self.last_at is None else max(self.last_at, at)
        kind = item.get("type")
        if kind == "message":
            self._message(item, at)
        elif kind == "function_call":
            self._function_call(item, at)
        elif kind == "function_call_output":
            self._function_call_output(item, at)
        elif kind == "agent_handoff" and self.last_answered is not None:
            handoff = self.last_answered
            handoff.output = {
                HANDOFF_MARKER: str(item.get("new_agent_id") or ""),
                "result": handoff.output,
            }
            self.last_answered = None

    def _message(self, item: Mapping[str, Any], at: float | None) -> None:
        role = item.get("role")
        if role not in ("user", "assistant"):
            return
        self.last_answered = None
        text = _message_text(item)
        if role == "assistant":
            text = strip_tts_markup(text)
        if role == "user":
            self.turns.append(
                ImportedTurn(
                    user_text=text, started_at=at, history_end=len(self.history)
                )
            )
        elif self.turns:
            self.turns[-1].messages.append(text)
            self.turns[-1].interrupted |= bool(item.get("interrupted"))
        if text.strip():
            self.transcript.append(
                {"role": "user" if role == "user" else "agent", "text": text}
            )
        self.history.append(
            _history_item(
                item,
                type="message",
                role=role,
                content=[text],
                interrupted=bool(item.get("interrupted")),
            )
        )

    def _function_call(self, item: Mapping[str, Any], at: float | None) -> None:
        self.last_answered = None
        call = ImportedToolCall(
            name=str(item.get("name") or ""),
            arguments=parse_json(item.get("arguments")),
            called_at=at,
        )
        self._current_calls().append(call)
        call_id = _text(item.get("call_id"))
        if call_id is not None:
            self.calls_by_id[call_id] = call
        self.history.append(
            _history_item(
                item,
                type="function_call",
                call_id=call_id or "",
                name=call.name,
                arguments=_json_text(item.get("arguments")),
            )
        )

    def _function_call_output(self, item: Mapping[str, Any], at: float | None) -> None:
        call_id = str(item.get("call_id") or "")
        call = self.calls_by_id.pop(call_id, None)
        if call is None:
            return
        self.history.append(
            _history_item(
                item,
                type="function_call_output",
                call_id=call_id,
                name=str(item.get("name") or call.name),
                output=_json_text(item.get("output")),
                is_error=bool(item.get("is_error")),
            )
        )
        call.answered = True
        call.answered_at = at
        output = item.get("output")
        if item.get("is_error"):
            call.error = _error_text(output)
        else:
            call.output = output
        self.last_answered = call


def _ended_by(details: Mapping[str, Any]) -> str | None:
    if ENDED_BY_KEY in details:
        value = details.get(ENDED_BY_KEY)
        return value if value in ENDED_BY_VALUES else None
    return ENDED_BY_CLOSE_REASON.get(str(details.get("close_reason")), "agent")


def _place_usage(
    used: list[ImportedUsage], turns: list[ImportedTurn]
) -> list[dict[str, Any]]:
    outside_turns: list[dict[str, Any]] = []
    for usage in used:
        started = [
            turn
            for turn in turns
            if usage.at is not None
            and turn.started_at is not None
            and turn.started_at <= usage.at
        ]
        target = started[-1].usage if started else outside_turns
        target.append(usage.context)
    return outside_turns


def read_report(report: Any) -> ImportedCall:
    plain = _report_dict(report)
    items = _chat_items(plain)
    reader = _ReportReader()
    for item in items:
        reader.read(item)
    details = plain if isinstance(plain, Mapping) else {}
    timestamps = [at for at in (_timestamp(item) for item in items) if at is not None]
    started_at = details.get("started_at")
    first = min(timestamps) if timestamps else None
    if isinstance(started_at, (int, float)) and (first is None or started_at < first):
        first = float(started_at)
    ended = details.get("timestamp")
    last = reader.last_at
    if isinstance(ended, (int, float)) and (last is None or ended > last):
        last = float(ended)
    for turn, following in zip(reader.turns, [*reader.turns[1:], None]):
        turn.ended_at = following.started_at if following is not None else last
    return ImportedCall(
        job_id=_text(details.get("job_id")),
        room_sid=_text(details.get("room_id")),
        room_name=_text(details.get("room")),
        agent_name=_text(details.get("agent_name")),
        ended_by=_ended_by(details),
        started_at=first,
        ended_at=last,
        transcript=reader.transcript,
        opening_tool_calls=reader.opening_tool_calls,
        turns=reader.turns,
        history=reader.history,
        usage=_place_usage(report_usage(details), reader.turns),
    )


def call_output(call: ImportedCall, call_direction: str | None) -> dict[str, Any]:
    output: dict[str, Any] = {
        "transcript": [dict(line) for line in call.transcript],
        "toolCalls": [tool.summary() for tool in call.tool_calls],
    }
    if call.ended_by is not None:
        output["endedBy"] = call.ended_by
    if call_direction is not None:
        output["callDirection"] = call_direction
    return output


def checked_call_direction(call_direction: str | None) -> str | None:
    if call_direction is not None and call_direction not in CALL_DIRECTIONS:
        raise ValueError(
            f"call_direction must be 'inbound', 'outbound', or None, not {call_direction!r}."
        )
    return call_direction


def checked_agent_expectations(agent_expectations: Any) -> str:
    if agent_expectations is None:
        return ""
    if not isinstance(agent_expectations, str):
        raise ValueError(
            "agent_expectations must be a string or None, not "
            f"{type(agent_expectations).__name__}."
        )
    return agent_expectations.strip()


def job_metadata_text(job_metadata: Any) -> str:
    if job_metadata is None:
        return ""
    if isinstance(job_metadata, str):
        return job_metadata
    return json.dumps(job_metadata)


def content_hash(recording: Mapping[str, Any]) -> str:
    serialized = json.dumps(
        {"format": IMPORT_FORMAT_VERSION, **recording},
        sort_keys=True,
        default=str,
        separators=(",", ":"),
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def tool_recording(call: ImportedToolCall) -> dict[str, Any]:
    return {
        "name": call.name,
        "arguments": call.arguments,
        "output": call.output,
        "error": call.error,
        "answered": call.answered,
        "calledAt": call.called_at,
        "answeredAt": call.answered_at,
    }


def recorded_tool_error(value: Any) -> str | None:
    if isinstance(value, Mapping) and isinstance(value.get(TOOL_ERROR_MARKER), str):
        return value[TOOL_ERROR_MARKER]
    return None
