"""Stage 15e tests: --override-path pure-FASM stub substitution (zero ctypes relaxation)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.cli.main import build_parser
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


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_override_path_shadows_ctypes_and_tracks_cache(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib"
    (lib_dir / "best_pygame").mkdir(parents=True)
    (lib_dir / "best_pygame" / "__init__.py").write_text("", encoding="utf-8")
    (lib_dir / "best_pygame" / "window_icons.py").write_text(
        "import ctypes\ndef install_pygame_icon(stem: str) -> None:\n    return\n",
        encoding="utf-8",
    )
    stub_dir = tmp_path / "stubs"
    (stub_dir / "best_pygame").mkdir(parents=True)
    (stub_dir / "best_pygame" / "__init__.py").write_text("", encoding="utf-8")
    stub_mod = stub_dir / "best_pygame" / "window_icons.py"
    stub_mod.write_text(
        "def install_pygame_icon(stem: str) -> int:\n    return len(stem) + 1\n",
        encoding="utf-8",
    )

    src_path = tmp_path / "app.py"
    src_path.write_text(
        "from best_pygame.window_icons import install_pygame_icon\n"
        "def main() -> None:\n"
        '    print(install_pygame_icon("arkanoid"))\n'
        'if __name__ == "__main__":\n'
        "    main()\n",
        encoding="utf-8",
    )
    exe_path = tmp_path / "app.exe"
    cache_dir = tmp_path / "cache"

    res1 = build_file(
        src_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=cache_dir,
        lib_paths=(lib_dir,),
        override_paths=(stub_dir,),
    )
    assert stub_mod.resolve() in res1.dependencies
    assert not res1.assemble_result.from_cache
    proc1 = subprocess.run([str(exe_path)], capture_output=True, text=True, check=False)
    assert proc1.returncode == 0
    assert proc1.stdout == "9\n"

    # Modifying the override stub MUST invalidate the SHA-256 build cache.
    stub_mod.write_text(
        "def install_pygame_icon(stem: str) -> int:\n    return len(stem) + 10\n",
        encoding="utf-8",
    )
    res2 = build_file(
        src_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=cache_dir,
        lib_paths=(lib_dir,),
        override_paths=(stub_dir,),
    )
    assert not res2.assemble_result.from_cache
    proc2 = subprocess.run([str(exe_path)], capture_output=True, text=True, check=False)
    assert proc2.returncode == 0
    assert proc2.stdout == "18\n"

    # Without override_path, the ctypes module MUST still be rejected.
    with pytest.raises(UnsupportedFeatureError, match="ctypes"):
        build_file(
            src_path,
            exe_path,
            target="win64",
            opt_level=2,
            sdk_path=SDK_DIR,
            cache_dir=cache_dir,
            lib_paths=(lib_dir,),
        )


def test_override_path_security_rejections(tmp_path: Path) -> None:
    ov = tmp_path / "ov"
    ov.mkdir()
    # Binary extension inside override_path must still be rejected.
    (ov / "bad_ext.pyd").write_bytes(b"MZ")
    with pytest.raises(UnsupportedFeatureError, match="Binary C-extension"):
        compile_to_asm("import bad_ext\n", override_paths=(ov,), sdk_path=SDK_DIR)

    # Private native bridge inside override_path must still be rejected.
    (ov / "sneaky.py").write_text(
        "from _pyfasmc_native import math_sqrt\ndef f() -> float:\n    return math_sqrt(4.0)\n",
        encoding="utf-8",
    )
    with pytest.raises(UnsupportedFeatureError, match="_pyfasmc_native"):
        compile_to_asm("from sneaky import f\nprint(f())\n", override_paths=(ov,), sdk_path=SDK_DIR)


def test_cli_parses_override_path_for_all_subcommands() -> None:
    parser = build_parser()
    for cmd in ("build", "check", "run"):
        args = parser.parse_args(
            [cmd, "a.py", "--override-path", "stubs", "--lib-path", "vendor"]
        )
        assert args.override_path == [Path("stubs")]
        assert args.lib_path == [Path("vendor")]


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage15e_override_elf(tmp_path: Path) -> None:
    ov = tmp_path / "stubs"
    ov.mkdir()
    (ov / "platform_hook.py").write_text(
        "def tag(name: str) -> str:\n    return f'stub:{name}'\n",
        encoding="utf-8",
    )
    base = tmp_path / "src"
    base.mkdir()
    (base / "platform_hook.py").write_text(
        "import ctypes\ndef tag(name: str) -> str:\n    return name\n",
        encoding="utf-8",
    )
    src = 'from platform_hook import tag\nprint(tag("neo"))\n'
    _, emit_res = compile_to_asm(
        src,
        filename=str(base / "main.py"),
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        lib_paths=(base,),
        override_paths=(ov,),
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage15e_elf", source_map=emit_res.source_map, use_cache=False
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
        assert proc.stdout == "stub:neo\n"
