"""Stage 150 tests: materializing forwarded `**kwargs` in `super().__init__`."""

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
def test_stage150_super_forwarding_kwargs_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s150_kwargs",
        """
import customtkinter as ctk

class Details(ctk.CTkScrollableFrame):
    def __init__(self, master: ctk.CTkBaseClass, title: str, **kwargs) -> None:
        super().__init__(master, fg_color=("#111111", "#222222"), **kwargs)
        self.title = title

def main() -> None:
    root = ctk.CTk()
    d1 = Details(root, "A", corner_radius=12, width=300)
    d2 = Details(root, "B")
    print(d1.title, d1.corner_radius, d1.req_w, d2.title, d2.corner_radius, d2.req_w)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "A 12 300 B 6 240"


def test_stage150_strict_rejects_kwargs() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
class Base:
    def __init__(self, x: int = 1) -> None:
        self.x = x

class Sub(Base):
    def __init__(self, **kwargs: int) -> None:
        super().__init__(**kwargs)
""",
            filename="s150_strict.py",
            target="win64",
            compat=False,
        )


def test_stage150_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
class Base:
    def __init__(self, tag: str, radius: int = 4, w: int = 100) -> None:
        self.tag = tag
        self.radius = radius
        self.w = w

class Sub(Base):
    def __init__(self, tag: str, **kwargs) -> None:
        super().__init__(tag, **kwargs)

def main() -> None:
    s1 = Sub("x", radius=9)
    s2 = Sub("y")
    print(s1.tag, s1.radius, s1.w, s2.radius)
"""
    py_path = tmp_path / "s150_l64.py"
    out_path = tmp_path / "s150_l64"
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
