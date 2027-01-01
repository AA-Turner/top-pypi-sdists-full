"""Stage 237 tests: ribbon `callbacks['k'](...)` & `--compat` `Optional[str]` slicing."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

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
def test_stage237_ribbon_subscript_and_opt_str_slice_win64(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Ribbon:
    def __init__(self, callbacks: dict[str, Callable]) -> None:
        self.callbacks = callbacks

    def trigger(self, q: str) -> None:
        if q and "search" in self.callbacks:
            self.callbacks["search"](q)
        elif "find" in self.callbacks:
            self.callbacks["find"]()

class App:
    log: str

    def __init__(self) -> None:
        self.log = ""
        callbacks = {
            "search": self.do_search,
            "find": self.do_find,
        }
        self.ribbon = Ribbon(callbacks)

    def do_search(self, q: str) -> None:
        self.log = self.log + "S:" + q + "|"

    def do_find(self) -> None:
        self.log = self.log + "F|"

def main() -> None:
    app = App()
    app.ribbon.trigger("abc")
    app.ribbon.trigger("")
    meta: dict[str, str] = {"desc": "HelloWorld"}
    print(app.log, meta.get("desc")[:5], len(meta.get("missing")[:5]))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s237_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "S:abc|F| Hello 0"


def test_stage237_strict_rejects_optional_str_slice() -> None:
    src = """
def f(d: dict[str, str]) -> str:
    return d.get("k")[:3]

def main() -> None:
    print(f({"k": "abcd"}))

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage237_linux64_ribbon_subscript_and_opt_str_slice_cross_compile(
    tmp_path: Path,
) -> None:
    src = """
from typing import Callable

class Bar:
    def __init__(self, cbs: dict[str, Callable]) -> None:
        self.cbs = cbs

    def run(self, q: str) -> None:
        self.cbs["go"](q)

class Host:
    out: str

    def __init__(self) -> None:
        self.out = ""
        cbs = {"go": self.on_go}
        self.bar = Bar(cbs)

    def on_go(self, q: str) -> None:
        self.out = q

def main() -> None:
    h = Host()
    m: dict[str, str] = {"d": "abcdef"}
    h.bar.run(m.get("d")[:3])
    print(h.out)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s237_linux64.py"
    elf = tmp_path / "s237_linux64"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        elf,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    assert res.assemble_result.output_path.exists()
