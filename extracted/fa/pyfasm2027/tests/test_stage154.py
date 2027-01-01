"""Stage 154 tests: `--compat` `Union[...]` type aliases and defaulted keyword-only args."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage154_union_alias_and_kwonly_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s154_main",
        """
from dataclasses import dataclass, field
from typing import Any, Union

@dataclass
class Para:
    text: str = ""

@dataclass
class Tbl:
    rows: int = 0

DocEl = Union[Para, Tbl]

@dataclass
class Doc:
    elements: list[DocEl] = field(default_factory=list)

class Engine:
    def __init__(self, base: int = 1, *, scale: int = 2, offset: int = 0) -> None:
        self.base = base
        self.scale = scale
        self.offset = offset

    def calc(self, x: int) -> int:
        return (self.base + x) * self.scale + self.offset

def main() -> None:
    d = Doc()
    d.elements.append(Para("hi"))
    d.elements.append(Tbl(3))
    out: str = ""
    for el in d.elements:
        if isinstance(el, Para):
            out = out + el.text + ":"
        elif isinstance(el, Tbl):
            out = out + str(el.rows)
    e1 = Engine(4, offset=5)
    e2 = Engine(scale=10)
    print(out, e1.calc(3), e2.calc(2))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "hi:3 19 30"


def test_stage154_strict_rejects_union_alias_and_kwonly() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
def f(a: int, *, b: int = 1) -> int:
    return a + b
""",
            filename="s154_strict_kw.py",
            target="win64",
            compat=False,
        )

    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
from typing import Union
class A:
    x: int = 1
class B:
    y: int = 2
AB = Union[A, B]
def f(v: AB) -> int:
    return 0
""",
            filename="s154_strict_u.py",
            target="win64",
            compat=False,
        )


def test_stage154_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass, field
from typing import Union

@dataclass
class P:
    v: int = 1

@dataclass
class Q:
    v: int = 2

PQ = Union[P, Q]

@dataclass
class Box:
    items: list[PQ] = field(default_factory=list)

def compute(x: int, *, mul: int = 3) -> int:
    return x * mul

def main() -> None:
    b = Box()
    b.items.append(P(4))
    print(len(b.items), compute(5, mul=7))
"""
    py_path = tmp_path / "s154_l64.py"
    out_path = tmp_path / "s154_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
    if HAS_WIN64_FASM:
        res = build_file(
            py_path,
            out_path,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
