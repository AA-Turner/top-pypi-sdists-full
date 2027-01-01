"""Stage 153 tests: native Win64 `subprocess` (`CreateProcessW`) and `argparse` formatters."""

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
    compat: bool = False,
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
def test_stage153_subprocess_and_argparse_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s153_proc",
        """
import argparse
import subprocess

def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="demo",
        description="desc",
        epilog="bye",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    help_txt: str = parser.format_help()
    print(
        parser.formatter_class,
        "desc" in help_txt,
        "bye" in help_txt,
    )
    r0: subprocess.CompletedProcess = subprocess.run(["cmd.exe", "/c", "exit", "0"])
    r7: subprocess.CompletedProcess = subprocess.run(
        ["cmd.exe", "/c", "exit", "7"], cwd="C:\\\\Windows"
    )
    rc3: int = subprocess.call(["cmd.exe", "/c", "exit", "3"])
    p: subprocess.Popen = subprocess.Popen(["cmd.exe", "/c", "exit", "0"])
    bad: subprocess.Popen = subprocess.Popen(["__no_such_pyfasm_exe_999__.exe"])
    print(r0.returncode, r7.returncode, rc3, p.pid > 0, p.returncode, bad.pid, bad.returncode)

if __name__ == "__main__":
    main()
""",
        compat=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "1 True True",
        "0 7 3 True 0 0 -1",
    ]


def test_stage153_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import argparse
import subprocess

def main() -> None:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="demo",
        description="d",
        epilog="e",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    p: subprocess.Popen = subprocess.Popen(["echo", "hi"])
    r: subprocess.CompletedProcess = subprocess.run(["echo", "ok"])
    print(parser.formatter_class, p.returncode, r.returncode)
"""
    py_path = tmp_path / "s153_l64.py"
    out_path = tmp_path / "s153_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=False,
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
            compat=False,
        )
        assert res.assemble_result.output_path.stat().st_size > 0
