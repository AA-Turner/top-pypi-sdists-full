"""Stage 172 tests: `Any` dict comprehension key inference & nested Callable lambda lift."""

from __future__ import annotations

import ast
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
def test_stage172_any_dictcomp_key_infer_and_lambda_lift_win64(tmp_path: Path) -> None:
    src = """
from typing import Any

class Para:
    def __init__(self, toc_target_index: int) -> None:
        self.toc_target_index: int = toc_target_index

def lookup_entries(entries: list[dict[str, Any]], p: Para) -> str:
    target_map = {e["idx"]: e for e in entries}
    t_idx = getattr(p, "toc_target_index", None)
    if t_idx is not None and t_idx in target_map:
        hit = target_map[t_idx]
        return str(hit["title"])
    return "miss"

def main() -> None:
    es: list[dict[str, Any]] = [
        {"idx": 1, "title": "Intro"},
        {"idx": 5, "title": "Body"},
    ]
    print(lookup_entries(es, Para(5)), lookup_entries(es, Para(9)))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s172_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Body miss"

    lam_src = """
from typing import Any, Callable

class Engine:
    def __init__(
        self,
        cb: Callable[[int, int, str | None], Any] | None = None,
    ) -> None:
        self._cb = cb

def outer(default_name: str) -> None:
    def inner(r: int, c: int, s: str | None = None) -> Any:
        _e = Engine(lambda rr, cc, ss=None: inner(rr, cc, ss or default_name))
        return None
"""
    tree = ast.parse(lam_src)
    defunctionalize_callbacks(tree)
    assert not any(isinstance(nd, ast.Lambda) for nd in ast.walk(tree))
    hoisted = [
        nd for nd in ast.walk(tree) if isinstance(nd, ast.FunctionDef) and nd.name == "_lam_cb_1"
    ]
    assert len(hoisted) == 1
    anns = [ast.unparse(a.annotation) if a.annotation else None for a in hoisted[0].args.args]
    assert anns == ["int", "int", "str | None"]


def test_stage172_strict_rejects_any_dictcomp_key_and_callable_lambda() -> None:
    src = """
def f(xs: list[int]) -> None:
    _d = {x: (lambda y: y)(x) for x in xs}
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_dc_lam.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage172_linux64_cross_compile_any_dictcomp_key(tmp_path: Path) -> None:
    src = """
from typing import Any

class Entry:
    def __init__(self, element_index: int) -> None:
        self.element_index: int = element_index

def find_title(rows: list[dict[str, Any]], el: Entry) -> str:
    by_idx = {r["element_index"]: r for r in rows}
    k = getattr(el, "element_index", None)
    if k is not None and k in by_idx:
        return str(by_idx[k]["name"])
    return ""

def main() -> None:
    print(find_title([{"element_index": 3, "name": "Ch1"}], Entry(3)))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s172_linux.py"
    elf = tmp_path / "s172_linux.elf"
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
