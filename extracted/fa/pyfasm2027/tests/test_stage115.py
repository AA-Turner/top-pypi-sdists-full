"""Stage 115 tests: pure-FASM tagged `Any` / `DynValue` Phase 1 (`--compat` mode)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run_raw(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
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
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_stage115_strict_rejects_typing_any() -> None:
    src = """
from typing import Any

def f(x: Any) -> Any:
    return x
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_any.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage115_strict_rejects_bare_any_annotation() -> None:
    src = """
def f(x: Any) -> int:
    return 1
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_bare_any.py",
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            compat=False,
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage115_dynvalue_phase1_win64(tmp_path: Path) -> None:
    proc = _build_and_run_raw(
        tmp_path,
        "s115_dyn",
        """
from typing import Any

class Box:
    def __init__(self, v: int) -> None:
        self.v: int = v

def echo(x: Any) -> Any:
    return x

def main() -> None:
    a_none: Any = None
    a_int: Any = 42
    a_zero: Any = 0
    a_flt: Any = 1.5
    a_fzero: Any = -0.0
    a_nan: Any = float("nan")
    a_true: Any = True
    a_false: Any = False
    a_str: Any = "hello"
    a_empty_str: Any = ""
    a_bytes: Any = b"xy"
    a_empty_bytes: Any = b""
    b1: Box = Box(7)
    b2: Box = Box(7)
    a_obj: Any = b1
    a_obj2: Any = b2

    # Unbox and promotions
    n: int = a_int
    nb: int = a_true
    nf: float = a_flt
    nif: float = a_int
    nbf: float = a_true
    s: str = a_str
    bs: bytes = a_bytes
    bu: Box = a_obj
    print(n, nb, nf, nif, nbf, s, len(bs), bu.v)

    # Reassignment across tags
    cur: Any = 1
    cur = "now_str"
    cur = None
    cur = 2.5
    print(str(cur), cur is None, cur is not None, a_none is None, None is a_none, None is not a_int)

    # Heterogeneous dict[str, Any] and list[Any]
    d: dict[str, Any] = {"i": 9, "s": "ok", "n": None, "f": 3.25}
    di: int = d["i"]
    ds: str = d["s"]
    dn: Any = d["n"]
    df: float = d["f"]
    xs: list[Any] = [10, "hi", True, b"z", b1, None]
    x0: int = xs[0]
    x1: str = xs[1]
    x4: Box = xs[4]
    print(di, ds, dn is None, df, x0, x1, x4.v, xs[5] is None)

    # Optional round-trips
    oi_some: Optional[int] = 123
    oi_none: Optional[int] = None
    a_oi_some: Any = oi_some
    a_oi_none: Any = oi_none
    ri_some: Optional[int] = a_oi_some
    ri_none: Optional[int] = a_oi_none
    os_some: Optional[str] = "abc"
    a_os_some: Any = os_some
    rs_some: Optional[str] = a_os_some
    rs_none: Optional[str] = a_oi_none
    print(ri_some, ri_none is None, rs_some, rs_none is None, echo(a_str))

    # Truthiness
    print(
        bool(a_none),
        bool(a_zero),
        bool(a_int),
        bool(a_fzero),
        bool(a_flt),
        bool(a_nan),
        bool(a_false),
        bool(a_true),
        bool(a_empty_str),
        bool(a_str),
        bool(a_empty_bytes),
        bool(a_bytes),
        bool(a_obj),
    )

    # str() / print() formatting
    print(a_none, a_int, a_flt, a_true, a_false, a_str, a_bytes, a_obj)

    # Cross-type equality / inequality
    a_one: Any = 1
    a_one_f: Any = 1.0
    a_zero_f: Any = 0.0
    a_two: Any = 2
    a_str2: Any = "hello"
    a_str3: Any = "world"
    a_bytes2: Any = b"xy"
    a_bytes3: Any = b"xz"
    print(
        a_one == a_true,
        a_one == a_one_f,
        a_zero == a_false,
        a_zero == a_zero_f,
        a_one == a_two,
        a_one == a_flt,
        a_nan == a_nan,
        a_str == a_str2,
        a_str == a_str3,
        a_bytes == a_bytes2,
        a_bytes == a_bytes3,
        a_none == None,
        a_none != a_one,
        a_one == "1",
        a_one != "1",
        a_obj == b1,
        a_obj == a_obj2,
        a_obj == 1,
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "42 1 1.5 42.0 1.0 hello 2 7"
    assert lines[1] == "2.5 False True True True True"
    assert lines[2] == "9 ok True 3.25 10 hi 7 True"
    assert lines[3] == "123 True abc True hello"
    assert lines[4] == "False False True False True True False True False True False True True"
    assert lines[5] == "None 42 1.5 True False hello <bytes> <object>"
    assert lines[6] == (
        "True True True True False False False True False True False "
        "True True False True True False False"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
@pytest.mark.parametrize(
    ("name", "body"),
    [
        ("bad_str", '    x: Any = 42\n    s: str = x\n    print(s)'),
        ("bad_int", '    x: Any = "hi"\n    n: int = x\n    print(n)'),
        ("bad_flt", '    x: Any = None\n    f: float = x\n    print(f)'),
    ],
)
def test_stage115_bad_unbox_raises_typeerror_win64(
    tmp_path: Path, name: str, body: str
) -> None:
    proc = _build_and_run_raw(
        tmp_path,
        name,
        f"from typing import Any\n\ndef main() -> None:\n{body}\n\nmain()\n",
        compat=True,
    )
    assert proc.returncode == 43
    assert "TypeError: incompatible dynamic value type" in proc.stderr


def test_stage115_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def main() -> None:
    x: Any = 10
    y: Any = 10.0
    s: Any = "ok"
    n: int = x
    f: float = y
    print(x, y, s, n, f, bool(x), x is None, x == y, x != s)
"""
    py_path = tmp_path / "s115_l64.py"
    out_path = tmp_path / "s115_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s115_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    for sym in (
        "_rt_dyn_box",
        "_rt_dyn_tag",
        "_rt_dyn_unbox_int",
        "_rt_dyn_unbox_float",
        "_rt_dyn_truth",
        "_rt_dyn_to_str",
        "_rt_dyn_eq",
    ):
        assert sym in emit_res.asm
    if HAS_WIN64_FASM:
        res = build_file(
            py_path,
            out_path,
            target="linux64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=tmp_path / "cache",
            use_cache=False,
            compat=True,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
