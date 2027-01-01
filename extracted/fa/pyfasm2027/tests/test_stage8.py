"""Stage 8 tests: compiled stdlib (math/os/sys/string/statistics/bisect), packages, --lib-path."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.cli.main import main as cli_main
from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import FrontendError, UnsupportedFeatureError

SDK_DIR = Path(__file__).resolve().parents[1] / "sdk"
HAS_FASM = (
    (os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file())
    or (sys.platform.startswith("linux") and (SDK_DIR / "bin" / "fasm.x64").is_file())
)
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _has_wsl() -> bool:
    if os.name != "nt" or shutil.which("wsl") is None:
        return False
    try:
        r = subprocess.run(["wsl", "--", "sh", "-c", "true"], timeout=15, check=False)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


HAS_WSL = _has_wsl()


def _win_to_wsl(path: Path) -> str:
    posix = path.resolve().as_posix()
    drive, rest = posix.split(":", 1)
    return f"/mnt/{drive.lower()}{rest}"


def _build_and_run_win64(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    lib_paths: tuple[Path, ...] = (),
) -> subprocess.CompletedProcess[str]:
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
        lib_paths=lib_paths,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_compiled_math_stdlib_and_tree_shaking(tmp_path: Path) -> None:
    src = """
import math
from math import gcd, lcm, factorial

def main() -> None:
    print(math.isclose(math.sqrt(9.0), 3.0), math.isclose(math.sqrt(2.0), 1.41421356237, 1e-9))
    print(math.fabs(-3.5), math.floor(-2.1), math.ceil(-2.1), math.trunc(-2.9))
    print(math.isnan(math.nan), math.isinf(math.inf), math.isfinite(math.pi))
    print(math.isclose(math.sin(math.pi / 2.0), 1.0, 1e-12))
    print(math.isclose(math.cos(0.0), 1.0, 1e-12))
    print(math.isclose(math.tan(math.pi / 4.0), 1.0, 1e-12))
    print(math.isclose(math.atan2(1.0, 1.0), math.pi / 4.0, 1e-12))
    print(math.isclose(math.exp(1.0), math.e, 1e-12))
    print(math.isclose(math.log(math.e), 1.0, 1e-12))
    print(math.isclose(math.log2(1024.0), 10.0, 1e-12))
    print(math.isclose(math.log10(1000.0), 3.0, 1e-12))
    print(math.isclose(math.pow(2.0, 10.0), 1024.0, 1e-9))
    print(math.isclose(math.pow(-2.0, 3.0), -8.0, 1e-9), math.isnan(math.pow(-2.0, 0.5)))
    print(math.isclose(math.degrees(math.pi), 180.0, 1e-12))
    print(math.isclose(math.radians(180.0), math.pi, 1e-12))
    print(math.isclose(math.hypot(3.0, 4.0), 5.0, 1e-12))
    print(math.copysign(5.0, -1.0))
    print(gcd(48, 18), lcm(12, 18), factorial(6))

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run_win64(tmp_path, "math8", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == (
        "True True\n"
        "3.5 -3 -2 -2\n"
        "True True True\n"
        "True\nTrue\nTrue\nTrue\n"
        "True\nTrue\nTrue\nTrue\n"
        "True\n"
        "True True\n"
        "True\nTrue\nTrue\n"
        "-5.0\n"
        "6 36 720\n"
    )

    # Verify AST + runtime tree-shaking for `from math import sqrt`.
    _, asm_res = compile_to_asm(
        "from math import sqrt\nprint(sqrt(16.0))\n",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
    )
    assert "_rt_math_sqrt" in asm_res.asm
    assert "_rt_math_sin" not in asm_res.asm
    assert "_rt_math_exp" not in asm_res.asm
    assert "mod_math__factorial" not in asm_res.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_compiled_os_sys_string_statistics_bisect(tmp_path: Path) -> None:
    target_file = (tmp_path / "probe.txt").as_posix()
    src = f"""
import os
import sys
import string
from os import path
from os.path import exists
from statistics import mean, median, stdev
from bisect import bisect_left, bisect_right

def main() -> None:
    print(sys.platform, sys.maxsize > 0)
    print(string.digits, len(string.ascii_lowercase))
    print(os.path.join("dir", "file.py"), path.basename("/a/b/c.txt"))
    print(os.path.dirname("/a/b/c.txt"), os.path.splitext("/a/b/c.txt"))
    print(len(os.getcwd()) > 0, exists("{target_file}"))
    with open("{target_file}", "w") as f:
        f.write("ok")
    print(
        os.path.exists("{target_file}"),
        os.path.isfile("{target_file}"),
        os.path.isdir("{target_file}"),
    )
    print(os.path.isdir("{tmp_path.as_posix()}"))
    os.remove("{target_file}")
    print(exists("{target_file}"))
    vals: list[float] = [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]
    print(mean(vals), median(vals), stdev(vals) > 2.0)
    xs: list[int] = [1, 3, 3, 7]
    print(bisect_left(xs, 3), bisect_right(xs, 3))
    sys.exit(7)

if __name__ == "__main__":
    main()
"""
    proc = _build_and_run_win64(tmp_path, "stdlib8", src)
    assert proc.returncode == 7, f"rc={proc.returncode} stderr={proc.stderr}"
    assert proc.stdout == (
        "win32 True\n"
        "0123456789 26\n"
        "dir/file.py c.txt\n"
        "/a/b ('/a/b/c', '.txt')\n"
        "True False\n"
        "True True False\n"
        "True\n"
        "False\n"
        "5.0 4.5 True\n"
        "1 3\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_external_package_lib_path_standalone_and_cache(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ext_lib = tmp_path / "ext_libs"
    pkg = ext_lib / "geometry"
    shapes = pkg / "shapes"
    shapes.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        "from . import vec2d\nUNIT: float = 1.0\n",
        encoding="utf-8",
    )
    (pkg / "vec2d.py").write_text(
        "from dataclasses import dataclass\n\n"
        "@dataclass\n"
        "class Vec2:\n"
        "    x: float\n"
        "    y: float\n\n"
        "def dot(a: Vec2, b: Vec2) -> float:\n"
        "    return a.x * b.x + a.y * b.y\n",
        encoding="utf-8",
    )
    (shapes / "__init__.py").write_text("", encoding="utf-8")
    (shapes / "circle.py").write_text(
        "from math import pi\n"
        "from ..vec2d import Vec2, dot\n\n"
        "def area_from_vec(v: Vec2) -> float:\n"
        "    return pi * dot(v, v)\n",
        encoding="utf-8",
    )

    app_py = tmp_path / "app.py"
    app_py.write_text(
        "import geometry\n"
        "from geometry.shapes.circle import area_from_vec\n"
        "from math import isclose, pi\n\n"
        "def main() -> None:\n"
        "    v: geometry.vec2d.Vec2 = geometry.vec2d.Vec2(3.0, 4.0)\n"
        "    print(geometry.UNIT, geometry.vec2d.dot(v, v), "
        "isclose(area_from_vec(v), 25.0 * pi))\n\n"
        "if __name__ == '__main__':\n"
        "    main()\n",
        encoding="utf-8",
    )

    run_dir = tmp_path / "isolated_run"
    run_dir.mkdir()
    exe_path = run_dir / "app.exe"
    cache_dir = tmp_path / "cache"

    res1 = build_file(
        app_py,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=cache_dir,
        use_cache=True,
        lib_paths=(ext_lib,),
    )
    assert not res1.assemble_result.from_cache
    assert len(res1.dependencies) >= 4
    # Only app.exe exists in isolated_run — zero .py files, zero _runtime bundled!
    assert [p.name for p in run_dir.iterdir()] == ["app.exe"]

    proc1 = subprocess.run([str(exe_path)], capture_output=True, text=True, check=True)
    assert proc1.stdout == "1.0 25.0 True\n"

    # Second build hits cache cleanly.
    res2 = build_file(
        app_py,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=cache_dir,
        use_cache=True,
        lib_paths=(ext_lib,),
    )
    assert res2.assemble_result.from_cache

    # Modifying an external dependency MUST invalidate the SHA-256 build cache.
    (pkg / "__init__.py").write_text(
        "from . import vec2d\nUNIT: float = 42.0\n",
        encoding="utf-8",
    )
    res3 = build_file(
        app_py,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=cache_dir,
        use_cache=True,
        lib_paths=(ext_lib,),
    )
    assert not res3.assemble_result.from_cache
    proc3 = subprocess.run([str(exe_path)], capture_output=True, text=True, check=True)
    assert proc3.stdout == "42.0 25.0 True\n"

    # Verify CLI `check --lib-path ... --report-deps`.
    cli_main(["check", str(app_py), "--lib-path", str(ext_lib), "--report-deps"])
    out = capsys.readouterr().out
    assert "OK" in out
    assert "geometry" in out
    assert "math.py" in out


def test_stage8_rejects_binary_extensions_wildcard_and_private_bridge(tmp_path: Path) -> None:
    ext_lib = tmp_path / "libs"
    ext_lib.mkdir()
    (ext_lib / "native_ext.cp315-win_amd64.pyd").write_bytes(b"MZ")
    app = tmp_path / "use_ext.py"
    app.write_text("import native_ext\n", encoding="utf-8")
    with pytest.raises(UnsupportedFeatureError, match="Binary C-extension"):
        compile_to_asm(
            app.read_text(encoding="utf-8"),
            filename=str(app),
            lib_paths=(ext_lib,),
            sdk_path=SDK_DIR,
        )

    with pytest.raises(UnsupportedFeatureError, match="Wildcard imports"):
        compile_to_asm("from math import *\n", sdk_path=SDK_DIR)

    with pytest.raises(UnsupportedFeatureError, match="Private compiler bridge"):
        helper = tmp_path / "bad_hlp.py"
        helper.write_text("from _pyfasmc_native import math_sqrt\n", encoding="utf-8")
        main_py = tmp_path / "main_bad.py"
        main_py.write_text("import bad_hlp\n", encoding="utf-8")
        compile_to_asm(
            main_py.read_text(encoding="utf-8"),
            filename=str(main_py),
            sdk_path=SDK_DIR,
        )

    with pytest.raises(FrontendError, match="beyond top-level package"):
        pkg = tmp_path / "p"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("from ..other import x\n", encoding="utf-8")
        main_py2 = tmp_path / "main_rel.py"
        main_py2.write_text("import p\n", encoding="utf-8")
        compile_to_asm(
            main_py2.read_text(encoding="utf-8"),
            filename=str(main_py2),
            sdk_path=SDK_DIR,
        )


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage8_stdlib_and_package(tmp_path: Path) -> None:
    ext_lib = tmp_path / "libs"
    pkg = ext_lib / "calc"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        "from math import sqrt, hypot\nSCALE: float = 2.0\n"
        "def norm(x: float, y: float) -> float:\n"
        "    return hypot(x, y) * SCALE\n"
        "def root(x: float) -> float:\n"
        "    return sqrt(x)\n",
        encoding="utf-8",
    )
    src = (
        "import math\n"
        "import os\n"
        "import sys\n"
        "import calc\n"
        "from statistics import mean, stdev\n"
        "def main() -> None:\n"
        "    print(sys.platform, calc.norm(3.0, 4.0), calc.root(9.0))\n"
        "    print(math.gcd(12, 18), math.floor(-1.2), math.ceil(-1.2))\n"
        "    print(math.isclose(math.exp(1.0), math.e, 1e-12), "
        "math.isclose(math.log(math.e), 1.0, 1e-12))\n"
        "    print(os.path.join('a', 'b'), os.path.isfile('/etc/alpine-release'), "
        "len(os.getcwd()) > 0)\n"
        "    print(mean([2.0, 4.0, 6.0]), stdev([2.0, 4.0, 6.0]) > 1.9)\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    py_path = tmp_path / "stage8_linux.py"
    elf_path = tmp_path / "stage8_linux"
    py_path.write_text(src, encoding="utf-8")
    _, emit_res = compile_to_asm(
        src,
        filename=str(py_path),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        lib_paths=(ext_lib,),
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, elf_path, source_map=emit_res.source_map, use_cache=False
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
        assert proc.stdout == (
            "linux 10.0 3.0\n"
            "6 -2 -1\n"
            "True True\n"
            "a/b True True\n"
            "4.0 True\n"
        )
