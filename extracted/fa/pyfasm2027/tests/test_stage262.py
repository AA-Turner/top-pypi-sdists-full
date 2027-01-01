"""Stage 262 tests: Win32 UTF-16LE migration of MessageBoxW, CreateProcessW,
and ShellExecuteW (no remaining user-string ANSI *A Win32 APIs).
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


def _build_exe(tmp_path: Path, name: str, src: str) -> Path:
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
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage262_createprocessw_unicode_cwd_and_arg_win64(tmp_path: Path) -> None:
    child_dir = tmp_path / "папка_запуск"
    child_dir.mkdir()
    child_py = tmp_path / "child_u16.py"
    child_exe = child_dir / "помощник.exe"
    child_py.write_text(
        """
import os
import sys


def main() -> None:
    out_p: str = os.path.join(os.getcwd(), "отчёт.txt")
    with open(out_p, "w") as fw:
        fw.write(sys.argv[1])


if __name__ == "__main__":
    main()
""",
        encoding="utf-8",
    )
    build_file(
        child_py,
        child_exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    parent_exe = _build_exe(
        tmp_path,
        "parent_u16",
        f"""
import os
import subprocess


def main() -> None:
    cwd: str = {str(child_dir)!r}
    exe: str = {str(child_exe)!r}
    r: subprocess.CompletedProcess = subprocess.run([exe, "Привет_2027"], cwd=cwd)
    with open(os.path.join(cwd, "отчёт.txt"), "r") as fr:
        print(r.returncode, fr.read())


if __name__ == "__main__":
    main()
""",
    )
    proc = subprocess.run(
        [str(parent_exe)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip() == "0 Привет_2027"


def test_stage262_emits_wide_proc_msgbox_shell_and_linux64_cross() -> None:
    from pyfasmc.backend.emitter import AsmEmitter
    from pyfasmc.runtime.win64_runtime import emit_win64_runtime_tree_shaken

    src = """
import subprocess
import webbrowser


def main() -> None:
    if False:
        _ = subprocess.run(["cmd.exe", "/c", "exit", "0"])
        webbrowser.open("https://example.com")
"""
    _ir_w, res_w = compile_to_asm(src, target="win64", sdk_path=SDK_DIR)
    for sym in ("CreateProcessW", "ShellExecuteW", "MultiByteToWideChar"):
        assert sym in res_w.asm, f"missing {sym}"
    for legacy in ("CreateProcessA", "ShellExecuteA", "MessageBoxA"):
        assert legacy not in res_w.asm, f"unexpected legacy {legacy}"

    em = AsmEmitter()
    needed = emit_win64_runtime_tree_shaken(em, extra_roots=("_rt_sdk_message_box",))
    rendered = em.render().asm
    assert "user32" in needed
    assert "utf16_win" in needed
    assert "MessageBoxW" in rendered
    assert "_rt_utf8_to_utf16" in rendered
    assert "MessageBoxA" not in rendered

    src_l64 = """
import subprocess


def main() -> None:
    if False:
        _ = subprocess.run(["true"])
"""
    _ir_l, res_l = compile_to_asm(src_l64, target="linux64", sdk_path=SDK_DIR)
    assert "format ELF64" in res_l.asm
    assert "CreateProcessW" not in res_l.asm
    assert "MessageBoxW" not in res_l.asm
