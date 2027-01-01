"""Stage 16c tests: arkanoid parity, straight-alpha SRCALPHA, nested ternary, Win32 title."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError, PyFasmcError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
ARKANOID_PATH = Path(r"C:\proekts\0037\arkanoid.py")
ARKANOID_SRC = Path(r"C:\proekts\0037\src")
STUBS_DIR = ROOT / "examples" / "stubs"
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
def test_e2e_stage16c_syntax_and_types_win64(tmp_path: Path) -> None:
    src = """
import random
from typing import Optional

class AudioCfg:
    sample_rate: int
    channels: int

    def __init__(self, init_info: tuple[int, int, int]) -> None:
        self.sample_rate, _, self.channels = init_info

class Item:
    val: int

    def __init__(self, v: int) -> None:
        self.val = v

def make_items(n: int) -> list[Item]:
    items = []
    for i in range(n):
        items.append(Item(i * 10))
    return items

def span_sum(rng: tuple[float, float] = (2.5, 5.5)) -> float:
    return rng[0] + rng[1]

def pick_color(flag_a: bool, flag_b: bool) -> str:
    accent = "red" if flag_a else ("green" if flag_b else "cyan")
    return f"accent={accent}"

def opt_val(flag: bool, x: float) -> Optional[float]:
    res: Optional[float] = x if flag else None
    return res

def main() -> None:
    cfg = AudioCfg((44100, -16, 2))
    print(cfg.sample_rate, cfg.channels)

    pts = [(1, 2), (3, 4)]
    acc = 0
    for i, (tx, ty) in enumerate(pts):
        acc += i * 100 + tx * 10 + ty
    print(acc)

    tsum = 0
    for rx, ry in ((1, 2), (5, 6)):
        tsum += rx + ry
    print(tsum)

    print(span_sum(), span_sum((1.0, 2.0)))

    items = make_items(3)
    target = items[1]
    print(target in items, items[0] == target, items[0] != target)
    items.remove(target)
    print(len(items), items[1].val)

    print(min(9, 4, 7, 2), max(1, 8, 3, 5))
    print(min(2.5, 1.5, 3.5), max(2.5, 1.5, 3.5))

    print(pick_color(True, False), pick_color(False, True), pick_color(False, False))

    o1 = opt_val(True, 3.5)
    o2 = opt_val(False, 3.5)
    print(o1 is not None, o2 is None)

    print(2 in (1, 2, 3), 4 in (1, 2, 3), 4 not in (1, 2, 3))

    n0 = 0
    n1 = 999
    n2 = 1000
    n3 = 1234567
    n4 = -12345
    print(f"{n0:,}", f"{n1:,}", f"{n2:,}", f"{n3:,}", f"{n4:,}")

    random.seed(7)
    picked = random.choices(["a", "b"], weights=[0, 10], k=1)
    print(picked[0])

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s16c_syntax", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "44100 2\n"
        "146\n"
        "14\n"
        "8.0 3.0\n"
        "True False True\n"
        "2 20\n"
        "2 8\n"
        "1.5 3.5\n"
        "accent=red accent=green accent=cyan\n"
        "True True\n"
        "True False True\n"
        "0 999 1,000 1,234,567 -12,345\n"
        "b\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage16c_stdlib_and_straight_alpha_win64(tmp_path: Path) -> None:
    src = """
import json
from pathlib import Path
import pygame

def main() -> None:
    r = pygame.Rect(10, 20, 30, 40)
    print(r.topleft, r.topright, r.bottomleft, r.bottomright, r.size)
    print(r.centerx, r.centerx(), r.right, r.bottom)

    p = Path("sub/file.txt")
    print(p.name, p.name(), p.stem, p.suffix, len(p.resolve().raw) > 0)

    ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, 0, 12, 34, 1)
    print(ev.pos)

    data = json.loads('{"score": 42, "name": "NEO", "rate": 1.5, "ok": true}')
    print(
        data.get("score", 0),
        data.get("missing_i", 9),
        data.get("name", "x"),
        data.get("missing_s", "fb"),
        data.get("rate", 0.0),
        data.get("ok", False),
    )

    # Straight-alpha drawing on uninitialized SRCALPHA surface must preserve alpha.
    hl = pygame.Surface((16, 16), pygame.SRCALPHA)
    pygame.draw.rect(hl, (255, 255, 255, 65), hl.get_rect(), border_radius=0)
    print(hl.get_at_rgba(8, 8))

    circ = pygame.Surface((20, 20), pygame.SRCALPHA)
    pygame.draw.circle(circ, (200, 100, 50, 80), (10, 10), 6)
    print(circ.get_at_rgba(10, 10))

    grid = pygame.Surface((16, 16), pygame.SRCALPHA)
    pygame.draw.line(grid, (60, 90, 150, 18), (4, 0), (4, 15))
    print(grid.get_at_rgba(4, 8))

    # Blitting straight-alpha highlight over opaque black blends cleanly.
    bg = pygame.Surface((16, 16))
    bg.fill((0, 0, 0))
    bg.blit(hl, (0, 0))
    print(bg.get_at(8, 8))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s16c_stdlib", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "(10, 20) (40, 20) (10, 60) (40, 60) (30, 40)\n"
        "25 25 40 60\n"
        "file.txt file.txt file .txt True\n"
        "(12, 34)\n"
        "42 9 NEO fb 1.5 True\n"
        "(255, 255, 255, 65)\n"
        "(200, 100, 50, 80)\n"
        "(60, 90, 150, 18)\n"
        "(65, 65, 65)\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage16c_window_unicode_title_and_client_rect_win64(tmp_path: Path) -> None:
    import ctypes
    from ctypes import wintypes

    src = """
import pygame

def main() -> None:
    pygame.init()
    pygame.display.set_caption("Арканоид Тест")
    screen = pygame.display.set_mode((320, 240))
    canvas = pygame.Surface((320, 240))
    canvas.fill((12, 24, 48))
    screen.fill((10, 20, 30))
    screen.blit(canvas, (0, 0))
    pygame.display.flip()
    clock = pygame.time.Clock()
    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
        clock.tick(60)
    pygame.quit()

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s16c_win.py"
    exe_path = tmp_path / "s16c_win.exe"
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
    proc = subprocess.Popen([str(res.assemble_result.output_path)], cwd=str(tmp_path))
    user32 = ctypes.windll.user32
    found: list[tuple[int, str, int, int]] = []
    wndenum_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd: int, _lp: int) -> bool:
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value == proc.pid and user32.IsWindowVisible(hwnd):
            ln = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(ln + 1)
            user32.GetWindowTextW(hwnd, buf, ln + 1)
            rc = wintypes.RECT()
            user32.GetClientRect(hwnd, ctypes.byref(rc))
            found.append((hwnd, buf.value, rc.right - rc.left, rc.bottom - rc.top))
        return True

    try:
        for _ in range(20):
            time.sleep(0.1)
            found.clear()
            user32.EnumWindows(wndenum_type(cb), 0)
            if found:
                break
        assert found, "Window did not appear"
        hwnd, title, cw, ch = found[0]
        assert title == "Арканоид Тест"
        assert (cw, ch) == (320, 240)
        user32.PostMessageW(hwnd, 0x0010, 0, 0)
        assert proc.wait(timeout=3) == 0
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=3)


def test_stage16c_rejections() -> None:
    with pytest.raises(CompileTypeError, match="Incompatible ternary branches"):
        compile_to_asm('def f(c: bool) -> int:\n    x = 1 if c else "a"\n    return 0\n')

    with pytest.raises(PyFasmcError):
        compile_to_asm('def f() -> str:\n    x: float = 1.5\n    return f"{x:,}"\n')

    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm('def f() -> int:\n    for x in (1, "a"):\n        pass\n    return 0\n')

    with pytest.raises(PyFasmcError):
        compile_to_asm("def f() -> int:\n    return min(1)\n")

    with pytest.raises(PyFasmcError):
        compile_to_asm(
            'import json\ndef f() -> None:\n    d = json.loads("{}")\n    x = d.get("k", [])\n'
        )


@pytest.mark.skipif(not HAS_FASM, reason="FASM not available")
def test_stage16c_linux64_cross_assembly(tmp_path: Path) -> None:
    src = """
def pick(a: bool, b: bool) -> str:
    return "red" if a else ("green" if b else "cyan")

def main() -> None:
    n = 1234567
    s = 0
    for i, (x, y) in enumerate([(1, 2), (3, 4)]):
        s += i * 10 + x + y
    print(pick(False, True), f"{n:,}", min(9, 3, 5), s, 2 in (1, 2, 3))

if __name__ == "__main__":
    main()
"""
    _mod, emit = compile_to_asm(src, target="linux64", opt_level=2, sdk_path=SDK_DIR)
    elf_path = tmp_path / "s16c_linux64"
    driver = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    driver.assemble(emit.asm, elf_path, use_cache=False)
    assert elf_path.is_file()
    assert elf_path.read_bytes()[:4] == b"\x7fELF"

    if HAS_WSL:
        wsl_bin = _win_to_wsl(elf_path)
        proc = subprocess.run(
            ["wsl", "--", "sh", "-c", f"chmod +x '{wsl_bin}' && '{wsl_bin}'"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout == "green 1,234,567 3 20 True\n"


@pytest.mark.skipif(
    not (HAS_WIN64_FASM and ARKANOID_PATH.is_file() and ARKANOID_SRC.is_dir()),
    reason="Unmodified arkanoid.py project or Win64 FASM not available",
)
def test_stage16c_arkanoid_builds_standalone_win64(tmp_path: Path) -> None:
    exe_path = tmp_path / "arkanoid.exe"
    res = build_file(
        ARKANOID_PATH,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        lib_paths=(ARKANOID_SRC,),
        override_paths=(STUBS_DIR,),
    )
    assert res.assemble_result.output_path.is_file()
    assert len(res.dependencies) >= 18
    assert res.assemble_result.output_path.stat().st_size < 512 * 1024
