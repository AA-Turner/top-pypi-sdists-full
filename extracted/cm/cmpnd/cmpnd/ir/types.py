"""TyExpr algebra for field types + Signature.

Frozen dataclasses, no logic. Canonicalization (record/signature field
sort) is enforced at construction time via ``__post_init__``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class PrimKind(Enum):
    BOOL = 0
    INT = 1
    FLOAT = 2
    STR = 3
    BYTES = 4
    NONE = 5


@dataclass(frozen=True, slots=True)
class Prim:
    kind: PrimKind


@dataclass(frozen=True, slots=True)
class List_:
    elt: "TyExpr"


@dataclass(frozen=True, slots=True)
class Set_:
    elt: "TyExpr"


@dataclass(frozen=True, slots=True)
class Tuple_:
    elts: tuple["TyExpr", ...]


@dataclass(frozen=True, slots=True)
class Map_:
    key: "TyExpr"
    val: "TyExpr"


@dataclass(frozen=True, slots=True)
class Record:
    fields: tuple[tuple[str, "TyExpr"], ...]

    def __post_init__(self) -> None:
        sorted_fields = tuple(sorted(self.fields, key=lambda kv: kv[0]))
        if sorted_fields != self.fields:
            object.__setattr__(self, "fields", sorted_fields)


@dataclass(frozen=True, slots=True)
class Opt:
    inner: "TyExpr"


@dataclass(frozen=True, slots=True)
class Opaque:
    """Reflector fallback for any type outside the IR alphabet.

    Distinct from ``program.Opaque`` (module-level fallback); they appear
    in different positions in the byte stream and carry different tag
    bytes.
    """

    name: str


TyExpr = Prim | List_ | Set_ | Tuple_ | Map_ | Record | Opt | Opaque


@dataclass(frozen=True, slots=True)
class Signature:
    inputs: tuple[tuple[str, TyExpr], ...]
    outputs: tuple[tuple[str, TyExpr], ...]

    def __post_init__(self) -> None:
        sorted_in = tuple(sorted(self.inputs, key=lambda kv: kv[0]))
        sorted_out = tuple(sorted(self.outputs, key=lambda kv: kv[0]))
        if sorted_in != self.inputs:
            object.__setattr__(self, "inputs", sorted_in)
        if sorted_out != self.outputs:
            object.__setattr__(self, "outputs", sorted_out)
