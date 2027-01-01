"""Stage 230 tests: local `_ScopeRenamer(compat=...)` & multi-site nested cb inside `try:`."""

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
def test_stage230_local_mod_is_not_none_and_try_nested_cb_win64(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Payload:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

class Dlg:
    def __init__(
        self,
        payload: Payload,
        on_apply: Callable[[Payload], None] | None = None,
    ) -> None:
        self.payload = payload
        self.on_apply = on_apply

    def apply(self) -> None:
        if self.on_apply:
            self.on_apply(self.payload)

class App:
    total: int

    def __init__(self) -> None:
        self.total = 0

    def run_try(self, p: Payload) -> None:
        try:
            import math
        except ImportError:
            math = None
        if math is not None:
            self.total += int(math.sqrt(16.0))
        try:
            def _on_apply(cfg: Payload) -> None:
                self.total += cfg.val

            dlg = Dlg(p, on_apply=_on_apply)
            dlg.apply()
        except Exception:
            pass

    def run_plain(self, p: Payload) -> None:
        def _on_apply(cfg: Payload) -> None:
            self.total += cfg.val * 2

        dlg = Dlg(p, on_apply=_on_apply)
        dlg.apply()

def main() -> None:
    a = App()
    a.run_try(Payload(5))
    a.run_plain(Payload(3))
    print(a.total)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s230_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "15"


def test_stage230_strict_rejects_local_module_is_not_none() -> None:
    src = """
def f() -> bool:
    import math
    return math is not None

def main() -> None:
    print(f())

if __name__ == "__main__":
    main()
"""
    with pytest.raises((CompileTypeError, UnsupportedFeatureError)):
        compile_to_asm(src, target="win64", opt_level=2, compat=False)


def test_stage230_linux64_local_mod_and_try_nested_cb_cross_compile(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Item:
    n: int

    def __init__(self, n: int) -> None:
        self.n = n

class Dlg:
    def __init__(self, it: Item, on_ok: Callable[[Item], None] | None = None) -> None:
        self.it = it
        self.on_ok = on_ok

    def ok(self) -> None:
        if self.on_ok:
            self.on_ok(self.it)

class Host:
    acc: int

    def __init__(self) -> None:
        self.acc = 0

    def first(self, it: Item) -> None:
        import math
        if math is not None:
            self.acc += int(math.sqrt(9.0))
        try:
            def _cb(x: Item) -> None:
                self.acc += x.n

            Dlg(it, on_ok=_cb).ok()
        except Exception:
            pass

    def second(self, it: Item) -> None:
        def _cb(x: Item) -> None:
            self.acc += x.n

        Dlg(it, on_ok=_cb).ok()

def main() -> None:
    h = Host()
    h.first(Item(1))
    h.second(Item(2))
    print(h.acc)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s230_linux64.py"
    elf = tmp_path / "s230_linux64"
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
