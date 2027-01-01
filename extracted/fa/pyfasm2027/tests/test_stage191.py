"""Stage 191 tests: `_DocxTargetPart.partname` and typed 3-arg dispatch dicts."""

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
def test_stage191_partname_and_typed_dispatch3_win64(tmp_path: Path) -> None:
    src = """
from pathlib import Path
from typing import Any, Callable
import docx

class Calc:
    def __init__(self) -> None:
        self._fn_map = self._build_function_map()

    def _build_function_map(self) -> dict[str, Callable]:
        m: dict[str, Callable] = {}
        m["JOIN"] = self._custom_join
        m["TAG"] = self._custom_tag
        return m

    def _custom_join(
        self, raw_args: list[str], current_sheet: str | None, engine: "Calc"
    ) -> Any:
        prefix: str = current_sheet if current_sheet is not None else "NONE"
        return prefix + ":" + ",".join(raw_args)

    def _custom_tag(
        self, raw_args: list[str], current_sheet: str | None, engine: "Calc"
    ) -> Any:
        return str(len(raw_args)) + ":" + engine.label()

    def label(self) -> str:
        return "CALC"

    def call(self, name: str, raw_args: list[str], sheet: str | None) -> Any:
        fn = self._fn_map.get(name)
        if fn:
            return fn(raw_args, sheet, self)
        return "MISS"

def main() -> None:
    c = Calc()
    r1 = str(c.call("JOIN", ["a", "b"], "S1"))
    r2 = str(c.call("TAG", ["x", "y", "z"], None))
    doc = docx.Document()
    rel = docx._DocxRel("media/pic.png")
    rel.target_part.partname = "word/media/pic.png"
    doc.part.rels["rId1"] = rel
    print(r1, r2, Path(doc.part.rels["rId1"].target_part.partname).name)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s191_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "S1:a,b 3:CALC pic.png"


def test_stage191_strict_rejects_untyped_dispatch_dict() -> None:
    src = """
class Calc:
    def __init__(self) -> None:
        self._fn_map: dict[str, int] = self._build_function_map()

    def _build_function_map(self) -> dict[str, int]:
        m: dict[str, int] = {}
        m["A"] = self._op_a
        return m

    def _op_a(self, raw_args: list[str], sheet: str | None, engine: "Calc") -> int:
        return len(raw_args)
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_dispatch3.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage191_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
from pathlib import Path
from typing import Any, Callable
import docx

class Calc:
    def __init__(self) -> None:
        self._fn_map = self._build_function_map()

    def _build_function_map(self) -> dict[str, Callable]:
        m: dict[str, Callable] = {}
        m["CNT"] = self._custom_cnt
        return m

    def _custom_cnt(
        self, raw_args: list[str], current_sheet: str | None, engine: "Calc"
    ) -> Any:
        return len(raw_args)

    def run(self, raw_args: list[str], sheet: str | None) -> Any:
        fn = self._fn_map.get("CNT")
        if fn:
            return fn(raw_args, sheet, self)
        return 0

def main() -> None:
    c = Calc()
    rel = docx._DocxRel("media/a.png")
    rel.target_part.partname = "word/media/a.png"
    print(str(c.run(["p", "q"], None)), Path(rel.target_part.partname).name)

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s191_linux.py"
    elf = tmp_path / "s191_linux.elf"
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
