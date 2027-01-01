"""Stage 18d tests: frozen-dataclass dict iteration and non-escaping Surface auto-release."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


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
def test_frozen_dataclass_dict_keys_values_items_and_pop(tmp_path: Path) -> None:
    src = """
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Card:
    suit: int
    rank: int

def main() -> None:
    c1 = Card(0, 1)
    c2 = Card(2, 10)
    pos: dict[Card, tuple[float, float]] = {c1: (1.0, 2.0)}
    pos[c2] = (3.5, 4.5)
    total_k: int = 0
    for k in pos.keys():
        total_k += k.suit * 100 + k.rank
    total_i: int = 0
    for k, xy in pos.items():
        p2 = pos[k]
        total_i += k.suit * 100 + k.rank + int(xy[0] + p2[1])
    total_f: int = 0
    for k in pos:
        total_f += k.rank
    vals = pos.values()
    dflt = pos.get(Card(1, 7), (-1.0, -2.0))
    got = pos.get(c1, (-1.0, -2.0))
    popped = pos.pop(c2)
    miss = pos.pop(Card(3, 13), (-9.0, -8.0))
    print(total_k, total_i, total_f, len(vals), dflt[0], got[1], popped[0], miss[1], len(pos))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s18d_fdict", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "211 222 11 1 -1.0 2.0 3.5 -8.0 1\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_non_escaping_surface_auto_freed_win64(tmp_path: Path) -> None:
    src = """
import pygame

def draw_temp(dst: pygame.Surface) -> None:
    tmp = pygame.Surface((64, 64), pygame.SRCALPHA)
    tmp.fill_rgba(10, 20, 30, 128)
    dst.blit(tmp, 0, 0)

def make_kept() -> pygame.Surface:
    kept = pygame.Surface((16, 16), pygame.SRCALPHA)
    kept.fill_rgba(50, 60, 70, 255)
    return kept

def main() -> None:
    dst = pygame.Surface((64, 64), pygame.SRCALPHA)
    i: int = 0
    while i < 200:
        draw_temp(dst)
        i += 1
    k = make_kept()
    dst.blit(k, 0, 0)
    print(dst.get_at(1, 1))

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "s18d_surf", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "(50, 60, 70)\n"
    # draw_temp must free its temporary Surface; make_kept must NOT free the returned Surface.
    assert "call    _rt_pg_surf_free" in asm
    kept_section = asm.split("pyfn_make_kept:", 1)[1].split("pyfn_", 1)[0]
    assert "_rt_pg_surf_free" not in kept_section


def test_surface_lifetime_linux64_cross_compile() -> None:
    src = """
import pygame

def draw_temp(dst: pygame.Surface) -> None:
    tmp = pygame.Surface((32, 32), pygame.SRCALPHA)
    tmp.fill_rgba(1, 2, 3, 255)
    dst.blit(tmp, 0, 0)

def main() -> None:
    dst = pygame.Surface((32, 32), pygame.SRCALPHA)
    draw_temp(dst)
"""
    _, emit_res = compile_to_asm(
        src, filename="s18d_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "_rt_pg_surf_free:" in emit_res.asm
