"""Stage 128 tests: bs4 get('class', []) + find_all(recursive=False), compat super **kwargs."""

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
def test_stage128_bs4_attrs_list_recursive_and_super_kwargs_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s128_all",
        """
from bs4 import BeautifulSoup

class BaseWidget:
    def __init__(self, tag: str) -> None:
        self.tag = tag

class SubWidget(BaseWidget):
    def __init__(self, tag: str, extra: int, **kwargs):
        super().__init__(tag, **kwargs)
        self.extra = extra

def main() -> None:
    html_s = (
        '<pre class="lang-py hl"><code class="language-python">x</code></pre>'
        '<ul><li>one<ul><li>nested</li></ul></li><li>two</li></ul>'
    )
    soup = BeautifulSoup(html_s, "html.parser")
    pre = soup.find("pre")
    code = pre.find("code") if pre is not None else None
    cls_all = (
        (pre.get("class", []) if pre is not None else [])
        + (code.get("class", []) if code is not None else [])
    )
    ul = soup.find("ul")
    direct_lis = ul.find_all("li", recursive=False) if ul is not None else []
    deep_lis = ul.find_all("li", recursive=True) if ul is not None else []
    w = SubWidget("card", 7)
    print(",".join(cls_all))
    print(len(direct_lis), len(deep_lis), w.tag, w.extra)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "lang-py,hl,language-python",
        "2 3 card 7",
    ]


def test_stage128_does_not_strip_used_kwargs() -> None:
    src = """
class Base:
    def __init__(self, x: int) -> None:
        self.x = x

class Sub(Base):
    def __init__(self, x: int, **kwargs) -> None:
        super().__init__(x, **kwargs)
        _used = kwargs
"""
    with pytest.raises(UnsupportedFeatureError, match="kwargs"):
        compile_to_asm(
            src,
            filename="s128_used_kw.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=True,
        )


def test_stage128_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from bs4 import BeautifulSoup

def main() -> None:
    s = BeautifulSoup('<pre class="a b"></pre><ul><li>1</li></ul>', "html.parser")
    pre = s.find("pre")
    ul = s.find("ul")
    cs = pre.get("class", []) if pre is not None else []
    lis = ul.find_all("li", recursive=False) if ul is not None else []
    print(len(cs), len(lis))
"""
    py_path = tmp_path / "s128_l64.py"
    out_path = tmp_path / "s128_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s128_l64.py",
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
