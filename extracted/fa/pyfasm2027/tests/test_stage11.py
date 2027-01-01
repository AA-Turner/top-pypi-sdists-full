"""Stage 11 tests: bytes ops/bridge, reflected dunders, hmac, struct, pathlib, fnmatch, re."""

from __future__ import annotations

import hashlib
import hmac as py_hmac
import os
import re as py_re
import shutil
import struct as py_struct
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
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
def test_e2e_bytes_bridge_methods_iter_and_errors(tmp_path: Path) -> None:
    src = """
def main() -> None:
    s: str = "hello"
    u: str = "привет"
    enc: str = "ascii"
    b: bytes = s.encode()
    ba: bytes = s.encode(enc)
    bu: bytes = u.encode("utf-8")
    print(b == ba, b.decode(), bu.decode("utf-8"))
    print(b.hex(), bu.hex())
    print(b.startswith(b"he"), b.startswith(b"lo"), b.endswith(b"lo"), b.endswith(b"he"))
    print(b.find(b"ll"), b.find(b"zz"), b.find(b""))
    print(b"ab" * 3, 2 * b"xy", b"ab" * 0)
    print(bytes(), bytes(3), bytes([1, 2, 255]), bytes(b"ok"))
    print(101 in b, 122 not in b, b"ell" in b, b"xyz" not in b)
    acc: int = 0
    for ch in b"abc":
        acc += ch
    print(acc, [x + 1 for x in b"ab"], list(b"hi"), sum(b"\\x01\\x02\\x03"))
    try:
        bad: bytes = u.encode("ascii")
        print(bad)
    except ValueError:
        print("ascii_err_ok")
    try:
        bad_in: bool = 300 in b"a"
        print(bad_in)
    except ValueError:
        print("range_err_ok")
    try:
        bad_n: bytes = bytes(-1)
        print(bad_n)
    except ValueError:
        print("neg_err_ok")

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "bytes11", src)
    assert proc.returncode == 0, proc.stderr
    expected = "\n".join(
        [
            "True hello привет",
            f"{b'hello'.hex()} {'привет'.encode().hex()}",
            "True False True False",
            "2 -1 0",
            "b'ababab' b'xyxy' b''",
            "b'' b'\\x00\\x00\\x00' b'\\x01\\x02\\xff' b'ok'",
            "True True True True",
            f"{sum(b'abc')} {[98, 99]} {list(b'hi')} 6",
            "ascii_err_ok",
            "range_err_ok",
            "neg_err_ok",
        ]
    ) + "\n"
    assert proc.stdout == expected


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_reflected_dunders_and_numpy_rmul(tmp_path: Path) -> None:
    src = """
import numpy as np

class Box:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

    def __radd__(self, lhs: int) -> Box:
        return Box(lhs + self.val)

    def __rsub__(self, lhs: int) -> Box:
        return Box(lhs - self.val)

    def __rmul__(self, lhs: int) -> Box:
        return Box(lhs * self.val)

    def __rtruediv__(self, lhs: int) -> Box:
        return Box(lhs // self.val)

class DoubleBox(Box):
    def __init__(self, val: int) -> None:
        self.val = val

    def __rmul__(self, lhs: int) -> Box:
        return Box(lhs * self.val * 2)

def scale_box(k: int, b: Box) -> Box:
    return k * b

def main() -> None:
    b: Box = Box(5)
    print((10 + b).val, (12 - b).val, (3 * b).val, (20 / b).val)
    db: Box = DoubleBox(5)
    print(scale_box(3, db).val)
    a: np.NdArray = np.array([1.0, 2.0, 3.0])
    scaled: np.NdArray = 2.5 * a
    print(scaled)

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "rdunder11", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "15 7 15 4\n30\n[2.5, 5.0, 7.5]\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_hmac_and_struct_match_cpython(tmp_path: Path) -> None:
    long_key = b"K" * 80
    src = f"""
import hmac
import struct

def main() -> None:
    k1: bytes = b"secret"
    m1: bytes = "hello world".encode()
    k2: bytes = {long_key!r}
    h1: str = hmac.hmac_sha256(k1, m1)
    h2: str = hmac.hmac_sha256(k2, m1)
    print(h1)
    print(h2)
    print(hmac.compare_digest(hmac.hmac_sha256_bytes(k1, m1), hmac.hmac_sha256_bytes(k1, m1)))
    print(hmac.compare_digest(b"abc", b"abd"))

    print(struct.calcsize("<2hIfd"))
    print(struct.pack_u8(200).hex(), struct.unpack_i8(struct.pack_i8(-42)))
    b16l: bytes = struct.pack_i16_le(-1234)
    b16b: bytes = struct.pack_i16_be(-1234)
    b32l: bytes = struct.pack_i32_le(-123456789)
    b32b: bytes = struct.pack_u32_be(305419896)
    b64l: bytes = struct.pack_i64_le(-9876543210123)
    bfl: bytes = struct.pack_f64_le(3.25)
    bfb: bytes = struct.pack_f64_be(-12.5)
    print(b16l.hex(), struct.unpack_i16_le(b16l), struct.unpack_u16_le(b16l))
    print(b16b.hex(), struct.unpack_i16_be(b16b))
    print(b32l.hex(), struct.unpack_i32_le(b32l))
    print(b32b.hex(), struct.unpack_u32_be(b32b))
    print(b64l.hex(), struct.unpack_i64_le(b64l))
    print(bfl.hex(), struct.unpack_f64_le(bfl))
    print(bfb.hex(), struct.unpack_f64_be(bfb))
    arr_b: bytes = struct.pack_i32_list_le([1, -2, 300])
    print(struct.unpack_i32_list_le(arr_b))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "hs11", src)
    assert proc.returncode == 0, proc.stderr

    u16_le = py_struct.unpack("<H", py_struct.pack("<h", -1234))[0]
    expected = "\n".join(
        [
            py_hmac.new(b"secret", b"hello world", hashlib.sha256).hexdigest(),
            py_hmac.new(long_key, b"hello world", hashlib.sha256).hexdigest(),
            "True",
            "False",
            str(py_struct.calcsize("<2hIfd")),
            f"{py_struct.pack('B', 200).hex()} -42",
            f"{py_struct.pack('<h', -1234).hex()} -1234 {u16_le}",
            f"{py_struct.pack('>h', -1234).hex()} -1234",
            f"{py_struct.pack('<i', -123456789).hex()} -123456789",
            f"{py_struct.pack('>I', 305419896).hex()} 305419896",
            f"{py_struct.pack('<q', -9876543210123).hex()} -9876543210123",
            f"{py_struct.pack('<d', 3.25).hex()} 3.25",
            f"{py_struct.pack('>d', -12.5).hex()} -12.5",
            "[1, -2, 300]",
        ]
    ) + "\n"
    assert proc.stdout == expected


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_pathlib_fnmatch_and_re(tmp_path: Path) -> None:
    work_dir = tmp_path / "pl_dir"
    work_dir.mkdir()
    src = f"""
import fnmatch
import pathlib
import re

def main() -> None:
    base: pathlib.Path = pathlib.Path({str(work_dir)!r})
    p: pathlib.Path = base / "hello.txt"
    print(p.name(), p.stem(), p.suffix(), p.parent() == base)
    p.write_text("alpha\\nbeta")
    print(p.exists(), p.is_file(), p.is_dir(), p.read_text())
    pb: pathlib.Path = base.joinpath("raw.bin")
    pb.write_bytes(b"\\x00\\x01\\xff")
    print(pb.read_bytes().hex())
    p.unlink()
    pb.unlink()
    print(p.exists(), pb.exists())

    print(fnmatch.fnmatch("Report.CSV", "*.csv"), fnmatch.fnmatchcase("Report.CSV", "*.csv"))
    print(fnmatch.fnmatch("file3.py", "file[0-9].py"), fnmatch.fnmatch("fileA.py", "file[!0-9].py"))
    print(fnmatch.filter(["a.py", "B.PY", "c.txt", "d?.rs"], "*.py"))

    m: re.Match = re.search("(\\\\w+)=(\\\\d+)", "x=123 y=45")
    print(m.matched, m.group(0), m.group(1), m.group(2), m.span(2))
    mg: re.Match = re.match("<.*?>", "<a><b>")
    print(mg.group(0))
    ma: re.Match = re.fullmatch("(a|ab)+b", "abab")
    print(ma.matched, re.fullmatch("^\\\\d+$", "12a").matched)
    print(re.findall("\\\\d+", "a1 b22 c333"))
    print(re.sub("\\\\s+", "-", "a   b\\tc"))
    print(re.split("[,;]+", "x,y;;z"))
    print(re.escape("a.b[1]?"))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "pfr11", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "hello.txt hello .txt True\n"
        "True True False alpha\nbeta\n"
        "0001ff\n"
        "False False\n"
        "True False\n"
        "True True\n"
        "['a.py', 'B.PY']\n"
        "True x=123 x 123 (2, 5)\n"
        "<a>\n"
        "True False\n"
        "['1', '22', '333']\n"
        "a-b-c\n"
        "['x', 'y', 'z']\n"
        f"{py_re.escape('a.b[1]?')}\n"
    )


def test_tree_shaking_stage11() -> None:
    _, fib_res = compile_to_asm(
        "def fib(n: int) -> int:\n    return n if n < 2 else fib(n - 1) + fib(n - 2)\n"
        "print(fib(10))\n",
        filename="fib11.py",
        target="win64",
        sdk_path=SDK_DIR,
    )
    for sym in (
        "_rt_str_encode",
        "_rt_bytes_decode",
        "_rt_bytes_hex",
        "_rt_bytes_mul",
        "_rt_bytes_zero",
        "_rt_bytes_find",
        "_rt_float_to_bits",
        "_rt_bits_to_float",
    ):
        assert sym not in fib_res.asm


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage11_elf_and_optional_wsl(tmp_path: Path) -> None:
    src = (
        "import fnmatch\n"
        "import hmac\n"
        "import numpy as np\n"
        "import re\n"
        "import struct\n"
        "def main() -> None:\n"
        "    b: bytes = 'hi'.encode()\n"
        "    print(b.decode(), (b * 2).hex(), 104 in b, b.startswith(b'h'))\n"
        "    print(hmac.hmac_sha256(b'k', b'm'))\n"
        "    print(struct.unpack_f64_le(struct.pack_f64_le(1.5)))\n"
        "    print(fnmatch.fnmatch('foo.py', '*.py'))\n"
        "    print(re.findall('\\\\d+', 'a1b22'))\n"
        "    a: np.NdArray = 2.0 * np.array([1.0, 3.0])\n"
        "    print(a)\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    _, emit_res = compile_to_asm(
        src, filename="stage11.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage11_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2

    if HAS_WSL:
        wsl_bin = _win_to_wsl(res.output_path)
        proc = subprocess.run(
            ["wsl", "--", "sh", "-c", f"chmod +x '{wsl_bin}' && '{wsl_bin}'"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout == (
            f"hi {(b'hi' * 2).hex()} True True\n"
            f"{py_hmac.new(b'k', b'm', hashlib.sha256).hexdigest()}\n"
            "1.5\n"
            "True\n"
            "['1', '22']\n"
            "[2.0, 6.0]\n"
        )
