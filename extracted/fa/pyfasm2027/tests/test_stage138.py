"""Stage 138 tests: static hasattr(), Optional getattr(x, a, default), dead-branch short-circuit."""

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
def test_stage138_hasattr_and_optional_getattr_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s138_attr",
        """
class Node:
    def __init__(self, name: str, parent: Node | None = None) -> None:
        self.name: str = name
        self.parent: Node | None = parent

    def ping(self) -> int:
        return len(self.name)

def climb(start: Node | None) -> str:
    names: list[str] = []
    curr: Node | None = start
    while curr is not None:
        if hasattr(curr, "_ghost_canvas") and curr._ghost_canvas:
            curr._ghost_canvas.explode()
        if hasattr(curr, "name"):
            names.append(curr.name)
        curr = getattr(curr, "parent", None)
    return ">".join(names)

def main() -> None:
    root = Node("root")
    child = Node("child", root)
    none_n: Node | None = None
    print(
        hasattr(root, "name"),
        hasattr(root, "ping"),
        hasattr(root, "nope"),
        hasattr(none_n, "name"),
        climb(child),
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "True True False False child>root"


def test_stage138_strict_rejects_hasattr() -> None:
    with pytest.raises(CompileTypeError, match="hasattr"):
        compile_to_asm(
            """
class X:
    v: int

    def __init__(self) -> None:
        self.v = 1

def main() -> None:
    print(hasattr(X(), "v"))
""",
            filename="s138_strict.py",
            target="win64",
            compat=False,
        )


def test_stage138_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
class Item:
    def __init__(self, nxt: Item | None = None) -> None:
        self.nxt: Item | None = nxt

def main() -> None:
    a = Item(None)
    b = Item(a)
    cur: Item | None = b
    steps: int = 0
    while cur is not None:
        if hasattr(cur, "_missing") and cur._missing:
            cur._missing.bad()
        steps += 1
        cur = getattr(cur, "nxt", None)
    print(steps, hasattr(a, "nxt"), hasattr(a, "zzz"))
"""
    py_path = tmp_path / "s138_l64.py"
    out_path = tmp_path / "s138_l64"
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
