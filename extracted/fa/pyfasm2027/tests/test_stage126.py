"""Stage 126 tests: _DateTimeBase vtable union, nested param prop, PageElement.get, x=None->Any."""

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
def test_stage126_datetime_base_vtable_and_bs4_nested_prop_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s126_all",
        """
from datetime import date, datetime, time
from typing import Union
from bs4 import BeautifulSoup, NavigableString, Tag

def fmt_temporal(v: datetime | date | time, fmt: str) -> str:
    return v.strftime(fmt) + "|" + str(v)

def fmt_temporal_u(v: Union[datetime, date, time], fmt: str) -> str:
    return v.strftime(fmt)

def collect_hrefs(node) -> str:
    out: list[str] = []

    def _walk(item, cur_url=None):
        if isinstance(item, NavigableString):
            return
        if not isinstance(item, Tag):
            return
        next_url = cur_url
        if item.name == "a":
            next_url = item.get("href", "")
            out.append(str(next_url))
        for ch in item.children:
            _walk(ch, next_url)

    _walk(node)
    return ",".join(out)

def main() -> None:
    d: date = date(2025, 3, 4)
    t: time = time(9, 15, 30)
    dt: datetime = datetime(2025, 3, 4, 9, 15, 30)
    print(fmt_temporal(d, "%Y-%m-%d"))
    print(fmt_temporal(t, "%H:%M"))
    print(fmt_temporal(dt, "%Y/%m/%d %H:%M"))
    print(fmt_temporal_u(d, "%d.%m.%Y"))
    html_s = '<div><a href="https://a">x</a><a href="https://b">y</a></div>'
    soup = BeautifulSoup(html_s, "html.parser")
    print(collect_hrefs(soup.find("div")))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "2025-03-04|2025-03-04",
        "09:15|09:15:30",
        "2025/03/04 09:15|2025-03-04 09:15:30",
        "04.03.2025",
        "https://a,https://b",
    ]


def test_stage126_strict_still_rejects_bare_none_local() -> None:
    with pytest.raises(CompileTypeError, match="Cannot assign None"):
        compile_to_asm(
            "def f() -> int:\n    x = None\n    return 0\n",
            filename="s126_strict_none.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage126_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from datetime import date, datetime, time

def fmt_t(v: datetime | date | time, f: str) -> str:
    return v.strftime(f) + "|" + str(v)

def main() -> None:
    d: date = date(2025, 1, 2)
    x = None
    x = "ok"
    print(fmt_t(d, "%Y"), x)
"""
    py_path = tmp_path / "s126_l64.py"
    out_path = tmp_path / "s126_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s126_l64.py",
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
