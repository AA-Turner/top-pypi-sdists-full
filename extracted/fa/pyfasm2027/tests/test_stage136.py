"""Stage 136 tests: compat ctypes desktop calls, __main__ local import, pure-IR str.count()."""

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
def test_stage136_ctypes_main_guard_import_and_str_count_win64(tmp_path: Path) -> None:
    src = """
import ctypes
import sys

APP_ID: str = "pyfasm.test.stage136"
ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)

def show_err(msg: str) -> None:
    if len(msg) > 9999:
        ctypes.windll.user32.MessageBoxW(0, msg, "Err", 0x10)

def main() -> None:
    show_err("ok")
    print("ababa".count("aba"), "aaaa".count("aa"), "abc".count(""), "".count("x"))

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        print(traceback.format_exc(), str(e), file=sys.stderr)
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s136_all.py",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "_rt_sdk_message_box" in emit_res.asm

    proc = _build_and_run(tmp_path, "s136_all", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 2 4 0"

    proc_strict = _build_and_run(
        tmp_path,
        "s136_strict_cnt",
        """
def main() -> None:
    print("hello world hello".count("hello"), "xy".count(""))

if __name__ == "__main__":
    main()
""",
        compat=False,
    )
    assert proc_strict.returncode == 0, proc_strict.stderr
    assert proc_strict.stdout.strip() == "2 3"


def test_stage136_rejects_unknown_ctypes_and_strict() -> None:
    with pytest.raises(UnsupportedFeatureError, match="ctypes"):
        compile_to_asm(
            """
import ctypes
ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("x")
""",
            filename="s136_strict_ct.py",
            target="win64",
            compat=False,
        )
    with pytest.raises(UnsupportedFeatureError, match="ctypes"):
        compile_to_asm(
            """
import ctypes
ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("x")
d = ctypes.CDLL("foo.dll")
""",
            filename="s136_mixed_ct.py",
            target="win64",
            compat=True,
        )


def test_stage136_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import ctypes

def maybe_popup(msg: str) -> None:
    if False:
        ctypes.windll.user32.MessageBoxW(0, msg, "T", 0)

def main() -> None:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("x")
    print("a|b|c".count("|"), "aa".count(""))
"""
    py_path = tmp_path / "s136_l64.py"
    out_path = tmp_path / "s136_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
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
