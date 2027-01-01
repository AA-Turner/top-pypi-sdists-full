"""Stage 87 tests: ET.canonicalize/tostring, dict.update, pathlib.mkdir, strftime, sys.stdout."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
FASM_EXE = SDK_DIR / "bin" / "fasm.exe"
HAS_WIN64_FASM = os.name == "nt" and FASM_EXE.is_file()


def _run_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False
) -> list[str]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=1,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / f"cache_{name}",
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
    return proc.stdout.strip().splitlines()


def test_stage87_linux64_cross_asm_and_strict_dict_update() -> None:
    src = """
import datetime
import pathlib
import sys
import xml.etree.ElementTree as ET

def main() -> None:
    d: dict[str, int] = {"a": 1}
    d.update({"b": 2})
    print(ET.canonicalize('<t b="2" a="1">x &amp; y</t>'))
    dt: datetime.datetime = datetime.datetime(2026, 3, 15, 9, 5, 7)
    print(dt.strftime("%y-%b-%B %H:%M:%S"))
    p: pathlib.Path = pathlib.Path.cwd()
    sys.stdout.write(str(len(p.raw) > 0) + "\\n")
    sys.stdout.flush()
    sys.stderr.flush()

if __name__ == "__main__":
    main()
"""
    _ir, emit_res = compile_to_asm(
        src, filename="s87_linux.py", target="linux64", sdk_path=SDK_DIR, compat=False
    )
    assert "pyfn_main:" in emit_res.asm

    bad_src = """
def main() -> None:
    d: dict[str, int] = {"a": 1}
    d.update({"b": "nope"})
"""
    with pytest.raises(CompileTypeError, match="Expected 'int', got 'str'"):
        compile_to_asm(
            bad_src, filename="s87_bad.py", target="win64", sdk_path=SDK_DIR, compat=False
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage87_runtime_win64(tmp_path: Path) -> None:
    target_dir = (tmp_path / "nested" / "sub").as_posix()
    single_dir = (tmp_path / "single").as_posix()
    src = f"""
import datetime
import os
import pathlib
import sys
import xml.etree.ElementTree as ET

def main() -> None:
    c: str = ET.canonicalize('<t z="9" a="1 &amp; 2"><e/>hi &lt;ok&gt;</t>')
    print(c)
    root: ET.Element = ET.fromstring('<r k="v">ok</r>')
    print(ET.tostring(root))

    d: dict[str, int] = {{"a": 1, "b": 2}}
    d.update({{"b": 20, "c": 30}})
    print(len(d), d["a"], d["b"], d["c"])

    td: dict[tuple[int, int], str] = {{(1, 2): "x"}}
    td.update({{(1, 2): "xx", (3, 4): "y"}})
    print(len(td), td[(1, 2)], td[(3, 4)])

    p: pathlib.Path = pathlib.Path("{target_dir}")
    p.mkdir(parents=True, exist_ok=True)
    p.mkdir(parents=True, exist_ok=True)
    os.mkdir("{single_dir}")
    print(p.is_dir(), pathlib.Path("{single_dir}").is_dir(), len(pathlib.Path.home().raw) > 0)

    d_obj: datetime.date = datetime.date(2026, 2, 9)
    t_obj: datetime.time = datetime.time(7, 8, 9)
    dt_obj: datetime.datetime = datetime.datetime(2026, 12, 22, 19, 30, 5)
    print(d_obj.strftime("%y-%b-%B-%d"))
    print(t_obj.strftime("%H:%M:%S"))
    print(dt_obj.strftime("%Y-%b-%d %H:%M:%S"))

    n: int = sys.stdout.write("out-ok\\n")
    sys.stdout.flush()
    sys.stderr.flush()
    print(n)

if __name__ == "__main__":
    main()
"""
    out = _run_win64(tmp_path, "s87_rt", src, compat=False)
    assert out == [
        '<t a="1 &amp; 2" z="9"><e></e>hi &lt;ok&gt;</t>',
        '<r k="v">ok</r>',
        "3 1 20 30",
        "2 xx y",
        "True True True",
        "26-Feb-February-09",
        "07:08:09",
        "2026-Dec-22 19:30:05",
        "out-ok",
        "7",
    ]
