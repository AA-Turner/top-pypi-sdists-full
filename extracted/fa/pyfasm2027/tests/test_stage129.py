"""Stage 129 tests: for-in-Any (list/str/bytes + TypeError 43), tkinter _on_* event infer."""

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
def test_stage129_for_in_any_and_tk_event_infer_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s129_all",
        """
import tkinter as tk
from typing import Any

class Handler:
    def _on_mousewheel(self, event) -> int:
        return event.delta

    def _on_key_release(self, event=None) -> str:
        return event.keysym if event is not None else "none"

def sum_or_join(xs: Any) -> str:
    acc: str = ""
    for item in xs:
        if len(acc) > 0:
            acc = acc + ","
        acc = acc + str(item)
    else:
        acc = acc + "!"
    return acc

def main() -> None:
    a_list: Any = [1, "two", True]
    a_str: Any = "ab"
    a_bytes: Any = b"AB"
    h = Handler()
    ev = tk.Event(keysym="Return", delta=120)
    print(sum_or_join(a_list))
    print(sum_or_join(a_str))
    print(sum_or_join(a_bytes))
    print(h._on_mousewheel(ev), h._on_key_release(ev), h._on_key_release())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "1,two,True!",
        "a,b!",
        "65,66!",
        "120 Return none",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage129_for_in_any_typeerror_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s129_err",
        """
from typing import Any

def main() -> None:
    x: Any = 42
    for item in x:
        print(item)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 43


def test_stage129_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Any

def main() -> None:
    xs: Any = [10, 20, "x"]
    for it in xs:
        print(it)
"""
    py_path = tmp_path / "s129_l64.py"
    out_path = tmp_path / "s129_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s129_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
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
