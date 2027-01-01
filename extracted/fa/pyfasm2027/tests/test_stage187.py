"""Stage 187 tests: literal `__import__("mod")` rewriting & `dict[str, str].get(k, int)`."""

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
def test_stage187_dunder_import_and_dict_str_int_default_win64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    r: float = __import__("random").random()
    rv: int = __import__("random").randint(5, 5)
    attrs: dict[str, str] = {"val": "3"}
    lv_hit: int = int(attrs.get("val", 0))
    lv_miss: int = int(attrs.get("missing", 0))
    ok_r: int = 1 if (r >= 0.0 and r < 1.0) else 0
    print(ok_r, rv, lv_hit, lv_miss)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s187_win64", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "1 5 3 0"


def test_stage187_strict_rejects_dunder_import() -> None:
    src = """
def main() -> None:
    _x: float = __import__("random").random()
"""
    with pytest.raises(CompileTypeError):
        compile_to_asm(
            src,
            filename="strict_dunder_imp.py",
            target="win64",
            sdk_path=SDK_DIR,
            compat=False,
        )


def test_stage187_linux64_cross_compile(tmp_path: Path) -> None:
    src = """
def main() -> None:
    rv: int = __import__("random").randint(2, 2)
    d: dict[str, str] = {"k": "7"}
    print(rv, int(d.get("x", 0)))

if __name__ == "__main__":
    main()
"""
    entry = tmp_path / "s187_linux.py"
    elf = tmp_path / "s187_linux.elf"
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
