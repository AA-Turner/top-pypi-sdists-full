from __future__ import annotations

from collections.abc import Collection
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import msgspec


def sensitive_struct_repr(
    *, value: msgspec.Struct, sensitive_fields: Collection[str]
) -> str:
    field_reprs = ", ".join(
        f"{name}={getattr(value, name)!r}"
        for name in value.__struct_fields__
        if name not in sensitive_fields
    )
    return f"{type(value).__qualname__}({field_reprs})"
