"""Stage 133 tests: BFS inherited method lookup (`self.class_bases` / `_lookup_method`)."""

from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError
from pyfasmc.frontend.compat import normalize_compat_ast
from pyfasmc.frontend.compat_infer import infer_compat_annotations
from pyfasmc.frontend.loader import merge_local_imports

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


def test_stage133_infer_recursive_inherited_winfo_children(tmp_path: Path) -> None:
    """`compat_infer` resolves `winfo_children()` through `Card -> CTkFrame -> CTkBaseClass`."""
    py_path = tmp_path / "s133_inf.py"
    src = """
import customtkinter as ctk

class Card(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master)
        self.count: int = 0

    def scan(self):
        for child in self.winfo_children():
            self._visit(child)

    def _visit(self, widget):
        self.count += 1
        for sub in widget.winfo_children():
            self._visit(sub)
"""
    py_path.write_text(src, encoding="utf-8")
    merged = merge_local_imports(
        ast.parse(src, filename=str(py_path)),
        filename=str(py_path),
        base_dir=tmp_path,
        compat=True,
    )
    tree = normalize_compat_ast(merged.tree)
    infer_compat_annotations(tree)
    card_cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Card")
    visit_fn = next(
        m for m in card_cls.body if isinstance(m, ast.FunctionDef) and m.name == "_visit"
    )
    ann = visit_fn.args.args[1].annotation
    assert ann is not None and ast.unparse(ann) == "mod_customtkinter__CTkBaseClass"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage133_multilevel_inheritance_infer_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s133_inherit",
        """
class Base:
    def __init__(self, tag: str) -> None:
        self.tag: str = tag
        self.kids: list[Base] = []

    def get_kids(self) -> list[Base]:
        return list(self.kids)

    def label(self) -> str:
        return self.tag

class Alt(Base):
    def __init__(self, tag: str) -> None:
        super().__init__(tag)

class Mid(Base):
    def __init__(self, tag: str) -> None:
        super().__init__(tag)

class Leaf(Mid):
    def __init__(self, tag: str) -> None:
        super().__init__(tag)
        self.seen: str = ""

    def walk(self):
        for ch in self.get_kids():
            self._collect(ch)

    def _collect(self, node):
        self.seen = self.seen + node.label() + ","
        for sub in node.get_kids():
            self._collect(sub)

def main() -> None:
    root: Leaf = Leaf("r")
    c1: Base = Base("a")
    c2: Base = Base("b")
    c1.kids.append(c2)
    root.kids.append(c1)
    root.walk()
    opt_leaf: Base | None = root
    opt_none: Base | None = None
    print(
        root.seen,
        isinstance(opt_leaf, Leaf),
        isinstance(opt_leaf, (Mid, Alt)),
        isinstance(opt_leaf, Alt),
        isinstance(opt_none, (Mid, Alt)),
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "a,b, True True False False"

    with pytest.raises(CompileTypeError):
        compile_to_asm(
            """
class A:
    def f(self, x):
        return x
""",
            filename="s133_strict.py",
            target="win64",
            compat=False,
        )


def test_stage133_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
class B:
    def __init__(self, v: int) -> None:
        self.v: int = v

    def items_list(self) -> list[B]:
        return [self]

class M(B):
    pass

class L(M):
    def run(self):
        acc: int = 0
        for x in self.items_list():
            acc += self._val(x)
        return acc

    def _val(self, item):
        return item.v

def main() -> None:
    obj: L = L(42)
    print(obj.run())
"""
    py_path = tmp_path / "s133_l64.py"
    out_path = tmp_path / "s133_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "_val" in emit_res.asm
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
