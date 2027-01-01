"""Stage 124 tests: Workbook.remove+Path, round(Any), timedelta(float), compat_infer mod_*."""

from __future__ import annotations

import os
import subprocess
import zipfile
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
    lib_paths: tuple[Path, ...] = (),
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
        lib_paths=lib_paths,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage124_workbook_remove_path_round_any_timedelta_win64(tmp_path: Path) -> None:
    xlsx_out = (tmp_path / "out.xlsx").as_posix()
    proc = _build_and_run(
        tmp_path,
        "s124_all",
        f"""
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from openpyxl import Workbook

def main() -> None:
    wb: Workbook = Workbook()
    wb.remove(wb.active)
    ws = wb.create_sheet(title="Data")
    ws.cell(row=1, column=1, value="hello")
    out_p: Path = Path("{xlsx_out}")
    wb.save(out_p)

    a_f: Any = 3.456
    a_i: Any = 7
    a_b: Any = True
    td: timedelta = timedelta(days=1.5)
    dt: datetime = datetime(2024, 1, 1) + td
    print(len(wb.sheetnames), wb.active.title, out_p.exists())
    print(round(a_f), round(a_f, 2), round(a_i), round(a_i, 2), round(a_b))
    print(td.days, td.seconds, dt.year, dt.month, dt.day, dt.hour)

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "1 Data True",
        "3 3.46 7 7.0 1",
        "1 43200 2024 1 2 12",
    ]
    with zipfile.ZipFile(tmp_path / "out.xlsx", "r") as zf:
        wb_xml = zf.read("xl/workbook.xml").decode("utf-8")
        assert 'name="Data"' in wb_xml
        assert 'name="Sheet"' not in wb_xml


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage124_round_any_typeerror_win64(tmp_path: Path) -> None:
    proc = _build_and_run(
        tmp_path,
        "s124_err",
        """
from typing import Any

def main() -> None:
    x: Any = "nope"
    print(round(x))

if __name__ == "__main__":
    main()
""",
        compat=True,
    )
    assert proc.returncode == 43


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage124_compat_infers_imported_user_module_class_win64(tmp_path: Path) -> None:
    lib = tmp_path / "lib"
    pkg = lib / "upkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "greeter.py").write_text(
        """
class Greeter:
    def __init__(self):
        self.prefix = "Hi, "

    def greet(self, name: str):
        return self.prefix + name
""",
        encoding="utf-8",
    )
    proc = _build_and_run(
        tmp_path,
        "s124_mod_inf",
        """
from upkg.greeter import Greeter

def main() -> None:
    g = Greeter()
    print(g.greet("FASM"))

if __name__ == "__main__":
    main()
""",
        compat=True,
        lib_paths=(lib,),
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "Hi, FASM"


def test_stage124_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from datetime import timedelta
from pathlib import Path
from typing import Any
from openpyxl import Workbook

def main() -> None:
    wb: Workbook = Workbook()
    wb.remove(wb.active)
    wb.create_sheet("S1")
    wb.save(Path("x.xlsx"))
    v: Any = 2.75
    td: timedelta = timedelta(days=2.5)
    print(round(v), round(v, 1), td.days, td.seconds)
"""
    py_path = tmp_path / "s124_l64.py"
    out_path = tmp_path / "s124_l64"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename="s124_l64.py",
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
