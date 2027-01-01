"""Stage 38 tests: Random.choice, dict(), set.clear(), and tuple(... for a, b in zip(...))."""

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
def test_stage38_features_win64(tmp_path: Path) -> None:
    src = """
import random

def lerp(a: int, b: int, t: float) -> float:
    return a + (b - a) * t

def main() -> None:
    rng = random.Random(7)
    colors: list[tuple[int, int, int]] = [(10, 20, 30), (40, 50, 60)]
    pick = rng.choice(colors)
    print("rc", pick == colors[0] or pick == colors[1])

    pairs: list[tuple[str, str]] = [("easy", "Easy"), ("hard", "Hard")]
    d = dict(pairs)
    d2 = dict(d)
    d_empty: dict[str, int] = dict()
    print("dict", d.get("easy", "?"), d2.get("hard", "?"), len(d_empty))

    seen: set[str] = {"a", "b"}
    seen.clear()
    print("set", len(seen), "a" in seen)

    base: tuple[int, int, int] = (100, 150, 200)
    hov: tuple[int, int, int] = (200, 250, 100)
    blended = tuple(int(lerp(a, b, 0.5)) for a, b in zip(base, hov))
    print("zip", blended[0], blended[1], blended[2])

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s38_win64", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "rc True",
        "dict Easy Hard 0",
        "set 0 False",
        "zip 150 200 150",
    ]


def test_stage38_linux64() -> None:
    src = """
def main() -> None:
    pairs: list[tuple[str, int]] = [("x", 1), ("y", 2)]
    d = dict(pairs)
    s: set[int] = {1, 2}
    s.clear()
    t1: tuple[int, int] = (2, 4)
    t2: tuple[int, int] = (10, 20)
    t3 = tuple(a + b for a, b in zip(t1, t2))
    print(d.get("y", 0), len(s), t3[0], t3[1])
"""
    _, emit_res = compile_to_asm(
        src, filename="s38_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "main" in emit_res.asm
