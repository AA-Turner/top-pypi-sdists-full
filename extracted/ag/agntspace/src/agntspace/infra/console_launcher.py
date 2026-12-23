"""Point AgntSpace's console launchers at the console Python again.

Measured on the owner's PC, 2026-12-22. The Update button ran pip under the
server's ``pythonw.exe``, and pip writes the interpreter that runs it into
every console-script launcher. ``agntspace.exe`` then started ``pythonw.exe``,
so every ``agntspace`` command, the git hooks included, ran without a console,
and each git or powershell it started opened its own window: seven windows in
four minutes.

``api/routes/health.py`` now runs pip under ``console_python()``. That does not
reach an install updated by an older version: the update that delivers the fix
still runs the old route, which writes a ``pythonw.exe`` launcher once more.
This module repairs that at the next start: it reads the interpreter each
launcher names, and rewrites a launcher that names ``pythonw.exe`` for the
``python.exe`` beside it, using pip's own script writer.

Windows only; elsewhere pip writes plain-text scripts and there is no
windowless interpreter. ``AGNTSPACE_KEEP_LAUNCHERS=1`` turns it off.
"""

from __future__ import annotations

import logging
import os
import re
import sys
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path

from agntspace.infra.process_flags import console_python

log = logging.getLogger(__name__)

_DIST = "agntspace"
# distlib writes the launcher stub, then "#!<interpreter>" on its own line,
# then the zip holding __main__.py.
_SHEBANG = re.compile(rb"#!([^\r\n]{1,1024})\r?\n")


@dataclass(frozen=True)
class LauncherResult:
    """What ``repair_console_launchers`` found and did for one launcher."""

    path: str
    interpreter: str
    repaired: bool
    detail: str = ""


def keep_launchers_requested(value: str | None = None) -> bool:
    raw = os.environ.get("AGNTSPACE_KEEP_LAUNCHERS", "") if value is None else value
    return raw.strip().lower() in {"1", "true", "on", "yes"}


def launcher_interpreter(path: Path) -> str:
    """The interpreter a distlib launcher starts, or ``""`` when none is found."""

    try:
        data = path.read_bytes()
    except OSError:
        return ""
    # The interpreter line is the one the zip starts right after, so random
    # bytes in the stub that happen to look like "#!" are never read.
    for match in reversed(list(_SHEBANG.finditer(data))):
        if data[match.end() : match.end() + 4] == b"PK\x03\x04":
            return match.group(1).decode("utf-8", "replace").strip().strip('"')
    return ""


def _console_scripts() -> list[tuple[str, str, Path]]:
    """``(name, "module:attr", launcher path)`` for each console script this install has."""

    try:
        dist = metadata.distribution(_DIST)
    except metadata.PackageNotFoundError:
        return []
    files = {Path(str(f)).name.lower(): f for f in (dist.files or [])}
    out: list[tuple[str, str, Path]] = []
    for ep in dist.entry_points:
        if ep.group != "console_scripts":
            continue
        record = files.get(f"{ep.name}.exe".lower())
        if record is None:
            continue
        out.append((ep.name, ep.value, Path(str(dist.locate_file(record))).resolve()))
    return out


def _rewrite(path: Path, name: str, target: str, interpreter: str) -> None:
    """Write a fresh launcher for ``interpreter`` at ``path``.

    A launcher that is running cannot be overwritten on Windows, but it can be
    renamed, so the old one moves aside first and goes back if the write fails.
    """

    from pip._vendor.distlib.scripts import ScriptMaker

    aside = path.with_name(path.name + ".pythonw-old")
    if aside.exists():
        aside.unlink()
    os.replace(path, aside)
    try:
        maker = ScriptMaker(None, str(path.parent))
        maker.executable = interpreter
        maker.variants = {""}
        maker.clobber = True
        maker.make(f"{name} = {target}")
        if launcher_interpreter(path).lower() != interpreter.lower():
            raise OSError(f"the new launcher does not start {interpreter}")
    except BaseException:
        if path.exists():
            path.unlink()
        os.replace(aside, path)
        raise
    try:
        aside.unlink()
    except OSError:
        pass  # still running; the next start removes it


def repair_console_launchers(
    scripts: list[tuple[str, str, Path]] | None = None,
    *,
    platform: str | None = None,
) -> list[LauncherResult]:
    """Rewrite each launcher that starts ``pythonw.exe``. Never raises."""

    if (platform or sys.platform) != "win32" or keep_launchers_requested():
        return []
    results: list[LauncherResult] = []
    try:
        found = _console_scripts() if scripts is None else scripts
    except Exception as exc:  # noqa: BLE001 — broken metadata must not stop a start
        log.warning("console launcher check skipped: %s", exc)
        return []
    for name, target, path in found:
        interpreter = launcher_interpreter(path)
        if Path(interpreter).name.lower() != "pythonw.exe":
            results.append(LauncherResult(str(path), interpreter, False, "not pythonw"))
            continue
        console = console_python(interpreter)
        if console == interpreter:
            results.append(
                LauncherResult(str(path), interpreter, False, "no python.exe beside pythonw.exe")
            )
            log.warning("launcher %s starts %s and no python.exe sits beside it", path, interpreter)
            continue
        try:
            _rewrite(path, name, target, console)
        except Exception as exc:  # noqa: BLE001 — a failed repair keeps the old launcher
            results.append(LauncherResult(str(path), interpreter, False, f"rewrite failed: {exc}"))
            log.warning("could not repair launcher %s: %s", path, exc)
            continue
        results.append(LauncherResult(str(path), console, True, f"was {interpreter}"))
        log.warning("repaired launcher %s: it started %s, now %s", path, interpreter, console)
    return results
