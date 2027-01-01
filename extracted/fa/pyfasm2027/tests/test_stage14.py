"""Stage 14 tests: pygame package facades, json.load/dump (TextIO), module-level tuple consts."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.driver import FasmDriver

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
    tmp_path: Path, name: str, src: str, *, lib_paths: tuple[Path, ...] = ()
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
def test_e2e_stage14_json_file_io_and_module_tuple_consts(tmp_path: Path) -> None:
    lib_dir = tmp_path / "lib14"
    lib_dir.mkdir()
    (lib_dir / "palette.py").write_text(
        "W: int = 800\n"
        "H: int = 600\n"
        "CY: int = H - 56\n"
        "CYAN: tuple[int, int, int] = (56, 232, 255)\n"
        "CYAN_A: tuple[int, int, int, int] = (*CYAN, 128)\n"
        "def get_cy() -> int:\n"
        "    return CY\n",
        encoding="utf-8",
    )
    save_path = tmp_path / "save.json"
    src = f"""
import json
import palette

def main() -> None:
    print(palette.W, palette.get_cy(), palette.CYAN, palette.CYAN_A)
    with open({str(save_path)!r}, "w", encoding="utf-8") as fw:
        json.dump_dict_str_int({{"high_score": 420}}, fw)
    with open({str(save_path)!r}, "r", encoding="utf-8") as fr:
        data: json.JsonValue = json.load(fr)
        print(data["high_score"].as_int())

if __name__ == "__main__":
    main()
"""
    proc, _ = _build_and_run_win64(tmp_path, "s14_jp", src, lib_paths=(lib_dir,))
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout == "800 544 (56, 232, 255) (56, 232, 255, 128)\n420\n"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_e2e_stage14_pygame_facades_draw_font_clock_mixer(tmp_path: Path) -> None:
    src = """
import array
import pygame

def main() -> None:
    print(pygame.init(), pygame.SRCALPHA, pygame.QUIT, pygame.KEYDOWN)
    surf: pygame.Surface = pygame.create_surface(64, 64)
    surf.fill(0, 0, 200)
    pygame.draw.rect(surf, (255, 0, 0), pygame.Rect(10, 10, 20, 20), 0, 6)
    pygame.draw.rect_rgba(surf, (0, 255, 0, 255), pygame.Rect(30, 10, 16, 16), 2, 0)
    pygame.draw.circle(surf, (255, 255, 0), (20, 45), 8, 2)
    pygame.draw.line(surf, (255, 0, 255), (0, 0), (10, 0))
    pygame.draw.lines(surf, (0, 255, 255), True, [(40, 40), (50, 40), (50, 50)])
    print(surf.get_at(10, 10), surf.get_at(20, 20))
    print(surf.get_at(30, 10), surf.get_at(38, 18))
    print(surf.get_at(20, 45), surf.get_at(28, 45))
    print(surf.get_at(5, 0), surf.get_at(45, 45))

    f1: pygame.Font = pygame.font.SysFont("arial,dejavusans", 20, True)
    ts: pygame.Surface = f1.render("Hi!", 255, 255, 255)
    f2: pygame.Font = pygame.font.Font(pygame.font.match_font("Arial"), 18, False)
    ts2: pygame.Surface = f2.render("NEO", 255, 255, 255)
    print(ts.width > 10, ts2.width > 10)

    clk: pygame.Clock = pygame.time.Clock()
    print(clk.tick(60) >= 0.0, pygame.mixer.get_init())

    pcm: array.Array = array.array("h")
    pcm.append(0)
    pcm.append(8000)
    snd: pygame.mixer.Sound = pygame.mixer.Sound(pcm.tobytes())
    print(len(snd.wav_data), snd.wav_data.startswith(b"RIFF"))

    pygame.quit()

if __name__ == "__main__":
    main()
"""
    proc, asm = _build_and_run_win64(tmp_path, "s14_pg", src)
    assert proc.returncode == 0, proc.stderr
    assert "pygame_win64.inc" in asm
    assert proc.stdout == (
        "(0, 0) 65536 256 768\n"
        "(0, 0, 200) (255, 0, 0)\n"
        "(0, 255, 0) (0, 0, 200)\n"
        "(0, 0, 200) (255, 255, 0)\n"
        "(255, 0, 255) (0, 255, 255)\n"
        "True True\n"
        "True (44100, -16, 1)\n"
        "48 True\n"
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage14_pygame_display_event_mouse_key_assembles_pe64(tmp_path: Path) -> None:
    src = """
import pygame

def main() -> None:
    win: pygame.Window = pygame.display.set_mode((320, 240), "facade")
    pygame.display.set_caption("updated")
    evs: list[pygame.Event] = pygame.event.get()
    keys: list[bool] = pygame.key.get_pressed()
    mx, my = pygame.mouse.get_pos()
    mp: tuple[bool, bool, bool] = pygame.mouse.get_pressed()
    pygame.mouse.set_visible(True)
    pygame.display.flip()
    print(len(evs), len(keys), mx >= -10000, my >= -10000, mp[0])
    win.close()

if __name__ == "__main__":
    main()
"""
    py_path = tmp_path / "s14_disp.py"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        tmp_path / "s14_disp.exe",
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
    )
    assert res.assemble_result.output_path.read_bytes()[:2] == b"MZ"
    assert "_pg_active_hwnd" in res.emit_result.asm
    assert "_pg_active_surf" in res.emit_result.asm


def test_tree_shaking_stage14() -> None:
    _, fib_res = compile_to_asm(
        "def fib(n: int) -> int:\n    return n if n < 2 else fib(n - 1) + fib(n - 2)\n"
        "print(fib(10))\n",
        filename="fib14.py",
        target="win64",
        sdk_path=SDK_DIR,
    )
    assert "_pg_active_hwnd" not in fib_res.asm
    assert "_pg_active_surf" not in fib_res.asm
    assert "pygame_win64.inc" not in fib_res.asm


@pytest.mark.skipif(not HAS_FASM, reason="FASM assembler not available")
def test_linux64_stage14_headless_draw_and_json(tmp_path: Path) -> None:
    src = (
        "import json\n"
        "import pygame\n"
        "def main() -> None:\n"
        "    s: pygame.Surface = pygame.create_surface(32, 32)\n"
        "    s.fill(0, 0, 100)\n"
        "    pygame.draw.rect(s, (255, 0, 0), pygame.Rect(4, 4, 10, 10))\n"
        "    pygame.draw.circle(s, (0, 255, 0), (20, 20), 4)\n"
        "    print(s.get_at(6, 6), s.get_at(20, 20), pygame.init())\n"
        "    print(json.loads('{\"k\": 7}')['k'].as_int())\n"
        "if __name__ == '__main__':\n"
        "    main()\n"
    )
    _, emit_res = compile_to_asm(
        src, filename="stage14.py", target="linux64", opt_level=2, sdk_path=SDK_DIR
    )
    drv = FasmDriver(sdk_dir=SDK_DIR, cache_dir=tmp_path / "cache")
    res = drv.assemble(
        emit_res.asm, tmp_path / "stage14_elf", source_map=emit_res.source_map, use_cache=False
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
        assert proc.stdout == "(255, 0, 0) (0, 255, 0) (0, 0)\n7\n"
