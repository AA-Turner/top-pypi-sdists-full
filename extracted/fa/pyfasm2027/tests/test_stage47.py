"""Stage 47 tests: var-tuple const/param arity, list-vs-float widen bug, local bare ann."""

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


def test_var_tuple_rejected_in_strict_mode() -> None:
    src = """
from dataclasses import dataclass
from typing import Tuple

@dataclass(frozen=True)
class Level:
    name: str

LEVELS: Tuple[Level, ...] = (Level("a"), Level("b"))

def main() -> None:
    print(len(LEVELS))
"""
    with pytest.raises(UnsupportedFeatureError, match="Variable-length tuple"):
        compile_to_asm(src, filename="strict_vt.py", compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage47_compat_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass
from typing import Tuple

@dataclass(frozen=True)
class Level:
    name: str
    cols: int

LEVELS: Tuple[Level, ...] = (
    Level("easy", 9),
    Level("hard", 30),
)

class Synth:
    @staticmethod
    def chord(freqs: tuple[float, ...], gain: float) -> float:
        return sum(freqs) * gain

def synth_samples(n: int) -> float:
    samples = []
    for i in range(n):
        samples.append(i * 0.5)
    samples = [s * 2.0 for s in samples]
    return sum(samples)

def pick_label(flag: bool) -> str:
    label: str
    try:
        if flag:
            label = "yes"
        else:
            label = "no"
    except ValueError:
        label = "err"
    return label

def main() -> None:
    print(LEVELS[0].name, LEVELS[1].cols, len(LEVELS))
    s = Synth()
    print(f"{s.chord((1.0, 2.0, 3.0), 0.5):.1f}")
    print(f"{synth_samples(4):.1f}")
    print(pick_label(True), pick_label(False))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s47_win64", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "easy 30 2",
        "3.0",
        "6.0",
        "yes no",
    ]
