"""Stage 24 tests: os.replace, csv.writer, struct.pack, dataclasses.field, deque, genexp."""

from __future__ import annotations

import os
import struct as py_struct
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
def test_os_replace_and_csv_writer_win64(tmp_path: Path) -> None:
    tmp_f = tmp_path / "data.tmp"
    dst_f = tmp_path / "data.csv"
    src = f"""
import csv
import os

def main() -> None:
    with open(r"{tmp_f}", "w", newline="", encoding="utf-8-sig") as f:
        w: csv.Writer = csv.writer(f, delimiter=";")
        w.writerow(["name", "note"])
        w.writerows([["alpha", "a;b"], ["beta", 'say "hi"']])
    with open(r"{dst_f}", "w", encoding="utf-8") as f2:
        f2.write("old")
    os.replace(r"{tmp_f}", r"{dst_f}")
    print("exists", os.path.exists(r"{tmp_f}"), os.path.exists(r"{dst_f}"))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s24_os_csv", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "exists False True"
    assert not tmp_f.exists()
    content = dst_f.read_text(encoding="utf-8")
    assert content == 'name;note\nalpha;"a;b"\nbeta;"say ""hi"""\n'


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_struct_pack_and_getattr_mod_win64(tmp_path: Path) -> None:
    src = """
import math
import struct

def main() -> None:
    b1: bytes = struct.pack("<h", -1234)
    samples: list[int] = [1, -2, 300]
    b2: bytes = struct.pack("<" + "h" * len(samples), *samples)
    b3: bytes = struct.pack(">iH2x", -42, 65500)
    b4: bytes = struct.pack("<d", 3.25)
    print(b1.hex())
    print(b2.hex())
    print(b3.hex())
    print(b4.hex())
    fn_ok: bool = getattr(math, "missing_attr", 99) == 99
    print("ga", getattr(math, "sqrt")(9.0), fn_ok)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s24_struct", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == py_struct.pack("<h", -1234).hex()
    assert lines[1] == py_struct.pack("<3h", 1, -2, 300).hex()
    assert lines[2] == py_struct.pack(">iH2x", -42, 65500).hex()
    assert lines[3] == py_struct.pack("<d", 3.25).hex()
    assert lines[4] == "ga 3 True" or lines[4] == "ga 3.0 True"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_field_deque_genexp_and_lru_cache_win64(tmp_path: Path) -> None:
    src = """
from collections import deque
from dataclasses import dataclass, field
from functools import lru_cache

@dataclass
class Box:
    label: str = "x"
    items: list[int] = field(default_factory=list)
    meta: dict[str, int] = field(default_factory=dict)
    tags: set[str] = field(default_factory=set)
    seed_vals: list[int] = field(default_factory=lambda: [1, 2])

@lru_cache(maxsize=16)
def sq(n: int) -> int:
    return n * n

def main() -> None:
    a: Box = Box()
    b: Box = Box(label="y")
    a.items.append(10)
    a.meta["k"] = 5
    a.tags.add("t")
    a.seed_vals.append(3)
    print(
        "dc",
        len(a.items),
        len(b.items),
        len(a.meta),
        len(b.meta),
        len(a.tags),
        len(b.tags),
        len(a.seed_vals),
        len(b.seed_vals),
    )

    q: deque[int] = deque([1, 2, 3, 4], maxlen=2)
    q.appendleft(9)
    first: int = q.popleft()
    print("dq", first, len(q), q[0], q[1])

    nums: list[int] = [3, 1, 4, 2]
    print("ge_list", list(x * 2 for x in nums if x > 1))
    print("ge_set", len(set(x % 2 for x in nums)))
    print("ge_sorted", sorted(x * 10 for x in nums))
    print("ge_mm", min(x + 5 for x in nums), max(x + 5 for x in nums))
    print("ge_join", ",".join(str(x) for x in nums))
    print("lru", sq(7))

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s24_lang", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "dc 1 0 1 0 1 0 3 2"
    assert lines[1] == "dq 9 2 3 4"
    assert lines[2] == "ge_list [6, 8, 4]"
    assert lines[3] == "ge_set 2"
    assert lines[4] == "ge_sorted [10, 20, 30, 40]"
    assert lines[5] == "ge_mm 6 9"
    assert lines[6] == "ge_join 3,1,4,2"
    assert lines[7] == "lru 49"


def test_stage24_linux64_cross_compile() -> None:
    src = """
from collections import deque
from dataclasses import dataclass, field
import os
import struct

@dataclass
class Bag:
    xs: list[int] = field(default_factory=list)

def main() -> None:
    os.replace("/tmp/a", "/tmp/b")
    b: Bag = Bag()
    b.xs.append(1)
    q: deque[int] = deque(x for x in b.xs)
    raw: bytes = struct.pack("<h", len(q))
    print(len(raw))
"""
    _, emit_res = compile_to_asm(
        src, filename="s24_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "_rt_os_replace:" in emit_res.asm
    assert "mod_struct___pack_fmt_ints" in emit_res.asm
