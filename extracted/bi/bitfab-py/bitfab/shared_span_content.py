from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from bitfab.span_meta import MAX_META_NODES, InputMeta


@dataclass(frozen=True)
class InputContent:
    readable: Any
    size: int
    meta: InputMeta | None
    too_large: bool = False

    def fields(self) -> dict[str, Any]:
        meta = self.meta.meta if self.meta is not None else None
        return {
            "input": self.readable,
            **({"input_meta": meta} if meta is not None else {}),
        }


@dataclass(frozen=True)
class OutputContent:
    readable: Any
    size: int
    meta: dict[str, Any] | None

    def fields(self) -> dict[str, Any]:
        return {
            "output": self.readable,
            **({"output_meta": self.meta} if self.meta is not None else {}),
        }


def _arranged(values: list[Any], names: list[str]) -> list[Any]:
    if not names:
        return values
    positional = len(values) - len(names)
    return [*values[:positional], dict(zip(names, values[positional:]))]


def _size_around_values(count: int, names: list[str]) -> int:
    return len(json.dumps(_arranged([0] * count, names))) - count


def plain_json_input(
    values: list[Any], names: list[str], nodes: int, max_size: int
) -> InputContent | None:
    text = _json_text(_arranged(values, names), max_size)
    meta = InputMeta.of_plain_json(len(values) - len(names), names, nodes)
    if text is None or meta is None:
        return None
    return InputContent(json.loads(text), len(text), meta)


def plain_json_output(result: Any, nodes: int, max_size: int) -> OutputContent | None:
    text = _json_text(result, max_size)
    if text is None or nodes > MAX_META_NODES:
        return None
    return OutputContent(json.loads(text), len(text), None)


def _json_text(value: Any, max_size: int) -> str | None:
    try:
        text = json.dumps(value, allow_nan=False)
    except Exception:
        return None
    return text if len(text) <= max_size else None


@dataclass(frozen=True)
class _KeptInput:
    values: list[Any]
    names: list[str]
    content: InputContent

    def arranged_as(self, names: list[str], max_size: int) -> InputContent | None:
        content = self.content
        if names == self.names or content.too_large:
            return content
        if content.meta is None or not isinstance(content.readable, list):
            return None
        count = len(self.values)
        meta = content.meta.arranged_as(count - len(names), names)
        size = (
            content.size
            - _size_around_values(count, self.names)
            + _size_around_values(count, names)
        )
        if meta is None or size > max_size:
            return None
        readable = list(content.readable)
        if self.names:
            readable.extend(readable.pop().values())
        return InputContent(_arranged(readable, names), size, meta)


class SharedSpanContent:
    def __init__(self) -> None:
        self._input: _KeptInput | None = None
        self._output: tuple[Any, OutputContent] | None = None

    def input_for(
        self, args: tuple[Any, ...], kwargs: dict[str, Any], max_size: int
    ) -> InputContent | None:
        kept = self._input
        values = [*args, *kwargs.values()]
        if (
            kept is None
            or len(kept.values) != len(values)
            or any(a is not b for a, b in zip(kept.values, values))
        ):
            return None
        return kept.arranged_as(list(kwargs), max_size)

    def keep_input(
        self, args: tuple[Any, ...], kwargs: dict[str, Any], content: InputContent
    ) -> None:
        self._input = _KeptInput([*args, *kwargs.values()], list(kwargs), content)

    def output_for(self, result: Any) -> OutputContent | None:
        if self._output is None or self._output[0] is not result:
            return None
        return self._output[1]

    def keep_output(self, result: Any, content: OutputContent) -> None:
        self._output = (result, content)
