"""Stage 145 tests: `Any` in compat_infer and CTk ternary color-pair normalization."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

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
def test_stage145_compat_infer_any_and_color_ternary_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s145_all",
        """
from typing import Any
import customtkinter as ctk

COLOR_OK = ("#111111", "#22cc88")
COLOR_MUTED = ("#666666", "#999999")

class Panel(ctk.CTkFrame):
    def __init__(self, master: Any) -> None:
        super().__init__(master, fg_color="#1e1e1e")
        self.last_title = ""

    def show(self, q: dict[str, Any], score: int) -> None:
        c = COLOR_OK if score > 0 else (COLOR_MUTED if score == 0 else "#ef4444")
        btn = ctk.CTkButton(
            self,
            text="copy",
            text_color=c,
            command=lambda item=q: self.on_copy(item),
        )
        btn.configure(command=lambda item=q: self.on_copy(item))
        self.last_title = f"{q.get('title', '')}:{q.get('views', 0):,}"

    def on_copy(self, item: dict[str, Any]) -> None:
        self.last_title = "COPIED:" + str(item.get("title", ""))

def main() -> None:
    root = ctk.CTk()
    p = Panel(root)
    p.show({"title": "Hello", "views": 12345}, 3)
    t1 = p.last_title
    p.show({"title": "Zero", "views": 0}, 0)
    t2 = p.last_title
    p.show({"title": "Neg", "views": 7}, -1)
    t3 = p.last_title
    p._dispatch_cb(2, "0")
    print(t1, t2, t3, p.last_title)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Hello:12,345 Zero:0 Neg:7 COPIED:Hello"


def test_stage145_strict_rejects_mixed_ternary_and_any() -> None:
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            """
def main() -> None:
    c: tuple[str, str] = ("#1", "#2")
    x = c if True else "#3"
""",
            filename="s145_strict_tern.py",
            target="win64",
            compat=False,
        )
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
from typing import Any

def f(d: dict[str, Any]) -> int:
    return 0
""",
            filename="s145_strict_any.py",
            target="win64",
            compat=False,
        )


def test_stage145_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

class Holder:
    def __init__(self) -> None:
        self.items = []

    def push(self, d: dict[str, Any]) -> None:
        self.items.append(d)

def main() -> None:
    h = Holder()
    h.push({"k": "ok"})
    print(str(h.items[0]["k"]))
"""
    py_path = tmp_path / "s145_l64.py"
    out_path = tmp_path / "s145_l64"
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
