"""Stage 18c tests: PE64 GUI subsystem, embedded .rsrc icons, --icon, and display.set_icon."""

from __future__ import annotations

import ctypes
import os
import struct
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

import pytest

from pyfasmc.backend.win64_icon import generate_app_icon_ico, parse_ico_entries
from pyfasmc.compiler import build_file

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _pe_subsystem_and_rsrc(exe: Path) -> tuple[int, int]:
    data = exe.read_bytes()
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    opt = pe + 24
    subsys = struct.unpack_from("<H", data, opt + 68)[0]
    _rsrc_rva, rsrc_size = struct.unpack_from("<II", data, opt + 112 + 2 * 8)
    return int(subsys), int(rsrc_size)


def test_procedural_ico_roundtrip() -> None:
    ico = generate_app_icon_ico("Main240.py", is_plot_app=True)
    entries = parse_ico_entries(ico)
    assert len(entries) == 4
    assert [(e[0], e[1]) for e in entries] == [(16, 16), (32, 32), (48, 48), (64, 64)]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_cli_keeps_console_subsystem_and_gui_gets_gui_plus_icon(tmp_path: Path) -> None:
    cli_py = tmp_path / "cli_app.py"
    cli_exe = tmp_path / "cli_app.exe"
    cli_py.write_text("print('hi')\n", encoding="utf-8")
    build_file(cli_py, cli_exe, target="win64", opt_level=2, sdk_path=SDK_DIR, use_cache=False)
    cli_subsys, cli_rsrc = _pe_subsystem_and_rsrc(cli_exe)
    assert cli_subsys == 3  # IMAGE_SUBSYSTEM_WINDOWS_CUI
    assert cli_rsrc == 0

    custom_ico = tmp_path / "custom.ico"
    custom_ico.write_bytes(generate_app_icon_ico("Custom.py", is_plot_app=True))

    gui_py = tmp_path / "gui_app.py"
    gui_exe = tmp_path / "gui_app.exe"
    gui_py.write_text(
        """
import pygame

def main() -> None:
    pygame.init()
    ico = pygame.Surface((32, 32), pygame.SRCALPHA)
    ico.fill_rgba(0, 0, 0, 0)
    pygame.draw.rect(ico, (37, 99, 235), (2, 2, 28, 28), 0, 6)
    pygame.display.set_icon(ico)
    pygame.display.set_caption("Icon Test")
    win = pygame.display.set_mode((240, 160))
    win.surface.fill(15, 23, 42)
    pygame.display.flip()
    running: bool = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
        pygame.time.delay(16)
    pygame.quit()

if __name__ == "__main__":
    main()
""",
        encoding="utf-8",
    )
    build_file(
        gui_py,
        gui_exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        use_cache=False,
        icon_path=custom_ico,
    )
    gui_subsys, gui_rsrc = _pe_subsystem_and_rsrc(gui_exe)
    assert gui_subsys == 2  # IMAGE_SUBSYSTEM_WINDOWS_GUI
    assert gui_rsrc > 0

    shell32 = ctypes.windll.shell32
    user32 = ctypes.windll.user32
    shell32.ExtractIconExW.argtypes = [
        wintypes.LPCWSTR,
        ctypes.c_int,
        ctypes.POINTER(wintypes.HICON),
        ctypes.POINTER(wintypes.HICON),
        wintypes.UINT,
    ]
    shell32.ExtractIconExW.restype = wintypes.UINT
    user32.SendMessageW.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
    ]
    user32.SendMessageW.restype = ctypes.c_ssize_t

    hbig = wintypes.HICON()
    hsm = wintypes.HICON()
    cnt = shell32.ExtractIconExW(str(gui_exe), 0, ctypes.byref(hbig), ctypes.byref(hsm), 1)
    assert cnt >= 1 and hbig.value
    user32.DestroyIcon(hbig)
    if hsm.value:
        user32.DestroyIcon(hsm)

    proc = subprocess.Popen(
        [str(gui_exe)],
        cwd=str(tmp_path),
        creationflags=0x00000008,  # DETACHED_PROCESS
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        hwnd = 0
        wnd_cb_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        found: list[int] = []

        def _cb(h: int, _lp: int) -> bool:
            if user32.IsWindowVisible(h):
                wp = wintypes.DWORD()
                user32.GetWindowThreadProcessId(h, ctypes.byref(wp))
                if wp.value == proc.pid:
                    found.append(h)
            return True

        cb_fn = wnd_cb_type(_cb)
        deadline = time.time() + 5.0
        while time.time() < deadline and hwnd == 0:
            found.clear()
            user32.EnumWindows(cb_fn, 0)
            if found:
                hwnd = found[0]
            else:
                time.sleep(0.05)
        assert hwnd != 0
        assert user32.SendMessageW(hwnd, 0x007F, 1, 0) != 0  # WM_GETICON ICON_BIG
        assert user32.SendMessageW(hwnd, 0x007F, 0, 0) != 0  # WM_GETICON ICON_SMALL
        user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
        assert proc.wait(timeout=5) == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=3)
