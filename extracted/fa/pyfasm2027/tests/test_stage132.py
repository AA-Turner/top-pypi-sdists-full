"""Stage 132 tests: singleton __new__, .configure(command=), multi-capture CTk closures."""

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
def test_stage132_singleton_new_win64(tmp_path: Path) -> None:
    (tmp_path / "store_mod.py").write_text(
        """
import threading

class Store:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(Store, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.count: int = 0
        self.inits: int = 1

    def bump(self) -> int:
        self.count += 1
        return self.count
""",
        encoding="utf-8",
    )
    proc = _build_and_run(
        tmp_path,
        "s132_singleton",
        """
from store_mod import Store

def main() -> None:
    a = Store()
    b = Store()
    print(a is b, a.inits, a.bump(), b.bump())

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "True 1 1 2"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage132_ctk_configure_multi_capture_and_winfo_children_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s132_ctk_cap",
        """
import customtkinter as ctk

class View(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkBaseClass) -> None:
        super().__init__(master)
        self.log: str = ""
        self.btns: list[ctk.CTkButton] = []
        tags: list[str] = ["alpha", "beta"]
        for t in tags:
            b = ctk.CTkButton(self, text=t)
            b.configure(command=lambda btn=b, lbl=t: self.record(lbl, btn))
            self.btns.append(b)
        unused_btn = ctk.CTkButton(
            self,
            text="u",
            command=lambda _ignored=self, msg="done": self.append_msg(msg),
        )
        self.btns.append(unused_btn)

    def record(self, lbl: str, btn: ctk.CTkButton) -> None:
        self.log = self.log + lbl + ":" + btn.text + "|"

    def append_msg(self, msg: str) -> None:
        self.log = self.log + msg

def main() -> None:
    app: ctk.CTk = ctk.CTk()
    v: View = View(app)
    v._dispatch_cb(1, "0")
    v._dispatch_cb(1, "1")
    v._dispatch_cb(2, "done")
    print(len(v.winfo_children()), v.log)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "3 alpha:alpha|beta:beta|done"


def test_stage132_rejects_used_varargs_in_new_and_strict() -> None:
    with pytest.raises(UnsupportedFeatureError, match=r"\*args/\*\*kwargs"):
        compile_to_asm(
            """
class Bad:
    _instance = None

    def __new__(cls, *args, **kwargs):
        print(args)
        if cls._instance is None:
            cls._instance = super(Bad, cls).__new__(cls)
        return cls._instance
""",
            filename="s132_bad_new.py",
            target="win64",
            compat=True,
        )
    with pytest.raises(UnsupportedFeatureError, match=r"\*args/\*\*kwargs"):
        compile_to_asm(
            """
class StrictBad:
    def __new__(cls, *args, **kwargs):
        return cls
""",
            filename="s132_strict_new.py",
            target="win64",
            compat=False,
        )


def test_stage132_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
class S:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(S, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.v: int = 7

def main() -> None:
    a = S()
    b = S()
    print(a is b, a.v)
"""
    py_path = tmp_path / "s132_l64.py"
    out_path = tmp_path / "s132_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "_singleton_S" in emit_res.asm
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
