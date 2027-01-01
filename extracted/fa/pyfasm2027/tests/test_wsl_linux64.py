"""Native Linux64 ELF64 execution tests run inside WSL when available."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import compile_to_asm
from pyfasmc.driver import FasmDriver

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)


def _detect_wsl_linux() -> bool:
    if os.name != "nt" or shutil.which("wsl") is None:
        return False
    try:
        probe = subprocess.run(
            ["wsl", "--", "sh", "-c", "true"],
            capture_output=True,
            timeout=15,
            check=False,
        )
        return probe.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


HAS_WSL = _detect_wsl_linux()
pytestmark = pytest.mark.skipif(
    not (HAS_FASM and HAS_WSL),
    reason="WSL Linux environment or FASM not available",
)


def _win_to_wsl(path: Path) -> str:
    posix = path.resolve().as_posix()
    drive, rest = posix.split(":", 1)
    return f"/mnt/{drive.lower()}{rest}"


def _build_and_run_wsl(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    opt_level: int = 2,
    extra_files: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    case_dir = tmp_path / name
    case_dir.mkdir(parents=True, exist_ok=True)
    if extra_files:
        for rel, content in extra_files.items():
            (case_dir / rel).write_text(content, encoding="utf-8")
    py_path = case_dir / f"{name}.py"
    elf_path = case_dir / name
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=opt_level,
        sdk_path=SDK_DIR,
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    drv.assemble(emit_res.asm, elf_path, source_map=emit_res.source_map, use_cache=False)
    wsl_bin = _win_to_wsl(elf_path)
    return subprocess.run(
        ["wsl", "--", "sh", "-c", f"chmod +x '{wsl_bin}' && '{wsl_bin}'"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _compare_cpython(tmp_path: Path, name: str, src: str) -> None:
    nat = _build_and_run_wsl(tmp_path, name, src)
    assert nat.returncode == 0, f"linux64 failed ({nat.returncode}): {nat.stderr}"
    cpy = subprocess.run(
        [sys.executable, str(tmp_path / name / f"{name}.py")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    assert nat.stdout == cpy.stdout


def test_wsl_linux64_fib_arith_and_sysv_stack_args(tmp_path: Path) -> None:
    src = (
        "def fib(n: int) -> int:\n"
        "    return n if n <= 1 else fib(n - 1) + fib(n - 2)\n"
        "def sum9(a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int, i: int) -> int:\n"
        "    return a + b*2 + c*3 + d*4 + e*5 + f*6 + g*7 + h*8 + i*9\n"
        "def mix(a: int, x: float, b: int, y: float, c: int, z: float,"
        " d: int, w: float, e: int, u: float) -> float:\n"
        "    return a + b + c + d + e + x + y + z + w + u\n"
        "def main() -> None:\n"
        "    print(fib(10), sum9(1, 2, 3, 4, 5, 6, 7, 8, 9))\n"
        "    print(mix(1, 0.5, 2, 1.5, 3, 2.5, 4, 3.5, 5, 4.5))\n"
        "    print(-7 // 2, -7 % 2, 1e20, 1e-6, -0.0, abs(-0.0))\n"
        "if __name__ == '__main__':\n    main()\n"
    )
    _compare_cpython(tmp_path, "sysv_core", src)


def test_wsl_linux64_stage4_to_6_and_showcases(tmp_path: Path) -> None:
    log_src = (ROOT / "examples" / "log_analyzer.py").read_text(encoding="utf-8")
    ws_src = (ROOT / "examples" / "word_stats.py").read_text(encoding="utf-8")
    _compare_cpython(tmp_path, "log_analyzer", log_src)
    _compare_cpython(tmp_path, "word_stats", ws_src)

    txt_path = "/tmp/pyfasmc_pytest_wsl.txt"
    src = (
        "def boom(n: int) -> int:\n"
        "    if n == 0:\n"
        "        raise ValueError('zero')\n"
        "    return boom(n - 1) + 1\n"
        "def make_calc(base: int) -> int:\n"
        "    def add(x: int) -> int:\n"
        "        return base + x\n"
        "    return add(5)\n"
        "def main() -> None:\n"
        "    s: set[int] = {x for x in range(6) if x % 2 == 0}\n"
        "    s.remove(2)\n"
        "    print(sorted(s, reverse=True), sum(s), make_calc(10))\n"
        "    try:\n"
        "        print(boom(2))\n"
        "    except ValueError as e:\n"
        "        print('err', e)\n"
        "    finally:\n"
        "        print('fin')\n"
        f"    with open('{txt_path}', 'w') as fw:\n"
        "        fw.write('hi\\n')\n"
        f"    with open('{txt_path}', 'r') as fr:\n"
        "        print(fr.readlines())\n"
        "if __name__ == '__main__':\n    main()\n"
    )
    try:
        res = _build_and_run_wsl(tmp_path, "stage456", src)
        assert res.returncode == 0, res.stderr
        assert res.stdout == "[4, 0] 4 15\nerr zero\nfin\n['hi\n']\n"
    finally:
        subprocess.run(["wsl", "--", "rm", "-f", txt_path], check=False)


def test_wsl_linux64_stage7_bytes_vtable_and_imports(tmp_path: Path) -> None:
    bin_path = "/tmp/pyfasmc_pytest_wsl.bin"
    src = (
        "from hlp import Base\n"
        "class Sub(Base):\n"
        "    def __init__(self, x: int) -> None:\n"
        "        super().__init__(x)\n"
        "    def __str__(self) -> str:\n"
        "        return f'Sub({self.x})'\n"
        "    def val(self) -> int:\n"
        "        return super().val() * 10\n"
        "def run_poly(b: Base) -> str:\n"
        "    return f'{b}:{b.val()}'\n"
        "def main() -> None:\n"
        "    print(run_poly(Base(2)), run_poly(Sub(3)))\n"
        "    a: bytes = b'hi\\x00\\xff'\n"
        "    b: bytes = b\"\\n\\t\\\\'\"\n"
        "    c: bytes = a + b\n"
        f"    with open('{bin_path}', 'wb') as fw:\n"
        "        fw.write(a)\n"
        f"    with open('{bin_path}', 'ab') as fa:\n"
        "        fa.write(b)\n"
        f"    with open('{bin_path}', 'rb') as fr:\n"
        "        loaded: bytes = fr.read()\n"
        "        print(loaded == c, len(loaded), loaded)\n"
        "if __name__ == '__main__':\n    main()\n"
    )
    try:
        res = _build_and_run_wsl(
            tmp_path,
            "stage7",
            src,
            extra_files={
                "hlp.py": (
                    "class Base:\n"
                    "    x: int\n"
                    "    def __init__(self, x: int) -> None:\n"
                    "        self.x = x\n"
                    "    def __str__(self) -> str:\n"
                    "        return f'Base({self.x})'\n"
                    "    def val(self) -> int:\n"
                    "        return self.x\n"
                ),
            },
        )
        assert res.returncode == 0, res.stderr
        assert res.stdout == "Base(2):2 Sub(3):30\nTrue 8 b\"hi\\x00\\xff\\n\\t\\\\'\"\n"
    finally:
        subprocess.run(["wsl", "--", "rm", "-f", bin_path], check=False)


@pytest.mark.parametrize(
    ("name", "src", "expected_rc"),
    [
        ("ovf", "a: int = -9223372036854775808\nb: int = -1\nprint(a // b)\n", 2),
        ("div0", "a: int = 5\nb: int = 0\nprint(a // b)\n", 3),
        ("idx", "xs: list[int] = [1, 2]\nprint(xs[5])\n", 4),
        ("key", "s: set[int] = {1, 2}\ns.remove(99)\n", 5),
        ("pop", "xs: list[int] = []\nprint(xs.pop())\n", 6),
    ],
)
def test_wsl_linux64_runtime_exit_codes(
    tmp_path: Path, name: str, src: str, expected_rc: int
) -> None:
    res = _build_and_run_wsl(tmp_path, name, src)
    assert res.returncode == expected_rc
