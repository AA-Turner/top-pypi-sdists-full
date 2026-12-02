from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

from pkgs.object_reflection import (
    dict_fields as dict_object_fields,
    iterate_fields as iterate_object_fields,
)

if TYPE_CHECKING:
    from _typeshed import DataclassInstance


def iterate_fields(d: DataclassInstance) -> Iterator[tuple[str, object]]:
    return iterate_object_fields(object_value=d)


def dict_fields(d: DataclassInstance) -> dict[str, object]:
    return dict_object_fields(object_value=d)
