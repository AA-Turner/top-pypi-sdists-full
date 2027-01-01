"""Stage 168 tests: `loader.py` `ast.List` type rewrite & single-site ctor cb lambda lift."""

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


def _build_and_run_dir(
    tmp_path: Path,
    name: str,
    files: dict[str, str],
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
    for rel, content in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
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
def test_stage168_callable_list_rewrite_and_ctor_cb_lambda_win64(tmp_path: Path) -> None:
    proc = _build_and_run_dir(
        tmp_path,
        "s168_main",
        {
            "s168_models.py": """
class CellStyle:
    def __init__(self) -> None:
        self.bold: bool = False
        self.size: int = 10
""",
            "s168_dialogs.py": """
from typing import Callable

class Picker:
    def __init__(self, on_select: Callable[[str], None]) -> None:
        self.on_select = on_select

    def pick(self, sym: str) -> None:
        self.on_select(sym)
""",
            "s168_main.py": """
from typing import Callable
from s168_dialogs import Picker
from s168_models import CellStyle

class Box:
    def __init__(self) -> None:
        self.buf: str = ""

    def insert(self, where: str, text: str) -> None:
        _w: str = where
        self.buf = self.buf + text

class Canvas:
    def __init__(self) -> None:
        self.text = Box()

class App:
    def __init__(self) -> None:
        self.canvas = Canvas()
        self.style = CellStyle()
        self.picker = Picker(on_select=lambda s: self.canvas.text.insert("end", s))

    def _apply_style(self, updater: Callable[[CellStyle], None]) -> None:
        st = self.style
        updater(st)

    def make_bold(self) -> None:
        self._apply_style(lambda s: setattr(s, "bold", True))

def main() -> None:
    app = App()
    app.picker.pick("OK")
    app.make_bold()
    print(app.canvas.text.buf, 1 if app.style.bold else 0)

if __name__ == "__main__":
    main()
""",
        },
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "OK 1"


def test_stage168_strict_rejects_ctor_cb_lambda() -> None:
    src = """
from typing import Callable

class Picker:
    def __init__(self, on_select: Callable[[str], None]) -> None:
        self.on_select = on_select

class Owner:
    def __init__(self) -> None:
        self.buf: str = ""
        self.p = Picker(on_select=lambda s: self.add(s))

    def add(self, s: str) -> None:
        self.buf = s
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src,
            filename="strict_ctor_cb.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage168_linux64_cross_compile_ctor_cb_lambda(tmp_path: Path) -> None:
    src = """
from typing import Callable

class Inner:
    def __init__(self) -> None:
        self.out: str = ""

    def append(self, s: str) -> None:
        self.out = self.out + s

class Picker:
    def __init__(self, on_select: Callable[[str], None]) -> None:
        self.on_select = on_select

    def choose(self, sym: str) -> None:
        self.on_select(sym)

class Owner:
    def __init__(self) -> None:
        self.inner = Inner()
        self.p = Picker(on_select=lambda s: self.inner.append(s))

def main() -> None:
    o = Owner()
    o.p.choose("X")
    print(o.inner.out)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s168_linux.py"
    elf = tmp_path / "s168_linux.elf"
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
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size > 0
