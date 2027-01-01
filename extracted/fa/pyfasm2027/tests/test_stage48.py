"""Stage 48 tests: Path.with_name(), homogeneous TupleType comprehensions, list-BinOp guard."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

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


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage48_strict_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Diff:
    key: str
    cols: int

DIFFS: tuple[Diff, Diff, Diff] = (
    Diff("easy", 9),
    Diff("med", 16),
    Diff("hard", 30),
)

def main() -> None:
    p1 = Path("dir/sub/game.py").with_name("save.json")
    p2 = Path("game.py").with_name("save.json")
    print(str(p1))
    print(str(p2))
    d = {x.key: x.cols for x in DIFFS}
    print(d["easy"], d["hard"])
    keys = [x.key for x in DIFFS if x.cols >= 16]
    print("|".join(keys))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s48_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0].replace("/", "\\") == "dir\\sub\\save.json"
    assert lines[1:] == [
        "save.json",
        "9 30",
        "med|hard",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage48_list_binop_widen_guard_win64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    n = 4
    samples = []
    for i in range(n):
        samples.append(i * 0.5)
    samples = [0.0] * n
    samples[1] = 2.5
    print(f"{sum(samples):.1f}")

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s48_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2.5"


def test_stage48_linux64_asm() -> None:
    src = """
from pathlib import Path

def main() -> None:
    p = Path("/tmp/app/main.py").with_name("cfg.json")
    xs: tuple[int, int, int] = (1, 2, 3)
    ys = [x * 10 for x in xs]
    print(str(p), sum(ys))
"""
    _, emit_res = compile_to_asm(
        src, filename="s48_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "with_name" in emit_res.asm
