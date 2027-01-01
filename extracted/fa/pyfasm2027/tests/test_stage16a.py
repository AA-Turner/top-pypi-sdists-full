"""Stage 16a tests: class constants, unannotated __init__ fields, module-const defaults."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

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
def test_e2e_class_constants_init_inference_and_defaults_win64(tmp_path: Path) -> None:
    src = """
BALL_RADIUS = 9
COLOR_CYAN = (56, 232, 255)
WINDOW_WIDTH = 1000

class Base:
    KIND = "BASE"

    def __init__(self, x: float) -> None:
        self.x = x

class Ball(Base):
    KIND = "BALL"
    TAGS = (1, 2)

    def __init__(
        self,
        x: float,
        radius: int = BALL_RADIUS,
        accent: tuple[int, int, int] = COLOR_CYAN,
    ) -> None:
        super().__init__(x)
        self.radius = radius
        self.accent = accent
        self.ready = True
        self.derived = self.radius * 2
        self.label = self.KIND
        self.trail: list[tuple[float, float]] = []

    def describe(self) -> str:
        return f"{self.label}:{self.x:.0f}:{self.radius}:{self.derived}:{self.accent[0]}"

class Game:
    STATE_MENU = "MENU"
    STATE_PLAY = "PLAY"

    def __init__(self) -> None:
        cx = WINDOW_WIDTH // 2
        self.state = self.STATE_MENU
        self.center_x = cx
        self.ball = Ball(float(cx))
        self.score = self._init_score()

    def _init_score(self) -> int:
        return 42

def main() -> None:
    g = Game()
    b2 = Ball(10.0, radius=12)
    print(Game.STATE_MENU, Game.STATE_PLAY, g.state, g.center_x, g.score)
    print(g.ball.describe(), b2.describe(), Ball.TAGS[1])
    print(g.ball.ready, len(g.ball.trail))

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s16a", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "MENU PLAY MENU 500 42\n"
        "BALL:500:9:18:56 BALL:10:12:24:56 2\n"
        "True 0\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_top_level_reads_inferred_field(tmp_path: Path) -> None:
    src = """
class Point:
    def __init__(self, x: int, y: int) -> None:
        self.x = x
        self.y = y

p = Point(3, 4)
print(p.x + p.y)
"""
    proc, _ = _build_and_run_win64(tmp_path, "s16a_top", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "7\n"


def test_stage16a_rejections() -> None:
    # Mutable class attribute rejected.
    with pytest.raises(UnsupportedFeatureError, match="immutable literal or constant tuple"):
        compile_to_asm("class A:\n    xs = [1, 2]\n", sdk_path=SDK_DIR)

    # Assigning to immutable class constant via instance or class rejected.
    with pytest.raises(CompileTypeError, match="immutable class constant"):
        compile_to_asm(
            'class A:\n    MODE = "X"\n'
            "    def bad(self) -> None:\n"
            '        self.MODE = "Y"\n',
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError, match="Cannot assign to class attribute"):
        compile_to_asm(
            'class A:\n    MODE = "X"\nA.MODE = "Y"\n',
            sdk_path=SDK_DIR,
        )

    # Subclass redefining inferred base field with incompatible type rejected.
    with pytest.raises(CompileTypeError, match="incompatible type"):
        compile_to_asm(
            "class Base:\n"
            "    def __init__(self) -> None:\n"
            "        self.v = 1\n"
            "class Sub(Base):\n"
            "    def __init__(self) -> None:\n"
            '        self.v = "bad"\n',
            sdk_path=SDK_DIR,
        )


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage16a_elf(tmp_path: Path) -> None:
    src = """
DEF_STEP = 5

class Counter:
    TAG = "CNT"

    def __init__(self, start: int, step: int = DEF_STEP) -> None:
        self.val = start
        self.step = step
        self.name = self.TAG

    def bump(self) -> int:
        self.val += self.step
        return self.val

c = Counter(10)
print(Counter.TAG, c.name, c.bump())
"""
    _, emit_res = compile_to_asm(
        src, filename="stage16a.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage16a_elf", source_map=emit_res.source_map, use_cache=False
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
        assert proc.stdout == "CNT CNT 15\n"
