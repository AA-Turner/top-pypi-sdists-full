"""Stage 9 tests: FASM SDK numpy_fast.inc (SSE2) and pygame_win64.inc (GDI32/USER32)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
NUMPY_DEMO = ROOT / "examples" / "numpy_demo.py"
PYGAME_DEMO = ROOT / "examples" / "pygame_demo.py"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _has_wsl() -> bool:
    if os.name != "nt" or shutil.which("wsl") is None:
        return False
    try:
        r = subprocess.run(["wsl", "--", "sh", "-c", "true"], timeout=15, check=False)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


HAS_WSL = _has_wsl()


def _win_to_wsl(path: Path) -> str:
    posix = path.resolve().as_posix()
    drive, rest = posix.split(":", 1)
    return f"/mnt/{drive.lower()}{rest}"


def _build_and_run_win64(
    tmp_path: Path, name: str, src: str
) -> tuple[subprocess.CompletedProcess[str], str]:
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
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return proc, res.emit_result.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_numpy_sse2_vector_and_matrix_ops(tmp_path: Path) -> None:
    src = """
import numpy as np

def main() -> None:
    a: np.NdArray = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    b: np.NdArray = np.ones(5)
    z: np.NdArray = np.zeros(3)
    ar: np.NdArray = np.arange(0.0, 4.0, 1.0)
    ls: np.NdArray = np.linspace(0.0, 10.0, 5)
    c: np.NdArray = np.add(a, b)
    d: np.NdArray = np.sub(c, b)
    e: np.NdArray = np.mul(a, c)
    f: np.NdArray = np.div(e, c)
    sc: np.NdArray = a.scale(2.0)
    print(c, d, f, sc)
    print(z, ar, ls)
    print(np.sum(a), np.mean(a), np.min(a), np.max(a), np.dot(a, c))
    print(np.norm(np.array([3.0, 4.0])), a.get(-1), a.size())
    print(a.tolist())
    m: np.NdArray = np.zeros2d(2, 3)
    m.set2(0, 0, 1.0)
    m.set2(0, 1, 2.0)
    m.set2(0, 2, 3.0)
    m.set2(1, 0, 4.0)
    m.set2(1, 1, 5.0)
    m.set2(1, 2, 6.0)
    mt: np.NdArray = np.transpose(m)
    prod: np.NdArray = np.matmul(m, mt)
    print(mt.rows(), mt.cols(), prod.get2(0, 0), prod.get2(0, 1), prod.get2(1, 0), prod.get2(1, 1))
    id3: np.NdArray = np.eye(3)
    print(np.sum(id3), id3.get2(1, 1), id3.get2(0, 2))

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "np9", src)
    assert proc.returncode == 0, proc.stderr
    assert "numpy_fast.inc" in asm
    assert "pygame_win64.inc" not in asm
    assert proc.stdout == (
        "[2.0, 3.0, 4.0, 5.0, 6.0] [1.0, 2.0, 3.0, 4.0, 5.0] "
        "[1.0, 2.0, 3.0, 4.0, 5.0] [2.0, 4.0, 6.0, 8.0, 10.0]\n"
        "[0.0, 0.0, 0.0] [0.0, 1.0, 2.0, 3.0] [0.0, 2.5, 5.0, 7.5, 10.0]\n"
        "15.0 3.0 1.0 5.0 70.0\n"
        "5.0 5.0 5\n"
        "[1.0, 2.0, 3.0, 4.0, 5.0]\n"
        "3 2 14.0 32.0 32.0 77.0\n"
        "3.0 1.0 0.0\n"
    )

    # Also verify examples/numpy_demo.py runs cleanly.
    demo_res = build_file(
        NUMPY_DEMO,
        tmp_path / "numpy_demo.exe",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    demo_proc = subprocess.run(
        [str(demo_res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "mm: 14.0 32.0 32.0 77.0" in demo_proc.stdout


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_pygame_surface_rendering_and_gui_demo(tmp_path: Path) -> None:
    src = """
import pygame

def main() -> None:
    s: pygame.Surface = pygame.create_surface(64, 48)
    s.fill(10, 20, 30)
    print(s.get_at(0, 0))
    s.set_at(5, 6, 200, 100, 50)
    print(s.get_at(5, 6), s.get_at(100, 100))
    pygame.draw_rect(s, 10, 10, 20, 15, 255, 0, 128)
    print(s.get_at(15, 15), s.get_at(9, 15), s.get_at(30, 15))
    pygame.draw_circle(s, 45, 25, 8, 12, 234, 56)
    print(s.get_at(45, 25), s.get_at(45, 10))
    pygame.draw_line(s, 0, 0, 10, 10, 100, 150, 200)
    print(s.get_at(3, 3), s.get_at(10, 10))

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "pg9", src)
    assert proc.returncode == 0, proc.stderr
    assert "pygame_win64.inc" in asm
    assert "numpy_fast.inc" not in asm
    assert proc.stdout == (
        "(10, 20, 30)\n"
        "(200, 100, 50) (0, 0, 0)\n"
        "(255, 0, 128) (10, 20, 30) (10, 20, 30)\n"
        "(12, 234, 56) (10, 20, 30)\n"
        "(100, 150, 200) (100, 150, 200)\n"
    )

    # Assemble full interactive Win32 pygame_demo.py and verify PE64 + imports.
    res = build_file(
        PYGAME_DEMO,
        tmp_path / "pygame_demo.exe",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    demo_asm = res.emit_result.asm
    assert "pygame_win64.inc" in demo_asm
    assert "USER32.DLL" in demo_asm
    assert "GDI32.DLL" in demo_asm
    assert "StretchDIBits" in demo_asm
    assert res.assemble_result.output_path.read_bytes()[:2] == b"MZ"


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage9_numpy_and_headless_pygame(tmp_path: Path) -> None:
    src = (
        "import numpy as np\n"
        "import pygame\n"
        "def main() -> None:\n"
        "    a: np.NdArray = np.array([1.0, 2.0, 3.0, 4.0, 5.0])\n"
        "    b: np.NdArray = np.ones(5)\n"
        "    c: np.NdArray = np.add(a, b)\n"
        "    print(np.sum(a), np.dot(a, c), np.norm(np.array([3.0, 4.0])))\n"
        "    m: np.NdArray = np.zeros2d(2, 2)\n"
        "    m.set2(0, 0, 1.0)\n"
        "    m.set2(0, 1, 2.0)\n"
        "    m.set2(1, 0, 3.0)\n"
        "    m.set2(1, 1, 4.0)\n"
        "    p: np.NdArray = np.matmul(m, np.transpose(m))\n"
        "    print(p.get2(0, 0), p.get2(0, 1), p.get2(1, 1))\n"
        "    s: pygame.Surface = pygame.create_surface(32, 32)\n"
        "    s.fill(1, 2, 3)\n"
        "    s.rect(4, 4, 10, 10, 200, 100, 50)\n"
        "    s.circle(20, 20, 5, 10, 20, 30)\n"
        "    s.line(0, 0, 3, 3, 9, 8, 7)\n"
        "    print(s.get_at(31, 31), s.get_at(6, 6), s.get_at(20, 20), s.get_at(2, 2))\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    _, emit_res = compile_to_asm(
        src, filename="stage9.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage9_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2

    if HAS_WSL:
        wsl_bin = _win_to_wsl(res.output_path)
        proc = subprocess.run(
            ["wsl", "--", "sh", "-c", f"chmod +x '{wsl_bin}' && '{wsl_bin}'"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout == (
            "15.0 70.0 5.0\n"
            "5.0 11.0 25.0\n"
            "(1, 2, 3) (200, 100, 50) (10, 20, 30) (9, 8, 7)\n"
        )


def test_pygame_window_rejected_on_linux64() -> None:
    with pytest.raises(UnsupportedFeatureError, match="only available on target win64"):
        compile_to_asm(
            "import pygame\nwin: pygame.Window = pygame.set_mode(320, 240)\n",
            target="linux64",
            sdk_path=SDK_DIR,
        )
