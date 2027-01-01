"""Stage 13 tests: @property, __slots__, genexpr in any/all/sum, starred tuple, Optional[T]."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _has_wsl() -> bool:
    if os.name != "nt" or shutil.which("wsl") is None:
        return False
    try:
        r = subprocess.run(
            ["wsl", "--", "sh", "-c", "true"],
            capture_output=True,
            timeout=5,
            check=False,
        )
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


HAS_WSL = _has_wsl()


def _win_to_wsl(path: Path) -> str:
    posix = path.resolve().as_posix()
    drive, rest = posix.split(":", 1)
    return f"/mnt/{drive.lower()}{rest}"


def _build_and_run_win64(
    tmp_path: Path, name: str, src: str
) -> tuple[subprocess.CompletedProcess[str], str]:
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
    )
    proc = subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    return proc, res.emit_result.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_property_slots_genexpr_starred_and_open_encoding(tmp_path: Path) -> None:
    out_file = tmp_path / "utf8_note.txt"
    src = f"""
class Brick:
    __slots__ = ("hp", "breakable")
    hp: int
    breakable: bool

    def __init__(self, hp: int, breakable: bool) -> None:
        self.hp = hp
        self.breakable = breakable

    @property
    def destructible(self) -> bool:
        return self.breakable and self.hp > 0

class ShieldBrick(Brick):
    __slots__ = ["shield"]
    shield: int

    def __init__(self, hp: int, shield: int) -> None:
        self.hp = hp
        self.breakable = True
        self.shield = shield

    @property
    def destructible(self) -> bool:
        return self.shield == 0 and self.hp > 0

def check_dest(b: Brick) -> bool:
    return b.destructible

def main() -> None:
    bricks: list[Brick] = [Brick(0, True), Brick(2, False), ShieldBrick(3, 1)]
    print(any(b.destructible for b in bricks))
    print(all(b.hp >= 0 for b in bricks))
    print(sum(b.hp for b in bricks if b.breakable))
    print(sum((b.hp * 0.5 for b in bricks), 1.0))
    bricks.append(ShieldBrick(1, 0))
    print(any(b.destructible for b in bricks), check_dest(bricks[3]))

    rgb: tuple[int, int, int] = (56, 232, 255)
    rgba: tuple[int, int, int, int] = (*rgb, 128)
    pair: tuple[int, int] = (2, 3)
    quad: tuple[int, int, int, int] = (1, *pair, 4)
    print(rgba, quad)

    with open({str(out_file)!r}, "w", encoding="utf-8") as fw:
        fw.write("привет")
    with open({str(out_file)!r}, "r", encoding="utf-8") as fr:
        print(fr.read())

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s13_feat", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "False\n"
        "True\n"
        "3\n"
        "3.5\n"
        "True True\n"
        "(56, 232, 255, 128) (1, 2, 3, 4)\n"
        "привет\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_optional_types_and_narrowing(tmp_path: Path) -> None:
    src = """
from typing import Optional

class Item:
    val: int

    def __init__(self, val: int) -> None:
        self.val = val

def add_opt(base: float, target: Optional[float]) -> float:
    if target is not None:
        return base + target
    return base

def show_opt_str(s: str | None) -> str:
    if s is None:
        return "MISSING"
    else:
        return "OK:" + s

def maybe_item(flag: bool) -> None | Item:
    if flag:
        return Item(42)
    return None

def main() -> None:
    print(add_opt(10.0, None), add_opt(10.0, 2.5))
    x: Optional[float] = None
    print(x is None, x is not None)
    x = 7.5
    if x is not None:
        print(x + 0.5)
    print(show_opt_str(None), show_opt_str("hi"))
    it1: Optional[Item] = maybe_item(False)
    it2: Optional[Item] = maybe_item(True)
    print(it1 is None, it2 is not None)
    if it2 is not None:
        print(it2.val)
    opt_int: Optional[int] = 99
    if None is not opt_int:
        print(opt_int + 1)

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s13_opt", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "10.0 12.5\n"
        "True False\n"
        "8.0\n"
        "MISSING OK:hi\n"
        "True True\n"
        "42\n"
        "100\n"
    )


def test_stage13_rejects_standalone_genexpr_and_bad_unions() -> None:
    with pytest.raises(UnsupportedFeatureError, match="GeneratorExp"):
        compile_to_asm("def f(xs: list[int]) -> int:\n    g = (x for x in xs)\n    return 0\n")
    with pytest.raises(UnsupportedFeatureError, match="Only 'T \\| None'"):
        compile_to_asm("def f(x: int | str) -> int:\n    return 0\n")
    with pytest.raises(UnsupportedFeatureError, match="Only 'is None'"):
        compile_to_asm("def f(a: int, b: int) -> bool:\n    return a is b\n")


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage13_elf_and_optional_wsl(tmp_path: Path) -> None:
    src = (
        "from typing import Optional\n"
        "class Pt:\n"
        "    __slots__ = ('x', 'y')\n"
        "    x: int\n"
        "    y: int\n"
        "    def __init__(self, x: int, y: int) -> None:\n"
        "        self.x = x\n"
        "        self.y = y\n"
        "    @property\n"
        "    def total(self) -> int:\n"
        "        return self.x + self.y\n"
        "def pick(v: Optional[float]) -> float:\n"
        "    if v is not None:\n"
        "        return v * 2.0\n"
        "    return -1.0\n"
        "def main() -> None:\n"
        "    pts: list[Pt] = [Pt(1, 2), Pt(3, 4)]\n"
        "    t: tuple[int, int] = (10, 20)\n"
        "    print(any(p.total > 5 for p in pts), (*t, 30), pick(None), pick(4.5))\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    _, emit_res = compile_to_asm(
        src, filename="stage13.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage13_elf", source_map=emit_res.source_map, use_cache=False
    )
    data = res.output_path.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert data[4] == 2

    if HAS_WSL:
        wsl_bin = _win_to_wsl(res.output_path)
        proc = subprocess.run(
            ["wsl", "--", "sh", "-c", f"chmod +x '{wsl_bin}' && '{wsl_bin}'"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout == "True (10, 20, 30) -1.0 9.0\n"
