"""Stage 15b tests: static try/except ImportError resolution and function-local imports."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver
from pyfasmc.errors import FrontendError, UnsupportedFeatureError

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
    return proc, res.emit_result.asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_top_level_try_import_guards(tmp_path: Path) -> None:
    src = """
try:
    import math
    HAS_MATH: bool = True
except ImportError:
    HAS_MATH: bool = False

try:
    import nonexistent_mod_xyz
    FALLBACK: int = 1
except (ImportError, ValueError):
    FALLBACK: int = 99

print(HAS_MATH, int(math.sqrt(16.0)), FALLBACK)
"""
    proc, _ = _build_and_run_win64(tmp_path, "s15b_top", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "True 4 99\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_root_only_fallback_no_top_level_imports(tmp_path: Path) -> None:
    src = """
try:
    import nonexistent_mod_xyz
    print(0)
except ModuleNotFoundError:
    print(42)
"""
    proc, _ = _build_and_run_win64(tmp_path, "s15b_only_fb", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "42\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_func_local_imports_and_no_top_level(tmp_path: Path) -> None:
    src = """
def calc() -> int:
    import os as _os
    from math import sqrt as sq
    from pathlib import Path as _Path
    p: _Path = _Path(_os.path.join("a", "b.txt"))
    return int(sq(25.0)) + len(p.name())

def nested_local() -> int:
    def inner() -> int:
        from math import floor
        return floor(4.8)
    return inner()

def fallback_fn() -> int:
    try:
        from missing_xyz import foo
        return foo()
    except ImportError:
        return 77

def try_ok_fn() -> int:
    try:
        from math import floor
        return floor(3.9)
    except ImportError:
        return -1

def main() -> None:
    print(calc(), nested_local(), fallback_fn(), try_ok_fn())

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s15b_local", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "10 4 77 3\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_local_import_shadows_top_level_and_lib_module(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "mod_a.py").write_text("def val() -> int:\n    return 10\n", encoding="utf-8")
    (lib_dir / "mod_b.py").write_text("def val() -> int:\n    return 20\n", encoding="utf-8")
    (lib_dir / "helper.py").write_text(
        "def join_local(a: str, b: str) -> str:\n"
        "    import os as _os\n"
        "    return _os.path.join(a, b)\n"
        "def unused_with_json() -> str:\n"
        "    import json\n"
        "    return json.dumps(True)\n",
        encoding="utf-8",
    )
    src = """
from mod_a import val
from helper import join_local

def shadowed() -> int:
    from mod_b import val
    return val()

def sibling() -> int:
    return val()

def main() -> None:
    print(shadowed(), sibling(), join_local("x", "y"))

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "s15b_shadow", src, lib_paths=(lib_dir,))
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "20 10 x/y\n"
    # Module imported only inside an unused function of helper.py is pruned.
    assert "mod_json__" not in asm


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_local_import_guard_falls_back_to_outer_import(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    lib_dir.mkdir()
    (lib_dir / "fb.py").write_text("def pick() -> int:\n    return 55\n", encoding="utf-8")
    src = """
from fb import pick

def run() -> int:
    try:
        from missing_xyz import pick
        return pick()
    except ImportError:
        return pick()

def main() -> None:
    print(run())

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s15b_fb_outer", src, lib_paths=(lib_dir,))
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "55\n"


def test_tree_shake_dropped_except_branch() -> None:
    src = """
try:
    import math
    X: int = int(math.sqrt(9.0))
except ImportError:
    import json
    X: int = len(json.dumps(True))

print(X)
"""
    _, emit_res = compile_to_asm(src, filename="s15b_shake.py", target="win64", sdk_path=SDK_DIR)
    assert "mod_math__sqrt" in emit_res.asm
    assert "mod_json__" not in emit_res.asm


def test_local_import_does_not_leak_to_sibling_function() -> None:
    src = """
def a() -> int:
    from math import sqrt as sq
    return int(sq(4.0))

def b() -> int:
    return int(sq(9.0))
"""
    with pytest.raises(Exception, match="sq"):
        compile_to_asm(src, filename="leak.py", target="win64", sdk_path=SDK_DIR)


def test_stage15b_rejections(tmp_path: Path) -> None:
    # Binary extension inside try/except ImportError must STILL be rejected.
    cext_dir = tmp_path / "cext"
    cext_dir.mkdir()
    (cext_dir / "fake_c.pyd").write_bytes(b"MZ")
    with pytest.raises(UnsupportedFeatureError, match="Binary C-extension"):
        compile_to_asm(
            "try:\n    import fake_c\nexcept ImportError:\n    print(1)\n",
            filename="cext.py",
            lib_paths=(cext_dir,),
            sdk_path=SDK_DIR,
        )

    # Wildcard import inside function rejected.
    with pytest.raises(UnsupportedFeatureError, match="Wildcard imports"):
        compile_to_asm(
            "def f() -> None:\n    from math import *\n",
            filename="wild.py",
            sdk_path=SDK_DIR,
        )

    # Unguarded missing import inside function rejected.
    with pytest.raises(UnsupportedFeatureError, match="missing_xyz"):
        compile_to_asm(
            "def f() -> None:\n    import missing_xyz\n",
            filename="miss.py",
            sdk_path=SDK_DIR,
        )

    # Private bridge inside function (unguarded and guarded) rejected.
    with pytest.raises(UnsupportedFeatureError, match="_pyfasmc_native"):
        compile_to_asm(
            "def f() -> None:\n    from _pyfasmc_native import math_sqrt\n",
            filename="priv1.py",
            sdk_path=SDK_DIR,
        )
    with pytest.raises(UnsupportedFeatureError, match="_pyfasmc_native"):
        compile_to_asm(
            "def f() -> None:\n"
            "    try:\n"
            "        from _pyfasmc_native import math_sqrt\n"
            "    except ImportError:\n"
            "        pass\n",
            filename="priv2.py",
            sdk_path=SDK_DIR,
        )

    # Relative import inside function rejected.
    with pytest.raises(UnsupportedFeatureError, match="Relative imports inside functions"):
        compile_to_asm(
            "def f() -> None:\n    from . import sibling\n",
            filename="rel.py",
            sdk_path=SDK_DIR,
        )

    # Unexported symbol in function-local from-import rejected.
    with pytest.raises(FrontendError, match="does not export"):
        compile_to_asm(
            "def f() -> None:\n    from math import no_such_symbol\n",
            filename="noexp.py",
            sdk_path=SDK_DIR,
        )


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage15b_elf(tmp_path: Path) -> None:
    src = """
try:
    import nonexistent_mod_xyz
    FLAG: int = 0
except ImportError:
    FLAG: int = 7

def calc() -> int:
    from math import sqrt as sq
    return int(sq(9.0))

def join_ab() -> str:
    import os as _os
    return _os.path.join("a", "b")

print(FLAG, calc(), join_ab())
"""
    _, emit_res = compile_to_asm(
        src, filename="stage15b.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage15b_elf", source_map=emit_res.source_map, use_cache=False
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
        assert proc.stdout == "7 3 a/b\n"
