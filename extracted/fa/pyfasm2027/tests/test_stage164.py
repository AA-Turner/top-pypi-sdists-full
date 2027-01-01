"""Stage 164 tests: PIL `split`/`point(lambda)` LUT lowering & shortcut `.bind` dict unrolling."""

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
def test_stage164_pil_point_and_shortcut_bind_dict_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from PIL import Image

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.hits: int = 0
        shortcuts = {
            "<Control-n>": lambda e: self._on_new(),
            "<Escape>": lambda e: self._on_esc(),
        }
        for key, handler in shortcuts.items():
            self.bind(key, handler)

    def _on_new(self) -> None:
        self.hits += 10

    def _on_esc(self) -> None:
        self.hits += 1

def main() -> None:
    im = Image.new("RGBA", (2, 2), (100, 150, 200, 200))
    alpha = im.split()[3].point(lambda p: int(p * 0.45))
    im.putalpha(alpha)
    px: int = im.getpixel_packed(0, 0)
    a_out: int = (px >> 24) & 255
    r_out: int = (px >> 16) & 255
    app = App()
    app._dispatch_cb(1, "")
    app._dispatch_cb(2, "")
    print(r_out, a_out, app.hits)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s164_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "100 90 11"


def test_stage164_strict_rejects_point_lambda_and_shortcut_dict() -> None:
    src_pil = """
from PIL import Image

def main() -> None:
    im = Image.new("RGBA", (2, 2), (10, 20, 30, 200))
    a = im.split()[3].point(lambda p: int(p * 0.45))
    im.putalpha(a)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src_pil,
            filename="strict_pil.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )

    src_tk = """
import tkinter as tk

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        shortcuts = {"<Escape>": lambda e: self.destroy()}
        for k, fn in shortcuts.items():
            self.bind(k, fn)
"""
    with pytest.raises(UnsupportedFeatureError):
        compile_to_asm(
            src_tk,
            filename="strict_tk.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage164_linux64_cross_compile_pil_split_point(tmp_path: Path) -> None:
    src = """
from PIL import Image

def main() -> None:
    im = Image.new("RGBA", (4, 4), (80, 120, 160, 200))
    alpha = im.split()[3].point(lambda p: int(p * 0.45))
    im.putalpha(alpha)
    print((im.getpixel_packed(1, 1) >> 24) & 255)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s164_linux.py"
    elf = tmp_path / "s164_linux.elf"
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
