"""Stage 12 tests: abspath, asin, PRNG, array, alpha blit, rounded/stroked draw, GDI fonts."""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _has_wsl() -> bool:
    if os.name != "nt" or shutil.which("wsl") is None:
        return False
    try:
        r = subprocess.run(
            ["wsl", "--", "sh", "-c", "true"],
            capture_output=True,
            timeout=5,
            check=False,
        )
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
def test_e2e_stage12a_abspath_asin_rng_and_array(tmp_path: Path) -> None:
    target = tmp_path / "sub" / "hello.txt"
    src = f"""
import array
import math
import os.path as osp
import random

def main() -> None:
    ap: str = osp.abspath("foo/../bar.txt")
    print(ap.endswith("bar.txt"), ".." not in ap)
    p2: str = osp.abspath({str(target)!r})
    print(p2 == {str(target)!r})
    print(f"{{math.asin(0.5):.6f}}|{{math.acos(0.5):.6f}}|{{math.tau:.6f}}")
    try:
        bad: float = math.asin(2.0)
        print(bad)
    except ValueError:
        print("asin_domain_ok")

    random.seed(12345)
    a1: int = random.randint(10, 50)
    f1: float = random.random()
    u1: float = random.uniform(-2.0, 3.0)
    cs: list[str] = random.choices(["a", "b", "c"], [0.0, 1.0, 0.0], 3)
    random.seed(12345)
    a2: int = random.randint(10, 50)
    f2: float = random.random()
    print(a1 == a2, f1 == f2, 10 <= a1 <= 50, 0.0 <= f1 < 1.0, -2.0 <= u1 < 3.0, cs)

    buf: array.Array = array.array("h")
    buf.append(0)
    buf.append(1000)
    buf.append(-1000)
    raw: bytes = buf.tobytes()
    print(len(buf), buf[1], len(raw), raw.hex())

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "s12a", src)
    assert proc.returncode == 0, proc.stderr
    assert "GetFullPathNameW" in asm
    assert "pygame_win64.inc" not in asm
    assert "WINMM.DLL" not in asm
    assert proc.stdout == (
        "True True\n"
        "True\n"
        f"{math.asin(0.5):.6f}|{math.acos(0.5):.6f}|{math.tau:.6f}\n"
        "asin_domain_ok\n"
        "True True True True True ['b', 'b', 'b']\n"
        "3 1000 6 0000e80318fc\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage12b_pygame_alpha_shapes_rect_font_clock_wav(tmp_path: Path) -> None:
    src = """
import array
import pygame

def main() -> None:
    r1: pygame.Rect = pygame.Rect(10, 20, 30, 40)
    r2: pygame.Rect = pygame.Rect(25, 35, 10, 10)
    print(r1.centerx(), r1.centery(), r1.collidepoint(15, 25), r1.colliderect(r2))
    r3: pygame.Rect = r1.inflate(10, 20).move(5, -5)
    print(r3.x, r3.y, r3.w, r3.h)

    dst: pygame.Surface = pygame.create_surface(64, 64)
    dst.fill(0, 0, 200)
    overlay: pygame.Surface = pygame.create_surface(20, 20)
    overlay.fill_rgba(255, 0, 0, 128)
    dst.blit(overlay, 10, 10)
    px: tuple[int, int, int] = dst.get_at(15, 15)
    print(px[0] > 100 and px[0] < 150, px[1] == 0, px[2] > 80 and px[2] < 120)

    # Rounded filled rect: corner (0,0) of rect stays blue, interior turns green.
    dst.rect_ex(30, 30, 24, 24, 0, 255, 0, 255, 0, 8)
    print(dst.get_at(30, 30), dst.get_at(42, 42))

    # Stroked rect: center stays green, border turns white.
    dst.rect_ex(30, 30, 24, 24, 255, 255, 255, 255, 2, 0)
    print(dst.get_at(30, 30), dst.get_at(42, 42))

    # Stroked circle: center stays blue, rim turns yellow.
    dst.fill(0, 0, 200)
    dst.circle_ex(32, 32, 10, 255, 255, 0, 255, 2)
    print(dst.get_at(32, 32), dst.get_at(42, 32))

    # Polyline.
    dst.lines([(0, 0), (10, 0), (10, 10)], 255, 0, 255)
    print(dst.get_at(5, 0), dst.get_at(10, 5))

    # Anti-aliased Unicode Cyrillic text via GDI32 (zero SDL2_ttf).
    font: pygame.Font = pygame.Font("Arial", 22, True)
    ts: pygame.Surface = font.render("Привет NEO!", 255, 255, 255)
    print(ts.width > 40, ts.height > 12)
    has_ink: bool = False
    yy: int = 0
    while yy < ts.height and not has_ink:
        xx: int = 0
        while xx < ts.width:
            rgba: tuple[int, int, int, int] = ts.get_at_rgba(xx, yy)
            if rgba[3] > 64:
                has_ink = True
                break
            xx += 1
        yy += 1
    print(has_ink)

    # Frame pacer & RIFF/WAVE PCM16 header.
    clk: pygame.Clock = pygame.Clock()
    ms: float = clk.tick(60)
    print(ms >= 0.0)
    pcm: array.Array = array.array("h")
    pcm.append(0)
    pcm.append(12000)
    wav: bytes = pygame.build_wav_pcm16(pcm.tobytes(), 44100, 1)
    print(len(wav), wav.startswith(b"RIFF"), b"WAVEfmt " in wav)

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "s12b", src)
    assert proc.returncode == 0, proc.stderr
    assert "pygame_win64.inc" in asm
    assert "GDI32.DLL" in asm
    assert "CreateFontW" in asm
    assert "TextOutW" in asm
    assert "MultiByteToWideChar" in asm
    assert "WINMM.DLL" in asm
    assert "PlaySoundA" in asm
    assert proc.stdout == (
        "25 40 True True\n"
        "10 5 40 60\n"
        "True True True\n"
        "(0, 0, 200) (0, 255, 0)\n"
        "(255, 255, 255) (0, 255, 0)\n"
        "(0, 0, 200) (255, 255, 0)\n"
        "(255, 0, 255) (255, 0, 255)\n"
        "True True\n"
        "True\n"
        "True\n"
        "48 True True\n"
    )


def test_tree_shaking_stage12() -> None:
    _, fib_res = compile_to_asm(
        "def fib(n: int) -> int:\n    return n if n < 2 else fib(n - 1) + fib(n - 2)\n"
        "print(fib(10))\n",
        filename="fib12.py",
        target="win64",
        sdk_path=SDK_DIR,
    )
    for sym in (
        "_rt_os_abspath",
        "_rt_rng_state",
        "_pg_ev_q",
        "_rt_pg_blit",
        "_rt_pg_render_text",
        "WINMM.DLL",
        "GDI32.DLL",
        "PlaySoundA",
    ):
        assert sym not in fib_res.asm


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage12_elf_and_optional_wsl(tmp_path: Path) -> None:
    src = (
        "import array\n"
        "import math\n"
        "import os.path as osp\n"
        "import pygame\n"
        "import random\n"
        "def main() -> None:\n"
        "    print(osp.abspath('a/../b.txt').endswith('/b.txt'))\n"
        "    print(f'{math.asin(0.5):.4f}')\n"
        "    random.seed(7)\n"
        "    print(1 <= random.randint(1, 5) <= 5)\n"
        "    buf: array.Array = array.array('h')\n"
        "    buf.append(1000)\n"
        "    print(buf.tobytes().hex())\n"
        "    dst: pygame.Surface = pygame.create_surface(32, 32)\n"
        "    dst.fill(0, 0, 200)\n"
        "    ov: pygame.Surface = pygame.create_surface(10, 10)\n"
        "    ov.fill_rgba(255, 0, 0, 128)\n"
        "    dst.blit(ov, 5, 5)\n"
        "    dst.rect_ex(20, 20, 8, 8, 0, 255, 0, 255, 2, 0)\n"
        "    print(dst.get_at(20, 20), dst.get_at(24, 24))\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    _, emit_res = compile_to_asm(
        src, filename="stage12.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage12_elf", source_map=emit_res.source_map, use_cache=False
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
            "True\n"
            f"{math.asin(0.5):.4f}\n"
            "True\n"
            "e803\n"
            "(0, 255, 0) (0, 0, 200)\n"
        )
