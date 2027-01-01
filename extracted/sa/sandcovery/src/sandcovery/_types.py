from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Any, get_args
from urllib.parse import quote
from uuid import UUID

from pydantic import (
    UUID7,
    AfterValidator,
    ConfigDict,
    Field,
    GetCoreSchemaHandler,
    TypeAdapter,
)
from pydantic_core import CoreSchema, core_schema

_CLERK_KEY_PREFIX = "ak_"
_UTC_TIMESTAMP = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,3})?Z", re.ASCII
)
_uuid = TypeAdapter(UUID)
_uuid7 = TypeAdapter(UUID7)
_github_id = TypeAdapter(
    Annotated[int, Field(strict=True, ge=1)], config=ConfigDict(title="GitHub ID")
)
_position = TypeAdapter(
    Annotated[int, Field(strict=True, ge=0)], config=ConfigDict(title="unit position")
)
_port = TypeAdapter(
    Annotated[int, Field(strict=True, ge=1, le=65535)], config=ConfigDict(title="port")
)


def _utc_timestamp(value: str) -> str:
    if _UTC_TIMESTAMP.fullmatch(value) is None:
        raise ValueError(
            f"expected a UTC timestamp such as 2026-11-08T11:20:00Z, not {value!r}"
        )
    datetime.fromisoformat(value)
    return value


UtcTimestamp = Annotated[str, AfterValidator(_utc_timestamp)]


class AnyTextFromJson:
    def __get_pydantic_core_schema__(
        self, source: Any, handler: GetCoreSchemaHandler
    ) -> CoreSchema:
        known, text = get_args(source)
        return core_schema.json_or_python_schema(
            handler.generate_schema(text),
            handler.generate_schema(known),
            serialization=core_schema.simple_ser_schema("str"),
        )


def uuid_segment(value: str) -> str:
    return str(_uuid.validate_python(value))


def prefixed_id_segment(value: str, prefix: str) -> str:
    rest = value.removeprefix(prefix)
    if (
        not value.startswith(prefix)
        or str(_uuid7.validate_python(rest)) != rest.lower()
    ):
        raise ValueError(f"expected {prefix} followed by a UUID v7, not {value!r}")
    return quote(value, safe="")


def key_id_segment(value: str) -> str:
    if not value.startswith(_CLERK_KEY_PREFIX) or value == _CLERK_KEY_PREFIX:
        raise ValueError(
            f"expected {_CLERK_KEY_PREFIX} followed by the rest of a Clerk API key ID, not {value!r}"
        )
    return quote(value, safe="")


def github_id_segment(value: int) -> str:
    return str(_github_id.validate_python(value))


def position_segment(value: int) -> str:
    return str(_position.validate_python(value))


def port_segment(value: int) -> str:
    return str(_port.validate_python(value))
