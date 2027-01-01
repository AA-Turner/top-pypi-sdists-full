"""Stage 289 tests: first-class `bytes` as `dict` keys and `set` elements
(including embedded NUL bytes, `Optional[bytes]`, `tuple[..., bytes]`, native
`print(d)` / `print(s)`, strict and `--compat` modes, Win64 PE64 & Linux64 ELF64).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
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
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage289_bytes_dict_and_set_strict_win64(tmp_path: Path) -> None:
    src = """
from typing import Optional


def main() -> int:
    # 1. dict[bytes, list[int]] (LZ77 3-byte prefix table pattern from main38.py:655)
    ht: dict[bytes, list[int]] = {}
    k0: bytes = b"\\x00\\x00\\x00"
    k1: bytes = b"\\x00\\x01\\x00"
    k2: bytes = b"\\xff\\xfe\\xfd"
    ke: bytes = b""
    kn: bytes = b"\\x00"
    ht[k0] = [1, 2]
    ht[k1] = [3]
    ht[k2] = [4, 5]
    ht[ke] = [6]
    ht[kn] = [7]
    print("LEN", len(ht))
    print("K0", ht[k0], ht[k1], ht[k2], ht[ke], ht[kn])
    print("HAS", k0 in ht, k1 in ht, b"\\x00\\x02\\x00" in ht, ke in ht, kn in ht)

    # get() Optional and get() default
    g_hit: Optional[list[int]] = ht.get(k0)
    g_miss: Optional[list[int]] = ht.get(b"nope")
    print("GET_OPT", 1 if g_hit is not None else 0, 1 if g_miss is None else 0)
    print("GET_DEF", ht.get(k1, [99]), ht.get(b"nope", [99]))

    # keys(), values(), items(), for loop
    ks: list[bytes] = list(ht.keys())
    vs: list[list[int]] = list(ht.values())
    its: list[tuple[bytes, list[int]]] = list(ht.items())
    print("KVI", len(ks), len(vs), len(its), ks[0] == k0, its[0][1])
    sum_first: int = 0
    for k in ht:
        sum_first += ht[k][0]
    print("SUM_FIRST", sum_first)

    # setdefault, update, pop, del, dict copy, comprehension
    sd: list[int] = ht.setdefault(b"abc", [8])
    sd.append(9)
    print("SD", ht[b"abc"])
    ht.update({b"xyz": [10]})
    print("UPD", ht[b"xyz"])
    p1: list[int] = ht.pop(b"xyz")
    p2: list[int] = ht.pop(b"missing", [42])
    print("POP", p1, p2)
    del ht[b"abc"]
    print("DEL_HAS", b"abc" in ht, len(ht))

    d_copy: dict[bytes, list[int]] = dict(ht)
    print("COPY", len(d_copy), d_copy[k2])

    d_small: dict[bytes, int] = {b"ab": 1, b"\\x00": 2}
    print("PRINT_D", d_small)

    b_list: list[bytes] = [b"", b"\\x00", b"ab", b"\\x00\\x00"]
    d_comp: dict[bytes, int] = {x: len(x) for x in b_list}
    print("DCOMP", len(d_comp), d_comp[b""], d_comp[b"\\x00"], d_comp[b"\\x00\\x00"])

    # 2. set[bytes] with embedded NUL bytes
    s1: set[bytes] = {b"a", b"\\x00", b""}
    s1.add(b"\\x00\\x00")
    s1.add(b"\\x00")
    print("S1", len(s1), b"" in s1, b"\\x00" in s1, b"\\x00\\x00" in s1, b"b" in s1)
    s2: set[bytes] = set([b"\\x00", b"b"])
    su: set[bytes] = s1 | s2
    si: set[bytes] = s1 & s2
    sdiff: set[bytes] = s1 - s2
    sx: set[bytes] = s1 ^ s2
    print("SOPS", len(su), len(si), len(sdiff), len(sx), s1 == s1, si < s1, si <= s1)
    s_iter_len: int = 0
    for bx in s1:
        s_iter_len += len(bx)
    print("SITER", s_iter_len)
    s_pr: set[bytes] = {b"ab"}
    s_pr.add(b"\\x00")
    print("PRINT_S", s_pr)
    s1.discard(b"nope")
    s1.remove(b"a")
    print("SREM", len(s1), b"a" in s1)
    s_comp: set[bytes] = {x for x in b_list}
    print("SCOMP", len(s_comp))

    # 3. Compound keys: tuple[bytes, int], Optional[bytes], set[tuple[bytes, bytes]]
    td: dict[tuple[bytes, int], str] = {}
    td[(b"\\x00", 1)] = "nul1"
    td[(b"", 1)] = "emp1"
    td[(b"\\x00", 2)] = "nul2"
    print("TD", td[(b"\\x00", 1)], td[(b"", 1)], td[(b"\\x00", 2)])

    od: dict[Optional[bytes], int] = {}
    od[None] = 1
    od[b""] = 2
    od[b"\\x00"] = 3
    print("OD", od[None], od[b""], od[b"\\x00"], None in od, b"" in od, b"\\x00" in od)

    st: set[tuple[bytes, bytes]] = set()
    st.add((b"\\x00", b"a"))
    st.add((b"", b"\\x00a"))
    print("ST", len(st), (b"\\x00", b"a") in st, (b"", b"\\x00a") in st)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s289_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "LEN 5",
        "K0 [1, 2] [3] [4, 5] [6] [7]",
        "HAS True True False True True",
        "GET_OPT 1 1",
        "GET_DEF [3] [99]",
        "KVI 5 5 5 True [1, 2]",
        "SUM_FIRST 21",
        "SD [8, 9]",
        "UPD [10]",
        "POP [10] [42]",
        "DEL_HAS False 5",
        "COPY 5 [4, 5]",
        "PRINT_D {b'ab': 1, b'\\x00': 2}",
        "DCOMP 4 0 1 2",
        "S1 4 True True True False",
        "SOPS 5 1 3 4 True True True",
        "SITER 4",
        "PRINT_S {b'ab', b'\\x00'}",
        "SREM 3 False",
        "SCOMP 4",
        "TD nul1 emp1 nul2",
        "OD 1 2 3 True True True",
        "ST 2 True True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage289_compat_and_linux64_elf(tmp_path: Path) -> None:
    compat_src = """
def main() -> int:
    hash_table = {}
    hash_table[b"\\x00ab"] = [1, 2]
    hit = hash_table.get(b"\\x00ab")
    if hit is not None:
        print("GET", hit)
    print("DICT", hash_table)
    s = {b"x", b"\\x00"}
    print("SET", len(s), b"\\x00" in s)
    return 0

main()
"""
    exe = _build_win64(tmp_path, "s289_compat", compat_src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "GET [1, 2]",
        "DICT {b'\\x00ab': [1, 2]}",
        "SET 2 True",
    ]

    if HAS_LINUX64_FASM:
        lin_src = """
def main() -> int:
    d: dict[bytes, int] = {b"ab": 1, b"\\x00": 2}
    s: set[bytes] = {b"ab", b"\\x00"}
    print(d)
    print(s)
    return 0

main()
"""
        ls = tmp_path / "s289_linux.py"
        ls.write_text(lin_src, encoding="utf-8")
        lo = tmp_path / "s289_linux"
        build_file(
            ls,
            lo,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=False,
        )
        data = lo.read_bytes()
        assert data[:4] == b"\x7fELF"
        assert data[4] == 2
        assert len(data) > 1024
