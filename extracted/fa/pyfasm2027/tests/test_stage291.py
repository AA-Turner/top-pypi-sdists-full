"""Stage 291 tests: expanded standard Python built-in exception hierarchy
(`UnicodeError`, `UnicodeDecodeError`, `UnicodeEncodeError`, `EOFError`,
`StopIteration`, `LookupError`, `ArithmeticError`, `NameError`, `RecursionError`,
`AssertionError`, `MemoryError`, and `OSError` subclasses) on Win64 & Linux64.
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
def test_stage291_exception_hierarchy_strict_win64(tmp_path: Path) -> None:
    src = """
def main() -> int:
    # UnicodeDecodeError (code 25) -> UnicodeError -> ValueError, NOT UnicodeEncodeError
    d_hit: str = ""
    try:
        _s: str = b"\\xff".decode("ascii")
    except UnicodeEncodeError:
        d_hit = "WRONG"
    except UnicodeDecodeError:
        d_hit = "DEC"
    d_ue: int = 0
    try:
        _s2: str = b"\\xff".decode("ascii")
    except UnicodeError:
        d_ue = 1
    d_ve: int = 0
    try:
        _s3: str = b"\\xff".decode("ascii")
    except ValueError:
        d_ve = 1
    print("DEC", d_hit, d_ue, d_ve)

    # UnicodeEncodeError (code 26) -> UnicodeError -> ValueError, NOT UnicodeDecodeError
    e_hit: str = ""
    try:
        _b: bytes = "привет".encode("ascii")
    except UnicodeDecodeError:
        e_hit = "WRONG"
    except UnicodeEncodeError:
        e_hit = "ENC"
    e_ue: int = 0
    try:
        _b2: bytes = "привет".encode("ascii")
    except UnicodeError:
        e_ue = 1
    e_ve: int = 0
    try:
        _b3: bytes = "привет".encode("ascii")
    except ValueError:
        e_ve = 1
    print("ENC", e_hit, e_ue, e_ve)

    # Plain ValueError is NOT caught by UnicodeError / UnicodeDecodeError
    v_hit: str = ""
    try:
        _x: int = int("bad")
    except UnicodeError:
        v_hit = "WRONG"
    except ValueError:
        v_hit = "VAL"
    print("VAL", v_hit)

    # LookupError catches IndexError and KeyError
    l1: int = 0
    try:
        xs: list[int] = [1]
        _v: int = xs[5]
    except LookupError:
        l1 = 1
    l2: int = 0
    try:
        d: dict[str, int] = {}
        _dv: int = d["nope"]
    except LookupError:
        l2 = 1
    print("LOOKUP", l1, l2)

    # ArithmeticError catches ZeroDivisionError
    ar: int = 0
    try:
        z: int = 0
        _q: int = 1 // z
    except ArithmeticError:
        ar = 1
    print("ARITH", ar)

    # RuntimeError catches NotImplementedError and RecursionError
    r1: int = 0
    try:
        raise NotImplementedError("ni")
    except RuntimeError:
        r1 = 1
    r2: int = 0
    try:
        raise RecursionError("rec")
    except RuntimeError:
        r2 = 1
    print("RT", r1, r2)

    # ConnectionError catches BrokenPipeError and ConnectionResetError
    c1: int = 0
    try:
        raise BrokenPipeError("bp")
    except ConnectionError:
        c1 = 1
    c2: int = 0
    try:
        raise ConnectionResetError("cr")
    except ConnectionError:
        c2 = 1
    print("CONN", c1, c2)

    # OSError catches FileExistsError, IsADirectoryError, NotADirectoryError,
    # BrokenPipeError, ConnectionResetError
    o_cnt: int = 0
    for kind in [0, 1, 2, 3, 4]:
        try:
            if kind == 0:
                raise FileExistsError("fe")
            elif kind == 1:
                raise IsADirectoryError("id")
            elif kind == 2:
                raise NotADirectoryError("nd")
            elif kind == 3:
                raise BrokenPipeError("bp")
            else:
                raise ConnectionResetError("cr")
        except OSError:
            o_cnt += 1
    print("OS", o_cnt)

    # Explicit raise/except for EOFError, StopIteration, NameError, AssertionError, MemoryError
    ex_cnt: int = 0
    for kind2 in [0, 1, 2, 3, 4]:
        try:
            if kind2 == 0:
                raise EOFError("eof")
            elif kind2 == 1:
                raise StopIteration("stop")
            elif kind2 == 2:
                raise NameError("nm")
            elif kind2 == 3:
                raise AssertionError("asrt")
            else:
                raise MemoryError("mem")
        except (EOFError, StopIteration, NameError, AssertionError, MemoryError):
            ex_cnt += 1
    print("EXTRA", ex_cnt)

    # Tuple except (RuntimeError, EOFError, UnicodeDecodeError)
    t_cnt: int = 0
    try:
        raise EOFError("eof")
    except (RuntimeError, EOFError, UnicodeDecodeError):
        t_cnt += 1
    try:
        _t: str = b"\\xff".decode("ascii")
    except (RuntimeError, EOFError, UnicodeDecodeError):
        t_cnt += 1
    print("TUP", t_cnt)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s291_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "DEC DEC 1 1",
        "ENC ENC 1 1",
        "VAL VAL",
        "LOOKUP 1 1",
        "ARITH 1",
        "RT 1 1",
        "CONN 1 1",
        "OS 5",
        "EXTRA 5",
        "TUP 2",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage291_compat_main38_patterns_and_linux64_elf(tmp_path: Path) -> None:
    compat_src = """
import lzma
import zipfile
import zlib

def main() -> int:
    caught = 0
    try:
        raise EOFError("eof")
    except (RuntimeError, zlib.error, zipfile.BadZipFile, lzma.LZMAError, EOFError):
        caught += 1
    try:
        _ = b"\\xff".decode("ascii")
    except UnicodeDecodeError:
        caught += 1
    print("COMPAT", caught)
    return 0

main()
"""
    exe = _build_win64(tmp_path, "s291_compat", compat_src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip() == "COMPAT 2"

    if HAS_LINUX64_FASM:
        lin_src = """
def main() -> int:
    c: int = 0
    try:
        _s: str = b"\\xff".decode("ascii")
    except UnicodeDecodeError:
        c += 1
    try:
        _b: bytes = "привет".encode("ascii")
    except UnicodeEncodeError:
        c += 1
    try:
        raise EOFError("eof")
    except EOFError:
        c += 1
    try:
        xs: list[int] = [1]
        _v: int = xs[5]
    except LookupError:
        c += 1
    print(c)
    return 0

main()
"""
        ls = tmp_path / "s291_linux.py"
        ls.write_text(lin_src, encoding="utf-8")
        lo = tmp_path / "s291_linux"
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
