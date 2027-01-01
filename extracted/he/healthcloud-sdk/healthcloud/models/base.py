from __future__ import annotations

import re
from dataclasses import asdict, dataclass, fields, is_dataclass
from typing import Any, TypeVar, Union, get_args, get_origin, get_type_hints

T = TypeVar("T", bound="ApiModel")

# Connector endpoints return JSON.  ``JsonValue`` is the explicit fallback for
# vendor-defined fragments (metadata, opaque webhook payloads, etc.), replacing
# the former public ``Any`` surface while preserving every valid JSON value.
JsonPrimitive = Union[str, int, float, bool, None]
JsonValue = Union[JsonPrimitive, list["JsonValue"], dict[str, "JsonValue"]]


def to_snake_case(value: Any) -> Any:
    """Recursively normalize vendor/gateway JSON keys to ``snake_case``.

    Connector vendors expose a mix of camelCase, PascalCase and legacy keys.
    The public SDK contract uses snake_case, including nested response objects.
    """
    if isinstance(value, list):
        return [to_snake_case(item) for item in value]
    if not isinstance(value, dict):
        return value

    normalized: dict[str, Any] = {}
    for key, item in value.items():
        snake_key = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(key))
        snake_key = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", "_", snake_key)
        snake_key = re.sub(r"(?<=[A-Za-z])(ID|URL|URI|NPI|API|UUID|GUID|SSN|DOB)$", r"_\1", snake_key)
        snake_key = snake_key.replace("-", "_").replace(" ", "_").lower()
        normalized[snake_key] = to_snake_case(item)
    return normalized


def to_api_dict(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, list):
        return [to_api_dict(item) for item in value]
    if isinstance(value, dict):
        # A mapping can represent arbitrary JSON metadata, where ``None`` is a
        # meaningful JSON null. Optional dataclass fields are still omitted by
        # the dataclass branch below.
        return {key: to_api_dict(item) for key, item in value.items()}
    if hasattr(value, "model_dump"):
        # mode="json" is required: without it pydantic keeps rich Python types
        # (UUID, datetime, date, ...) in the dumped dict, which httpx's JSON
        # serializer then rejects. Wire-safe JSON types are what the API wants.
        return to_api_dict(value.model_dump(mode="json", by_alias=True, exclude_none=True))
    if is_dataclass(value):
        return {key: to_api_dict(item) for key, item in asdict(value).items() if item is not None}
    return value


def _coerce(field_type: Any, value: Any) -> Any:
    if value is None:
        return None
    origin = get_origin(field_type)
    args = get_args(field_type)
    if origin is list and args:
        return [_coerce(args[0], item) for item in value]
    if origin is dict:
        return value
    if origin is not None and type(None) in args:
        non_none = [arg for arg in args if arg is not type(None)]
        return _coerce(non_none[0], value) if non_none else value
    if isinstance(field_type, type) and issubclass(field_type, ApiModel) and isinstance(value, dict):
        return field_type.from_dict(value)
    if isinstance(field_type, type) and hasattr(field_type, "model_validate") and isinstance(value, dict):
        return field_type.model_validate(value)
    return value


#: Services that predate the subject rename still send the user's identity-provider
#: subject under this key. ``from_dict`` reads it into ``idp_subject`` for this major
#: release; drop it once every service sends ``idp_subject``.
_LEGACY_SUBJECT_KEY = "cognito_sub"


@dataclass
class ApiModel:
    def to_dict(self) -> dict[str, Any]:
        return to_api_dict(self)

    @classmethod
    def from_dict(cls: type[T], data: dict[str, Any] | None) -> T | None:
        if data is None:
            return None
        data = to_snake_case(data)
        names = {field.name: field for field in fields(cls)}
        if "idp_subject" in names and "idp_subject" not in data and _LEGACY_SUBJECT_KEY in data:
            data = {**data, "idp_subject": data[_LEGACY_SUBJECT_KEY]}
        try:
            hints = get_type_hints(cls)
        except (NameError, TypeError):
            # A forward reference can be unavailable only while a module is
            # still importing.  The raw dataclass annotation remains a safe
            # fallback; normal SDK use occurs after module initialization.
            hints = {}
        values = {
            name: _coerce(hints.get(name, field.type), data[name]) for name, field in names.items() if name in data
        }
        return cls(**values)
