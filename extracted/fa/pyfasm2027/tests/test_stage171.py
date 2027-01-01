"""Stage 171 tests: empty-list ctor infer & nested `Callable` arg annotation inference."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError
from pyfasmc.frontend.compat_callbacks import defunctionalize_callbacks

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
def test_stage171_empty_list_ctor_and_callable_nested_annot_win64(tmp_path: Path) -> None:
    import ast

    src = """
class Heading:
    def __init__(self, title: str, level: int) -> None:
        self.title: str = title
        self.level: int = level

def collect_headings(items: list[str]) -> list[Heading]:
    out = []
    for idx, txt in enumerate(items):
        clean = txt.strip()
        if len(clean) > 0:
            out.append(Heading(title=clean, level=idx + 1))
    return out

def main() -> None:
    hs = collect_headings([" A ", "", " B "])
    print(len(hs), hs[0].title, hs[1].level)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s171_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2 A 3"

    cb_src = """
from typing import Any, Callable

class Engine:
    def __init__(
        self,
        resolver: Callable[[int, int, str | None], Any] | None = None,
    ) -> None:
        self._resolver = resolver

def eval_with(flag: bool) -> Any:
    if flag:
        def resolver(rr, cc, s=None):
            return rr + cc
    else:
        def resolver(rr, cc, s=None):
            return 0
    _eng = Engine(resolver)
    return None
"""
    tree = ast.parse(cb_src)
    defunctionalize_callbacks(tree)
    resolvers = [
        nd for nd in ast.walk(tree) if isinstance(nd, ast.FunctionDef) and nd.name == "resolver"
    ]
    assert len(resolvers) == 2
    for fn in resolvers:
        anns = [ast.unparse(a.annotation) if a.annotation else None for a in fn.args.args]
        assert anns == ["int", "int", "str | None"]
        assert fn.returns is not None and ast.unparse(fn.returns) == "Any"


def test_stage171_strict_rejects_unannotated_nested_callable() -> None:
    src = """
from typing import Callable

class Eng:
    def __init__(self, cb: Callable[[int, int], int]) -> None:
        self._cb = cb

def main() -> None:
    def f(a, b):
        return a + b

    _e = Eng(f)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_nested_cb.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage171_linux64_cross_compile_empty_list_ctor(tmp_path: Path) -> None:
    src = """
class Item:
    def __init__(self, label: str, n: int) -> None:
        self.label: str = label
        self.n: int = n

def build_items(names: list[str]) -> int:
    xs = []
    for i, nm in enumerate(names):
        trimmed = nm.strip()
        if len(trimmed) > 0:
            xs.append(Item(label=trimmed, n=i))
    return len(xs)

def main() -> None:
    print(build_items(["x", "", "y"]))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s171_linux.py"
    elf = tmp_path / "s171_linux.elf"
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
