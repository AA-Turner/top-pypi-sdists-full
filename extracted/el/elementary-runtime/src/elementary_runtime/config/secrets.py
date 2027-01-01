from dataclasses import dataclass
from functools import cache
from pathlib import Path
from types import UnionType
from typing import Annotated, Any, Union, get_args, get_origin

from pydantic import AfterValidator, BaseModel, SecretStr

FILE_SUFFIX = "_file"


@dataclass(frozen=True, slots=True)
class FileBacked:
    pass


def _require_non_empty_secret(value: SecretStr) -> SecretStr:
    if not value.get_secret_value():
        raise ValueError("value must not be empty")
    return value


FileBackedSecret = Annotated[
    SecretStr,
    FileBacked(),
    AfterValidator(_require_non_empty_secret),
]


def read_secret_file(path: object) -> str:
    if not isinstance(path, str) or not path:
        raise ValueError("secret file path must be a non-empty string")
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        raise ValueError(f"unable to read secret file {path}") from None


def _has_file_backed(annotation: object) -> bool:
    origin = get_origin(annotation)
    if origin is Annotated:
        args = get_args(annotation)
        return any(isinstance(arg, FileBacked) for arg in args[1:]) or _has_file_backed(
            args[0]
        )
    if origin in {Union, UnionType}:
        return any(_has_file_backed(arg) for arg in get_args(annotation))
    return False


@cache
def file_backed_field_names(cls: type[BaseModel]) -> tuple[str, ...]:
    return tuple(
        name
        for name, field in cls.model_fields.items()
        if any(isinstance(marker, FileBacked) for marker in field.metadata)
        or _has_file_backed(field.annotation)
    )


def resolve_file_backed(cls: type[BaseModel], data: Any) -> Any:
    if not isinstance(data, dict):
        return data
    names = file_backed_field_names(cls)
    if not names:
        return data
    resolved = dict(data)
    for name in names:
        file_key = f"{name}{FILE_SUFFIX}"
        has_value = name in resolved
        has_file = file_key in resolved
        if has_value and has_file:
            raise ValueError(f"{name} and {file_key} cannot both be set")
        if not has_file:
            continue
        resolved[name] = read_secret_file(resolved.pop(file_key))
    return resolved
