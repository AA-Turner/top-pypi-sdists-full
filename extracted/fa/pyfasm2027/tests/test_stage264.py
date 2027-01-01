"""Stage 264 tests: --compat passes for classmethod const return inference,
multi-item with splitting, bytes()/bytearray() generator expressions,
set/regex class constant hoisting, arithmetic default folding, and
OSError subclass / queue.Empty exception normalization.
"""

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
def test_stage264_compat_transforms_win64(tmp_path: Path) -> None:
    p_src = tmp_path / "in.bin"
    p_dst = tmp_path / "out.bin"
    p_src.write_bytes(bytes([0x10, 0x20, 0x30]))
    src = f"""
import os
import queue
import re


class Theme:
    FONT_MAIN = "Segoe UI"
    FONT_MONO = "Consolas"

    @classmethod
    def font(cls, size: int = 10, mono: bool = False):
        fam = cls.FONT_MONO if mono else cls.FONT_MAIN
        return (fam, size)


class Engine:
    EXTS = {{".py", ".ps1"}}
    RULES = [
        (re.compile(r"abc", re.IGNORECASE), 10, "Demo"),
    ]

    @staticmethod
    def cap(limit: int = 2 * 1024 * 1024) -> int:
        return limit


def main() -> None:
    f1 = Theme.font(12, True)
    print(f1[0], f1[1], ".py" in Engine.EXTS, len(Engine.RULES), Engine.cap())
    with open({str(p_src)!r}, "rb") as rf, open({str(p_dst)!r}, "wb") as wf:
        data = rf.read()
        wf.write(bytes(b ^ 0x5A for b in data))
    with open({str(p_dst)!r}, "rb") as chk:
        raw = chk.read()
    print(raw[0], raw[1], raw[2])
    caught: str = "no"
    try:
        raise FileNotFoundError("missing")
    except (PermissionError, OSError):
        caught = "os"
    q: queue.Queue = queue.Queue()
    print(caught, q.empty())


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s264_all", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "Consolas 12 True 1 2097152",
        "74 122 106",
        "os True",
    ]


def test_stage264_strict_rejects_and_linux64_cross() -> None:
    multi_with = (
        "def main() -> None:\n"
        "    with open('a', 'r') as f1, open('b', 'r') as f2:\n"
        "        print(f1.read(), f2.read())\n"
    )
    _ir_w, res_w = compile_to_asm(multi_with, target="win64", sdk_path=SDK_DIR)
    assert "format PE64" in res_w.asm

    gen_src = (
        "def main() -> None:\n"
        "    b: bytes = b'abc'\n"
        "    print(len(bytes(x ^ 1 for x in b)))\n"
    )
    with pytest.raises(UnsupportedFeatureError, match="GeneratorExp"):
        compile_to_asm(gen_src, target="win64", sdk_path=SDK_DIR)

    _ir, res_l = compile_to_asm(gen_src, target="linux64", sdk_path=SDK_DIR, compat=True)
    assert "format ELF64" in res_l.asm
