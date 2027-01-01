"""Stage 10 tests: operator overloading, f-string format specs, and pure-FASM stdlib."""

from __future__ import annotations

import base64
import hashlib
import os
import shutil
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
def test_e2e_operator_overloading_and_numpy_ops(tmp_path: Path) -> None:
    src = """
import numpy as np

class Vec:
    x: int
    y: int

    def __init__(self, x: int, y: int) -> None:
        self.x = x
        self.y = y

    def __add__(self, other: Vec) -> Vec:
        return Vec(self.x + other.x, self.y + other.y)

    def __sub__(self, other: Vec) -> Vec:
        return Vec(self.x - other.x, self.y - other.y)

    def __mul__(self, k: int) -> Vec:
        return Vec(self.x * k, self.y * k)

    def __truediv__(self, k: int) -> Vec:
        return Vec(self.x // k, self.y // k)

    def __floordiv__(self, k: int) -> Vec:
        return Vec(self.x // k, self.y // k)

    def __mod__(self, k: int) -> Vec:
        return Vec(self.x % k, self.y % k)

    def __pow__(self, k: int) -> Vec:
        return Vec(self.x ** k, self.y ** k)

    def __matmul__(self, other: Vec) -> int:
        return self.x * other.x + self.y * other.y

    def __neg__(self) -> Vec:
        return Vec(-self.x, -self.y)

    def __pos__(self) -> Vec:
        return Vec(self.x, self.y)

    def __eq__(self, other: Vec) -> bool:
        return self.x == other.x and self.y == other.y

    def __ne__(self, other: Vec) -> bool:
        return self.x != other.x or self.y != other.y

    def __lt__(self, other: Vec) -> bool:
        return (self.x * self.x + self.y * self.y) < (other.x * other.x + other.y * other.y)

    def __le__(self, other: Vec) -> bool:
        return (self.x * self.x + self.y * self.y) <= (other.x * other.x + other.y * other.y)

    def __gt__(self, other: Vec) -> bool:
        return (self.x * self.x + self.y * self.y) > (other.x * other.x + other.y * other.y)

    def __ge__(self, other: Vec) -> bool:
        return (self.x * self.x + self.y * self.y) >= (other.x * other.x + other.y * other.y)

    def __getitem__(self, i: int) -> int:
        return self.x if i == 0 else self.y

    def __setitem__(self, i: int, val: int) -> None:
        if i == 0:
            self.x = val
        else:
            self.y = val

    def __len__(self) -> int:
        return 2

class ScaledVec(Vec):
    def __init__(self, x: int, y: int) -> None:
        self.x = x
        self.y = y

    def __add__(self, other: Vec) -> Vec:
        return Vec((self.x + other.x) * 2, (self.y + other.y) * 2)

def combine(a: Vec, b: Vec) -> Vec:
    return a + b

def main() -> None:
    u: Vec = Vec(3, 4)
    v: Vec = Vec(1, 2)
    s: Vec = u + v
    d: Vec = u - v
    m: Vec = v * 3
    q: Vec = Vec(10, 8) // 2
    td: Vec = Vec(10, 8) / 2
    md: Vec = Vec(10, 7) % 4
    pw: Vec = Vec(2, 3) ** 3
    ng: Vec = -v
    ps: Vec = +v
    print(s.x, s.y, d.x, d.y, m.x, m.y)
    print(q.x, q.y, td.x, td.y, md.x, md.y, pw.x, pw.y)
    print(ng.x, ng.y, ps.x, ps.y, u @ v)
    print(u == Vec(3, 4), u != v, v < u, v <= v, u > v, u >= u)
    print(len(u), u[0], u[1])
    u[0] = 9
    u[1] = 11
    print(u[0], u[1])
    sv: Vec = ScaledVec(1, 2)
    cv: Vec = combine(sv, Vec(3, 4))
    print(cv.x, cv.y)

    a: np.NdArray = np.array([1.0, 2.0, 3.0, 4.0])
    b: np.NdArray = np.array([2.0, 4.0, 6.0, 8.0])
    c: np.NdArray = a + b
    sub_r: np.NdArray = b - a
    mul_r: np.NdArray = a * b
    div_r: np.NdArray = b / a
    neg_r: np.NdArray = -a
    print(c, sub_r, mul_r, div_r, neg_r)
    print(len(a), a[2])
    a[2] = 9.0
    print(a[2])
    m1: np.NdArray = np.zeros2d(2, 2)
    m1.set2(0, 0, 1.0)
    m1.set2(0, 1, 2.0)
    m1.set2(1, 0, 3.0)
    m1.set2(1, 1, 4.0)
    mm: np.NdArray = m1 @ m1
    print(mm.get2(0, 0), mm.get2(0, 1), mm.get2(1, 0), mm.get2(1, 1))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "op10", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "4 6 2 2 3 6\n"
        "5 4 5 4 2 3 8 27\n"
        "-1 -2 1 2 11\n"
        "True True True True True True\n"
        "2 3 4\n"
        "9 11\n"
        "8 12\n"
        "[3.0, 6.0, 9.0, 12.0] [1.0, 2.0, 3.0, 4.0] "
        "[2.0, 8.0, 18.0, 32.0] [2.0, 2.0, 2.0, 2.0] [-1.0, -2.0, -3.0, -4.0]\n"
        "4 3.0\n"
        "9.0\n"
        "7.0 10.0 15.0 22.0\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_fstring_format_specs_match_cpython(tmp_path: Path) -> None:
    src = """
import math

def main() -> None:
    x: float = 3.14159
    r: float = 1.999
    nz: float = -0.0
    nan_v: float = math.nan
    inf_v: float = math.inf
    ninf_v: float = -math.inf
    n: int = 42
    neg: int = -5
    s: str = "hi"
    w: str = "abcdef"
    print(f"{x:.2f}")
    print(f"{x:.0f}")
    print(f"{r:.2f}")
    print(f"{nz:.1f}")
    print(f"{nan_v:.2f}|{inf_v:.2f}|{ninf_v:.2f}")
    print(f"{n:04d}")
    print(f"{neg:04d}")
    print(f"{n:+d}|{neg:+d}")
    print(f"{255:x}|{255:X}|{10:b}|{63:o}")
    print(f"{neg:x}|{neg:X}")
    print(f"{s:>8}|{s:<8}|{s:*^7}|{w:.3s}")
    print(f"{n:>6d}|{x:08.2f}|{n:+06d}")

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "fmt10", src)
    assert proc.returncode == 0, proc.stderr

    x = 3.14159
    r = 1.999
    nz = -0.0
    nan_v = float("nan")
    inf_v = float("inf")
    ninf_v = float("-inf")
    n = 42
    neg = -5
    s = "hi"
    w = "abcdef"
    expected = "\n".join(
        [
            f"{x:.2f}",
            f"{x:.0f}",
            f"{r:.2f}",
            f"{nz:.1f}",
            f"{nan_v:.2f}|{inf_v:.2f}|{ninf_v:.2f}",
            f"{n:04d}",
            f"{neg:04d}",
            f"{n:+d}|{neg:+d}",
            f"{255:x}|{255:X}|{10:b}|{63:o}",
            f"{neg:x}|{neg:X}",
            f"{s:>8}|{s:<8}|{s:*^7}|{w:.3s}",
            f"{n:>6d}|{x:08.2f}|{n:+06d}",
        ]
    ) + "\n"
    assert proc.stdout == expected


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_time_and_random_stdlib(tmp_path: Path) -> None:
    src = """
import time
import random

def main() -> None:
    t0: float = time.monotonic()
    p0: float = time.perf_counter()
    wall: float = time.time()
    time.sleep(0.025)
    t1: float = time.monotonic()
    print(t1 - t0 >= 0.01, p0 >= 0.0, wall > 1700000000.0)

    r1: random.Random = random.Random(42)
    r2: random.Random = random.Random(42)
    ok_det: bool = True
    ok_rng: bool = True
    i: int = 0
    while i < 20:
        a: int = r1.randint(10, 20)
        b: int = r2.randint(10, 20)
        if a != b:
            ok_det = False
        if a < 10 or a > 20:
            ok_rng = False
        f1: float = r1.random()
        f2: float = r2.random()
        if f1 != f2:
            ok_det = False
        if f1 < 0.0 or f1 >= 1.0:
            ok_rng = False
        u1: float = r1.uniform(2.0, 5.0)
        u2: float = r2.uniform(2.0, 5.0)
        if u1 != u2 or u1 < 2.0 or u1 >= 5.0:
            ok_rng = False
        i += 1
    r1.seed(42)
    r2.seed(42)
    ci: int = r1.choice_int([100, 200, 300])
    cs: str = r2.choice_str(["alpha", "beta", "gamma"])
    print(ok_det, ok_rng, ci == 100 or ci == 200 or ci == 300)
    print(cs == "alpha" or cs == "beta" or cs == "gamma")

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "tr10", src)
    assert proc.returncode == 0, proc.stderr
    assert "QueryPerformanceCounter" in asm
    assert proc.stdout == "True True True\nTrue True True\nTrue\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_base64_and_hashlib_match_cpython(tmp_path: Path) -> None:
    src = """
import base64
import hashlib

def main() -> None:
    d0: bytes = b""
    d1: bytes = b"f"
    d2: bytes = b"fo"
    d3: bytes = b"foo"
    d4: bytes = b"foob"
    d5: bytes = b"fooba"
    d6: bytes = b"foobar"
    db: bytes = b"hi\\x00\\xff"
    print(base64.b64encode(d0))
    print(base64.b64encode(d1))
    print(base64.b64encode(d2))
    print(base64.b64encode(d3))
    print(base64.b64encode(d4))
    print(base64.b64encode(d5))
    print(base64.b64encode(d6))
    print(base64.b64encode(db))
    print(base64.b64decode(base64.b64encode(db)) == db)
    print(base64.b64decode(b"Zm 9v\\r\\nYmFy") == d6)
    print(base64.b64decode(b"") == d0)
    print(hashlib.sha256(b""))
    print(hashlib.sha256(b"abc"))
    print(hashlib.sha256(b""" + ('"' + "a" * 200 + '"') + """))
    print(hashlib.sha256(b"\\x00\\xff\\x01"))
    print(len(hashlib.sha256_bytes(b"abc")))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "bh10", src)
    assert proc.returncode == 0, proc.stderr

    samples = [b"", b"f", b"fo", b"foo", b"foob", b"fooba", b"foobar", b"hi\x00\xff"]
    expected_lines = [repr(base64.b64encode(s)) for s in samples]
    expected_lines.extend(
        [
            "True",
            "True",
            "True",
            hashlib.sha256(b"").hexdigest(),
            hashlib.sha256(b"abc").hexdigest(),
            hashlib.sha256(b"a" * 200).hexdigest(),
            hashlib.sha256(b"\x00\xff\x01").hexdigest(),
            "32",
        ]
    )
    assert proc.stdout == "\n".join(expected_lines) + "\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_csv_and_json_stdlib(tmp_path: Path) -> None:
    src = '''
import csv
import json

def main() -> None:
    raw: str = 'name,note,val\\r\\n"Smith, Joe","he said ""hi""",42\\r\\nplain,ok,7\\r\\n'
    rows: list[list[str]] = csv.parse(raw)
    print(len(rows), rows[1][0], rows[1][1], rows[1][2])
    print(csv.parse_line("a,b,", ","))
    out_csv: str = csv.dumps(rows)
    print(csv.parse(out_csv)[1][1])

    doc: str = (
        '{"s": "hi\\\\n\\\\"yo\\\\"", "n": -12, "f": 1.25, "e": 1.5e2, '
        '"b": true, "bf": false, "z": null, "arr": [1, 2, 3]}'
    )
    v: json.JsonValue = json.loads(doc)
    print(len(v), v["s"].as_str(), v["n"].as_int(), v["n"].as_float())
    print(v["f"].as_float(), v["e"].as_float(), v["b"].as_bool(), v["bf"].as_bool())
    print(v["z"].kind, len(v["arr"]), v["arr"].at(2).as_int(), v.has_key("missing"))
    print(json.dumps_str('a"b\\nc'))
    print(json.dumps_bool(True), json.dumps_bool(False), json.dumps_int(99))
    print(json.dumps_list_str(["x", "y"]))
    print(json.dumps_dict_str_int({"a": 1}))
    print(json.dumps_dict_str_str({"k": "v"}))

if __name__ == "__main__":
    main()
'''
    proc, _ = _build_and_run_win64(tmp_path, "cj10", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        '3 Smith, Joe he said "hi" 42\n'
        "['a', 'b', '']\n"
        'he said "hi"\n'
        '8 hi\n"yo" -12 -12.0\n'
        "1.25 150.0 True False\n"
        "null 3 3 False\n"
        '"a\\"b\\nc"\n'
        "true false 99\n"
        '["x", "y"]\n'
        '{"a": 1}\n'
        '{"k": "v"}\n'
    )


def test_tree_shaking_and_merged_sleep_import() -> None:
    _, fib_res = compile_to_asm(
        "def fib(n: int) -> int:\n    return n if n < 2 else fib(n - 1) + fib(n - 2)\n"
        "print(fib(10))\n",
        filename="fib_shake.py",
        target="win64",
        sdk_path=SDK_DIR,
    )
    for sym in (
        "_rt_int_to_base",
        "_rt_float_to_fixed",
        "_rt_time_monotonic",
        "_rt_bytes_from_list",
        "QueryPerformanceCounter",
    ):
        assert sym not in fib_res.asm

    _, both_res = compile_to_asm(
        "import time\nimport pygame\ntime.sleep(0.01)\nprint(pygame.K_ESCAPE)\n",
        filename="both_sleep.py",
        target="win64",
        sdk_path=SDK_DIR,
    )
    assert both_res.asm.count("Sleep,'Sleep'") <= 1
    assert both_res.asm.count("Sleep, 'Sleep'") <= 1


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage10_elf_and_optional_wsl(tmp_path: Path) -> None:
    src = (
        "import base64\n"
        "import csv\n"
        "import hashlib\n"
        "import json\n"
        "import numpy as np\n"
        "import random\n"
        "import time\n"
        "def main() -> None:\n"
        "    a: np.NdArray = np.array([1.0, 2.0])\n"
        "    b: np.NdArray = np.array([3.0, 4.0])\n"
        "    c: np.NdArray = a + b\n"
        "    print(f'{c[0]:.1f}|{c[1]:.1f}|{255:04X}|{len(c)}')\n"
        "    t0: float = time.monotonic()\n"
        "    time.sleep(0.01)\n"
        "    t1: float = time.monotonic()\n"
        "    rng: random.Random = random.Random(7)\n"
        "    rv: int = rng.randint(1, 10)\n"
        "    print(t1 >= t0, 1 <= rv <= 10)\n"
        "    print(base64.b64encode(b'foo'), hashlib.sha256(b'abc'))\n"
        "    print(csv.parse_line('a,\"b,c\"', ',')[1])\n"
        "    print(json.loads('{\"k\": 5}')['k'].as_int())\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    _, emit_res = compile_to_asm(
        src, filename="stage10.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage10_elf", source_map=emit_res.source_map, use_cache=False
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
            "4.0|6.0|00FF|2\n"
            "True True\n"
            f"b'Zm9v' {hashlib.sha256(b'abc').hexdigest()}\n"
            "b,c\n"
            "5\n"
        )
