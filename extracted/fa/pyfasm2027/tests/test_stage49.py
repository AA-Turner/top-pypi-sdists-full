"""Stage 49 tests: Path.read_text/write_text(encoding=...) & lazy-init attr narrowing."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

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
def test_stage49_strict_win64(tmp_path: Path) -> None:
    target_file = tmp_path / "data.txt"
    escaped = str(target_file).replace("\\", "\\\\")
    src = f"""
from pathlib import Path
from typing import Optional

class Box:
    def __init__(self, v: int) -> None:
        self.v = v

class Cache:
    def __init__(self) -> None:
        self._box: Optional[Box] = None

    def get_box(self) -> Box:
        if self._box is None:
            b = Box(42)
            self._box = b
        return self._box

def main() -> None:
    p = Path("{escaped}")
    p.write_text("hello-utf8", encoding="utf-8")
    print(p.read_text(encoding="utf-8"))
    try:
        print(p.read_text(encoding="unknown-enc-xyz"))
    except LookupError:
        print("bad_enc_err")
    c = Cache()
    print(c.get_box().v)
    print(c.get_box().v)

if __name__ == "__main__":
    main()
"""
    exe = _build_win64(tmp_path, "s49_strict", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", check=False)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "hello-utf8",
        "bad_enc_err",
        "42",
        "42",
    ]


def test_stage49_linux64_asm() -> None:
    src = """
from pathlib import Path
from typing import Optional

class Holder:
    def __init__(self) -> None:
        self.msg: Optional[str] = None

    def ensure(self) -> str:
        if self.msg is None:
            self.msg = "ready"
        return self.msg

def main() -> None:
    p = Path("/tmp/s49.txt")
    p.write_text(Holder().ensure(), encoding="utf-8")
    print(p.read_text(encoding="utf-8"))
"""
    _, emit_res = compile_to_asm(
        src, filename="s49_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR, compat=False
    )
    assert "read_text" in emit_res.asm
    assert "write_text" in emit_res.asm
