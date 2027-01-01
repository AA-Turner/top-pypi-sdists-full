"""Stage 78 tests: `with` `__enter__`/`__exit__`, `Lock`, `Thread(target=...)`, nested if-def."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage78_with_enter_exit_and_lock_strict_win64(tmp_path: Path) -> None:
    src = """
import threading

class Guard:
    log: list[str]
    tag: str

    def __init__(self, log: list[str], tag: str) -> None:
        self.log = log
        self.tag = tag

    def __enter__(self) -> str:
        self.log.append("enter:" + self.tag)
        return "val:" + self.tag

    def __exit__(self) -> None:
        self.log.append("exit:" + self.tag)

def main() -> None:
    log: list[str] = []
    with Guard(log, "ok") as g:
        log.append(g)
    try:
        with Guard(log, "err"):
            raise ValueError("boom")
    except ValueError:
        log.append("caught")
    lock: threading.Lock = threading.Lock()
    print(lock.locked())
    with lock as lk:
        print(lk.locked())
    print(lock.locked())
    for item in log:
        print(item)

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s78_with.py"
    exe_path = tmp_path / "s78_with.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "False",
        "True",
        "False",
        "enter:ok",
        "val:ok",
        "exit:ok",
        "enter:err",
        "exit:err",
        "caught",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage78_thread_target_and_nested_if_def_compat_win64(tmp_path: Path) -> None:
    src = """
import threading

class Box:
    def __init__(self):
        self.lock = threading.Lock()
        self.result = 0

    def trigger(self, active, base):
        if active:
            def worker():
                with self.lock:
                    self.result = base + 42

            threading.Thread(target=worker, daemon=True).start()

def main():
    b = Box()
    b.trigger(True, 8)
    print(b.result)
    print(b.lock.locked())

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s78_thr.py"
    exe_path = tmp_path / "s78_thr.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == ["50", "False"]


def test_stage78_lock_and_thread_linux64_asm() -> None:
    src = """
import threading

def main():
    lk = threading.Lock()
    if True:
        def job():
            with lk:
                print(1)
        threading.Thread(target=job, daemon=True).start()
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s78_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm
