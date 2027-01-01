"""Stage 18b tests: numpy out=, math.pow(x, 0), matplotlib, customtkinter, and Main240.py."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
MAIN240_PATH = Path(r"C:\proekts\0037\Main240.py")
SRC_DIR = Path(r"C:\proekts\0037\src")
STUBS_DIR = ROOT / "examples" / "stubs"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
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
def test_e2e_stage18b_numpy_out_and_math_pow_win64(tmp_path: Path) -> None:
    src = """
import math
import numpy as np

def main() -> None:
    print(math.pow(10.0, 0.0), math.pow(1.0, 7.0), math.pow(10.0, -1.0))
    t: np.NdArray = np.linspace(-1.0, 1.0, 5, dtype=np.float64)
    x: np.NdArray = np.zeros_like(t)
    y: np.NdArray = np.zeros_like(t)
    np.mul_scalar_out(2.0, t, x)
    np.add_scalar_out(x, 1.0, x)
    np.mul_out(x, x, y)
    print(int(x[0]), int(x[2]), int(x[4]), int(y[4]))
    z: np.NdArray = np.multiply(x, x)
    print(int(np.min(z)), int(np.max(z)))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run_win64(tmp_path, "s18b_np", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "1.0 1.0 0.1",
        "-1 1 3 9",
        "0 9",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage18b_matplotlib_render_surface_win64(tmp_path: Path) -> None:
    src = """
import numpy as np
from matplotlib.figure import Figure

def main() -> None:
    fig = Figure(figsize=(4.0, 3.0), dpi=100)
    fig.set_facecolor("#0B1120")
    ax = fig.add_subplot(111)
    ax.set_facecolor("#111827")
    xs = np.linspace(-2.0, 2.0, 41, dtype=np.float64)
    ys = np.multiply(xs, xs)
    ln = ax.plot_arr(xs, ys, linewidth=2.0, label="f(x)")
    ln.set_color("#3B82F6")
    ax.set_xlim(-2.0, 2.0)
    ax.set_ylim(-0.5, 4.5)
    ax.set_title("x²")
    s = fig.render_to_surface(320, 220)
    bg = s.get_at(2, 2)
    plot_bg = s.get_at(100, 100)
    print(s.width, s.height, bg[0], bg[1], bg[2], plot_bg[0], plot_bg[1], plot_bg[2])

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run_win64(tmp_path, "s18b_mpl", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "320 220 11 17 32 17 24 39"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage18b_customtkinter_and_compat_gui_win64(tmp_path: Path) -> None:
    src = """
from typing import Final, Literal
import customtkinter as ctk

Mode = Literal["dark", "light"]
_PAD: Final[int] = 8

class MiniApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self._mode: Mode = "dark"
        self.count: int = 0
        self._v = ctk.StringVar(value="init")
        btn = ctk.CTkButton(self, text="Go", command=self._inc, fg_color="#2563EB")
        btn.grid(row=0, column=0, padx=_PAD, pady=4)
        self.protocol("WM_DELETE_WINDOW", self.destroy)

    def _inc(self) -> None:
        self.count += 1
        self._v.set(f"{1.25:.6g}")

def main() -> None:
    app = MiniApp()
    app._dispatch_cb(1, "")
    print(app.count, app._v.get(), complex(2.0, -3.0).imag)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run_win64(tmp_path, "s18b_ctk", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 1.25 -3.0"


@pytest.mark.skipif(not HAS_FASM, reason="FASM not available")
def test_stage18b_linux64_cross_assembly_headless(tmp_path: Path) -> None:
    src = """
import math
import numpy as np

def main() -> None:
    xs = np.linspace(-1.0, 1.0, 5, dtype=np.float64)
    ys = np.zeros_like(xs)
    np.mul_scalar_out(3.0, xs, ys)
    print(math.pow(10.0, 0.0), int(ys[4]))
"""
    _ir, em = compile_to_asm(src, target="linux64", opt_level=2, sdk_path=SDK_DIR)
    driver = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    out_bin = tmp_path / "s18b.elf"
    driver.assemble(em.asm, out_bin, use_cache=False)
    assert out_bin.is_file() and out_bin.read_bytes()[:4] == b"\x7fELF"


@pytest.mark.skipif(
    not (HAS_WIN64_FASM and MAIN240_PATH.is_file()),
    reason="Win64 FASM or C:\\proekts\\0037\\Main240.py not available",
)
def test_build_main240_standalone_under_512kib(tmp_path: Path) -> None:
    exe = tmp_path / "Main240.exe"
    res = build_file(
        MAIN240_PATH,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        lib_paths=[SRC_DIR] if SRC_DIR.is_dir() else [],
        override_paths=[STUBS_DIR] if STUBS_DIR.is_dir() else [],
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size < 512 * 1024
