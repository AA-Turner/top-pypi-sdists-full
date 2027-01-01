"""Unit tests for static type checking and frozen slotted IR construction."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError
from pyfasmc.frontend import parse_and_validate
from pyfasmc.ir import ConstInt, Temp, build_ir
from pyfasmc.types import INT


def test_ir_nodes_are_frozen_and_slotted() -> None:
    tmp = Temp(name="x", ty=INT)
    const = ConstInt(42)
    assert not hasattr(tmp, "__dict__")
    assert not hasattr(const, "__dict__")
    with pytest.raises(FrozenInstanceError):
        tmp.name = "y"  # type: ignore[misc]


def test_type_mismatch_and_missing_empty_container_annotation() -> None:
    with pytest.raises(CompileTypeError, match="Cannot assign"):
        build_ir(parse_and_validate("x: int = 1\nx = 'hello'\n"))

    with pytest.raises(CompileTypeError, match="empty list literal"):
        build_ir(parse_and_validate("xs = []\n"))

    with pytest.raises(CompileTypeError, match="empty dict literal"):
        build_ir(parse_and_validate("d = {}\n"))

    with pytest.raises(CompileTypeError, match="without returning"):
        build_ir(parse_and_validate("def f(x: int) -> int:\n    if x > 0:\n        return 1\n"))


def test_definite_return_allows_exhaustive_if_else() -> None:
    src = """
def f(x: int) -> int:
    if x > 0:
        return 1
    else:
        return -1
"""
    mod = build_ir(parse_and_validate(src))
    assert any(fn.name == "f" for fn in mod.functions)


def test_unsupported_dict_key_type() -> None:
    with pytest.raises(UnsupportedFeatureError, match="Unsupported dict key type"):
        parse_and_validate("def f(d: dict[float, int]) -> int:\n    return 0\n")


def test_string_and_float_literals_are_deduplicated() -> None:
    src = """
def main() -> None:
    a: str = "hi"
    b: str = "hi"
    x: float = 1.5
    y: float = 1.5
    z: float = -0.0
    w: float = 0.0
    print(a, b, x, y, z, w)
"""
    mod = build_ir(parse_and_validate(src))
    hi_entries = [item for item in mod.string_literals if item[1] == "hi"]
    assert len(hi_entries) == 1
    flt_15 = [item for item in mod.float_literals if item[1] == 1.5]
    assert len(flt_15) == 1
    # +0.0 and -0.0 must remain distinct IEEE-754 bit patterns.
    zeros = [item for item in mod.float_literals if item[1] == 0.0]
    assert len(zeros) == 2
