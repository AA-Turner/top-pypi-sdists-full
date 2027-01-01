"""Stage 15d tests: annotated __init__ fields and pygame-ce polymorphic API dispatch."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError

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
def test_e2e_init_annotated_fields_and_glow_cache_win64(tmp_path: Path) -> None:
    src = """
import pygame

class GlowCache:
    def __init__(self) -> None:
        self._cache: dict[str, pygame.Surface] = {}

    def get_circle_glow(
        self, color: tuple[int, int, int], radius: int, max_alpha: int = 95
    ) -> pygame.Surface:
        key = f"{color[0]}_{color[1]}_{color[2]}_{radius}_{max_alpha}"
        if key not in self._cache:
            size = radius * 2 + 2
            surf = pygame.Surface((size, size), pygame.SRCALPHA)
            center = size // 2
            pygame.draw.circle(surf, (*color, max_alpha), (center, center), radius)
            self._cache[key] = surf
        return self._cache[key]

GLOW_CACHE = GlowCache()

class Holder:
    def __init__(self) -> None:
        self.items: list[int] = []
        self.color: tuple[int, int, int] = (12, 34, 56)

def main() -> None:
    g1 = GLOW_CACHE.get_circle_glow((56, 232, 255), 10, 120)
    g2 = GLOW_CACHE.get_circle_glow((56, 232, 255), 10, 120)
    h = Holder()
    h.items.append(7)
    px = g1.get_at_rgba(11, 11)
    print(g1.width, g1.height, g2.width, px[0], px[3] > 0, len(h.items), h.color[1])

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s15d_glow", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "22 22 22 56 True 1 34\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_pygame_ce_polymorphic_api_win64(tmp_path: Path) -> None:
    src = """
import array
import pygame

def main() -> None:
    surf = pygame.Surface((64, 64), pygame.SRCALPHA)
    surf.fill((10, 20, 30))
    ov = pygame.Surface((12, 8))
    ov.fill((200, 100, 50, 255))

    pygame.draw.rect(surf, (255, 0, 0), pygame.Rect(4, 4, 16, 12), border_radius=3)
    pygame.draw.rect(surf, (0, 255, 0, 255), (28, 4, 16, 12), width=2, border_radius=2)
    pygame.draw.circle(surf, (255, 255, 0, 255), (20.5, 45.5), 6, width=0)
    pygame.draw.line(surf, (255, 0, 255), (0.0, 60.0), (15.0, 60.0), 2)
    pygame.draw.line(surf, (0, 255, 255, 255), (0, 56), (10, 56))
    pygame.draw.lines(surf, (255, 255, 255), True, [(40, 40), (50, 40), (50, 50)], 1)

    surf.blit(ov, (2.0, 20.0))
    rc = ov.get_rect(center=(32, 32))
    surf.blit(ov, rc)
    rr = ov.get_rect(right=50, centery=20)

    f = pygame.font.SysFont("Arial", 16, bold=True)
    f.set_bold(False)
    txt = f.render("NEO!", True, (255, 255, 255))

    buf = array.array("h")
    buf.append(0)
    buf.append(1200)
    snd = pygame.mixer.Sound(buffer=buf)

    print(surf.get_at(0, 0), surf.get_at(10, 10), surf.get_at(20, 45), surf.get_at(32, 32))
    print(rr.width, rr.height, rr.x, rr.y, rr.center, rr.collidepoint((45, 20)))
    print(txt.width > 0, txt.height > 0, len(snd.wav_data) > 44)

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s15d_pg", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "(10, 20, 30) (255, 0, 0) (255, 255, 0) (200, 100, 50)\n"
        "12 8 38 16 (44, 20) True\n"
        "True True True\n"
    )


def test_stage15d_rejections() -> None:
    with pytest.raises(CompileTypeError, match="Expected 'int', got 'str'"):
        compile_to_asm(
            'class A:\n    def __init__(self) -> None:\n        self.x: int = "bad"\n',
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError, match="Conflicting annotation"):
        compile_to_asm(
            "class A:\n"
            "    x: int\n"
            "    def __init__(self) -> None:\n"
            '        self.x: str = "a"\n',
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError, match="RGB 3-tuple or RGBA 4-tuple"):
        compile_to_asm(
            "import pygame\n"
            "def f() -> None:\n"
            "    s = pygame.Surface((8, 8))\n"
            "    s.fill((1, 2))\n",
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError, match="RGB 3-tuple"):
        compile_to_asm(
            "import pygame\n"
            "def f() -> None:\n"
            '    ft = pygame.font.SysFont("Arial", 12)\n'
            '    ft.render("x", True, (1, 2))\n',
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError, match=r"bytes or array\.array"):
        compile_to_asm(
            "import pygame\n"
            "def f() -> None:\n"
            "    pygame.mixer.Sound(buffer=123)\n",
            sdk_path=SDK_DIR,
        )


def test_pygame_helpers_tree_shaken_when_unused() -> None:
    src = (
        "def fib(n: int) -> int:\n"
        "    return n if n <= 1 else fib(n - 1) + fib(n - 2)\n"
        "print(fib(10))\n"
    )
    _, emit_res = compile_to_asm(src, filename="nopg.py", target="win64", sdk_path=SDK_DIR)
    assert "mod_pygame__" not in emit_res.asm


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage15d_headless_pygame_elf(tmp_path: Path) -> None:
    src = """
import pygame

class Box:
    def __init__(self) -> None:
        self.s: pygame.Surface = pygame.Surface((48, 48), pygame.SRCALPHA)

def main() -> None:
    b = Box()
    b.s.fill((0, 0, 100))
    pygame.draw.rect(b.s, (255, 0, 0, 255), (4, 4, 12, 12), width=0, border_radius=0)
    pygame.draw.circle(b.s, (0, 255, 0, 255), (30.2, 30.8), 5)
    ov = pygame.Surface((6, 6))
    ov.fill((200, 200, 0))
    rc = ov.get_rect(center=(20, 20))
    b.s.blit(ov, rc)
    print(b.s.get_at(6, 6), b.s.get_at(30, 30), b.s.get_at(20, 20), rc.collidepoint((20, 20)))

if __name__ == "__main__":
    main()
"""
    _, emit_res = compile_to_asm(
        src, filename="stage15d.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage15d_elf", source_map=emit_res.source_map, use_cache=False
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
        assert proc.stdout == "(255, 0, 0) (0, 255, 0) (200, 200, 0) True\n"
