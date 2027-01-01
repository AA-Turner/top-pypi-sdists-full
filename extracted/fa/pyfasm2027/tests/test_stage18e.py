"""Stage 18e tests: float `**` pow fix, audio WAV synthesis, and `gonki.py` compat features."""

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
GONKI_PATH = Path(r"C:\proekts\0037\gonki.py")
STUBS_DIR = ROOT / "examples" / "stubs"
LIB_0037 = Path(r"C:\proekts\0037\src")


def _build_and_run_win64(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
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
        compat=compat,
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
def test_float_pow_and_pcm_envelope_win64(tmp_path: Path) -> None:
    src = """
import array
import math

def main() -> None:
    print(0.5 ** 1.6, 0.99 ** 1.3, 0.0 ** 1.6, 1.0 ** 1.6, 2.0 ** 3.0)
    buf = array.array("h")
    n: int = 100
    i: int = 0
    nonzero: int = 0
    peak: int = 0
    while i < n:
        t: float = i / n
        decay: float = (1.0 - t) ** 1.6
        val: int = int(math.sin(2.0 * math.pi * 440.0 * i / 44100.0) * decay * 0.25 * 32767)
        buf.append(val)
        if val != 0:
            nonzero += 1
        av: int = val if val >= 0 else -val
        if av > peak:
            peak = av
        i += 1
    print(nonzero, peak, len(buf.tobytes()))

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "s18e_fpow", src)
    assert proc.returncode == 0, proc.stderr
    assert "call    _rt_math_pow" in asm
    lines = proc.stdout.strip().splitlines()
    assert len(lines) == 2
    vals = [float(x) for x in lines[0].split()]
    assert vals[0] == pytest.approx(0.5**1.6, rel=1e-9)
    assert vals[1] == pytest.approx(0.99**1.3, rel=1e-9)
    assert vals[2] == 0.0
    assert vals[3] == 1.0
    assert vals[4] == pytest.approx(8.0, rel=1e-9)
    nz_s, peak_s, blen_s = lines[1].split()
    assert int(nz_s) >= 95
    assert 100 < int(peak_s) < 9000
    assert int(blen_s) == 200


def test_float_pow_linux64_cross_compile() -> None:
    src = """
def main() -> None:
    x: float = 0.5 ** 1.6
    print(x)
"""
    _, emit_res = compile_to_asm(
        src, filename="s18e_l64.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    assert "call    _rt_math_pow" in emit_res.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_gonki_compat_features_win64(tmp_path: Path) -> None:
    src = """
from enum import Enum, auto
import json
import random
import pygame

class Mode(Enum):
    MENU = auto()
    PLAY = auto()
    OVER = auto()

class Item:
    PALETTE = [(1, 2, 3), (4, 5, 6)]
    def __init__(self, idx: int) -> None:
        self.idx = idx
        self.color: tuple[int, int, int] = random.choice(self.PALETTE)

class Store:
    def __init__(self, path: str) -> None:
        self.path = path
        self.data = {
            "scores": {"a": 10, "b": 20},
            "selected": 1,
            "sound": True,
        }
    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

def check_mode(m: Mode, items: list[Item], target: Item | None) -> int:
    hits = 0
    for it in items:
        if it is target:
            hits += 1
    seen = set()
    for it in items:
        seen.add(it.idx)
    both = seen & {1, 2}
    lanes = list(range(4))
    random.seed(7)
    random.shuffle(lanes)
    side = random.choice((-1, 1))
    return (100 if m == Mode.PLAY else 0) + hits * 10 + len(both) + len(lanes) + (side + 2)

def main() -> None:
    pygame.mixer.quit()
    a = Item(1)
    b = Item(2)
    f = pygame.font.Font(None, 16)
    surf = pygame.Surface((20, 10))
    r = surf.get_rect(midbottom=(50, 40))
    rot = pygame.transform.rotozoom(surf, 90.0, 1.0)
    st = Store(r"__SAVE__")
    st.save()
    with open(r"__SAVE__", "r", encoding="utf-8") as rf:
        loaded = json.load(rf)
    raw = loaded.get("scores")
    total = 0
    if isinstance(raw, dict):
        for _k, v in raw.items():
            total += int(v)
    print(
        check_mode(Mode.PLAY, [a, b], b),
        r.x,
        r.y,
        rot.width,
        rot.height,
        pygame.K_LSHIFT,
        pygame.K_RSHIFT,
        total,
        f.size,
    )

if __name__ == "__main__":
    main()
""".replace("__SAVE__", str(tmp_path / "save.json"))
    proc, _ = _build_and_run_win64(tmp_path, "s18e_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    parts = proc.stdout.strip().split()
    assert len(parts) == 9
    assert int(parts[0]) in (117, 119)  # 100 + 10 + 2 + 4 + (side + 2 in {1, 3})
    assert parts[1:8] == ["40", "30", "10", "20", "160", "161", "30"]


def test_strict_mode_rejects_class_identity_and_enum() -> None:
    src_is = """
class Box:
    x: int
    def __init__(self, x: int) -> None:
        self.x = x

def main() -> None:
    a: Box = Box(1)
    b: Box = Box(2)
    print(a is b)
"""
    with pytest.raises(UnsupportedFeatureError, match="is None"):
        compile_to_asm(src_is, filename="s18e_strict.py", target="win64", compat=False)


@pytest.mark.skipif(
    not (HAS_WIN64_FASM and GONKI_PATH.is_file() and LIB_0037.is_dir()),
    reason="Win64 FASM or C:\\proekts\\0037\\gonki.py not available",
)
def test_gonki_standalone_build(tmp_path: Path) -> None:
    out_exe = tmp_path / "gonki.exe"
    res = build_file(
        GONKI_PATH,
        out_exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        override_paths=(STUBS_DIR,),
        lib_paths=(LIB_0037,),
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    assert res.assemble_result.output_path.is_file()
    assert res.assemble_result.output_path.stat().st_size < 512 * 1024
