"""Unit tests for AST frontend validation and UnsupportedFeatureError diagnostics."""

from __future__ import annotations

import pytest

from pyfasmc.errors import CompileTypeError, FrontendError, UnsupportedFeatureError
from pyfasmc.frontend import parse_and_validate


def test_accepts_whitelisted_imports_and_main_guard() -> None:
    src = """
from __future__ import annotations
from typing import List, Dict

def add(a: int, b: int) -> int:
    return a + b

if __name__ == "__main__":
    print(add(1, 2))
"""
    mod = parse_and_validate(src, filename="sample.py")
    assert list(mod.signatures) == ["add"]
    assert len(mod.entry_stmts) == 1


@pytest.mark.parametrize(
    ("src", "expected_fragment"),
    [
        ("import ssl\n", "ssl"),
        ("from dataclasses import asdict\n", "dataclasses import asdict"),
        ("from decimal import Decimal\n", "decimal"),
        ("from typing import Any\n", "Any"),
        ("class Sub(Base):\n    pass\n", "known local base class"),
        ("class C(A, B):\n    pass\n", "Multiple inheritance"),
        ("@dec\nclass Foo:\n    pass\n", "only @dataclass"),
        ("class Foo:\n    x: int = 1\n", "default values"),
        ("from pyfasmc_sdk import nonexistent\n", "nonexistent"),
        ("def f(x: int) -> int:\n    return (lambda y: y)(x)\n", "Lambda"),
        (
            "def f(xs: list[int]) -> set[int]:\n    return {x async for x in xs}\n",
            "Async comprehensions",
        ),
        ("def f(xs: list[int]) -> None:\n    xs[0:1] += [1]\n", "Augmented slice assignment"),
        ("def f(x: int) -> str:\n    return f'{x!r}'\n", "f-string conversion"),
        (
            "def f(x: int, w: int) -> str:\n    return f'{x:{w}}'\n",
            "static constant f-string format",
        ),
        (
            "def f() -> None:\n    def g() -> None:\n        nonlocal x\n",
            "Nonlocal",
        ),
        ("def f(x: list[int] = []) -> int:\n    return len(x)\n", "constant literal default"),
        ("def f(*args: int) -> int:\n    return 0\n", "*args/**kwargs"),
        (
            "def f() -> None:\n    with open('a.txt') as (a, b):\n        pass\n",
            "simple variable name",
        ),
        (
            "async def f() -> None:\n    pass\n",
            "AsyncFunctionDef",
        ),
        (
            "def f() -> int:\n    yield 1\n",
            "Yield",
        ),
        ("def f(t: tuple[int, ...]) -> int:\n    return 0\n", "Variable-length tuple"),
        ("def f(s: set[float]) -> int:\n    return 0\n", "Unsupported set element type"),
        ("@dec\ndef f() -> None:\n    pass\n", "decorators"),
    ],
)
def test_rejects_unsupported_constructs(src: str, expected_fragment: str) -> None:
    with pytest.raises(UnsupportedFeatureError) as exc_info:
        parse_and_validate(src, filename="bad.py")
    assert expected_fragment in str(exc_info.value)
    assert exc_info.value.span is not None
    assert exc_info.value.span.line >= 1


def test_requires_annotations_on_function_boundaries() -> None:
    with pytest.raises(CompileTypeError, match="requires a type annotation"):
        parse_and_validate("def f(x) -> int:\n    return x\n")
    with pytest.raises(CompileTypeError, match="return type annotation"):
        parse_and_validate("def f(x: int):\n    return x\n")


def test_syntax_and_duplicate_function_errors() -> None:
    with pytest.raises(FrontendError, match="Syntax error"):
        parse_and_validate("def f(:\n")
    with pytest.raises(FrontendError, match="Duplicate function"):
        parse_and_validate("def f() -> None:\n    pass\ndef f() -> None:\n    pass\n")
