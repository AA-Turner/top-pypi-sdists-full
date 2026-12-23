from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any, Literal

from bitfab.livekit_import import (
    HANDOFF_MARKER,
    ImportedCall,
    ImportedToolCall,
    ImportedTurn,
)
from bitfab.redact_text import (
    RedactedError,
    never_raising_redact,
    redacted_error,
    redacted_value,
)
from bitfab.voice_turn import parse_json

LiveKitTextPart = Literal[
    "message", "tool_arguments", "tool_result", "job", "scenario", "error"
]
HISTORY_IDENTIFIERS = frozenset(
    {"id", "type", "role", "call_id", "name", "old_agent_id", "new_agent_id"}
)
JOB_IDENTIFIERS = frozenset({"id", "sid"})
SCENARIO_IDENTIFIERS = frozenset({"id"})


@dataclass(frozen=True)
class LiveKitRedactContext:
    """Where the text handed to ``redact`` comes from.

    Passed to ``redact`` when it takes two arguments.

    Attributes:
        part: ``"message"`` for what the caller or the agent said and any other
            line of the conversation the model saw, ``"tool_arguments"`` and
            ``"tool_result"`` for a tool call, ``"job"`` for the job's dispatch
            metadata, room name, ``replay_userdata``, and the trace's name,
            ``"scenario"`` for the LiveKit scenario a simulated call ran and the
            ``agent_expectations`` of an imported one, and
            ``"error"`` for the message of an error the session raised.
        tool: The tool's name, for ``"tool_arguments"``, ``"tool_result"``, and
            the error a tool raised. ``None`` otherwise.
    """

    part: LiveKitTextPart
    tool: str | None = None


class LiveKitRedactor:
    def __init__(self, redact: Callable[..., str] | None) -> None:
        self._redact = (
            None if redact is None else never_raising_redact(redact, "livekit")
        )
        self._seen: dict[tuple[str, LiveKitRedactContext], str] = {}

    def value(self, value: Any, part: LiveKitTextPart, tool: str | None = None) -> Any:
        redact = self._redact
        if redact is None:
            return value
        context = LiveKitRedactContext(part, tool)

        def once(text: str) -> str:
            if not text:
                return text
            key = (text, context)
            if key not in self._seen:
                self._seen[key] = redact(text, context)
            return self._seen[key]

        return redacted_value(value, once)

    def _fields(
        self, value: Any, part: LiveKitTextPart, identifiers: frozenset[str]
    ) -> Any:
        if self._redact is None or not isinstance(value, dict):
            return value
        return {
            key: item if key in identifiers else self.value(item, part)
            for key, item in value.items()
        }

    def job(self, job: Any) -> Any:
        if self._redact is None or not isinstance(job, dict):
            return job
        redacted = {
            **job,
            "metadata": self.value(job.get("metadata"), "job"),
        }
        if "room" in job:
            redacted["room"] = self._fields(job["room"], "job", JOB_IDENTIFIERS)
        if "replay_userdata" in job:
            redacted["replay_userdata"] = self.value(job["replay_userdata"], "job")
        if "agent_expectations" in job:
            redacted["agent_expectations"] = self.value(
                job["agent_expectations"], "scenario"
            )
        return redacted

    def scenario(self, scenario: Any) -> Any:
        return self._fields(scenario, "scenario", SCENARIO_IDENTIFIERS)

    def result(self, tool: str, value: Any) -> Any:
        redacted = self.value(value, "tool_result", tool)
        if isinstance(value, dict) and HANDOFF_MARKER in value:
            redacted[HANDOFF_MARKER] = value[HANDOFF_MARKER]
        return redacted

    def arguments(self, tool: str, arguments: Any) -> Any:
        return self.value(arguments, "tool_arguments", tool)

    def tool_calls(self, calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [
            {**call, "arguments": self.arguments(call["name"], call["arguments"])}
            for call in calls
        ]

    def turn_output(self, output: dict[str, Any]) -> dict[str, Any]:
        return {
            **output,
            "messages": self.value(output["messages"], "message"),
            "toolCalls": self.tool_calls(output["toolCalls"]),
        }

    def transcript(self, lines: list[dict[str, str]]) -> list[dict[str, str]]:
        return [{**line, "text": self.value(line["text"], "message")} for line in lines]

    def call_output(self, output: dict[str, Any]) -> dict[str, Any]:
        redacted = {
            **output,
            "transcript": self.transcript(output["transcript"]),
            "toolCalls": self.tool_calls(output["toolCalls"]),
        }
        if "failedCheck" in output:
            redacted["failedCheck"] = self.value(output["failedCheck"], "message")
        return redacted

    def history(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if self._redact is None:
            return items
        return [self._history_item(item) for item in items]

    def _history_item(self, item: dict[str, Any]) -> dict[str, Any]:
        name = str(item.get("name") or "")
        kind = item.get("type")
        if kind == "function_call":
            text = item.get("arguments")
            parsed = parse_json(text)
            arguments = self.arguments(name, parsed)
            unchanged = arguments == parsed
            return {
                **self._fields(item, "message", HISTORY_IDENTIFIERS),
                "arguments": text
                if unchanged
                else arguments
                if isinstance(arguments, str)
                else json.dumps(arguments, ensure_ascii=False),
            }
        if kind == "function_call_output":
            output = item.get("output")
            if item.get("is_error"):
                return {**item, "output": self.value(output, "error", name)}
            return {**item, "output": self.result(name, output)}
        return self._fields(item, "message", HISTORY_IDENTIFIERS)

    def error(self, error: Exception, tool: str | None = None) -> RedactedError | None:
        if self._redact is None:
            return None
        return redacted_error(error, lambda text: self.value(text, "error", tool))

    def imported_call(self, call: ImportedCall) -> ImportedCall:
        if self._redact is None:
            return call
        return replace(
            call,
            room_name=self.value(call.room_name, "job"),
            transcript=self.transcript(call.transcript),
            opening_tool_calls=self._imported_tools(call.opening_tool_calls),
            turns=[self._imported_turn(turn) for turn in call.turns],
            history=self.history(call.history),
        )

    def _imported_turn(self, turn: ImportedTurn) -> ImportedTurn:
        return replace(
            turn,
            user_text=self.value(turn.user_text, "message"),
            messages=self.value(turn.messages, "message"),
            tool_calls=self._imported_tools(turn.tool_calls),
        )

    def _imported_tools(self, tools: list[ImportedToolCall]) -> list[ImportedToolCall]:
        return [
            replace(
                tool,
                arguments=self.arguments(tool.name, tool.arguments),
                output=self.result(tool.name, tool.output),
                error=self.value(tool.error, "error", tool.name),
            )
            for tool in tools
        ]
