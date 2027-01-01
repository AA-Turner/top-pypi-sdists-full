"""Stage 62 tests: `compat_infer._Rec` nested records and `--compat` step-slice assignment."""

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


def test_stage62_strict_rejects_aug_slice_assign() -> None:
    src = """
def main() -> None:
    xs: list[int] = [0, 0, 0, 0]
    xs[0::2] += [1, 2]
    print(xs)
"""
    with pytest.raises(
        UnsupportedFeatureError, match="Augmented slice assignment is not supported"
    ):
        compile_to_asm(src, filename="s62_strict.py", sdk_path=SDK_DIR, compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage62_compat_nested_dict_record_inference_win64(tmp_path: Path) -> None:
    src = """
BALL_SPECS = {
    "white": {"value": 0, "name": "Cue", "color": (244, 244, 238)},
    "red": {"value": 1, "name": "Red", "color": (204, 28, 36)},
    "black": {"value": 7, "name": "Black", "color": (28, 30, 36)},
}

THEMES = {
    "dark": {"name": "Dark", "bg": (13, 19, 33)},
    "light": {"name": "Light", "bg": (240, 244, 250)},
}

class Ball:
    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.value = BALL_SPECS[kind]["value"]
        self.color = BALL_SPECS[kind]["color"]
        self.name = BALL_SPECS[kind]["name"]

def main() -> None:
    b = Ball("red")
    print(b.value, b.name, b.color[0], b.color[1], b.color[2])
    total = 0
    for _k, spec in BALL_SPECS.items():
        total += spec["value"]
    print(total)
    th = THEMES["dark"]
    print(th["name"], th["bg"][0], th["bg"][1], th["bg"][2])

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s62_rec", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "1 Red 204 28 36",
        "8",
        "Dark 13 19 33",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage62_step_slice_assign_compat_win64(tmp_path: Path) -> None:
    src = """
import array

def main() -> None:
    mono = array.array("h", [10, 20, 30])
    ch = 2
    interleaved = array.array("h", [0] * (len(mono) * ch))
    for offset in range(ch):
        interleaved[offset::ch] = mono
    print(
        interleaved[0],
        interleaved[1],
        interleaved[2],
        interleaved[3],
        interleaved[4],
        interleaved[5],
    )

    xs = [0, 0, 0, 0, 0, 0]
    xs[1::2] = [7, 8, 9]
    xs[::2] = [1, 2, 3]
    print(xs)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s62_slice", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "10 10 20 20 30 30",
        "[1, 7, 2, 8, 3, 9]",
    ]


def test_stage62_linux64_asm() -> None:
    src = """
SPECS = {
    "a": {"v": 2, "c": (1, 2, 3)},
    "b": {"v": 5, "c": (4, 5, 6)},
}

def main() -> None:
    xs = [0, 0, 0, 0]
    xs[::2] = [3, 4]
    print(SPECS["b"]["v"], xs[2])
"""
    _, emit_res = compile_to_asm(
        src, filename="s62_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
