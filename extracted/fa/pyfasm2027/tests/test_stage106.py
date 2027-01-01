"""Stage 106 tests: compat _hoist_mutable_cls_attrs fix, urlsplit, os.SEEK_*, Qt6 widgets."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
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
def test_stage106_urlsplit_seek_and_qt6_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s106_all",
        """
import os
from urllib.parse import urlsplit, urlunsplit
from PyQt6.QtCore import QUrlQuery
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QMenuBar
from PySide6.QtGui import QBrush

def main() -> None:
    sp = urlsplit("https://example.com/a;p?k=v#frag")
    qq = QUrlQuery(sp.query)
    qq.addQueryItem("m", "2")
    mb = QMenuBar()
    m = mb.addMenu("File")
    br = QBrush(QColor(10, 20, 30, 255))
    print(sp.scheme, sp.netloc, sp.path, sp.params, sp.query, sp.fragment)
    print(urlunsplit(sp), qq.hasQueryItem("k"), qq.queryItemValue("m"))
    print(os.SEEK_SET, os.SEEK_CUR, os.SEEK_END, m.title(), br.color().r)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    lines = out.splitlines()
    assert lines[0] == "https example.com /a;p  k=v frag"
    assert lines[1] == "https://example.com/a;p?k=v#frag True 2"
    assert lines[2] == "0 1 2 File 10"


def test_stage106_compat_no_assert_on_valueless_cls_ann() -> None:
    # Previously crashed with AssertionError in _hoist_mutable_cls_attrs (compat.py:4613).
    src = """
class Holder:
    val: int

    def __init__(self, v: int) -> None:
        self.val = v

    @classmethod
    def touch(cls) -> int:
        cls.val = 1
        return 1

def main() -> None:
    h = Holder(7)
    print(h.val)
"""
    with pytest.raises(CompileTypeError, match="Undefined variable 'cls'"):
        compile_to_asm(
            src,
            filename="s106_cls.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=True,
        )


def test_stage106_linux64_cross_compile() -> None:
    src = """
import os
from urllib.parse import urlsplit
from PyQt6.QtCore import QUrlQuery
from PySide6.QtGui import QBrush

def main() -> None:
    sp = urlsplit("https://a.test/x?q=1")
    qq = QUrlQuery(sp.query)
    print(os.SEEK_CUR, qq.queryItemValue("q"), QBrush().color().g)
"""
    _, emit_res = compile_to_asm(
        src, filename="s106_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
