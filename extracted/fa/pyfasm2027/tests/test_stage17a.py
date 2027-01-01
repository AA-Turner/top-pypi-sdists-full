"""Stage 17a tests: minigame1 parity, --compat rewrites, os/pathlib/stderr, pygame draw/scale."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
MINIGAME1_PATH = Path(r"C:\proekts\0037\minigame1.py")
MINIGAME1_SRC = Path(r"C:\proekts\0037\src")
STUBS_DIR = ROOT / "examples" / "stubs"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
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
        compat=compat,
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
def test_e2e_stage17a_core_and_stdlib_win64(tmp_path: Path) -> None:
    src = """
import json
import os
import random
import sys
from pathlib import Path
from typing import Optional

def pick_score(x: Optional[int]) -> int:
    return 99 if x is None else x

def main() -> None:
    print("os=", os.name, len(os.environ.get("WINDIR", "fallback")) > 0)
    print("err-msg", file=sys.stderr)
    p = Path.home()
    print(len(p.raw) > 0)

    d = json.loads('{"a": 7}')
    print(isinstance(d, dict), isinstance(d, list))
    out_p = Path("s17a_scores.json")
    with out_p.open("w", encoding="utf-8") as f:
        json.dump({"A": 5, "B": 12}, f, indent=2)
    with out_p.open("r", encoding="utf-8") as f2:
        raw = json.load(f2)
    print(raw.get("A", 0), raw.get("B", 0))
    out_p.unlink()

    xs = [10, 20, 30]
    xs.insert(0, 5)
    xs.insert(2, 15)
    print(xs)

    random.seed(123)
    deck = [1, 2, 3, 4, 5, 6]
    random.shuffle(deck)
    print(len(deck), sum(deck))

    pairs = [(1, 10), (3, 5), (2, 20)]
    best = max(pairs, key=lambda item: item[1])
    print(best, pick_score(None), pick_score(7))

    opt_s: Optional[str] = "classic"
    opt_n: Optional[str] = None
    print(opt_s == "classic", opt_s != "cyber", opt_n != "classic", opt_n == "classic")

    pts = []
    for i in range(3):
        pts.append((i, i * 2))
    print(pts)

    z = zip((1, 2, 3), [10, 20, 30])
    print(z)

    a: tuple[int, int, int] = (10, 20, 30)
    t = tuple(a[k] + 1 for k in range(3))
    print(t)

    n = 42
    print(f"{n:4d}")

    sd: dict[str, int] = {"x": 8}
    print(sd.get("x") is not None, sd.get("missing") is None)

    assert len(xs) == 5

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s17a_core", src)
    assert proc.returncode == 0, proc.stderr
    assert "err-msg\n" in proc.stderr
    assert proc.stdout == (
        "os= nt True\n"
        "True\n"
        "True False\n"
        "5 12\n"
        "[5, 10, 15, 20, 30]\n"
        "6 21\n"
        "(2, 20) 99 7\n"
        "True True True False\n"
        "[(0, 0), (1, 2), (2, 4)]\n"
        "[(1, 10), (2, 20), (3, 30)]\n"
        "(11, 21, 31)\n"
        "  42\n"
        "True True\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage17a_pygame_draw_and_transform_win64(tmp_path: Path) -> None:
    src = """
import pygame

def main() -> None:
    surf = pygame.Surface((40, 40)).convert()
    surf.fill((0, 0, 0))
    pygame.draw.polygon(surf, (255, 0, 0), [(10, 10), (30, 10), (30, 30), (10, 30)])
    pygame.draw.ellipse(surf, (0, 255, 0), (15, 15, 10, 10))
    pygame.draw.arc(surf, (0, 0, 255), pygame.Rect(4, 4, 32, 32), 0.0, 3.14, 2)
    print(surf.get_at(12, 12), surf.get_at(20, 20), surf.get_size())

    r = pygame.Rect(5, 6, 10, 12)
    r2 = pygame.Rect(r)
    r3 = pygame.Rect((1, 2, 3, 4))
    rx, ry, rw, rh = r2
    print(rx, ry, rw, rh, r3.midtop, r3.midright, r.copy().w)

    scaled = pygame.transform.smoothscale(surf, (20, 20))
    print(scaled.get_size(), scaled.get_at(10, 10)[1] > 100)

    # Straight-alpha polygon on empty SRCALPHA surface preserves alpha.
    ov = pygame.Surface((20, 20), pygame.SRCALPHA)
    pygame.draw.polygon(ov, (255, 255, 255, 16), [(0, 0), (19, 0), (19, 19), (0, 19)])
    print(ov.get_at_rgba(10, 10))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s17a_pg", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "(255, 0, 0) (0, 255, 0) (40, 40)\n"
        "5 6 10 12 (2, 2) (4, 4) 10\n"
        "(20, 20) True\n"
        "(255, 255, 255, 16)\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage17a_compat_rewrites_win64(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass, field
from typing import Dict, Tuple

PALETTE: Dict[str, Dict[str, Tuple[int, ...]]] = {
    "dark": {"name": "DARK", "bg": (10, 20, 30)},
}

def render_tag(t: Dict[str, Tuple[int, ...]]) -> int:
    return t["bg"][1]

def scale_step(x: int) -> float:
    eff = x
    if x >= 10:
        eff = 5 + (x - 10) * 0.5
    return eff

def apply_both(base: int) -> int:
    acc = 0
    def wrap(fn, *args, **kwargs):
        fn(*args, offset=2, **kwargs)
        fn(*args, offset=3, **kwargs)
    def add_val(v: int, offset: int = 0) -> None:
        return
    wrap(add_val, base)
    return acc + render_tag(PALETTE["dark"])

def main() -> None:
    print(apply_both(1), scale_step(14), scale_step(4))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s17a_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "20 7.0 4.0\n"


def test_stage17a_strict_mode_preserved() -> None:
    with pytest.raises(UnsupportedFeatureError, match="dataclasses import asdict"):
        compile_to_asm("from dataclasses import asdict\n", compat=False)
    with pytest.raises(UnsupportedFeatureError, match="Variable-length tuple"):
        compile_to_asm("def f(t: tuple[int, ...]) -> int:\n    return 0\n", compat=False)
    with pytest.raises(UnsupportedFeatureError, match="Lambda"):
        compile_to_asm("def f(x: int) -> int:\n    return (lambda y: y)(x)\n")
    with pytest.raises(CompileTypeError):
        compile_to_asm("def f() -> int:\n    return max(1, key=lambda x: x)\n")


@pytest.mark.skipif(not HAS_FASM, reason="FASM not available")
def test_stage17a_linux64_cross_assembly(tmp_path: Path) -> None:
    src = """
import os
import sys

def main() -> None:
    xs = [3, 1, 2]
    xs.insert(1, 9)
    print(os.name, xs, max([(1, 5), (2, 2)], key=lambda p: p[1]))
    print("stderr-ok", file=sys.stderr)

if __name__ == "__main__":
    main()
"""
    _mod, emit = compile_to_asm(src, target="linux64", opt_level=2, sdk_path=SDK_DIR)
    elf_path = tmp_path / "s17a_linux64"
    driver = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    driver.assemble(emit.asm, elf_path, use_cache=False)
    assert elf_path.is_file()
    assert elf_path.read_bytes()[:4] == b"\x7fELF"


@pytest.mark.skipif(
    not (HAS_WIN64_FASM and MINIGAME1_PATH.is_file() and MINIGAME1_SRC.is_dir()),
    reason="Unmodified minigame1.py or Win64 FASM not available",
)
def test_stage17a_minigame1_builds_standalone_win64(tmp_path: Path) -> None:
    exe_path = tmp_path / "minigame1.exe"
    res = build_file(
        MINIGAME1_PATH,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        lib_paths=(MINIGAME1_SRC,),
        override_paths=(STUBS_DIR,),
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert len(res.dependencies) >= 19
    assert res.assemble_result.output_path.stat().st_size < 512 * 1024
