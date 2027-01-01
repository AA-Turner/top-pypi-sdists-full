"""Stage 25 tests: os.rename, extra exceptions, dataclass const/tuple defaults, class tables."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import FrontendError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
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
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_os_rename_exceptions_and_dataclass_defaults_win64(tmp_path: Path) -> None:
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    src = f"""
from dataclasses import dataclass
import os

DEF_DUR: float = 0.25
ACCENT: tuple[int, int, int] = (10, 20, 30)

@dataclass
class Ring:
    dur: float = DEF_DUR
    color: tuple[int, int, int] = ACCENT
    bg: tuple[int, int, int] = (255, 255, 255)

class CardData:
    PIPS: dict[int, list[tuple[float, float, bool]]] = {{
        2: [(0.0, -0.5, False), (0.0, 0.5, True)],
    }}

def main() -> None:
    with open(r"{a}", "w", encoding="utf-8") as f:
        f.write("hello")
    os.rename(r"{a}", r"{b}")
    print("rn", os.path.exists(r"{a}"), os.path.exists(r"{b}"))

    r: Ring = Ring()
    print("dc", r.dur, r.color[0], r.color[2], r.bg[0])
    print("tbl", len(CardData.PIPS[2]), CardData.PIPS[2][1][2])

    caught_ki: bool = False
    try:
        raise KeyboardInterrupt("stop")
    except KeyboardInterrupt:
        caught_ki = True
    caught_rt: bool = False
    try:
        raise RuntimeError("boom")
    except RuntimeError:
        caught_rt = True
    caught_be: bool = False
    try:
        raise SystemExit("bye")
    except BaseException:
        caught_be = True
    print("exc", caught_ki, caught_rt, caught_be)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s25_core", src)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "rn False True"
    assert lines[1] == "dc 0.25 10 30 255"
    assert lines[2] == "tbl 2 True"
    assert lines[3] == "exc True True True"
    assert b.read_text(encoding="utf-8") == "hello"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_compat_dedupe_top_level_def_and_strict_mode(tmp_path: Path) -> None:
    src = """
def helper() -> int:
    return 1

def helper() -> int:
    return 42

def main() -> None:
    print(helper())

if __name__ == "__main__":
    main()
"""
    with pytest.raises(FrontendError, match="Duplicate function definition"):
        compile_to_asm(src, filename="dup.py", compat=False)
    with pytest.raises(UnsupportedFeatureError, match="constant literal default"):
        compile_to_asm("def f(x: list[int] = []) -> int:\n    return len(x)\n", compat=False)
    exe = _build_win64(tmp_path, "s25_dup", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "42"


def test_stage25_linux64_cross_compile() -> None:
    src = """
import os

def main() -> None:
    try:
        os.rename("/tmp/a", "/tmp/b")
    except KeyboardInterrupt:
        print("ki")
"""
    _, emit_res = compile_to_asm(
        src, filename="s25_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "_rt_os_replace:" in emit_res.asm
