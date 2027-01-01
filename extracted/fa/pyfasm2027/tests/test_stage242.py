"""Stage 242 tests: CTkBaseClass cget/cget_int, grid aliases, and .bind lambda event binding."""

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
def test_stage242_cget_grid_aliases_and_bind_event_lambda_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk

class MiniSheet(tk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg="#123456", bd=2)
        self.wheel_dir: int = 0
        self.clicked_r: int = -1
        self.clicked_c: int = -1
        self.clicked_x: int = -1
        self.columnconfigure(0, weight=2)
        self.rowconfigure(0, weight=1)
        self._canvas = tk.Canvas(self, height=28)
        self._canvas.bind(
            "<MouseWheel>",
            lambda e: self._on_wheel(-1 if e.delta > 0 else 1),
        )
        entry = tk.Entry(self)
        for r_idx in [1]:
            for c_idx in [2]:
                entry.bind(
                    "<Button-1>",
                    lambda e, r=r_idx, c=c_idx: self._on_click(r, c, e),
                )

    def _on_wheel(self, step: int) -> None:
        self.wheel_dir = step

    def _on_click(self, r: int, c: int, event: tk.Event) -> None:
        self.clicked_r = r
        self.clicked_c = c
        self.clicked_x = event.x

def main() -> None:
    root = tk.Tk()
    ms = MiniSheet(root)
    ms._dispatch_cb(1, "")
    ms._dispatch_cb(2, "0")
    print(
        ms.cget("bg"),
        ms.cget_int("bd"),
        ms.wheel_dir,
        ms.clicked_r,
        ms.clicked_c,
        ms.clicked_x,
    )

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s242_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "#123456 2 1 1 2 0"


def test_stage242_strict_rejects_bind_event_lambda() -> None:
    src = """
import tkinter as tk

class MiniSheet(tk.Frame):
    def __init__(self, parent: tk.Tk) -> None:
        super().__init__(parent)
        c: tk.Canvas = tk.Canvas(self, height=20)
        c.bind("<MouseWheel>", lambda e: c.xview_scroll(-1 if e.delta > 0 else 1, "units"))

def main() -> None:
    root: tk.Tk = tk.Tk()
    _ms: MiniSheet = MiniSheet(root)
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage242_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk

class MiniSheet(tk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg="#abcdef", bd=1)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        _bg: str = self.cget("bg")
        c = tk.Canvas(self, height=24)
        c.bind("<MouseWheel>", lambda e: c.xview_scroll(-1 if e.delta > 0 else 1, "units"))

def main() -> None:
    root = tk.Tk()
    _ms = MiniSheet(root)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s242_linux64.py"
    elf = tmp_path / "s242_linux64"
    entry.write_text(src, encoding="utf-8")
    with pytest.raises(UnsupportedFeatureError, match="pg_render_text"):
        build_file(
            entry,
            elf,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
