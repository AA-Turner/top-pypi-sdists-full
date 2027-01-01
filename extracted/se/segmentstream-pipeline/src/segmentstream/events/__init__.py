"""Declare streams in events/events.py and export them as a streams tuple."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import auth, protocol
from ._schemas import MAX_SCHEMAS, EventSchema, require_additive
from .auth import Origin, WorkspaceOrigin, WriteKey
from .protocol import Json


class Stream(BaseModel):
    """A managed JSON collector and append-only raw warehouse destination."""

    model_config = ConfigDict(
        frozen=True, extra="forbid", strict=True, arbitrary_types_allowed=True
    )
    key: str = Field(pattern=r"^[a-z][a-z0-9_]{0,62}$")
    protocol: Json = Field(default_factory=Json)
    auth: tuple[WriteKey | Origin | WorkspaceOrigin, ...] = Field(
        default_factory=lambda: (WriteKey(),)
    )
    max_body_bytes: int = Field(default=65536, ge=1, le=1048576)
    schemas: tuple[EventSchema, ...] = ()
    retention_days: int | None = Field(default=None, ge=1)

    def __init__(
        self,
        *,
        key: str,
        auth: WriteKey
        | Origin
        | WorkspaceOrigin
        | tuple[WriteKey | Origin | WorkspaceOrigin, ...] = (WriteKey(),),
        protocol: Json = Json(),
        max_body_bytes: int = 65536,
        schemas: tuple[EventSchema, ...] = (),
        retention_days: int | None = None,
    ) -> None:
        super().__init__(
            key=key,
            auth=auth,
            protocol=protocol,
            max_body_bytes=max_body_bytes,
            schemas=schemas,
            retention_days=retention_days,
        )

    @field_validator("auth", mode="before")
    @classmethod
    def normalize_auth(cls, value: object) -> tuple[WriteKey | Origin | WorkspaceOrigin, ...]:
        entries = (value,) if isinstance(value, WriteKey | Origin | WorkspaceOrigin) else value
        if not isinstance(entries, tuple) or not entries:
            raise ValueError("auth requires a declaration or a nonempty tuple of declarations")
        if not all(isinstance(entry, WriteKey | Origin | WorkspaceOrigin) for entry in entries):
            raise ValueError("unsupported authentication mode")
        if len({entry.type for entry in entries}) != len(entries):
            raise ValueError("authentication modes must be unique")
        if any(isinstance(entry, WorkspaceOrigin) for entry in entries) and any(
            isinstance(entry, Origin) and len(entry.origins) >= 100 for entry in entries
        ):
            raise ValueError("a stream supports at most 100 origins including the workspace")
        return tuple(sorted(entries, key=lambda entry: entry.type))

    @property
    def kind(self) -> Literal["server", "browser", "hybrid"]:
        if any(isinstance(entry, WriteKey) for entry in self.auth):
            return "server" if len(self.auth) == 1 else "hybrid"
        return "browser"

    @field_validator("schemas")
    @classmethod
    def validate_schemas(cls, schemas: tuple[EventSchema, ...]) -> tuple[EventSchema, ...]:
        if len(schemas) > MAX_SCHEMAS:
            raise ValueError("a stream supports at most 64 active event schemas")
        identities = {(schema.event_type, schema.version) for schema in schemas}
        if len(identities) != len(schemas):
            raise ValueError("event schema identities must be unique")
        previous: dict[str, EventSchema] = {}
        for schema in sorted(schemas, key=lambda item: (item.event_type, item.version)):
            if schema.event_type in previous:
                require_additive(previous[schema.event_type], schema)
            previous[schema.event_type] = schema
        return schemas


__all__ = ["EventSchema", "Stream", "auth", "protocol", "require_additive"]
