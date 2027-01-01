"""Stage 28 tests: str padding/isprintable, Event.mod/unicode, io, heapq, csv.DictReader."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str) -> Path:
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
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_str_pad_io_heapq_csv_dictreader_win64(tmp_path: Path) -> None:
    csv_path = tmp_path / "items.csv"
    csv_path.write_text("name;val\nalpha;10\nbeta;20\n", encoding="utf-8")
    src = f"""
import csv
import heapq
import io

def main() -> None:
    print(
        "pad",
        "|" + "7".rjust(4) + "|",
        "|" + "7".ljust(4, ".") + "|",
        "|" + "hi".center(6, "-") + "|",
    )
    print("zf", "42".zfill(5), "-42".zfill(5))
    print("pr", "abc".isprintable(), "a\\nb".isprintable(), "".isprintable())

    bio: io.BytesIO = io.BytesIO()
    bio.write(b"ab")
    bio.write(b"cd")
    bio.seek(1)
    chunk: bytes = bio.read(2)
    print("bio", bio.getvalue().hex(), chunk.hex(), bio.tell())

    sio: io.StringIO = io.StringIO("hi ")
    sio.write("there")
    print("sio", sio.getvalue())

    pq: list[tuple[int, str]] = []
    heapq.heappush(pq, (30, "c"))
    heapq.heappush(pq, (10, "a"))
    heapq.heappush(pq, (20, "b"))
    p1: tuple[int, str] = heapq.heappop(pq)
    p2: tuple[int, str] = heapq.heappop(pq)
    p3: tuple[int, str] = heapq.heappop(pq)
    print("hq", p1[1], p2[1], p3[1], len(pq))

    arr: list[int] = [9, 1, 5, 3, 7]
    heapq.heapify(arr)
    print("hf", heapq.heappop(arr), heapq.heappop(arr), heapq.heappop(arr))

    with open(r"{csv_path}", "r", encoding="utf-8") as f:
        rows: list[dict[str, str]] = csv.DictReader(f, delimiter=";")
        print("csv", len(rows), rows[0]["name"], rows[1]["val"])

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s28_core", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "pad |   7| |7...| |--hi--|"
    assert lines[1] == "zf 00042 -0042"
    assert lines[2] == "pr True False True"
    assert lines[3] == "bio 61626364 6263 3"
    assert lines[4] == "sio hi there"
    assert lines[5] == "hq a b c 0"
    assert lines[6] == "hf 1 3 5"
    assert lines[7] == "csv 2 alpha 20"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_pygame_event_mod_and_unicode_win64(tmp_path: Path) -> None:
    src = """
import pygame

def main() -> None:
    ev: pygame.event.Event = pygame.event.Event(
        pygame.KEYDOWN, 65, 0, 0, 0, 0, 0, pygame.KMOD_CTRL, "A"
    )
    print("ev", ev.mod & pygame.KMOD_CTRL, ev.unicode, ev.unicode.isprintable())

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s28_ev", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "ev 192 A True"


def test_stage28_linux64_cross_compile() -> None:
    src = """
import heapq
import io

def main() -> None:
    b: io.BytesIO = io.BytesIO(b"ok")
    xs: list[int] = [3, 1, 2]
    heapq.heapify(xs)
    print("x".rjust(3), len(b.getvalue()), heapq.heappop(xs))
"""
    _, emit_res = compile_to_asm(
        src, filename="s28_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "hsd_c" in emit_res.asm or "main" in emit_res.asm
