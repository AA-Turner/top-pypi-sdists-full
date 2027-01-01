"""Stage 144 tests: defunctionalizing `list[Callable[[], None]]` bound-method listeners."""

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
def test_stage144_nullary_listener_registry_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s144_listeners",
        """
from typing import Callable, List

class Bus:
    def __init__(self) -> None:
        self._listeners: List[Callable[[], None]] = []

    def add_listener(self, fn: Callable[[], None]) -> None:
        if fn not in self._listeners:
            self._listeners.append(fn)

    def remove_listener(self, fn: Callable[[], None]) -> None:
        if fn in self._listeners:
            self._listeners.remove(fn)

    def notify(self) -> None:
        for fn in list(self._listeners):
            try:
                fn()
            except Exception as e:
                print("ERR", e)

class View:
    def __init__(self, label: str, bus: Bus) -> None:
        self.label = label
        self.hits = 0
        self.bus = bus
        self.bus.add_listener(self.on_change)

    def on_change(self) -> None:
        self.hits += 1
        print("C", self.label, self.hits)

    def on_ping(self) -> None:
        print("P", self.label)

def main() -> None:
    bus = Bus()
    v1 = View("A", bus)
    v2 = View("B", bus)
    bus.add_listener(v1.on_change)
    bus.add_listener(v1.on_ping)
    bus.notify()
    bus.remove_listener(v1.on_change)
    bus.notify()
    bus.remove_listener(v2.on_change)
    bus.notify()
    print("DONE", v1.hits, v2.hits)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "C A 1",
        "C B 1",
        "P A",
        "C B 2",
        "P A",
        "P A",
        "DONE 1 2",
    ]


def test_stage144_strict_rejects_callable_list() -> None:
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            """
from typing import Callable

class Bus:
    _ls: list[Callable[[], None]]
    def __init__(self) -> None:
        self._ls = []
""",
            filename="s144_strict.py",
            target="win64",
            compat=False,
        )


def test_stage144_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Bus:
    def __init__(self) -> None:
        self._ls: list[Callable[[], None]] = []

    def add(self, fn: Callable[[], None]) -> None:
        if fn not in self._ls:
            self._ls.append(fn)

    def fire(self) -> None:
        for fn in list(self._ls):
            fn()

class App:
    def __init__(self, bus: Bus) -> None:
        self.n = 0
        bus.add(self.tick)

    def tick(self) -> None:
        self.n += 1

def main() -> None:
    b = Bus()
    a = App(b)
    b.fire()
    print(a.n)
"""
    py_path = tmp_path / "s144_l64.py"
    out_path = tmp_path / "s144_l64"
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
