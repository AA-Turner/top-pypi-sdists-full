"""The type of a JSON value, for the bodies the ingest routes take."""

from __future__ import annotations

from typing import TypeAlias

#: A JSON value, as ``json.loads`` returns it.
JsonValue: TypeAlias = "str | int | float | bool | None | list[JsonValue] | dict[str, JsonValue]"
#: A JSON object.
JsonObject: TypeAlias = "dict[str, JsonValue]"
