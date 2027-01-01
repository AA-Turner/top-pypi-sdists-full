"""Stage 226 tests: `config(font=...)` skip & `Any | None` ctor param specialization."""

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
def test_stage226_config_font_and_opt_any_ctor_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from typing import Any

class Doc:
    has_title_page: bool

    def __init__(self) -> None:
        self.has_title_page = False

    def score(self) -> int:
        return 7 if self.has_title_page else 3

class TocDlg(tk.Toplevel):
    def __init__(self, parent: tk.Tk, doc_data: Any | None = None) -> None:
        super().__init__(parent)
        self.doc_data = doc_data
        self.lbl = tk.Label(self, text="Aa")
        self.lbl.config(font=("Segoe UI", 12, "bold", "italic"), fg="#112233")

    def apply(self) -> int:
        if self.doc_data and hasattr(self.doc_data, "score"):
            self.doc_data.has_title_page = True
            return self.doc_data.score()
        return 0

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.doc: Doc | None = None

    def run_dlg(self) -> int:
        self.doc = Doc()
        dlg = TocDlg(self, doc_data=self.doc)
        return dlg.apply()

def main() -> None:
    app = App()
    print(app.run_dlg())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s226_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "7"


def test_stage226_strict_rejects_label_config_font() -> None:
    src = """
import tkinter as tk

def main() -> None:
    r = tk.Tk()
    lbl = tk.Label(r, text="hi")
    lbl.config(font=("Segoe UI", 10, "bold", "italic"))

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage226_linux64_config_font_and_opt_any_cross_compile(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from typing import Any

class Doc:
    flag: bool

    def __init__(self) -> None:
        self.flag = False

class Dlg(tk.Toplevel):
    def __init__(self, parent: tk.Tk, doc_data: Any | None = None) -> None:
        super().__init__(parent)
        self.doc_data = doc_data
        lbl = tk.Label(self, text="ok")
        lbl.config(font=("Segoe UI", 9, "normal", "roman"), fg="#000000")

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.doc: Doc | None = Doc()

    def open(self) -> None:
        _d = Dlg(self, doc_data=self.doc)

def main() -> None:
    App().open()

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s226_linux64.py"
    elf = tmp_path / "s226_linux64"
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
