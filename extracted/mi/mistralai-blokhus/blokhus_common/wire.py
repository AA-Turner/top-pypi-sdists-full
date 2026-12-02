import functools
from collections.abc import Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from pydantic import (
    BaseModel,
    SerializerFunctionWrapHandler,
    model_serializer,
    model_validator,
)

_LEGACY_OUTPUT: ContextVar[bool] = ContextVar("legacy_field_names", default=False)
_STRICT_INPUT: ContextVar[bool] = ContextVar("strict_input", default=False)


@dataclass(frozen=True, slots=True)
class LegacyName:
    """The camelCase name of this field in SDKs that predate snake_case."""

    name: str


@contextmanager
def legacy_field_names() -> Iterator[None]:
    """Write legacy names for every `WireModel` serialized in this context."""
    token = _LEGACY_OUTPUT.set(True)
    try:
        yield
    finally:
        _LEGACY_OUTPUT.reset(token)


@contextmanager
def _input_mode(*, strict: bool) -> Iterator[None]:
    token = _STRICT_INPUT.set(strict)
    try:
        yield
    finally:
        _STRICT_INPUT.reset(token)


def strict_input() -> AbstractContextManager[None]:
    """Reject unknown fields of `extra="forbid"` models parsed in this context."""
    return _input_mode(strict=True)


def strict() -> bool:
    """Whether input is parsed as a request, not as a stored row or a response."""
    return _STRICT_INPUT.get()


def stored_input() -> AbstractContextManager[None]:
    """Ignore unknown fields even inside strict_input(), for rows a newer API wrote."""
    return _input_mode(strict=False)


@functools.cache
def _known_keys(model: type[BaseModel]) -> frozenset[str]:
    return frozenset(
        key
        for name, field in model.model_fields.items()
        for key in (name, field.alias)
        if key is not None
    )


@functools.cache
def _legacy_names(model: type[BaseModel]) -> Mapping[str, str]:
    """Field name to legacy name, for the fields of `model` that have one."""
    return {  # noqa: APS003
        name: marker.name
        for name, field in model.model_fields.items()
        for marker in field.metadata
        if isinstance(marker, LegacyName)  # noqa: APS007
    }


class WireModel(BaseModel):
    @model_validator(mode="before")
    @classmethod
    # Pydantic passes unvalidated input; anything but an object passes through.
    def _read_compatible_input(cls, data: object) -> object:  # noqa: APS005
        if not isinstance(data, dict):  # noqa: APS007
            return data
        names = _legacy_names(cls)
        if names:
            fields = {legacy: name for name, legacy in names.items()}
            # A field name wins over its legacy name.
            data = {fields.get(key, key): value for key, value in data.items()} | {
                key: value for key, value in data.items() if key in names
            }
        # Released SDKs must accept responses with fields added by a newer API; the API
        # parses requests inside strict_input().
        if cls.model_config.get("extra") == "forbid" and not _STRICT_INPUT.get():
            known = _known_keys(cls)
            data = {key: value for key, value in data.items() if key in known}
        return data

    # Unannotated on purpose: pydantic would publish a return annotation as the
    # serialization schema of every subclass, replacing the model's own schema.
    @model_serializer(mode="wrap")
    def _write_legacy_names(self, handler: SerializerFunctionWrapHandler):  # type: ignore[no-untyped-def]
        data = handler(self)
        names = _legacy_names(self.__class__)
        if not names or not _LEGACY_OUTPUT.get() or not isinstance(data, dict):  # noqa: APS007
            return data
        return {names.get(key, key): value for key, value in data.items()}
