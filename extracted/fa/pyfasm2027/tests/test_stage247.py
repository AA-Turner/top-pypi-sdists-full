"""Stage 247 tests: 8-cycle batched compat, layout shadowing, narrowing, and GUI upgrades."""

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


def _run_win64(tmp_path: Path, name: str, src: str, *, compat: bool = True) -> list[str]:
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
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, f"stderr:\n{proc.stderr}\nstdout:\n{proc.stdout}"
    return proc.stdout.strip().splitlines()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage247_batched_compat_win64_e2e(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from functools import partial
from tkinter import simpledialog, ttk
from typing import Any, Callable


class Item:
    toc_idx: int | None
    label: str

    def __init__(self, label: str, toc_idx: int | None = None) -> None:
        self.label = label
        self.toc_idx = toc_idx


class DocPanel(ttk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        on_scroll: Callable[[int, int], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.on_scroll = on_scroll
        self.jumped: list[int] = []
        self.text = tk.Text(self, undo=True)
        self.vsb = ttk.Scrollbar(self)
        self.text.tag_configure(
            "hdr",
            justify="center",
            rmargin=8,
            spacing2=2,
            underline=True,
            overstrike=False,
            offset=-2,
        )
        self.text.tag_config("sub", foreground="#112233", offset=4)
        self.text.insert(tk.END, "Hello ", ("hdr", "sub"))
        tags = ["hdr"]
        self.text.insert(tk.END, "World", tuple(tags))
        self.text.edit_undo()
        self.text.edit_redo()
        margin = 14
        self.pack_configure(padx=margin, pady=8, fill=tk.Y)

    def handle_scroll(self, a: str, b: str) -> None:
        self.vsb.set(a, b)
        if not self.on_scroll:
            return
        self.on_scroll(2, 5)

    def jump(self, idx: int) -> None:
        self.jumped.append(idx)

    def bind_toc(self, it: Item) -> int:
        if getattr(it, "toc_idx", None) is not None:
            t_idx = it.toc_idx
            self.text.tag_bind(
                "toc",
                "<Button-1>",
                lambda e, target=t_idx: self.jump(target),
            )
            return t_idx
        return -1


class App(tk.Frame):
    def __init__(self, root: tk.Tk) -> None:
        super().__init__(root)
        self.pages: list[int] = []
        self.hdrs: list[int] = []
        self.panel = DocPanel(self, on_scroll=self._on_page)
        self.lbl = ttk.Label(self, text="Zoom", cursor="hand2")
        self.btn = ttk.Button(self, text="Go", compound="left")
        self.sc = ttk.Scale(
            self, from_=50, to=200, orient=tk.HORIZONTAL, length=100, command=self._on_scale
        )
        self.sc.set(125)
        self.tag_lbl = tk.Label(
            self, text="Bold", font=("Segoe UI", 11, "bold", "italic")
        )
        self.tv = ttk.Treeview(self, columns=["c0", "c1"])
        for i in range(2):
            self.tv.heading(
                f"c{i}",
                text=f"H{i}",
                anchor="center",
                command=partial(self._on_hdr, i),
            )
        self.after_idle(self._on_idle)

    def _on_page(self, cur: int, tot: int) -> None:
        self.pages.append(cur * 10 + tot)

    def _on_hdr(self, col: int) -> None:
        self.hdrs.append(col)

    def _on_scale(self, val: str) -> None:
        _v = float(val)

    def _on_idle(self) -> None:
        return


def take_set(s: set[str]) -> int:
    return len(s)


def main() -> None:
    root = tk.Tk()
    app = App(root)
    # Verify subclass shadowed `text` without corrupting CTkBaseClass.text
    print(
        "panel",
        app.panel.text.get("1.0", tk.END),
        app.panel.text.index(tk.INSERT),
        len(app.panel.text.tag_names()),
        app.panel.text.search("x", "1.0"),
        app.panel.pad_l,
    )
    app.panel.handle_scroll("0.25", "0.75")
    it1 = Item("A", 9)
    it2 = Item("B", 3)
    print("toc", app.panel.bind_toc(it1), app.pages[0], int(app.sc.get()))

    # simpledialog with parent= + clipboard_get() + CTkEntry.selection_clear()
    ans = simpledialog.askstring("T", "P", initialvalue="ok", parent=app)
    app.clipboard_clear()
    app.clipboard_append("tsv_data")
    ent = tk.Entry(app)
    ent.selection_clear()
    print("dlg", ans, app.clipboard_get(), app.tag_lbl.font.slant)

    # Local bound method aliases + mixed list[int].append(str) + tuple(list) + tv.item()["values"]
    tree_insert = app.tv.insert
    tree_detach = app.tv.detach
    display_row = [1]
    display_row.append("Alice")
    iid = tree_insert("", tk.END, values=tuple(display_row), tags=("r0",))
    tree_detach(iid)
    app.tv.reattach(iid, "", 0)
    vals = list(app.tv.item(iid)["values"])
    idx_any: Any = 1
    vals[idx_any] = "Bob"
    app.tv.item(iid, values=vals)
    print(
        "tv",
        app.tv.item(iid)["values"][0],
        app.tv.item(iid)["values"][1],
        app.tv.identify_region(0, 0),
    )

    # Optional[float] -> float var reassign + dict -> set + Optional[set] -> set
    nums: list[float | None] = [2.5]
    x = 1.0
    if nums[0] is not None:
        x = nums[0]
    crit: dict[int, set[str]] = {}
    crit[-1] = {"type": "scale", "mode": "gyr"}
    opt_some: set[str] | None = {"a", "b"}
    opt_none: set[str] | None = None
    print("conv", x, len(crit[-1]), take_set(opt_some), take_set(opt_none))

    # Object identity `is` / `is not` (ClassType and Any/ClassType) + runtime AttributeError
    elems: list[Any] = [it1, it2, "raw"]
    hits = [i for i, e in enumerate(elems) if e is it2]
    same = it1 is it1
    diff = it1 is not it2
    ae_caught = False
    try:
        _bad = it1.nonexistent_attr
    except AttributeError:
        ae_caught = True
    print("id", hits[0], same, diff, ae_caught)


if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s247_e2e", src, compat=True)
    assert out == [
        "panel Hello World 1.0 2  14",
        "toc 9 25 125",
        "dlg ok tsv_data italic",
        "tv 1 Bob heading",
        "conv 2.5 2 2 0",
        "id 1 True True True",
    ]


def test_stage247_strict_mode_soundness() -> None:
    """Strict mode keeps rejecting compat-only relaxations."""
    # 1. Subclass incompatible field redefinition rejected in strict mode
    with pytest.raises(CompileTypeError, match="cannot redefine field"):
        compile_to_asm(
            "class Base:\n"
            "    text: str\n"
            "    def __init__(self) -> None:\n"
            "        self.text = ''\n"
            "class Sub(Base):\n"
            "    text: int\n"
            "    def __init__(self) -> None:\n"
            "        super().__init__()\n"
            "        self.text = 1\n"
            "def main() -> None:\n"
            "    s: Sub = Sub()\n"
            "    print(s.text)\n",
            filename="s247_strict_shadow.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    # 2. Nonexistent attribute on user class rejected in strict mode
    with pytest.raises(CompileTypeError, match="has no field 'ghost'"):
        compile_to_asm(
            "class Box:\n"
            "    v: int\n"
            "    def __init__(self) -> None:\n"
            "        self.v = 1\n"
            "def main() -> None:\n"
            "    b: Box = Box()\n"
            "    print(b.ghost)\n",
            filename="s247_strict_attr.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    # 3. tuple(list) rejected in strict mode
    with pytest.raises(UnsupportedFeatureError, match="tuple\\(\\) only supports"):
        compile_to_asm(
            "def main() -> None:\n"
            "    xs: list[int] = [1, 2]\n"
            "    t = tuple(xs)\n"
            "    print(len(t))\n",
            filename="s247_strict_tup.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    # 4. Object identity `is` on ClassType rejected in strict mode
    with pytest.raises(UnsupportedFeatureError, match="Only 'is None'"):
        compile_to_asm(
            "class Node:\n"
            "    x: int\n"
            "    def __init__(self) -> None:\n"
            "        self.x = 1\n"
            "def main() -> None:\n"
            "    a: Node = Node()\n"
            "    b: Node = Node()\n"
            "    print(a is b)\n",
            filename="s247_strict_is.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    # 5. dict -> set and Optional[set] -> set rejected in strict mode
    with pytest.raises(CompileTypeError, match="Expected 'set\\[str\\]'"):
        compile_to_asm(
            "def f(s: set[str]) -> int:\n"
            "    return len(s)\n"
            "def main() -> None:\n"
            "    d: dict[str, str] = {'a': '1'}\n"
            "    print(f(d))\n",
            filename="s247_strict_d2s.py",
            target="linux64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage247_linux64_cross_compile() -> None:
    src = """
from typing import Any


class Base:
    text: str

    def __init__(self) -> None:
        self.text = "base"


class Sub(Base):
    def __init__(self) -> None:
        super().__init__()
        self.text = 42


def count_s(s: set[str]) -> int:
    return len(s)


def main() -> None:
    a = Sub()
    b = Sub()
    bag: list[Any] = [a, b]
    ok = (bag[0] is a) and (a is not b)
    d: dict[str, str] = {"k": "v"}
    oset: set[str] | None = None
    xs = [1]
    xs.append("two")
    t = tuple(xs)
    idx: Any = 0
    xs[idx] = "zero"
    try:
        _g = a.missing_field
    except AttributeError:
        pass
    print(a.text, ok, count_s(d), count_s(oset), len(t))
"""
    _, emit_res = compile_to_asm(
        src, filename="s247_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
