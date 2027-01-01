import json
from collections.abc import AsyncIterable, AsyncIterator
from dataclasses import dataclass
from enum import Enum

from pydantic import TypeAdapter, ValidationError

from elementary_runtime.protocol.tasks.stream import StreamEvent

_STREAM_EVENT_ADAPTER: TypeAdapter[StreamEvent] = TypeAdapter(StreamEvent)

_EVENT_FIELD = "event"
_DATA_FIELD = "data"


class StreamParseReason(Enum):
    MALFORMED_JSON = "malformed_json"
    INVALID_EVENT = "invalid_event"
    INCOMPLETE_EVENT = "incomplete_event"


@dataclass(frozen=True)
class StreamParseFailure:
    event: str | None
    reason: StreamParseReason


class EventReader:
    def __init__(self) -> None:
        self._event: str | None = None
        self._data_lines: list[str] = []

    def _reset(self) -> None:
        self._event = None
        self._data_lines = []

    def _flush(self) -> StreamEvent | StreamParseFailure | None:
        event_name = self._event
        has_data = bool(self._data_lines)
        if event_name is None or not has_data:
            self._reset()
            if event_name is None and not has_data:
                return None
            return StreamParseFailure(
                event=event_name, reason=StreamParseReason.INCOMPLETE_EVENT
            )
        data_text = "\n".join(self._data_lines)
        self._reset()
        try:
            data = json.loads(data_text)
        except json.JSONDecodeError:
            return StreamParseFailure(
                event=event_name, reason=StreamParseReason.MALFORMED_JSON
            )
        try:
            return _STREAM_EVENT_ADAPTER.validate_python(
                {_EVENT_FIELD: event_name, _DATA_FIELD: data}
            )
        except ValidationError:
            return StreamParseFailure(
                event=event_name, reason=StreamParseReason.INVALID_EVENT
            )

    def read_line(self, line: str) -> StreamEvent | StreamParseFailure | None:
        if not line:
            return self._flush()
        if line.startswith(":"):
            return None
        key, partition, value = line.partition(":")
        if not partition:
            return None
        if value.startswith(" "):
            value = value[1:]
        if key == _EVENT_FIELD:
            self._event = value
        elif key == _DATA_FIELD:
            self._data_lines.append(value)
        return None

    async def async_read_lines(
        self, lines: AsyncIterable[str]
    ) -> AsyncIterator[StreamEvent | StreamParseFailure]:
        async for line in lines:
            event = self.read_line(line)
            if event:
                yield event
        last_event = self._flush()
        if last_event:
            yield last_event
