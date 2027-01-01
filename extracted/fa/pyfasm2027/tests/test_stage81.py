"""Stage 81 tests: audit fixes across backend, IR, stdlib, and `--compat`."""

from __future__ import annotations

import os
import struct
import subprocess
from pathlib import Path

import pytest

from pyfasmc.backend.emitter import AsmEmitter
from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, PyFasmcError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> list[str]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / f"cache_{name}",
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
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip().splitlines()


def test_stage81_no_roundsd_in_baseline_emit() -> None:
    src = """
def calc(a: float, b: float) -> float:
    return (a // b) + (a % b)

def main() -> None:
    print(calc(-7.5, 2.0))
"""
    for tgt in ("win64", "linux64"):
        _, emit_res = compile_to_asm(
            src,
            filename=f"s81_{tgt}.py",
            target=tgt,
            opt_level=1,
            sdk_path=SDK_DIR,
        )
        assert "roundsd" not in emit_res.asm


def test_stage81_peephole_exact_opcode() -> None:
    em = AsmEmitter()
    em.section("text")
    em.directive("    movsd   xmm0, xmm1")
    em.directive("    movzx   eax, byte [rbx]")
    em.directive("    mov     rax, 0")
    em.directive("    mov     [rbp - 8], rax")
    em.directive("    mov     rax, [rbp - 8]")
    em.peephole_section("text")
    rendered = em.render(peephole=False).asm
    assert "movsd   xmm0, xmm1" in rendered
    assert "movzx   eax, byte [rbx]" in rendered
    assert "xor     eax, eax" in rendered
    assert "mov     rax, [rbp - 8]" not in rendered


def test_stage81_strict_rejects_mutable_dataclass_key_and_var_tuple() -> None:
    dc_src = """
from dataclasses import dataclass

@dataclass
class Box:
    v: int

def main() -> None:
    s: set[Box] = {Box(1)}
    print(len(s))
"""
    with pytest.raises(CompileTypeError, match="Unhashable class"):
        compile_to_asm(dc_src, filename="s81_dc.py", sdk_path=SDK_DIR, compat=False)

    vt_src = """
def pick(xs: tuple[str, ...]) -> int:
    return len(xs)

def main() -> None:
    print(pick(("a", "b")))
"""
    with pytest.raises(PyFasmcError):
        compile_to_asm(vt_src, filename="s81_vt.py", sdk_path=SDK_DIR, compat=False)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage81_ir_and_stdlib_features_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional
import array

class Node:
    val: int
    def __init__(self, val: int) -> None:
        self.val = val

    def key_fn(self, x: int) -> int:
        return -x

class Bag:
    tip: Optional[str]
    def __init__(self, tip: Optional[str]) -> None:
        self.tip = tip

    def show_tip(self) -> str:
        if getattr(self, "tip", None):
            t: str = self.tip
            return t
        return getattr(self, "missing", "fallback")

G_OPT: Optional[int] = None

def pick_global() -> int:
    if G_OPT is not None:
        return G_OPT + 1
    return -1

def lazy_cache(cache: dict[tuple[int, int], Node], k: tuple[int, int]) -> int:
    n: Optional[Node] = cache.get(k)
    if n is None:
        n = Node(k[0] * 10 + k[1])
        cache[k] = n
    return n.val

def branch_merge(flag: bool, maybe: Optional[Node]) -> int:
    if flag:
        x: Optional[Node] = maybe
        if x is None:
            return -1
    else:
        x = Node(99)
    return x.val

def sort_key(v: int) -> int:
    return -v

def main() -> None:
    global G_OPT
    print(int(-7.5 // 2.0), int((-7.5 % 2.0) * 10.0))
    print(pick_global())
    G_OPT = 41
    print(pick_global())

    a = Node(1)
    b = Node(1)
    seen: set[Node] = {a}
    print(a in seen, b in seen)

    cache: dict[tuple[int, int], Node] = {}
    print(lazy_cache(cache, (2, 3)), lazy_cache(cache, (2, 3)))
    print(len(cache.keys()), len(cache.items()))

    groups: dict[int, list[int]] = {}
    groups.setdefault(5, []).append(7)
    groups.setdefault(5, []).append(8)
    print(len(groups[5]), groups[5][0], groups[5][1])

    finished = []
    for key in list(cache.keys()):
        finished.append(key)
    print(len(finished))

    ext = []
    ext.extend([10, 20])
    print(len(ext), ext[1])

    print((0).bit_count(), (22).bit_count(), (-5).bit_count())
    print((0).bit_length(), (1).bit_length(), (22).bit_length(), (-5).bit_length())

    print(branch_merge(True, Node(7)), branch_merge(True, None), branch_merge(False, None))

    bag1 = Bag("hi")
    bag2 = Bag(None)
    print(bag1.show_tip(), bag2.show_tip())

    nums: list[int] = [1, 3, 2]
    nums.sort(key=sort_key)
    print(nums[0], nums[1], nums[2])
    s2: list[int] = sorted([1, 3, 2], key=a.key_fn)
    print(s2[0], s2[2])

    idx_sum: int = 0
    for i, v in enumerate(range(3)):
        idx_sum += i * v
    print(idx_sum)

    farr = array.array("f", (float(x) / 2.0 for x in range(1, 3)))
    raw: bytes = farr.tobytes()
    print(len(raw), raw[0], raw[1], raw[2], raw[3])

if __name__ == "__main__":
    main()
"""
    f0 = struct.pack("<f", 0.5)
    out = _run_win64(tmp_path, "s81_ir", src, compat=False)
    assert out == [
        "-4 5",
        "-1",
        "42",
        "True False",
        "23 23",
        "1 1",
        "2 7 8",
        "1",
        "2 20",
        "0 3 2",
        "0 1 5 3",
        "7 -1 99",
        "hi fallback",
        "3 2 1",
        "3 1",
        "5",
        f"8 {f0[0]} {f0[1]} {f0[2]} {f0[3]}",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage81_compat_rewrites_win64(tmp_path: Path) -> None:
    src = """
from typing import Dict, FrozenSet, Tuple

THEME_A = {"name": "dark", "fg": (255, 255, 255), "bg": (10, 20, 30)}
THEME_B = {"name": "light", "fg": (0, 0, 0), "bg": (240, 240, 240)}

class View:
    dark: bool
    _cache: Dict[Tuple, int]

    def __init__(self, dark: bool) -> None:
        self.dark = dark
        self._cache = {}

    @property
    def theme(self) -> dict:
        return THEME_A if self.dark else THEME_B

    def get_val(self, size: int, color: Tuple[int, int, int]) -> int:
        key = ("clock", size, color)
        if key in self._cache:
            return self._cache[key]
        v = size + color[0]
        self._cache[key] = v
        return v

def pick_fg(t: dict) -> int:
    return t["fg"][0]

def has_any(target: str, legal: Tuple[str, ...]) -> bool:
    return target in legal

def count_seen(seen: FrozenSet[int] = frozenset()) -> int:
    return len(seen)

def pack_bytes() -> int:
    buf = bytearray()
    buf += b"ab"
    buf += b"cde"
    return len(bytes(buf))

def main() -> None:
    v = View(True)
    print(v.theme["name"], pick_fg(v.theme))
    print(v.get_val(10, (5, 6, 7)), v.get_val(10, (5, 6, 7)))
    print(has_any("b", ("a", "b")), has_any("z", ("a",)))
    print(count_seen(), count_seen(frozenset([1, 2])))
    print(pack_bytes())

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s81_compat", src, compat=True)
    assert out == [
        "dark 255",
        "15 15",
        "True False",
        "0 2",
        "5",
    ]
