"""Stage 239 tests: imported annotated user-class field inference & ttk configure/Treeview/Entry."""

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
    extra_files: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    if extra_files:
        for rel, content in extra_files.items():
            fp = tmp_path / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_text(content, encoding="utf-8")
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
def test_stage239_imported_annotated_class_fields_and_ttk_win64(tmp_path: Path) -> None:
    widgets_src = """
import tkinter as tk
from tkinter import ttk

class MiniFormulaBar(ttk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, padding=(4, 2))
        self.text = "ok"
        self._build_ui()

    def _build_ui(self) -> None:
        self._name_box = ttk.Entry(self, width=10, justify=tk.CENTER)
        self._name_box.insert(0, "A1")
        self._name_box.icursor(2)
        self._name_box.select_range(0, tk.END)
        self._tree = ttk.Treeview(self, selectmode="browse", show="tree")
        self._tree.configure(style="Outline.Treeview")
        self._tree.config(bootstyle="success")
        st = ttk.Style()
        st.configure(
            "Outline.Treeview",
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#000000",
            font=("Segoe UI", 9),
            rowheight=24,
            borderwidth=0,
        )

    def run_check(self) -> str:
        headers = ["A", "B", "C"]
        rules = []
        col_idx = headers.index("B") if "B" in headers else 0
        rules.append((col_idx, True))
        iid = self._tree.insert("", tk.END, text="Heading", values=(42,), open=True)
        v1 = self._tree.item(iid, "values")
        v2 = self._tree.item(iid, values=["99"])
        return (
            self._name_box.get()
            + " "
            + self.text
            + " "
            + v1[0]
            + " "
            + v2[0]
            + " "
            + str(rules[0][0])
        )
"""
    main_src = """
import tkinter as tk
from mywidgets import MiniFormulaBar

def main() -> None:
    root = tk.Tk()
    fb = MiniFormulaBar(root)
    print(fb.run_check())

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(
        tmp_path,
        "s239_win64",
        main_src,
        compat=True,
        extra_files={"mywidgets.py": widgets_src},
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "A1 ok 42 99 1"


def test_stage239_strict_rejects_compat_only_ttk_forms(tmp_path: Path) -> None:
    src1 = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    root: tk.Tk = tk.Tk()
    _f: ttk.Frame = ttk.Frame(root, padding=(4, 2))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "strict_fail.py"
    entry.write_text(src1, encoding="utf-8")
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        build_file(
            entry,
            tmp_path / "strict_fail.exe",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=False,
        )
    src2 = """
import tkinter as tk
from tkinter import ttk

def main() -> None:
    root: tk.Tk = tk.Tk()
    tree: ttk.Treeview = ttk.Treeview(root, show="tree")
    _iid: str = tree.insert("", tk.END, text="H", values=(1,), open=True)

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src2, target="win64", opt_level=2, compat=False)


def test_stage239_linux64_cross_compile(tmp_path: Path) -> None:
    widgets_src = """
import tkinter as tk
from tkinter import ttk

class MiniBar(ttk.Frame):
    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        self._box = ttk.Entry(self, width=8, justify=tk.CENTER)
        self._box.icursor(0)
        self._tree = ttk.Treeview(self, show="tree")
        self._tree.configure(style="S.Treeview", bootstyle="primary")
        _iid = self._tree.insert("", tk.END, text="T", values=(1,), open=True)
"""
    main_src = """
import tkinter as tk
from mywidgets import MiniBar

def main() -> None:
    root = tk.Tk()
    _mb = MiniBar(root)

if __name__ == "__main__":
    main()
"""
    (tmp_path / "mywidgets.py").write_text(widgets_src, encoding="utf-8")
    entry = tmp_path / "s239_linux64.py"
    elf = tmp_path / "s239_linux64"
    entry.write_text(main_src, encoding="utf-8")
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
