"""Stage 15c tests: module-level globals, TypedDict record dicts, `global`, and `__file__`."""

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
    tmp_path: Path, name: str, src: str, lib_paths: tuple[Path, ...] = ()
) -> tuple[subprocess.CompletedProcess[str], str, Path]:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        lib_paths=lib_paths,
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
    return proc, res.emit_result.asm, py_path.resolve()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_module_level_bindings_and_mutation_win64(tmp_path: Path) -> None:
    src = """
import os

WINDOW_HEIGHT = 740
PADDLE_Y = WINDOW_HEIGHT - 56
COLOR_CYAN = (56, 232, 255)
COLOR_METAL = (130, 146, 174)
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")

class GlowCache:
    items: dict[str, int]

    def __init__(self) -> None:
        self.items = {}

    def get(self, key: str) -> int:
        if key not in self.items:
            self.items[key] = len(self.items) + 10
        return self.items[key]

GLOW_CACHE = GlowCache()

POWERUP_SPECS = {
    "wide": {"label": "W", "name": "WIDE", "color": COLOR_CYAN},
    "metal": {"label": "M", "name": "METAL", "color": COLOR_METAL},
}

LEVEL_MAPS: list[tuple[str, list[str]]] = [
    ("L1", ["111", "222"]),
]

BRICK_PALETTE: dict[str, tuple[int, int, int]] = {
    "1": (255, 78, 126),
    "S": COLOR_METAL,
}

COUNTER: int = 0

def bump(delta: int) -> int:
    global COUNTER
    COUNTER += delta
    return COUNTER

def shadow_test(WINDOW_HEIGHT: int) -> int:
    COUNTER: int = 999
    return WINDOW_HEIGHT + COUNTER

def closure_read() -> int:
    def inner() -> int:
        return PADDLE_Y + COUNTER
    return inner()

def describe_powerup(kind: str) -> str:
    spec = POWERUP_SPECS[kind]
    c = spec["color"]
    return f"{spec['label']}:{spec['name']}:{c[0]}"

def main() -> None:
    lvl_name, rows = LEVEL_MAPS[0]
    brick_c = BRICK_PALETTE["S"]
    print(PADDLE_Y, os.path.basename(SAVE_FILE))
    print(GLOW_CACHE.get("a"), GLOW_CACHE.get("b"), GLOW_CACHE.get("a"))
    print(describe_powerup("wide"), describe_powerup("metal"))
    print(lvl_name, len(rows), brick_c[0])
    print(bump(3), bump(4), COUNTER, shadow_test(1), closure_read())

if __name__ == "__main__":
    main()
"""
    proc, _, _ = _build_and_run_win64(tmp_path, "s15c_main", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "684 save.json\n"
        "10 11 10\n"
        "W:WIDE:56 M:METAL:130\n"
        "L1 2 130\n"
        "3 7 7 1000 691\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_imported_module_globals_and_tree_shaking(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    lib_mod = lib_dir / "cfgmod.py"
    lib_mod.write_text(
        "class Config:\n"
        "    scale: int\n"
        "    def __init__(self, scale: int) -> None:\n"
        "        self.scale = scale\n"
        "def make_unused() -> int:\n"
        "    return 123456\n"
        "CFG = Config(7)\n"
        "UNUSED_GLOBAL = make_unused()\n"
        "_STATE: int = 10\n"
        "MOD_FILE = __file__\n"
        "def inc(n: int) -> int:\n"
        "    global _STATE\n"
        "    _STATE += n\n"
        "    return _STATE\n"
        "def get_scale() -> int:\n"
        "    return CFG.scale\n",
        encoding="utf-8",
    )
    src = """
from cfgmod import MOD_FILE, get_scale, inc

def main() -> None:
    print(get_scale(), inc(5), inc(2), MOD_FILE)

if __name__ == "__main__":
    main()
"""
    proc, asm, _ = _build_and_run_win64(tmp_path, "s15c_imp", src, lib_paths=(lib_dir,))
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == f"7 15 17 {lib_mod.resolve()}\n"
    assert "UNUSED_GLOBAL" not in asm
    assert "make_unused" not in asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_homogeneous_nested_dict_unaffected(tmp_path: Path) -> None:
    src = """
TABLE = {"a": {"x": 1, "y": 2}, "b": {"x": 3, "y": 4}}

def lookup(k1: str, k2: str) -> int:
    return TABLE[k1][k2]

print(lookup("a", "y"), lookup("b", "x"))
"""
    proc, _, _ = _build_and_run_win64(tmp_path, "s15c_hom", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "2 3\n"


def test_stage15c_rejections() -> None:
    # Dynamic key on TypedDict rejected.
    with pytest.raises(CompileTypeError, match="string literal constant"):
        compile_to_asm(
            'SPECS = {"w": {"a": "x", "b": 1}}\n'
            "def f(k: str) -> int:\n"
            '    return SPECS["w"][k]\n',
            sdk_path=SDK_DIR,
        )
    # Unknown key on TypedDict rejected.
    with pytest.raises(CompileTypeError, match="no key 'missing'"):
        compile_to_asm(
            'SPECS = {"w": {"a": "x", "b": 1}}\n'
            "def f() -> int:\n"
            '    return SPECS["w"]["missing"]\n',
            sdk_path=SDK_DIR,
        )
    # Item assignment on TypedDict rejected.
    with pytest.raises(CompileTypeError, match="does not support item assignment"):
        compile_to_asm(
            'SPECS = {"w": {"a": "x", "b": 1}}\n'
            "def f() -> None:\n"
            '    SPECS["w"]["b"] = 2\n',
            sdk_path=SDK_DIR,
        )
    # print() on TypedDict rejected.
    with pytest.raises(UnsupportedFeatureError, match="print\\(\\) is not supported"):
        compile_to_asm(
            'SPECS = {"w": {"a": "x", "b": 1}}\n'
            "def f() -> None:\n"
            '    print(SPECS["w"])\n',
            sdk_path=SDK_DIR,
        )
    # Undeclared global variable rejected.
    with pytest.raises(CompileTypeError, match="not defined at module level"):
        compile_to_asm(
            "def f() -> None:\n    global MISSING\n    MISSING = 1\n",
            sdk_path=SDK_DIR,
        )
    # Incompatible type assigned to global rejected.
    with pytest.raises(CompileTypeError, match="Cannot assign 'str' to global 'X'"):
        compile_to_asm(
            'X: int = 1\ndef f() -> None:\n    global X\n    X = "bad"\n',
            sdk_path=SDK_DIR,
        )


def test_zero_global_overhead() -> None:
    src = """
def fib(n: int) -> int:
    if n <= 1:
        return n
    return fib(n - 1) + fib(n - 2)

a: int = fib(10)
print(a)
"""
    _, emit_res = compile_to_asm(src, filename="noglob.py", target="win64", sdk_path=SDK_DIR)
    assert "_gv_" not in emit_res.asm


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage15c_elf(tmp_path: Path) -> None:
    src = """
BASE = 100
SPECS = {
    "wide": {"label": "W", "val": 12},
    "slow": {"label": "S", "val": 5},
}
ACC: int = 0

def step(kind: str) -> int:
    global ACC
    ACC += BASE + SPECS[kind]["val"]
    return ACC

def main() -> None:
    print(step("wide"), step("slow"), SPECS["wide"]["label"])

if __name__ == "__main__":
    main()
"""
    _, emit_res = compile_to_asm(
        src, filename="stage15c.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage15c_elf", source_map=emit_res.source_map, use_cache=False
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
        assert proc.stdout == "112 217 W\n"
