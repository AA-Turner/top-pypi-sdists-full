import functools
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from contextvars import ContextVar
from types import MappingProxyType
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, model_validator

_STRICT_INPUT: ContextVar[bool] = ContextVar("strict_input", default=False)


@contextmanager
def _input_mode(*, strict: bool) -> Iterator[None]:
    token = _STRICT_INPUT.set(strict)
    try:
        yield
    finally:
        _STRICT_INPUT.reset(token)


def strict_input() -> AbstractContextManager[None]:
    return _input_mode(strict=True)


def strict() -> bool:
    return _STRICT_INPUT.get()


def stored_input() -> AbstractContextManager[None]:
    return _input_mode(strict=False)


@functools.cache
def _known_keys(model: type[BaseModel]) -> frozenset[str]:
    return frozenset(
        key
        for name, field in model.model_fields.items()
        for key in (name, field.alias)
        if key is not None
    )


class WireModel(BaseModel):
    model_config = ConfigDict(use_attribute_docstrings=True)
    legacy_names: ClassVar[MappingProxyType[str, str]] = MappingProxyType({})

    @model_validator(mode="before")
    @classmethod
    def _read_compatible_input(cls, data: object) -> object:
        if not isinstance(data, dict):
            return data
        names = cls.legacy_names
        if names:
            fields = {legacy: name for name, legacy in names.items()}
            data = {fields.get(key, key): value for key, value in data.items()} | {
                key: value for key, value in data.items() if key in names
            }
        # WARNING: Released SDKs must accept responses with fields added by a newer API.
        if cls.model_config.get("extra") == "forbid" and not _STRICT_INPUT.get():
            known = _known_keys(cls)
            data = {key: value for key, value in data.items() if key in known}
        return data
