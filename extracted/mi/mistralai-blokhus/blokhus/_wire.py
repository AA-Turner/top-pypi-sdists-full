from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum
from urllib.parse import quote

import pydantic_core
from pydantic import BaseModel, JsonValue


class Unset(Enum):
    VALUE = "unset"


UNSET = Unset.VALUE
type Value = (
    JsonValue | BaseModel | bytes | Mapping[str, JsonValue | Sequence[str]] | Unset
)


def _json(value: Value) -> bytes:
    match value:
        case BaseModel():
            return value.model_dump_json().encode()
        case _:
            return pydantic_core.to_json(value)


@dataclass(frozen=True)
class Request:
    method: str
    path: str
    params: tuple[tuple[str, str], ...] = ()
    headers: tuple[tuple[str, str], ...] = ()
    body: bytes | None = None

    def at(self, base: str) -> "Request":
        return replace(self, path=f"{base.rstrip('/')}{self.path}")


def make_request(
    method: str,
    path: str,
    *,
    path_parameters: Mapping[str, str | int],
    query_parameters: Sequence[tuple[str, Value, bool]],
    headers: Mapping[str, Value],
    body: Value = UNSET,
    media_type: str = "application/json",
) -> Request:
    for key, path_value in path_parameters.items():
        path = path.replace("{" + key + "}", quote(str(path_value), safe=""))
    params: list[tuple[str, str]] = []
    for key, value, json_content in query_parameters:
        if value is UNSET:
            continue
        if json_content:
            params.append((key, _json(value).decode()))
        elif value is not None:
            match value:
                case list() | tuple():
                    params.extend((key, str(item)) for item in value)
                case bool():
                    params.append((key, str(value).lower()))
                case _:
                    params.append((key, str(value)))
    fields = {
        key: str(value)
        for key, value in headers.items()
        if value is not UNSET and value is not None
    }
    data = None
    if body is not UNSET:
        match body:
            case bytes():
                data = body
            case _:
                data = _json(body)
        fields.setdefault("Content-Type", media_type)
    return Request(method, path, tuple(params), tuple(fields.items()), data)


def metadata_filter(
    metadata: Mapping[str, str | Sequence[str]] | None,
) -> dict[str, list[str]] | Unset:
    return (
        {key: metadata_values(value) for key, value in metadata.items()}
        if metadata
        else UNSET
    )


def metadata_values(value: str | Sequence[str] | None) -> list[str]:
    match value:
        case None:
            return []
        case str():
            return [value]
    return list(value)
