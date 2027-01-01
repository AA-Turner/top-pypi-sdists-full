"""Stage 97 tests: scoped import-guard rollback, tkinter/ttkbootstrap widgets, math.fsum, PIL."""

from __future__ import annotations

import math
import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import FrontendError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
    lib_paths: tuple[Path, ...] = (),
) -> str:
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
        lib_paths=lib_paths,
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.strip()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage97_compat_optional_ctypes_bridge_fallback_win64(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "opt_ctypes.py").write_text("import ctypes\n\ndef ping() -> int:\n    return 1\n")
    (lib_dir / "consumer.py").write_text(
        """
try:
    import opt_ctypes
except ImportError:
    opt_ctypes = None

def top_has_bridge() -> bool:
    return opt_ctypes is not None

def fn_has_bridge() -> bool:
    has_local: bool = False
    try:
        import opt_ctypes as local_bridge
        has_local = local_bridge is not None
    except ImportError:
        has_local = False
    return has_local
""",
        encoding="utf-8",
    )
    out = _build_and_run(
        tmp_path,
        "s97_bridge",
        """
import consumer

def main() -> None:
    print(consumer.top_has_bridge(), consumer.fn_has_bridge())

if __name__ == "__main__":
    main()
""",
        compat=True,
        lib_paths=(lib_dir,),
    )
    assert out == "False False"


def test_stage97_relative_import_error_not_masked(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    pkg = lib_dir / "mypkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "real_mod.py").write_text("import nonexistent_dep_s97\n", encoding="utf-8")
    (pkg / "entry.py").write_text(
        """
try:
    from .real_mod import helper
except ImportError:
    from fallback_mod import helper
""",
        encoding="utf-8",
    )
    (lib_dir / "fallback_mod.py").write_text("def helper() -> int:\n    return 99\n")
    with pytest.raises((FrontendError, UnsupportedFeatureError), match="nonexistent_dep_s97"):
        compile_to_asm(
            "import mypkg.entry\n",
            filename="s97_rel.py",
            target="win64",
            sdk_path=SDK_DIR,
            lib_paths=(lib_dir,),
            compat=True,
        )


def test_stage97_binary_ext_still_rejected_in_compat_try(tmp_path: Path) -> None:
    lib_dir = tmp_path / "cext"
    lib_dir.mkdir()
    (lib_dir / "native_s97.pyd").write_bytes(b"MZ")
    with pytest.raises(UnsupportedFeatureError, match="Binary C-extension"):
        compile_to_asm(
            "try:\n    import native_s97\nexcept ImportError:\n    x = 1\n",
            filename="s97_cext.py",
            target="win64",
            sdk_path=SDK_DIR,
            lib_paths=(lib_dir,),
            compat=True,
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage97_math_fsum_pil_tkinter_ttk_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s97_stdlib",
        """
import math
import tkinter as tk
import ttkbootstrap as ttk
from PIL import Image, ImageDraw, ImageTk

def main() -> None:
    vals: list[float] = [1e16, 1.0, -1e16, 0.25, 0.5]
    s: float = math.fsum(vals)

    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([4.0, 4.0, 27.0, 27.0], fill=(33, 115, 70))
    d.polygon([(8.0, 8.0), (24.0, 8.0), (16.0, 24.0)], fill=(255, 255, 255))
    small = img.resize((8, 8), Image.Resampling.LANCZOS)
    photo = ImageTk.PhotoImage(small)
    center_px: int = small.getpixel_packed(4, 4)

    lb = tk.Listbox(None, 120, 80, tk.SINGLE)
    lb.insert(tk.END, "alpha")
    lb.insert(tk.END, "beta")
    lb.selection_set(1)

    nb = ttk.Notebook(None)
    lf = ttk.Labelframe(None, "Group")
    nb.add(lf, "Main")
    cb = ttk.Combobox(None, ["a", "b"])
    cb.set("b")

    print(s, photo.width, photo.height, center_px != 0)
    print(lb.size(), lb.get(1), len(lb.curselection()), nb.tab_text(0), cb.current())

if __name__ == "__main__":
    main()
""",
    )
    lines = out.splitlines()
    assert lines[0] == f"{math.fsum([1e16, 1.0, -1e16, 0.25, 0.5])} 8 8 True"
    assert lines[1] == "2 beta 1 Main 1"


def test_stage97_compat_star_import_at_root(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "consts_s97.py").write_text("PUB_VAL: int = 42\n_PRIV: int = 7\n")
    _, emit_res = compile_to_asm(
        "from consts_s97 import *\n\ndef main() -> None:\n    print(PUB_VAL)\n",
        filename="s97_root_star.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        lib_paths=(lib_dir,),
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm


def test_stage97_linux64_cross_compile() -> None:
    src = """
import math
from PIL import Image, ImageDraw

def main() -> None:
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 255))
    d = ImageDraw.Draw(img)
    d.line([0.0, 0.0, 15.0, 15.0], fill=(255, 0, 0), width=2)
    print(math.fsum([0.1, 0.2, 0.3]), img.width)
"""
    _, emit_res = compile_to_asm(
        src, filename="s97_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
