"""Stage 261 tests: Win32 UTF-8 <-> UTF-16LE migration (*W APIs) for
GetCommandLineW, CreateFileW, GetFileAttributesW, DeleteFileW, MoveFileExW,
CreateDirectoryW, RemoveDirectoryW, FindFirstFileW/FindNextFileW,
GetCurrentDirectoryW, GetFullPathNameW, and GetEnvironmentVariableW.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()

_LEGACY_ANSI_SYMS = (
    "CreateFileA",
    "GetFileAttributesA",
    "DeleteFileA",
    "MoveFileExA",
    "CreateDirectoryA",
    "RemoveDirectoryA",
    "FindFirstFileA",
    "FindNextFileA",
    "GetCurrentDirectoryA",
    "GetFullPathNameA",
    "GetEnvironmentVariableA",
    "GetCommandLineA",
)


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    args: tuple[str, ...] = (),
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage261_unicode_paths_argv_and_env_win64(tmp_path: Path) -> None:
    src = """
import os
import sys


def main() -> None:
    base: str = sys.argv[1]
    sub: str = os.path.join(base, "папка_тест")
    os.mkdir(sub)
    f1: str = os.path.join(sub, "файл_план.txt")
    f2: str = os.path.join(sub, "итог_план.txt")
    with open(f1, "w") as fw:
        fw.write("привет мир")
    has_dir: bool = os.path.isdir(sub)
    has_f1: bool = os.path.isfile(f1)
    abs_f1: str = os.path.abspath(f1)
    names: list[str] = os.listdir(sub)
    os.replace(f1, f2)
    with open(f2, "r") as fr:
        body: str = fr.read()
    ev: str = os.getenv("PYFASMC_U16_VAL", "")
    cwd: str = os.getcwd()
    os.remove(f2)
    os.rmdir(sub)
    print(has_dir, has_f1, len(names), names[0], body, ev, os.path.exists(sub))
    print(abs_f1.endswith("файл_план.txt"), len(cwd) > 0)


if __name__ == "__main__":
    main()
"""
    root_cyr = tmp_path / "корень_тест"
    root_cyr.mkdir()
    env = dict(os.environ)
    env["PYFASMC_U16_VAL"] = "ФИНАНСЫ_2027"
    proc = _build_and_run(tmp_path, "s261_u16", src, args=(str(root_cyr),), env=env)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "True True 1 файл_план.txt привет мир ФИНАНСЫ_2027 False",
        "True True",
    ]


def test_stage261_emits_wide_apis_no_legacy_ansi_and_linux64_cross() -> None:
    src = """
import os
import sys


def main() -> None:
    a: str = sys.argv[1]
    s1: str = os.getcwd()
    s2: str = os.path.abspath(a)
    s3: str = os.getenv("HOME", "")
    b1: bool = os.path.exists(a)
    b2: bool = os.path.isfile(a)
    b3: bool = os.path.isdir(a)
    os.mkdir(a)
    os.rmdir(a)
    ns: list[str] = os.listdir(a)
    os.replace(a, a)
    os.remove(a)
    with open(a, "r") as f:
        print(s1, s2, s3, b1, b2, b3, len(ns), f.read())
"""
    _ir_w, res_w = compile_to_asm(src, target="win64", sdk_path=SDK_DIR)
    for sym in (
        "CreateFileW",
        "GetFileAttributesW",
        "DeleteFileW",
        "MoveFileExW",
        "CreateDirectoryW",
        "RemoveDirectoryW",
        "FindFirstFileW",
        "FindNextFileW",
        "GetCurrentDirectoryW",
        "GetFullPathNameW",
        "GetEnvironmentVariableW",
        "GetCommandLineW",
        "MultiByteToWideChar",
        "WideCharToMultiByte",
    ):
        assert sym in res_w.asm, f"missing {sym}"
    for legacy in _LEGACY_ANSI_SYMS:
        assert legacy not in res_w.asm, f"unexpected legacy {legacy}"

    _ir_l, res_l = compile_to_asm(src, target="linux64", sdk_path=SDK_DIR)
    assert "format ELF64" in res_l.asm
    assert "CreateFileW" not in res_l.asm
    assert "WideCharToMultiByte" not in res_l.asm
