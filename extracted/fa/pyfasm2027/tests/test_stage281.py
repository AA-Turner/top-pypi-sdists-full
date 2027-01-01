"""Stage 281 tests: Win64 Unicode console output (`WriteConsoleW` when stdout/stderr
is attached to a real Windows console host regardless of CP866/OEM code page, with
leak-free `HeapFree` and raw UTF-8 `WriteFile` fallback for pipes/files).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage281_win64_utf8_pipe_and_console_asm(tmp_path: Path) -> None:
    src = """
def main() -> None:
    print("🚀 AetherCMS запущен и готов к работе!")
    print("• Публичный сайт: http://127.0.0.1:8000/")
    print("• Привет — проверка кодировки UTF-8")
"""
    entry = tmp_path / "s281_utf8.py"
    exe = tmp_path / "s281_utf8.exe"
    entry.write_text(src, encoding="utf-8")

    _, emit = compile_to_asm(src, filename="s281_utf8.py", target="win64", opt_level=2)
    for sym in ("GetConsoleMode", "MultiByteToWideChar", "WriteConsoleW", "HeapFree", "WriteFile"):
        assert sym in emit.asm

    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        check=False,
        timeout=15,
    )
    assert proc.returncode == 0, proc.stderr.decode("utf-8", errors="replace")
    lines = proc.stdout.decode("utf-8").splitlines()
    assert lines == [
        "🚀 AetherCMS запущен и готов к работе!",
        "• Публичный сайт: http://127.0.0.1:8000/",
        "• Привет — проверка кодировки UTF-8",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage281_real_cp866_console_writeconsolew(tmp_path: Path) -> None:
    """Spawn exe attached to a real CP866 console buffer and read back Unicode cells."""
    src = """
def main() -> None:
    print("Привет мир — AetherCMS готов!")
"""
    entry = tmp_path / "s281_con.py"
    exe = tmp_path / "s281_con.exe"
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
    exe_path = res.assemble_result.output_path

    # Run a detached Python probe that owns a hidden CP866 console, runs `exe_path`
    # with STD_OUTPUT_HANDLE pointing to a real console screen buffer, and reads back
    # UTF-16 characters directly via `ReadConsoleOutputCharacterW`.
    probe = tmp_path / "con_probe.py"
    out_file = tmp_path / "con_out.txt"
    probe.write_text(
        f"""
import ctypes
from ctypes import wintypes
import subprocess
from pathlib import Path

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.FreeConsole()
if not k32.AllocConsole():
    raise RuntimeError("AllocConsole failed")
k32.SetConsoleOutputCP(866)
GENERIC_RW = 0xC0000000
FILE_SHARE_RW = 0x3
conout = k32.CreateConsoleScreenBuffer(GENERIC_RW, FILE_SHARE_RW, None, 1, None)
if conout in (0, -1):
    raise RuntimeError("CreateConsoleScreenBuffer failed")
k32.SetConsoleActiveScreenBuffer(conout)

class _COORD(ctypes.Structure):
    _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

si = subprocess.STARTUPINFO()
si.dwFlags = subprocess.STARTF_USESTDHANDLES
k32.SetStdHandle(-11, conout)
k32.SetHandleInformation(conout, 1, 1)
rc = subprocess.run([r"{exe_path}"], close_fds=False, timeout=10).returncode
buf = ctypes.create_unicode_buffer(80)
read_n = wintypes.DWORD(0)
k32.ReadConsoleOutputCharacterW(conout, buf, 80, _COORD(0, 0), ctypes.byref(read_n))
Path(r"{out_file}").write_text(f"{{rc}}|{{buf.value.strip()}}", encoding="utf-8")
k32.CloseHandle(conout)
k32.FreeConsole()
""",
        encoding="utf-8",
    )
    creationflags = 0x00000008  # DETACHED_PROCESS
    sp = subprocess.run(
        [sys.executable, str(probe)],
        creationflags=creationflags,
        timeout=20,
        check=False,
    )
    assert sp.returncode == 0
    assert out_file.is_file()
    got = out_file.read_text(encoding="utf-8")
    assert got.startswith("0|"), got
    assert "Привет мир — AetherCMS готов!" in got, got


def test_stage281_linux64_unaffected() -> None:
    src = """
def main() -> None:
    print("🚀 Привет")
"""
    _, emit = compile_to_asm(src, filename="s281_l64.py", target="linux64", opt_level=2)
    assert "format ELF64" in emit.asm
    assert "WriteConsoleW" not in emit.asm
