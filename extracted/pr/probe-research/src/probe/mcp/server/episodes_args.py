"""The `episodes` tool's argument types: plain `str` with "" for absent (a slug like `1` stays text), lists of them;
every list also takes one bare string as a one-item list (`by: "step"`)."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import BeforeValidator, Field

from probe.mcp.server.tool_text import _none_as_empty

_SampleText = Annotated[str, BeforeValidator(_none_as_empty), Field(max_length=256)]
_SampleItem = Annotated[str, Field(min_length=1, max_length=256)]
_SampleList = Annotated[list[_SampleItem] | None, Field(max_length=32)]
#: An episode key: a producer chooses it, up to the find route's 512.
_EpisodeKey = Annotated[str, BeforeValidator(_none_as_empty), Field(max_length=512)]


def _to_one_item_list(value: Any) -> Any:
    """One value sent as a bare string is that value, as a one-item list (it is never a list of letters)."""
    return [value] if isinstance(value, str) else value


#: Every list argument (`by`, `measure`, `include`, `where`, `at`, `state`). The schema publishes the string form too,
#: so a client that validates against it (Pi) can send it.
_SampleTexts = Annotated[_SampleList, BeforeValidator(_to_one_item_list, json_schema_input_type=_SampleList | _SampleItem)]
