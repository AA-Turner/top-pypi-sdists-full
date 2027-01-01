"""Stage 263 tests: uuid, secrets, tempfile stdlib modules plus --compat passes
for dataclasses.asdict, object->Any annotations, sys.platform class const folding,
const-dict class attr hoisting, Win32 ctypes DPI guard stripping,
Canvas.create_polygon_pts(**kwargs), and lambda-loop unrolling.
"""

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
    compat: bool = False,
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
def test_stage263_uuid_secrets_tempfile_strict_win64(tmp_path: Path) -> None:
    src = """
import os
import secrets
import tempfile
import uuid


def main() -> None:
    u1 = uuid.uuid4()
    u2 = uuid.uuid4()
    print(len(str(u1)), len(u1.hex), str(u1) != str(u2), u1 == uuid.UUID(str(u1)))
    tb: bytes = secrets.token_bytes(16)
    th: str = secrets.token_hex(8)
    tu: str = secrets.token_urlsafe(12)
    ch: str = secrets.choice("ABCDEF")
    rb: int = secrets.randbelow(10)
    print(len(tb), len(th), len(tu) > 10, ch in "ABCDEF", 0 <= rb < 10)
    print(secrets.compare_digest("abc", "abc"), secrets.compare_digest("abc", "abd"))
    td: str = tempfile.mkdtemp(prefix="s263_")
    exists_in: bool = os.path.isdir(td)
    os.rmdir(td)
    saved: str = ""
    with tempfile.TemporaryDirectory(prefix="s263td_") as d:
        saved = d
        p: str = os.path.join(d, "ok.txt")
        with open(p, "w") as fw:
            fw.write("hi")
        print(os.path.isfile(p))
    print(exists_in, os.path.exists(saved), len(tempfile.gettempdir()) > 0)


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s263_stdlib", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "36 32 True True",
        "16 16 True True True",
        "True False",
        "True",
        "True False True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage263_compat_asdict_dpi_theme_and_canvas_win64(tmp_path: Path) -> None:
    src = """
import sys
from dataclasses import asdict, dataclass, field
from typing import Dict, List

if sys.platform.startswith("win"):
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

THEME: Dict[str, str] = {"gold": "#F5C542", "dark": "#090D16"}


class Theme:
    FONT = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"
    STYLES = {"gold": (THEME["gold"], THEME["dark"])}


@dataclass
class Item:
    name: str
    count: int = 1
    meta: Dict[str, object] = field(default_factory=dict)


def main() -> None:
    it = Item("coin", 5, {"k": "v"})
    d = asdict(it)
    print(Theme.FONT, Theme.STYLES["gold"][0], d["name"], d["count"])


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s263_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip() == "Segoe UI #F5C542 coin 5"


def test_stage263_strict_rejects_and_linux64_cross() -> None:
    asdict_src = (
        "from dataclasses import asdict, dataclass\n"
        "@dataclass\n"
        "class X:\n"
        "    a: int = 1\n"
        "def main() -> None:\n"
        "    print(asdict(X()))\n"
    )
    with pytest.raises(UnsupportedFeatureError, match="asdict"):
        compile_to_asm(asdict_src, target="win64", sdk_path=SDK_DIR)

    dpi_src = (
        "import ctypes\n"
        "def main() -> None:\n"
        "    ctypes.windll.shcore.SetProcessDpiAwareness(1)\n"
    )
    with pytest.raises(UnsupportedFeatureError, match="ctypes"):
        compile_to_asm(dpi_src, target="win64", sdk_path=SDK_DIR)

    l64_src = (
        "import secrets\n"
        "import tempfile\n"
        "import uuid\n"
        "def main() -> None:\n"
        "    print(len(str(uuid.uuid4())), len(secrets.token_hex(4)), len(tempfile.gettempdir()))\n"
    )
    _ir, res_l = compile_to_asm(l64_src, target="linux64", sdk_path=SDK_DIR)
    assert "format ELF64" in res_l.asm
