"""Stage 293 tests: exception type annotations & first-class values, dynamic
`raise expr` / `raise X from Y`, native multi-item `with`, and exact `--compat`
stdlib/OS exception mapping (`zlib.error`/`zipfile.BadZipFile`/`lzma.LZMAError` ->
`ValueError`, native `PermissionError` not downgraded to `Exception`).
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
def test_stage293_exc_values_raise_from_multi_with_strict_win64(tmp_path: Path) -> None:
    p1 = tmp_path / "in.txt"
    p2 = tmp_path / "out.txt"
    p3 = tmp_path / "exc_out.txt"
    p1.write_text("hello-stage293", encoding="utf-8")
    p1_s = str(p1).replace("\\", "\\\\")
    p2_s = str(p2).replace("\\", "\\\\")
    p3_s = str(p3).replace("\\", "\\\\")

    src = f"""
from typing import Optional


def try_raise_last(mode: int) -> None:
    last_err: Optional[Exception] = None
    if mode == 1:
        for _i in range(2):
            try:
                raise PermissionError("bad-secret")
            except PermissionError as exc:
                last_err = exc
    elif mode == 2:
        try:
            raise PermissionError()
        except PermissionError as exc2:
            last_err = exc2
    raise last_err or PermissionError("fallback")


def try_ifexp(flag: bool) -> None:
    raise ValueError("left") if flag else KeyError("right")


def main() -> int:
    # 1. Stored exception inside loop preserves code (PermissionError, NOT ValueError) and msg
    c1: str = ""
    m1: str = ""
    try:
        try_raise_last(1)
    except ValueError:
        c1 = "WRONG"
    except PermissionError as e1:
        c1 = "PERM"
        m1 = str(e1)
    print("R1", c1, m1)

    # 2. Empty-message PermissionError() is truthy (OptIsSome), NOT fallback
    c2: str = ""
    m2: str = "SENTINEL"
    try:
        try_raise_last(2)
    except PermissionError as e2:
        c2 = "PERM"
        m2 = str(e2)
    print("R2", c2, len(m2))

    # 3. None -> fallback
    c3: str = ""
    m3: str = ""
    try:
        try_raise_last(0)
    except PermissionError as e3:
        c3 = "PERM"
        m3 = str(e3)
    print("R3", c3, m3)

    # 4. raise X from last_exc and raise Y from None
    m4: str = ""
    c4: str = ""
    try:
        last_exc: Optional[Exception] = None
        try:
            raise EOFError("eof-cause")
        except EOFError as ex:
            last_exc = ex
        raise PermissionError("bad-pwd") from last_exc
    except ValueError:
        c4 = "WRONG"
    except PermissionError as e4:
        c4 = "PERM"
        m4 = str(e4)
    print("R4", c4, m4)

    m5: str = ""
    try:
        raise ValueError("clean") from None
    except ValueError as e5:
        m5 = str(e5)
    print("R5", m5)

    # 5. IfExp raise
    k_hit: str = ""
    try:
        try_ifexp(False)
    except ValueError:
        k_hit = "WRONG"
    except KeyError as ek:
        k_hit = str(ek)
    v_hit: str = ""
    try:
        try_ifexp(True)
    except KeyError:
        v_hit = "WRONG"
    except ValueError as ev:
        v_hit = str(ev)
    print("R6", v_hit, k_hit)

    # 6. Exception constructor as first-class value
    stored: ValueError = ValueError("stored-msg")
    s_hit: str = ""
    s_msg: str = ""
    try:
        raise stored
    except KeyError:
        s_hit = "WRONG"
    except ValueError as es:
        s_hit = "VAL"
        s_msg = str(es)
    print("R7", s_hit, s_msg)

    # 7. Native multi-item `with` (normal path)
    with open("{p1_s}", "r") as f1, open("{p2_s}", "w") as f2:
        txt: str = f1.read()
        f2.write(txt + "-copied")

    # 8. Native multi-item `with` (exception path still flushes/closes)
    w_hit: int = 0
    try:
        with open("{p1_s}", "r") as f3, open("{p3_s}", "w") as f4:
            f4.write(f3.read() + "-before-err")
            raise RuntimeError("boom")
    except RuntimeError:
        w_hit = 1
    print("W", w_hit)
    return 0


main()
"""
    exe = _build_win64(tmp_path, "stage293_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "R1 PERM bad-secret",
        "R2 PERM 0",
        "R3 PERM fallback",
        "R4 PERM bad-pwd",
        "R5 clean",
        "R6 left right",
        "R7 VAL stored-msg",
        "W 1",
    ]
    assert p2.read_text(encoding="utf-8") == "hello-stage293-copied"
    assert p3.read_text(encoding="utf-8") == "hello-stage293-before-err"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage293_compat_stdlib_exc_mapping_and_native_perm_win64(tmp_path: Path) -> None:
    zip_bad = tmp_path / "bad.zip"
    zip_bad.write_bytes(b"not-a-valid-zip-file")
    zip_bad_s = str(zip_bad).replace("\\", "\\\\")

    src = f"""
import lzma
import zipfile
import zlib
from typing import Optional


def run_case(kind):
    last_exc: Optional[Exception] = None
    try:
        if kind == 1:
            zlib.decompress(b"bad-zlib-stream")
        elif kind == 2:
            lzma.decompress(b"bad-lzma-stream")
        elif kind == 3:
            with zipfile.ZipFile("{zip_bad_s}", "r") as zf:
                zf.namelist()
    except (RuntimeError, zlib.error, zipfile.BadZipFile, lzma.LZMAError, EOFError) as exc:
        last_exc = exc
        raise PermissionError("wrong-pwd") from last_exc


def check_perm_isolation():
    hit = ""
    try:
        raise ValueError("not-perm")
    except PermissionError:
        hit = "WRONG"
    except ValueError as e:
        hit = "VAL:" + str(e)
    return hit


def main() -> int:
    for k in (1, 2, 3):
        got = ""
        try:
            run_case(k)
        except ValueError:
            got = "WRONG"
        except PermissionError as e:
            got = "PERM:" + str(e)
        print("C", k, got)
    print("ISO", check_perm_isolation())
    return 0


main()
"""
    exe = _build_win64(tmp_path, "stage293_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "C 1 PERM:wrong-pwd",
        "C 2 PERM:wrong-pwd",
        "C 3 PERM:wrong-pwd",
        "ISO VAL:not-perm",
    ]


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available for linux64 cross-asm")
def test_stage293_linux64_elf64(tmp_path: Path) -> None:
    src = """
from typing import Optional


def check(flag: bool) -> str:
    last_err: Optional[Exception] = None
    if flag:
        try:
            raise PermissionError("denied")
        except PermissionError as exc:
            last_err = exc
    try:
        raise last_err or PermissionError("fallback") from last_err
    except PermissionError as e2:
        return str(e2)


def main() -> int:
    with open("/tmp/a.txt", "r") as f1, open("/tmp/b.txt", "w") as f2:
        f2.write(f1.read())
    print(check(True))
    print(check(False))
    return 0


main()
"""
    py_path = tmp_path / "s293_linux.py"
    out_path = tmp_path / "s293_linux"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        out_path,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    elf = res.assemble_result.output_path.read_bytes()
    assert elf[:4] == b"\x7fELF"
