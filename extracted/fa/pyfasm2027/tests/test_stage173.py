"""Stage 173 tests: const `setattr` fix & 1-arg top-fn dict `.get()` with `fallback` def."""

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
def test_stage173_const_setattr_and_1arg_icon_registry_win64(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Para:
    def __init__(self, idx: int) -> None:
        self.toc_target_index: int = idx

class Buf:
    def __init__(self) -> None:
        self.val: int = 0

def _draw_save(b: Buf, s: int) -> None:
    b.val += s

_DRAWERS: dict[str, Callable[[Buf, int], None]] = {
    "save": _draw_save,
}

def _run(drawer: Callable[[Buf, int], None], b: Buf, s: int) -> None:
    drawer(b, s)

def render(name: str, s: int) -> int:
    b = Buf()
    drawer = _DRAWERS.get(name)
    if drawer is None:
        def fallback(bb: Buf, ss: int) -> None:
            bb.val += ss * 10
        drawer = fallback
    _run(drawer, b, s)
    return b.val

def main() -> None:
    p = Para(1)
    setattr(p, "toc_target_index", 42)
    print(p.toc_target_index, render("save", 3), render("missing", 4))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s173_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "42 3 40"


def test_stage173_strict_rejects_1arg_top_fn_dict() -> None:
    src = """
from typing import Callable

def _d(x: int) -> None:
    _v: int = x

D: dict[str, Callable[[int], None]] = {"k": _d}

def main() -> None:
    fn = D.get("k")
    if fn is not None:
        fn(1)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_1arg_dict.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage173_linux64_cross_compile_const_setattr_and_fallback(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Node:
    def __init__(self, target_idx: int) -> None:
        self.target_idx: int = target_idx

def _f1(n: Node, v: int) -> None:
    n.target_idx += v

_MAP: dict[str, Callable[[Node, int], None]] = {"f1": _f1}

def _call(fn: Callable[[Node, int], None], n: Node, v: int) -> None:
    fn(n, v)

def main() -> None:
    n = Node(0)
    setattr(n, "target_idx", 7)
    fn = _MAP.get("none")
    if fn is None:
        def fb(nd: Node, val: int) -> None:
            nd.target_idx += val * 5
        fn = fb
    _call(fn, n, 2)
    print(n.target_idx)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s173_linux.py"
    elf = tmp_path / "s173_linux.elf"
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
