"""Stage 61 tests: Optional dict/set keys and `--compat` `ast.Set` literal inference."""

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


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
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
    return res.assemble_result.output_path


def test_stage61_unhashable_optional_rejected() -> None:
    src = """
from typing import Optional

def main() -> None:
    d: dict[Optional[float], int] = {}
    print(len(d))
"""
    with pytest.raises(UnsupportedFeatureError, match="Unsupported dict key type"):
        compile_to_asm(src, filename="s61_bad.py", sdk_path=SDK_DIR, compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage61_optional_dict_and_set_keys_strict_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional

def main() -> None:
    cache: dict[tuple[int, Optional[str]], int] = {}
    cache[(1, None)] = 10
    cache[(1, "")] = 20
    cache[(1, "a")] = 30
    print(cache[(1, None)], cache[(1, "")], cache[(1, "a")])
    print((1, None) in cache, (1, "b") in cache)

    by_opt: dict[Optional[str], int] = {}
    by_opt[None] = 1
    by_opt[""] = 2
    by_opt["n"] = 3
    by_opt["on"] = 4
    print(by_opt[None], by_opt[""], by_opt["n"], by_opt["on"])

    seen: set[Optional[int]] = set()
    seen.add(None)
    seen.add(0)
    seen.add(1)
    other: set[Optional[int]] = set()
    other.add(0)
    other.add(2)
    diff = seen - other
    print(None in diff, 0 in diff, 1 in diff, 2 in (seen | other))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s61_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "10 20 30",
        "True False",
        "1 2 3 4",
        "True False True True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage61_compat_ast_set_param_win64(tmp_path: Path) -> None:
    src = """
class Ball:
    def __init__(self, ball_id: int) -> None:
        self.ball_id = ball_id

class Table:
    def is_clear(self, target: int, ignore_ids: set) -> bool:
        return target in ignore_ids

    def run(self) -> None:
        a = Ball(1)
        b = Ball(7)
        ignore = {a.ball_id, b.ball_id}
        print(
            self.is_clear(1, ignore),
            self.is_clear(3, ignore),
            self.is_clear(7, {a.ball_id, b.ball_id}),
        )

def main() -> None:
    Table().run()

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s61_compat_set", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["True False True"]


def test_stage61_optional_dict_key_linux64_asm() -> None:
    src = """
from typing import Optional

def main() -> None:
    cache: dict[tuple[int, Optional[str]], int] = {}
    cache[(2, None)] = 9
    cache[(2, "x")] = 11
    s: set[Optional[int]] = set()
    s.add(None)
    s.add(5)
    print(cache[(2, None)], None in s)
"""
    _, emit_res = compile_to_asm(
        src, filename="s61_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm
