"""Stage 296 tests verifying all 5 Phase-1 runtime & stdlib bug fixes:
- Bug #10: Hash table tombstones + compaction/shrink + VirtualFree/sys_munmap + OOM checks
  + SDK FasmDictDelete / FasmDictFree / FasmDictGrow.
- Bug #9: Unlimited O(1) dynamic indexing on homogeneous tuples (`TupleGetDyn`) in strict & compat.
- Bug #3: Exact exception hierarchy separation (`zlib.error`, `zipfile.BadZipFile`,
  `lzma.LZMAError`, `tarfile.TarError`, `struct.error`, `json.JSONDecodeError`).
- Bug #5: Real RFC 1951 LZ77 + Fixed Huffman DEFLATE compression in `zlib`, `zipfile`, `gzip`.
- Bug #7: Exact IEEE-754 shortest-round-trip `float64 -> str` via Ryu (Win64 & Linux64).
"""

from __future__ import annotations

import ctypes
import gzip as py_gzip
import math
import os
import random
import struct
import subprocess
import zipfile as py_zipfile
import zlib as py_zlib
from pathlib import Path
from typing import Any, cast

import pytest

from pyfasmc.compiler import build_file
from pyfasmc.driver import FasmDriver, locate_sdk_dir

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


def _run_with_peak_pf_mb(exe: Path) -> tuple[int, str, str, float]:
    class _PMC(ctypes.Structure):
        _fields_ = [
            ("cb", ctypes.c_ulong),
            ("PageFaultCount", ctypes.c_ulong),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    proc = subprocess.Popen(
        [str(exe)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    pmc = _PMC()
    pmc.cb = ctypes.sizeof(pmc)
    peak_pf = 0
    psapi = ctypes.windll.psapi
    handle = int(cast(Any, proc)._handle)
    while proc.poll() is None:
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
            peak_pf = max(peak_pf, pmc.PeakPagefileUsage)
    if psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
        peak_pf = max(peak_pf, pmc.PeakPagefileUsage)
    out, err = proc.communicate(timeout=30)
    return proc.returncode, out, err, peak_pf / (1024 * 1024)


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bug10_sdk_fasm_dict_delete_grow_free(tmp_path: Path) -> None:
    inc_dir = str(locate_sdk_dir() / "include").replace("\\", "/")
    asm_code = f"""format PE64 console
entry start
include '{inc_dir}/core/win64a.inc'
include '{inc_dir}/data_structures.inc'

section '.code' code readable executable
start:
    sub rsp, 40
    mov rcx, 16
    call FasmDictCreate
    mov r12, rax
    xor r13, r13
.ins_loop:
    cmp r13, 1200
    jge .ins_done
    mov rax, [r12]
    mov rcx, [r12 + 8]
    shl rcx, 1
    cmp rcx, rax
    jb .do_ins
    mov rcx, r12
    mov rdx, rax
    shl rdx, 1
    call FasmDictGrow
    test rax, rax
    jz .fail_grow
    mov r12, rax
.do_ins:
    invoke GetProcessHeap
    invoke HeapAlloc, rax, 8, 16
    mov rbx, rax
    mov byte [rbx], 'k'
    mov rax, r13
    lea rdi, [rbx + 1]
    mov rcx, 8
.hex:
    mov rdx, rax
    and edx, 15
    cmp dl, 10
    jb .dig
    add dl, 'a' - 10
    jmp .st
.dig:
    add dl, '0'
.st:
    mov [rdi], dl
    inc rdi
    shr rax, 4
    dec rcx
    jnz .hex
    mov byte [rdi], 0
    mov rcx, r12
    mov rdx, rbx
    mov r8, r13
    call FasmDictSet
    test rax, rax
    jz .fail_set
    ; Test delete + reinsert tombstone reuse on even keys
    test r13, 1
    jnz .next
    mov rcx, r12
    mov rdx, rbx
    call FasmDictDelete
    cmp rax, 1
    jne .fail_del
    mov rcx, r12
    mov rdx, rbx
    mov r8, r13
    call FasmDictSet
    test rax, rax
    jz .fail_reins
.next:
    inc r13
    jmp .ins_loop
.ins_done:
    mov rcx, r12
    call FasmDictFree
    xor ecx, ecx
    invoke ExitProcess, rcx
.fail_grow:
    invoke ExitProcess, 2
.fail_set:
    invoke ExitProcess, 3
.fail_del:
    invoke ExitProcess, 4
.fail_reins:
    invoke ExitProcess, 5

section '.idata' import data readable writeable
    library kernel32, 'KERNEL32.DLL'
    include '{inc_dir}/core/api/kernel32.inc'
"""
    exe = tmp_path / "sdk_dict_tomb.exe"
    FasmDriver().assemble(asm_code, exe)
    p = subprocess.run([str(exe)], capture_output=True, timeout=15)
    assert p.returncode == 0


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bug10_python_dict_scale_and_bounded_pop_clear_win64(tmp_path: Path) -> None:
    src = """
def main() -> int:
    # 1. Scale past 1024 -> 4096 -> 100000
    d_i: dict[int, int] = {}
    i: int = 0
    while i < 100000:
        d_i[i] = i * 3
        i += 1
    print("CAP100K", len(d_i), d_i[0], d_i[1025], d_i[4096], d_i[99999])

    # 2. 2000x insert + pop (both int and str keys)
    p_i: dict[int, int] = {}
    p_s: dict[str, int] = {}
    j: int = 0
    while j < 2000:
        p_i[j] = j
        _: int = p_i.pop(j)
        k: str = "k" + str(j)
        p_s[k] = j
        _2: int = p_s.pop(k)
        j += 1
    print("POP2000", len(p_i), len(p_s))

    # 3. Fill 2000 then drain all 2000 via pop() (used to leak 212 MB!)
    dr: dict[int, int] = {}
    a: int = 0
    while a < 2000:
        dr[a] = a + 7
        a += 1
    b: int = 0
    s_acc: int = 0
    while b < 2000:
        s_acc += dr.pop(b)
        b += 1
    print("DRAIN2000", len(dr), s_acc)

    # 4. Repeated clear() after growing past initial cap
    cl: dict[int, int] = {}
    r: int = 0
    while r < 200:
        m: int = 0
        while m < 200:
            cl[m] = m
            m += 1
        cl.clear()
        r += 1
    print("CLEAR_OK", len(cl))
    return 0


main()
"""
    exe = _build_win64(tmp_path, "b10_dict", src, compat=False)
    rc, out, err, peak_pf_mb = _run_with_peak_pf_mb(exe)
    assert rc == 0, err
    lines = [ln.strip() for ln in out.splitlines()]
    assert lines[0] == "CAP100K 100000 0 3075 12288 299997"
    assert lines[1] == "POP2000 0 0"
    assert lines[2] == f"DRAIN2000 0 {sum(a + 7 for a in range(2000))}"
    assert lines[3] == "CLEAR_OK 0"
    assert peak_pf_mb < 35.0, f"Unexpectedly high peak pagefile: {peak_pf_mb:.2f} MB"

    pop_only_src = """
def main() -> int:
    dr: dict[int, int] = {}
    a: int = 0
    while a < 2000:
        dr[a] = a
        a += 1
    b: int = 0
    while b < 2000:
        _: int = dr.pop(b)
        b += 1
    print(len(dr))
    return 0


main()
"""
    exe_p = _build_win64(tmp_path, "b10_drain_only", pop_only_src, compat=False)
    rc2, out2, err2, pf2 = _run_with_peak_pf_mb(exe_p)
    assert rc2 == 0, err2
    assert out2.strip() == "0"
    assert pf2 < 15.0, f"drain2000 leaked: {pf2:.2f} MB"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bug9_unlimited_tuple_dynamic_index_win64(tmp_path: Path) -> None:
    tup65 = "(" + ", ".join(str(i * 3) for i in range(65)) + ")"
    tup256 = "(" + ", ".join(str((i * 7 + 1) & 0xFF) for i in range(256)) + ")"
    src_strict = f"""
def pick_local(i: int) -> int:
    t = {tup65}
    return t[i]


def main() -> int:
    t256 = {tup256}
    i: int = 200
    j: int = -1
    print("OK", pick_local(64), pick_local(-1), t256[i], t256[j])
    try:
        bad: int = pick_local(65)
        print("FAIL", bad)
    except IndexError:
        print("OOB_OK")
    return 0


main()
"""
    exe_s = _build_win64(tmp_path, "b9_strict", src_strict, compat=False)
    p_s = subprocess.run([str(exe_s)], capture_output=True, text=True, timeout=15)
    assert p_s.returncode == 0, p_s.stderr
    lines = [ln.strip() for ln in p_s.stdout.splitlines()]
    assert lines[0] == f"OK {64 * 3} {64 * 3} {(200 * 7 + 1) & 0xFF} {(255 * 7 + 1) & 0xFF}"
    assert lines[1] == "OOB_OK"

    exe_c = _build_win64(tmp_path, "b9_compat", src_strict, compat=True)
    p_c = subprocess.run([str(exe_c)], capture_output=True, text=True, timeout=15)
    assert p_c.returncode == 0, p_c.stderr
    assert [ln.strip() for ln in p_c.stdout.splitlines()] == lines


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
@pytest.mark.parametrize("compat", [False, True])
def test_bug3_exact_exception_hierarchy_win64(tmp_path: Path, compat: bool) -> None:
    bad_zip = (tmp_path / "bad.zip").as_posix()
    (tmp_path / "bad.zip").write_bytes(b"NOT_A_ZIP_ARCHIVE_DATA_1234567890")
    bad_tar = (tmp_path / "bad.tar").as_posix()
    (tmp_path / "bad.tar").write_bytes(b"\x01" * 1024)

    src = f"""
import json
import lzma
import struct
import tarfile
import zipfile
import zlib


def main() -> int:
    # 1. None of the 5 non-ValueError stdlib exceptions should be caught by ValueError
    c_zlib: str = "none"
    try:
        zlib.decompress(b"bad")
    except ValueError:
        c_zlib = "VE"
    except zlib.error:
        c_zlib = "zlib.error"

    c_zip: str = "none"
    try:
        zipfile.ZipFile("{bad_zip}", "r")
    except ValueError:
        c_zip = "VE"
    except zipfile.BadZipFile:
        c_zip = "BadZipFile"

    c_lzma: str = "none"
    try:
        lzma.decompress(b"bad")
    except ValueError:
        c_lzma = "VE"
    except lzma.LZMAError:
        c_lzma = "LZMAError"

    c_tar: str = "none"
    try:
        with tarfile.open("{bad_tar}", "r") as tf:
            _ = tf.getnames()
    except ValueError:
        c_tar = "VE"
    except tarfile.TarError:
        c_tar = "TarError"

    c_struct: str = "none"
    try:
        struct.unpack_u32_le(b"x", 0)
    except ValueError:
        c_struct = "VE"
    except struct.error:
        c_struct = "struct.error"

    # 2. JSONDecodeError IS a subclass of ValueError in CPython
    c_json_ve: str = "none"
    try:
        json.loads("{{bad")
    except ValueError:
        c_json_ve = "VE"
    except Exception:
        c_json_ve = "other"

    c_json_exact: str = "none"
    try:
        json.loads("{{bad")
    except json.JSONDecodeError:
        c_json_exact = "JSONDecodeError"
    except ValueError:
        c_json_exact = "VE"

    # 3. Plain ValueError must NOT be caught by ANY of the 6 module exceptions
    r_z: str = "none"
    try:
        int("abc")
    except zlib.error:
        r_z = "WRONG"
    except ValueError:
        r_z = "OK"

    r_zip: str = "none"
    try:
        int("abc")
    except zipfile.BadZipFile:
        r_zip = "WRONG"
    except ValueError:
        r_zip = "OK"

    r_lz: str = "none"
    try:
        int("abc")
    except lzma.LZMAError:
        r_lz = "WRONG"
    except ValueError:
        r_lz = "OK"

    r_tar: str = "none"
    try:
        int("abc")
    except tarfile.TarError:
        r_tar = "WRONG"
    except ValueError:
        r_tar = "OK"

    r_st: str = "none"
    try:
        int("abc")
    except struct.error:
        r_st = "WRONG"
    except ValueError:
        r_st = "OK"

    r_js: str = "none"
    try:
        int("abc")
    except json.JSONDecodeError:
        r_js = "WRONG"
    except ValueError:
        r_js = "OK"

    print(c_zlib, c_zip, c_lzma, c_tar, c_struct)
    print(c_json_ve, c_json_exact)
    print(r_z, r_zip, r_lz, r_tar, r_st, r_js)
    return 0


main()
"""
    mode = "compat" if compat else "strict"
    exe = _build_win64(tmp_path, f"b3_exc_{mode}", src, compat=compat)
    p = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    lines = [ln.strip() for ln in p.stdout.splitlines()]
    assert lines[0] == "zlib.error BadZipFile LZMAError TarError struct.error"
    assert lines[1] == "VE JSONDecodeError"
    assert lines[2] == "OK OK OK OK OK OK"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bug5_real_deflate_compression_and_interop_win64(tmp_path: Path) -> None:
    z_out = (tmp_path / "fasm_zlib.bin").as_posix()
    gz_out = (tmp_path / "fasm_gzip.gz").as_posix()
    zip_out = (tmp_path / "fasm_deflate.zip").as_posix()
    rnd_in = tmp_path / "rand.bin"
    rnd_bytes = random.Random(12345).randbytes(4096)
    rnd_in.write_bytes(rnd_bytes)
    rnd_out = (tmp_path / "fasm_rand.zlib").as_posix()
    txt_in = tmp_path / "sample.py"
    txt_bytes = Path(__file__).read_bytes()
    txt_in.write_bytes(txt_bytes)
    txt_out = (tmp_path / "fasm_txt.zlib").as_posix()

    src = f"""
import gzip
import zipfile
import zlib


def main() -> int:
    data: bytes = b"A" * 100000
    zb: bytes = zlib.compress(data, 9)
    with open("{z_out}", "wb") as fz:
        fz.write(zb)
    gb: bytes = gzip.compress(data, 9)
    with open("{gz_out}", "wb") as fg:
        fg.write(gb)
    with zipfile.ZipFile("{zip_out}", "w", zipfile.ZIP_DEFLATED, True, 9) as zf:
        zf.writestr_bytes("aaa.bin", data)
    with open("{rnd_in.as_posix()}", "rb") as fr:
        rb: bytes = fr.read()
    rc: bytes = zlib.compress(rb, 6)
    with open("{rnd_out}", "wb") as fro:
        fro.write(rc)
    with open("{txt_in.as_posix()}", "rb") as ft:
        tb: bytes = ft.read()
    tc: bytes = zlib.compress(tb, 6)
    with open("{txt_out}", "wb") as fto:
        fto.write(tc)
    print("SIZES", len(zb), len(gb), len(rc), len(tc))
    print("RT_OK", zlib.decompress(zb) == data, gzip.decompress(gb) == data)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "b5_deflate", src, compat=False)
    p = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    assert "RT_OK True True" in p.stdout

    expected_a = b"A" * 100000
    zb = (tmp_path / "fasm_zlib.bin").read_bytes()
    gb = (tmp_path / "fasm_gzip.gz").read_bytes()
    zp = tmp_path / "fasm_deflate.zip"
    rc = (tmp_path / "fasm_rand.zlib").read_bytes()
    tc = (tmp_path / "fasm_txt.zlib").read_bytes()

    # Must ACTUALLY compress (was 100,016 B / 100,122 B before!)
    assert len(zb) < 1000, f"zlib did not compress: {len(zb)} B"
    assert len(gb) < 1000, f"gzip did not compress: {len(gb)} B"
    assert zp.stat().st_size < 1000, f"zipfile did not compress: {zp.stat().st_size} B"
    assert len(tc) < len(txt_bytes), f"source text did not shrink: {len(tc)} vs {len(txt_bytes)}"
    # Incompressible random data falls back cleanly to stored block (+11 B max overhead)
    assert len(rc) <= len(rnd_bytes) + 16

    # CPython interoperability
    assert py_zlib.decompress(zb) == expected_a
    assert py_gzip.decompress(gb) == expected_a
    assert py_zlib.decompress(rc) == rnd_bytes
    assert py_zlib.decompress(tc) == txt_bytes
    with py_zipfile.ZipFile(zp, "r") as zf:
        assert zf.infolist()[0].compress_type == py_zipfile.ZIP_DEFLATED
        assert zf.infolist()[0].compress_size < 1000
        assert zf.read("aaa.bin") == expected_a


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bug7_ryu_float_roundtrip_cpython_parity_win64(tmp_path: Path) -> None:
    rng = random.Random(20261228)
    vals: list[float] = [
        0.0,
        -0.0,
        math.inf,
        -math.inf,
        math.nan,
        0.1,
        0.2,
        0.1 + 0.2,
        1.0 / 3.0,
        1e-4,
        1e-5,
        1e15,
        1e16,
        1.7976931348623157e308,
        2.2250738585072014e-308,
        2.225073858507201e-308,
        5e-324,
        1e-320,
        1e-310,
        1.0000000000000002,
        0.12345678901234568,
        9.99999999999999e20,
        123456789012345.67,
        math.pi,
        math.e,
        -1.8526756525774358e17,
    ]
    for exp in (0, 1, 2, 10, 500, 1022, 1023, 1024, 1075, 2045, 2046):
        for mant in (0, 1, 2, (1 << 52) - 1, 0x5555555555555, 1 << 51):
            if exp == 0 and mant == 0:
                continue
            b = (exp << 52) | mant
            vals.append(struct.unpack("<d", struct.pack("<Q", b))[0])
    while len(vals) < 5000:
        b = rng.getrandbits(64)
        if ((b >> 52) & 0x7FF) == 0x7FF:
            continue
        vals.append(struct.unpack("<d", struct.pack("<Q", b))[0])

    bin_p = tmp_path / "floats.bin"
    bin_p.write_bytes(b"".join(struct.pack("<d", x) for x in vals))
    src = f"""
import struct


def main() -> int:
    with open("{bin_p.as_posix()}", "rb") as f:
        raw: bytes = f.read()
    n: int = len(raw) // 8
    i: int = 0
    while i < n:
        x: float = struct.unpack_f64_le(raw, i * 8)
        print(str(x))
        i += 1
    return 0


main()
"""
    exe = _build_win64(tmp_path, "b7_ryu", src, compat=False)
    p = subprocess.run([str(exe)], capture_output=True, text=True, timeout=30, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    got = [ln.strip() for ln in p.stdout.splitlines()]
    assert len(got) == len(vals)
    for x, g in zip(vals, got, strict=True):
        assert g == str(x), f"Mismatch for {x!r}: got {g!r}, expected {str(x)!r}"
        if not math.isnan(x):
            assert float(g) == x, f"Round-trip failed for {x!r}: {g!r}"


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage296_linux64_elf_cross_asm(tmp_path: Path) -> None:
    tup65 = "(" + ", ".join(str(i) for i in range(65)) + ")"
    src = f"""
def main() -> int:
    d: dict[int, int] = {{}}
    d[1] = 10
    d[2] = 20
    v: int = d.pop(1)
    d.clear()
    t = {tup65}
    i: int = 64
    s: str = str(0.1 + 0.2)
    return v + t[i] + len(s)


main()
"""
    py_path = tmp_path / "s296_l64.py"
    elf_path = tmp_path / "s296_l64"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        elf_path,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    assert res.assemble_result.output_path.read_bytes()[:4] == b"\x7fELF"
