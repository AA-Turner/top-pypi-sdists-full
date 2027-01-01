"""Stage 100 tests: bs4 find_all(list[str]), --compat const container class attr hoisting."""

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
def test_stage100_bs4_find_all_list_and_str_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s100_bs4",
        """
from bs4 import BeautifulSoup

def main() -> None:
    soup = BeautifulSoup("<p>Hi <b>FASM</b> <code>drop()</code> <pre>blk</pre> ok</p>")
    bolds = soup.find_all("b")
    for t in soup.find_all(["pre", "code"]):
        t.decompose()
    print(len(bolds), " ".join(soup.get_text().split()))

if __name__ == "__main__":
    main()
""",
    )
    assert out == "1 Hi FASM ok"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage100_compat_const_container_cls_attrs_win64(tmp_path: Path) -> None:
    out = _build_and_run(
        tmp_path,
        "s100_cfg",
        """
class AppCfg:
    NAME = "Demo"
    THEMES = ["litera", "darkly", "flatly"]
    PALETTES = {
        "warm": ["#FF0000", "#FFA500"],
        "cool": ["#0000FF"],
    }

def main() -> None:
    print(AppCfg.NAME, len(AppCfg.THEMES), AppCfg.THEMES[1], AppCfg.PALETTES["warm"][0])

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert out == "Demo 3 darkly #FF0000"


def test_stage100_strict_rejects_class_list_constant() -> None:
    src = """
class Cfg:
    THEMES = ["a", "b"]
"""
    with pytest.raises(UnsupportedFeatureError, match="immutable literal"):
        compile_to_asm(
            src,
            filename="strict_cfg.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage100_linux64_cross_compile() -> None:
    src = """
from bs4 import BeautifulSoup

class Cfg:
    ITEMS = ["x", "y"]

def main() -> None:
    soup = BeautifulSoup("<div><pre>skip</pre><span>keep</span></div>")
    for t in soup.find_all(["pre", "code"]):
        t.decompose()
    print(len(Cfg.ITEMS), soup.get_text())
"""
    _, emit_res = compile_to_asm(
        src,
        filename="s100_l64.py",
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        compat=True,
    )
    assert "format ELF64" in emit_res.asm or "section '.text'" in emit_res.asm
