"""Cross-platform subprocess creation flags for windowless background spawns.

On Windows, a console-subsystem child process (node, ffmpeg, ffprobe, npm,
git, netstat, agent-browser, piper, ...) spawned from a parent that has NO
console — which is exactly the case for AgntSpace's multiplexed daemon running
under ``pythonw.exe`` — allocates its OWN visible console window. Redirecting
``stdout``/``stderr`` to ``PIPE`` or ``DEVNULL`` does NOT suppress this: the
console *window* is a separate object from the standard *streams*. Only the
``CREATE_NO_WINDOW`` creation flag prevents the window from appearing.

This module is the single source of truth for that flag. Every BACKGROUND
subprocess spawn (``subprocess.Popen`` / ``subprocess.run`` and
``asyncio.create_subprocess_exec`` / ``...shell``) that should run invisibly
MUST splat ``**no_window_kwargs()`` (or pass
``creationflags=no_window_creationflags()``). On macOS / Linux the flag does
not exist, so the helpers return ``{}`` / ``0`` and call sites stay
platform-clean.

Do NOT use this for processes that SHOULD show a console window (e.g.
``agntspace restart`` deliberately uses ``CREATE_NEW_CONSOLE`` so the user can
watch logs). This is for silent background work only.

The canonical bug this prevents: the WhatsApp Baileys bridge restart loop
spawning a fresh ``conhost.exe`` window on every supervised restart (2026-06-24).
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

# ``CREATE_NO_WINDOW`` (0x08000000) only exists on the Windows build of the
# stdlib ``subprocess`` module. ``getattr`` keeps this import-safe on POSIX,
# where the constant is absent.
_CREATE_NO_WINDOW: int = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def no_window_creationflags(extra: int = 0) -> int:
    """Return the ``creationflags`` int that suppresses a console window on
    Windows, optionally OR-ed with ``extra`` (e.g.
    ``subprocess.CREATE_NEW_PROCESS_GROUP``).

    Returns ``0`` on non-Windows platforms — passing creationflags there is
    meaningless, and a windowless background process is the default anyway.
    """
    if sys.platform != "win32":
        return 0
    return _CREATE_NO_WINDOW | extra


def no_window_kwargs(extra: int = 0) -> dict[str, int]:
    """Return ``{"creationflags": ...}`` for a windowless background subprocess
    on Windows, or ``{}`` on non-Windows so it splats cleanly into
    ``subprocess.Popen`` / ``subprocess.run`` / ``asyncio.create_subprocess_*``::

        subprocess.Popen([node, "bridge.mjs"], **no_window_kwargs())
    """
    flags = no_window_creationflags(extra)
    return {"creationflags": flags} if flags else {}


def console_python(executable: str | None = None) -> str:
    """Return the console ``python.exe`` beside a windowless ``pythonw.exe``.

    Use it for a subprocess that WRITES launchers, above all ``pip install``.
    pip records the interpreter that runs it in every console-script launcher
    it writes. The owner server runs under ``pythonw.exe``, so a pip started
    with ``sys.executable`` rewrote ``agntspace.exe`` to start ``pythonw.exe``.
    From then on every ``agntspace`` command, the git hooks included, ran
    without a console, and each console program it started (git, powershell)
    opened its own window (2026-12-22).

    Returns ``executable`` unchanged when it is not ``pythonw.exe`` or when no
    ``python.exe`` sits beside it. ``executable`` defaults to ``sys.executable``.
    """
    exe = executable if executable is not None else sys.executable
    path = Path(exe)
    if path.name.lower() != "pythonw.exe":
        return exe
    candidate = path.with_name("python.exe")
    return str(candidate) if candidate.exists() else exe
