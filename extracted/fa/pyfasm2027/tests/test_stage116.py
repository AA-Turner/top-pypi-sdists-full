"""Stage 116 tests: DynValue Phase 2 (arithmetic, ordering, isinstance, dynamic containers)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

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


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage116_dynvalue_phase2_win64(tmp_path: Path) -> None:
    proc = _build_and_run_raw(
        tmp_path,
        "s116_dyn2",
        """
from typing import Any

def main() -> None:
    ai: Any = 10
    aj: Any = 4
    af: Any = 2.5
    anan: Any = float("nan")
    ab: Any = True
    astr: Any = "hi"
    aby: Any = b"ab"
    al: list[Any] = [1, "two", None]
    ael: list[Any] = []
    ad: dict[str, Any] = {"a": 7, "items": al}
    aed: dict[str, Any] = {}
    a_list: Any = al
    a_elist: Any = ael
    a_dict: Any = ad
    a_edict: Any = aed

    # isinstance on Any (incl. bool subclass of int & tuple of types)
    print(
        isinstance(ai, int),
        isinstance(ab, int),
        isinstance(ai, bool),
        isinstance(ab, bool),
        isinstance(af, float),
        isinstance(astr, str),
        isinstance(aby, bytes),
        isinstance(a_list, list),
        isinstance(a_dict, dict),
        isinstance(af, (int, float)),
        isinstance(astr, (int, float)),
    )

    # Arithmetic (+, -, *, /, unary -/+) on Any and mixed Any/concrete
    s_cat: str = astr + "!"
    b_cat: bytes = aby + b"c"
    s_rep1: str = astr * 3
    s_rep2: str = 2 * astr
    b_rep1: bytes = aby * 2
    b_rep2: bytes = 2 * aby
    print(
        ai + aj,
        ai + af,
        ai - aj,
        ai - 3,
        10 - af,
        ai * aj,
        af * 2,
        ai / aj,
        ab + ai,
        -ai,
        -af,
        +ab,
        s_cat,
        len(b_cat),
        s_rep1,
        s_rep2,
        len(b_rep1),
        len(b_rep2),
    )

    # Ordering comparisons (incl. NaN returning False for all 4 operators)
    a_s2: Any = "hz"
    a_b2: Any = b"ac"
    print(
        aj < ai,
        ai <= 10,
        ai > aj,
        ai >= 10,
        ai >= 11,
        aj < af,
        anan < ai,
        anan <= ai,
        anan > ai,
        anan >= ai,
        astr < a_s2,
        a_s2 >= astr,
        aby < a_b2,
        a_b2 <= aby,
    )

    # Dynamic containers: truthiness, repr, len, get, nested get, set, contains
    print(
        bool(a_elist),
        bool(a_list),
        bool(a_edict),
        bool(a_dict),
        a_list,
        a_dict,
        len(astr),
        len(aby),
        len(a_list),
        len(a_dict),
    )
    a_dict["k"] = 99
    a_list[0] = 55
    print(
        a_dict["a"],
        a_dict["k"],
        a_dict["items"][1],
        a_list[0],
        astr[1],
        aby[0],
        "a" in a_dict,
        "zzz" not in a_dict,
        55.0 in a_list,
        None in a_list,
        "missing" in a_list,
        "h" in astr,
        "z" in astr,
        97 in aby,
        b"ab" in aby,
    )

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "True True False True True True True True True True False"
    assert (
        lines[1]
        == "14 12.5 6 7 7.5 40 5.0 2.5 11 -10 -2.5 1 hi! 3 hihihi hihi 4 4"
    )
    assert (
        lines[2]
        == "True True True True False False False False False False True True True False"
    )
    assert lines[3] == "False True False True <list> <dict> 2 2 3 2"
    assert lines[4] == "7 99 two 55 i 97 True True True True False True False True True"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
@pytest.mark.parametrize(
    ("name", "body", "expected_rc", "expected_err"),
    [
        ("div0", "    x: Any = 1\n    y: Any = 0.0\n    print(x / y)", 3, "ZeroDivisionError"),
        ("bad_add", '    x: Any = "a"\n    y: Any = 1\n    print(x + y)', 43, "TypeError"),
        ("bad_cmp", "    x: Any = None\n    y: Any = 1\n    print(x < y)", 43, "TypeError"),
        ("bad_sub", "    x: Any = 42\n    print(x[0])", 43, "TypeError"),
    ],
)
def test_stage116_runtime_errors_win64(
    tmp_path: Path, name: str, body: str, expected_rc: int, expected_err: str
) -> None:
    proc = _build_and_run_raw(
        tmp_path,
        name,
        f"from typing import Any\n\ndef main() -> None:\n{body}\n\nmain()\n",
        compat=True,
    )
    assert proc.returncode == expected_rc
    assert expected_err in proc.stderr


def test_stage116_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def main() -> None:
    ai: Any = 6
    aj: Any = 2
    al: list[Any] = [1, "x"]
    ad: dict[str, Any] = {"k": 9}
    x: Any = al
    d: Any = ad
    d["m"] = -ai + aj * 3
    print(isinstance(x, list), len(x), len(d), d["m"], "k" in d, x[0] < ai, ai / aj)
"""
    py_path = tmp_path / "s116_l64.py"
    out_path = tmp_path / "s116_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s116_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    for sym in (
        "_rt_dyn_add",
        "_rt_dyn_mul",
        "_rt_dyn_div",
        "_rt_dyn_neg",
        "_rt_dyn_cmp_order",
        "_rt_dyn_len",
        "_rt_dyn_getitem",
        "_rt_dyn_setitem",
        "_rt_dyn_contains",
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
