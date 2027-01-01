"""Stage 71 tests: `--compat` static defunctionalization of callbacks and pure lambdas."""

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


def test_stage71_strict_still_rejects_lambda() -> None:
    src = """
def main() -> None:
    print(lambda x: x + 1)
"""
    with pytest.raises(UnsupportedFeatureError, match="Lambda"):
        compile_to_asm(src, filename="s71_strict.py", sdk_path=SDK_DIR, compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage71_compat_method_callbacks_and_lambdas_win64(tmp_path: Path) -> None:
    src = """
class Synth:
    def _eval(self, dur: float, fn) -> float:
        return fn(dur * 0.5, dur)

    def run(self) -> None:
        def base_fn(t: float, d: float) -> float:
            return t + d

        def double_fn(t: float, d: float) -> float:
            return base_fn(t, d) * 2.0

        print(self._eval(4.0, base_fn))
        print(self._eval(4.0, double_fn))
        print(self._eval(4.0, lambda t, d: t * 10.0 + d))
        print(self._eval(2.0, fn=lambda t, d: d - t))

def main() -> None:
    Synth().run()

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s71_synth", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "6.0",
        "12.0",
        "24.0",
        "1.0",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage71_compat_nested_void_callback_win64(tmp_path: Path) -> None:
    src = """
class Box:
    def __init__(self, v: int) -> None:
        self.v = v

class Builder:
    def build(self) -> int:
        def make_box(draw_fn):
            b = Box(0)
            draw_fn(b)
            return b

        def draw_a(b):
            b.v = 7

        def draw_b(b):
            b.v = 13

        return make_box(draw_a).v + make_box(draw_b).v

def main() -> None:
    print(Builder().build())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s71_void", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["20"]


def test_stage71_compat_callbacks_linux64_asm() -> None:
    src = """
class Audio:
    def _eval(self, x: float, fn) -> float:
        return fn(x)

    def run(self) -> float:
        def sq(v: float) -> float:
            return v * v
        return self._eval(3.0, sq) + self._eval(2.0, lambda v: v + 1.0)

def main() -> None:
    print(Audio().run())
"""
    _, emit_res = compile_to_asm(
        src, filename="s71_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=True
    )
    assert "format ELF64" in emit_res.asm
