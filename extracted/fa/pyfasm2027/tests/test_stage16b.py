"""Stage 16b tests: tuple dict keys, tuple-unpacking comprehensions, *args, endswith, remove."""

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
def test_e2e_tuple_dict_keys_collision_free_win64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    glow: dict[tuple[tuple[int, int, int], int, int], int] = {}
    k1 = ((56, 232, 255), 16, 95)
    k2 = ((56, 232, 255), 16, 120)
    glow[k1] = 100
    glow[k2] = 200
    print(k1 in glow, glow[k1], glow[k2], glow.get(((1, 2, 3), 4, 5), -1))
    print(glow.pop(k1), k1 in glow, len(glow))

    # Collision-free length-prefixed string encoding.
    sd: dict[tuple[str, str], int] = {}
    sd[("a,b", "c")] = 1
    sd[("a", "b,c")] = 2
    sd[("a:1", "2")] = 3
    print(sd[("a,b", "c")], sd[("a", "b,c")], sd[("a:1", "2")])

    # bool/int tuple equivalence: (True, 0) == (1, 0).
    bd: dict[tuple[int, int], str] = {}
    bd[(1, 0)] = "one"
    print(bd[(True, 0)])

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s16b_tdict", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "True 100 200 -1\n"
        "100 False 1\n"
        "1 2 3\n"
        "one\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_comp_unpack_starred_endswith_remove_win64(tmp_path: Path) -> None:
    src = """
import random

def add3(a: float, b: float, c: float) -> float:
    return a + b + c

def main() -> None:
    weights = {"wide": 24, "multi": 22, "life": 0}
    kinds = [k for k, w in weights.items() if w > 0]
    timers = {"wide": 1.5, "slow": 0.0, "laser": 2.0}
    active = [(k, v) for k, v in timers.items() if v > 0]
    print(kinds, len(active), active[1][0])

    random.seed(42)
    rng = (1.0, 2.0)
    u = random.uniform(*rng)
    print(1.0 <= u <= 2.0, add3(*rng, 3.0))

    p = "SegoeUI-Bold.ttf"
    print(
        p.endswith(("li.ttf", "bi.ttf", "i.ttf")),
        p.endswith(("otf", ".ttf")),
        p.startswith(("Arial", "Seg")),
        p.startswith(()),
    )

    xs = [10, 20, 30, 20]
    xs.remove(20)
    print(xs)
    try:
        xs.remove(99)
    except ValueError:
        print("missing-ok")

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s16b_ops", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "['wide', 'multi'] 2 laser\n"
        "True 6.0\n"
        "False True True False\n"
        "[10, 30, 20]\n"
        "missing-ok\n"
    )


def test_stage16b_rejections() -> None:
    # Unhashable tuple dict key rejected.
    with pytest.raises(UnsupportedFeatureError, match="Unsupported dict key type"):
        compile_to_asm("def f(d: dict[tuple[float, int], int]) -> int:\n    return 0\n")

    # Tuple-keyed dict keys/items now lower via pair-storage; printing remains rejected cleanly.
    compile_to_asm(
        "def f() -> None:\n"
        "    d: dict[tuple[int, int], int] = {(1, 2): 3}\n"
        "    ks = d.keys()\n"
        "    its = d.items()\n"
    )
    with pytest.raises(UnsupportedFeatureError, match="print\\(\\) is not supported"):
        compile_to_asm(
            "def f() -> None:\n"
            "    d: dict[tuple[int, int], int] = {(1, 2): 3}\n"
            "    print(d)\n",
            sdk_path=SDK_DIR,
        )

    # Starred non-tuple rejected.
    with pytest.raises(CompileTypeError, match="requires a tuple"):
        compile_to_asm(
            "def g(a: int, b: int) -> int:\n    return a + b\n"
            "def f() -> int:\n    xs = [1, 2]\n    return g(*xs)\n"
        )

    # str.endswith tuple with non-str element rejected.
    with pytest.raises(CompileTypeError, match="tuple elements must be str"):
        compile_to_asm('def f(s: str) -> bool:\n    return s.endswith(("a", 1))\n')


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage16b_elf(tmp_path: Path) -> None:
    src = """
def sum2(a: int, b: int) -> int:
    return a + b

def main() -> None:
    d: dict[tuple[int, str], int] = {(1, "a"): 10, (2, "b"): 20}
    w = {"x": 1, "y": 0, "z": 3}
    ks = [k for k, v in w.items() if v > 0]
    pair = (4, 5)
    xs = [1, 2, 3]
    xs.remove(2)
    print(d[(1, "a")], ks, sum2(*pair), "abc.py".endswith((".txt", ".py")), xs)

if __name__ == "__main__":
    main()
"""
    _, emit_res = compile_to_asm(
        src, filename="stage16b.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage16b_elf", source_map=emit_res.source_map, use_cache=False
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
        assert proc.stdout == "10 ['x', 'z'] 9 True [1, 3]\n"
