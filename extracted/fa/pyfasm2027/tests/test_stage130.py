"""Stage 130 tests: DYN_TUPLE=9, str.splitlines(), enumerate(Any), _tk_event leaf."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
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
def test_stage130_dyn_tuple_list_unpack_enumerate_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s130_all",
        """
from typing import Any
import tkinter as tk
import customtkinter as ctk

def main() -> None:
    t: Any = ("#fff", "#000")
    t_empty: Any = ()
    print(
        isinstance(t, tuple),
        isinstance(t, list),
        isinstance(t, (tuple, list)),
        str(t),
        len(t),
        t[0],
        "#000" in t,
        bool(t),
        bool(t_empty),
    )
    segs: list[tuple[str, str, Any]] = [("hi", "text", None), ("code", "inline", "u")]
    blk: dict[str, Any] = {"segments": segs}
    got_segs: Any = blk["segments"]
    out: str = ""
    for txt, tag, url in got_segs:
        u_s: str = str(url) if url is not None else "-"
        out = out + f"{txt}:{tag}:{u_s}|"
    print(out)

    a_lines: Any = "line1\\r\\nline2\\nline3\\rline4\\n"
    sl: list[str] = a_lines.splitlines()
    print(len(sl), ",".join(sl))

    items_a: Any = ["a", "b"]
    enum_out: str = ""
    for idx, val in enumerate(items_a, 1):
        enum_out = enum_out + f"{idx}={val} "
    ev_tk = tk.Event(delta=120)
    ev_ctk = ctk.Event(delta=240)
    print(enum_out.strip(), ev_tk.delta, ev_ctk.delta)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "True False True <tuple> 2 #fff True True False",
        "hi:text:-|code:inline:u|",
        "4 line1,line2,line3,line4",
        "1=a 2=b 120 240",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage130_dyn_tuple_immutable_and_splitlines_strict_win64(tmp_path: Path) -> None:
    proc_err = _build_and_run(
        tmp_path,
        "s130_immut",
        """
from typing import Any

def main() -> None:
    t: Any = (1, 2)
    t[0] = 9

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc_err.returncode == 43

    proc_sl = _build_and_run(
        tmp_path,
        "s130_sl_strict",
        """
def main() -> None:
    print(len("".splitlines()), ",".join("a\\r\\nb\\nc\\r".splitlines()))

if __name__ == "__main__":
    main()
""",
        compat=False,
    )
    assert proc_sl.returncode == 0, proc_sl.stderr
    assert proc_sl.stdout.strip() == "0 a,b,c"


def test_stage130_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def main() -> None:
    t: Any = ("a", 1)
    xs: Any = [t]
    for k, v in xs:
        print(isinstance(t, tuple), str(t), k, v)
"""
    py_path = tmp_path / "s130_l64.py"
    out_path = tmp_path / "s130_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s130_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "_rt_str_tuple_repr" in emit_res.asm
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
