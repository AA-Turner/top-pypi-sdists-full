"""Stage 147 tests: `self.<CONST>` reads of hoisted read-only class container constants."""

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
def test_stage147_self_const_container_class_attr_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s147_cls_const",
        """
from typing import Any
import customtkinter as ctk

class Header:
    TOPICS = ["python", "fasm", "rust"]
    LIMITS = {"fast": 10}

    def __init__(self, override: bool) -> None:
        self.override = override

    def summary(self) -> str:
        return ",".join(self.TOPICS) + ":" + str(self.LIMITS["fast"]) + ":" + Header.TOPICS[1]

class Shadowed:
    ITEMS = ["cls_a", "cls_b"]

    def __init__(self) -> None:
        self.ITEMS: list[str] = ["inst_x"]

    def get(self) -> str:
        return self.ITEMS[0]

def main() -> None:
    h = Header(False)
    s = Shadowed()
    root = ctk.CTk()
    e = ctk.CTkEntry(root)
    e.insert(0, "hello")
    e.delete(0, "end")
    e.insert(0, "ok")
    e.select_range(0, "end")
    av: Any = 1500
    print(h.summary(), s.get(), e.get(), f"{av:.1f}")

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "python,fasm,rust:10:fasm inst_x ok 1500.0"


def test_stage147_strict_rejects_unannotated_class_attr() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
class H:
    TOPICS = ["a", "b"]
""",
            filename="s147_strict.py",
            target="win64",
            compat=False,
        )


def test_stage147_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
class Config:
    MODES = ["dark", "light"]

    def first(self) -> str:
        return self.MODES[0]

def main() -> None:
    print(Config().first())
"""
    py_path = tmp_path / "s147_l64.py"
    out_path = tmp_path / "s147_l64"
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
