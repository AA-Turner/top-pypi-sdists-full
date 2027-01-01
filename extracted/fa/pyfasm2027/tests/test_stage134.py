"""Stage 134 tests: threading.Thread(args=...) start & single-threaded UI queue lowering."""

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
def test_stage134_thread_args_and_ui_queue_dispatch_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s134_q",
        """
import queue
import threading

class App:
    def __init__(self) -> None:
        self.ui_queue = queue.Queue()
        self.log: list[str] = []

    def _poll_ui_queue(self):
        try:
            while not self.ui_queue.empty():
                callback, args = self.ui_queue.get_nowait()
                callback(*args)
        except Exception:
            pass

    def run_on_ui_thread(self, callback, *args):
        self.ui_queue.put((callback, args))

    def set_status(self, msg: str, code: int) -> None:
        def _update():
            self.log.append(f"{msg}:{code}")

        self.run_on_ui_thread(_update)

    def start_job(self, tag: str, num: int) -> None:
        t = threading.Thread(target=self._worker, args=(tag, num), daemon=True)
        t.start()

    def _worker(self, tag: str, num: int) -> None:
        self.run_on_ui_thread(self._finish, tag, num * 2)

    def _finish(self, tag: str, val: int) -> None:
        self.log.append(f"{tag}={val}")

def main() -> None:
    app: App = App()
    app.set_status("ok", 200)
    app.start_job("ans", 21)
    threading.Thread(target=app._worker, args=("x", 5), daemon=True).start()
    app._poll_ui_queue()
    print("|".join(app.log))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "ok:200|ans=42|x=10"


def test_stage134_strict_mode_unchanged() -> None:
    with pytest.raises(UnsupportedFeatureError, match=r"\*args/\*\*kwargs"):
        compile_to_asm(
            """
class S:
    def run(self, cb, *args):
        return None
""",
            filename="s134_strict.py",
            target="win64",
            compat=False,
        )


def test_stage134_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
import queue
import threading

class Runner:
    def __init__(self) -> None:
        self.ui_queue = queue.Queue()
        self.out: int = 0

    def _poll(self):
        while not self.ui_queue.empty():
            cb, args = self.ui_queue.get_nowait()
            cb(*args)

    def run_on_ui_thread(self, cb, *args):
        self.ui_queue.put((cb, args))

    def _apply(self, a: int, b: int) -> None:
        self.out = a + b

    def go(self, a: int, b: int) -> None:
        th = threading.Thread(target=self._w, args=(a, b), daemon=True)
        th.start()

    def _w(self, a: int, b: int) -> None:
        self.run_on_ui_thread(self._apply, a, b)

def main() -> None:
    r: Runner = Runner()
    r.go(19, 23)
    print(r.out)
"""
    py_path = tmp_path / "s134_l64.py"
    out_path = tmp_path / "s134_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "_apply" in emit_res.asm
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
