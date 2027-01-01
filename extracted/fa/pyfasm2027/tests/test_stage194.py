"""Stage 194 tests: compat `dict.pop(k, None)` and `tkinter.Toplevel` sizing methods."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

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
def test_stage194_dict_pop_none_and_toplevel_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk

class Item:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

class Dlg(tk.Toplevel):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master)
        self.title("Find")
        self.resizable(False, False)
        self.minsize(400, 260)

def main() -> None:
    m: dict[int, Item] = {1: Item(42)}
    hit: Item | None = m.pop(1, None)
    miss: Item | None = m.pop(99, None)
    tmap: dict[tuple[int, int], int] = {(0, 1): 7}
    thit: int | None = tmap.pop((0, 1), None)
    tmiss: int | None = tmap.pop((9, 9), None)
    root = tk.Tk()
    dlg = Dlg(root)
    print(
        hit.val if hit is not None else -1,
        1 if miss is None else 0,
        len(m),
        thit if thit is not None else -1,
        1 if tmiss is None else 0,
        len(tmap),
        dlg.title(),
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s194_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "42 1 0 7 1 0 Find"


def test_stage194_strict_rejects_non_opt_dict_pop_none() -> None:
    src = """
class Item:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

def main() -> None:
    m: dict[int, Item] = {1: Item(5)}
    m.pop(1, None)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_dict_pop_none.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage194_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
class Item:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

def main() -> None:
    m: dict[int, Item] = {1: Item(9)}
    x: Item | None = m.pop(1, None)
    print(x.val if x is not None else 0)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s194_linux.py"
    elf = tmp_path / "s194_linux.elf"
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
