"""Stage 146 tests: single-owner bound-method callback fields (`cb=self.method`)."""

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
def test_stage146_single_owner_bound_method_callbacks_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s146_cb",
        """
from typing import Callable

import customtkinter as ctk

class SearchBar:
    def __init__(
        self,
        on_search_callback: Callable[[str, int], None],
        on_theme_callback: Callable[[str], None],
    ) -> None:
        self.on_search = on_search_callback
        self.on_theme = on_theme_callback

    def trigger(self, q: str, n: int, mode: str) -> None:
        if self.on_search:
            self.on_search(q, n)
        self.on_theme(mode)

class App:
    def __init__(self) -> None:
        self.log = ""
        self.bar = SearchBar(
            on_search_callback=self.handle_search,
            on_theme_callback=self.handle_theme,
        )
        self.pending: dict[str, int] | None = None

    def handle_search(self, query: str, limit: int) -> None:
        self.log = self.log + f"S:{query}:{limit};"

    def handle_theme(self, mode: str) -> None:
        self.log = self.log + f"T:{mode}"

    def take_map(self, m: dict[str, int]) -> int:
        return m["k"]

class FreeBar(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master)
        self.msg = ""

    def bind_action(self, label: str, count: int) -> None:
        btn = ctk.CTkButton(
            self,
            text=label,
            command=lambda: self.record(label, count),
        )
        btn.pack()

    def record(self, label: str, count: int) -> None:
        self.msg = f"{label}={count}"

def main() -> None:
    app = App()
    app.bar.trigger("fasm", 5, "dark")
    app.pending = {"k": 7}
    v = 0
    if app.pending:
        v = app.take_map(app.pending)
    root = ctk.CTk()
    fb = FreeBar(root)
    fb.bind_action("hits", 12)
    fb._dispatch_cb(1, "0")
    print(app.log, v, fb.msg)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "S:fasm:5;T:dark 7 hits=12"


def test_stage146_strict_rejects_bound_method_callback() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
from typing import Callable

class Bar:
    def __init__(self, cb: Callable[[int], None]) -> None:
        self.cb = cb
""",
            filename="s146_strict.py",
            target="win64",
            compat=False,
        )


def test_stage146_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Child:
    def __init__(self, cb: Callable[[int, str], None]) -> None:
        self.cb = cb

    def fire(self, a: int, b: str) -> None:
        self.cb(a, b)

class Host:
    def __init__(self) -> None:
        self.child = Child(cb=self.on_fire)
        self.out = ""

    def on_fire(self, n: int, s: str) -> None:
        self.out = f"{s}:{n}"

def main() -> None:
    h = Host()
    h.child.fire(9, "ok")
    print(h.out)
"""
    py_path = tmp_path / "s146_l64.py"
    out_path = tmp_path / "s146_l64"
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
