"""Stage 234 tests: bound-method attr callbacks & `if self.<cb> and ...:` guard."""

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
def test_stage234_bound_attr_cb_and_boolop_guard_win64(tmp_path: Path) -> None:
    src = """
from typing import Callable

class RulerH:
    def __init__(self) -> None:
        self.on_margin_changed: Callable[[int, int], None] | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        self.on_double_click: Callable[[], None] | None = None

    def fire(self) -> None:
        if self.on_margin_changed:
            self.on_margin_changed(10, 20)
        if self.on_double_click:
            self.on_double_click()

class RulerV:
    def __init__(self) -> None:
        self.on_margin_changed: Callable[[int], None] | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        self.on_double_click: Callable[[], None] | None = None

    def fire(self) -> None:
        if self.on_margin_changed:
            self.on_margin_changed(5)
        if self.on_double_click:
            self.on_double_click()

class RefDlg:
    def __init__(self, on_insert_formula: Callable[[str], None] | None = None) -> None:
        self._on_insert = on_insert_formula
        self._syntax: str = "=SUM()"

    def insert(self) -> None:
        if self._on_insert and hasattr(self, "_syntax"):
            self._on_insert(self._syntax)

class Host:
    acc: int
    last: str

    def __init__(self) -> None:
        self.acc = 0
        self.last = ""
        self.h = RulerH()
        self.v = RulerV()
        self.h.on_margin_changed = self._on_hm
        self.v.on_margin_changed = self._on_vm
        self.h.on_double_click = self._on_dbl
        self.v.on_double_click = self._on_dbl

    def _on_hm(self, left: int, right: int) -> None:
        self.acc += left + right

    def _on_vm(self, top: int) -> None:
        self.acc += top

    def _on_dbl(self) -> None:
        self.acc += 100

    def _insert_txt(self, s: str) -> None:
        self.last = s

    def run(self) -> None:
        self.h.fire()
        self.v.fire()
        dlg = RefDlg(on_insert_formula=self._insert_txt)
        dlg.insert()

def main() -> None:
    h = Host()
    h.run()
    print(h.acc, h.last)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s234_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "235 =SUM()"


def test_stage234_strict_rejects_bound_method_attr_cb() -> None:
    src = """
from typing import Callable

class Child:
    def __init__(self) -> None:
        self.on_click: Callable[[], None] | None = None

class Owner:
    def __init__(self) -> None:
        self.c = Child()
        self.c.on_click = self._hit

    def _hit(self) -> None:
        return

def main() -> None:
    _o = Owner()

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage234_linux64_bound_attr_cb_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Ruler:
    def __init__(self) -> None:
        self._build_ui()

    def _build_ui(self) -> None:
        self.on_double_click: Callable[[], None] | None = None

    def fire(self) -> None:
        if self.on_double_click:
            self.on_double_click()

class App:
    n: int

    def __init__(self) -> None:
        self.n = 0
        self.r = Ruler()
        self.r.on_double_click = self._bump

    def _bump(self) -> None:
        self.n += 7

def main() -> None:
    a = App()
    a.r.fire()
    print(a.n)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s234_linux64.py"
    elf = tmp_path / "s234_linux64"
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
    assert res.assemble_result.output_path.exists()
