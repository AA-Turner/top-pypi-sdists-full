"""Stage 165 tests: IfExp `**kwargs` dicts & single-call higher-order updater inlining."""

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
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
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
def test_stage165_ifexp_kwargs_and_updater_inlining_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

class Style:
    def __init__(self) -> None:
        self.bold: bool = False
        self.size: int = 10
        self.font_name: str = "Arial"
        self.tags: dict[str, str] = {}

class Sheet(ttk.Frame):
    def __init__(self, parent: tk.Tk, use_bs: bool) -> None:
        super().__init__(parent)
        self.st = Style()
        self.mods: int = 0
        bs_kw: dict[str, Any] = {"bootstyle": "secondary-outline"} if use_bs else {}
        self.btn = ttk.Button(self, text="+", width=2, **bs_kw)
        self.btn.pack(side=tk.RIGHT, padx=1)

    def _apply_style(self, updater: Callable[[Style], None]) -> None:
        style = self.st
        updater(style)
        self.mods += 1

    def apply_dict(self, d: dict[str, Any]) -> None:
        def update_style(st: Style):
            if "font_name" in d:
                st.font_name = d["font_name"]
            if "size" in d:
                st.size = d["size"]

        self._apply_style(update_style)

    def toggle_bold(self) -> None:
        self._apply_style(lambda s: setattr(s, "bold", not s.bold))

    def bump_size(self) -> None:
        self._apply_style(lambda s: setattr(s, "size", min(72, s.size + 2)))

    def set_tag(self, kind: str) -> None:
        self._apply_style(lambda s: s.tags.update({"kind": kind}))

def main() -> None:
    root = tk.Tk()
    sh = Sheet(root, True)
    sh.apply_dict({"font_name": "Mono", "size": 14})
    sh.toggle_bold()
    sh.bump_size()
    sh.set_tag("hdr")
    b_flag: int = 1 if sh.st.bold else 0
    print(sh.btn.text, sh.st.font_name, sh.st.size, b_flag, sh.st.tags["kind"], sh.mods)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s165_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "+ Mono 16 1 hdr 4"


def test_stage165_strict_rejects_ifexp_kwargs_and_setattr_lambda() -> None:
    src_kw = """
import tkinter as tk
from tkinter import ttk

def make(root: tk.Tk, flag: bool) -> None:
    bs_kw = {"bootstyle": "info"} if flag else {}
    b = ttk.Button(root, text="x", **bs_kw)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src_kw,
            filename="strict_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    src_lam = """
from typing import Callable

class S:
    def __init__(self) -> None:
        self.v: int = 0

class App:
    def __init__(self) -> None:
        self.s = S()

    def _upd(self, fn: Callable[[S], None]) -> None:
        fn(self.s)

    def run(self) -> None:
        self._upd(lambda s: setattr(s, "v", 7))
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src_lam,
            filename="strict_lam.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage165_linux64_cross_compile_updater_inlining(tmp_path: Path) -> None:
    src = """
from typing import Any, Callable

class Style:
    def __init__(self) -> None:
        self.bold: bool = False
        self.size: int = 12

class Sheet:
    def __init__(self) -> None:
        self.st = Style()

    def _apply_style(self, updater: Callable[[Style], None]) -> None:
        s = self.st
        updater(s)

    def apply_dict(self, d: dict[str, Any]) -> None:
        def update_style(st: Style):
            if "size" in d:
                st.size = d["size"]

        self._apply_style(update_style)

    def toggle_bold(self) -> None:
        self._apply_style(lambda s: setattr(s, "bold", not s.bold))

def main() -> None:
    sh = Sheet()
    sh.apply_dict({"size": 18})
    sh.toggle_bold()
    print(sh.st.size, 1 if sh.st.bold else 0)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s165_linux.py"
    elf = tmp_path / "s165_linux.elf"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
