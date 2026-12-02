"""Deliberate in-process server restarts — ONE supervision-aware primitive.

Three routes historically restarted the server three different ways:
``/api/health/update`` (self-update) spawned a fully-detached replacement and
``os._exit(0)``; ``/api/setup`` and ``/api/sync`` re-exec'd in place via
``os.execv``. Both designs predate the supervisors and ESCAPE them: under the
multiplexer, the "replacement" ends up unsupervised (next crash = dead
forever) while the supervisor believes its child finished cleanly — and the
clean rc=0 was precisely the exit the supervisors never respawned (the
2026-07-13 silent-missing-scheduler class).

The primitive here makes restart intent EXPLICIT:

* **Supervised** (multiplexer child ``AGNTSPACE_MULTIPLEXED=1`` or singleton
  supervisor child ``AGNTSPACE_SUPERVISED_CHILD=1``): exit with
  ``RESTART_EXIT_CODE``. The supervisor respawns immediately WITHOUT burning
  its crash budget — a fresh interpreter picks up new code/config, and the
  replacement stays UNDER supervision.
* **Unsupervised** (``--no-supervise`` dev runs): the legacy detached-spawn
  path — start a replacement that survives our exit, then ``os._exit(0)``.

``os._exit`` (not ``sys.exit``) on both paths is deliberate: these run inside
event-loop callbacks (``call_later``) where ``SystemExit`` would be swallowed
by asyncio, and skipping atexit/uvicorn graceful shutdown releases the port
immediately for the successor (uvicorn can otherwise hold it for 30+ s).
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import time
from pathlib import Path

log = logging.getLogger(__name__)

# Deliberate self-restart handoff. Distinct from the whole exit-code alphabet
# the supervisors already classify: 0 = clean (now respawned WITH budget),
# 1 = crash, 2 = config/lock (never respawned), 3 = server-never-started
# (bind failure made honest), <0 = signaled (never respawned), 130 = Ctrl-C.
RESTART_EXIT_CODE = 8  # arch:deterministic — process-contract constant, not tunable strategy


def is_supervised() -> bool:
    """True when a supervisor owns this process's lifecycle (and therefore
    a plain exit-with-sentinel is the correct restart mechanism)."""
    return (
        os.environ.get("AGNTSPACE_MULTIPLEXED") == "1"
        or os.environ.get("AGNTSPACE_SUPERVISED_CHILD") == "1"
    )


def resolve_start_command() -> list[str]:
    """Return the command to launch a replacement AgntSpace server.

    Prefers the original invocation (preserves --host/--port/etc.) but falls
    back to ``python -m agntspace start`` if the entry-point shim was renamed
    by ``pip install --upgrade`` (a common Windows pattern — pip can't
    overwrite a running .exe so it renames it to .exe.old).
    """
    orig = getattr(sys, "orig_argv", None) or []
    if orig:
        exe = orig[0]
        # Only reuse orig_argv if its launcher still exists on disk. A missing
        # launcher is what makes os.execv silently fail post-upgrade.
        if exe and Path(exe).is_file():
            return list(orig)

    # Robust fallback: sys.executable is never renamed by pip. Preserve any
    # runtime args (--port, --host, etc.) from sys.argv beyond the program name.
    args = list(sys.argv[1:]) if len(sys.argv) > 1 else []
    if "start" not in args:
        args = ["start", *args]
    return [sys.executable, "-m", "agntspace", *args]


def spawn_detached_replacement() -> None:
    """Spawn a fully-detached replacement server (unsupervised path only).

    The child survives our exit and does its own port reclaim via the
    built-in ``_try_reclaim_port()`` in ``cli.start()``. A detached child
    with its own port-reclaim step sidesteps the Windows TIME_WAIT race
    that made ``os.execv`` replacements fail to bind.
    """
    cmd = resolve_start_command()
    log.info("Restart: spawning replacement server: %s", " ".join(str(c) for c in cmd))

    if sys.platform == "win32":
        # CREATE_NO_WINDOW: silent background (no console flash for UI-triggered restart)
        # CREATE_NEW_PROCESS_GROUP: isolates child from our Ctrl-C / parent death signals
        create_no_window = 0x08000000
        create_new_process_group = 0x00000200
        subprocess.Popen(  # noqa: S603 — command is built from sys.executable / orig_argv
            cmd,
            creationflags=create_no_window | create_new_process_group,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            close_fds=True,
        )
    else:
        # start_new_session=True: POSIX equivalent — child becomes its own session leader
        subprocess.Popen(  # noqa: S603
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )


def restart_server(reason: str) -> None:
    """Restart the running server process (see module docstring).

    Never returns on success. On a failed detached spawn (unsupervised path)
    it logs and RETURNS so the caller's server keeps running rather than
    dying with no successor.
    """
    if is_supervised():
        log.info(
            "Restart requested (%s) — supervised: exiting rc=%d for a "
            "budget-free supervisor respawn.", reason, RESTART_EXIT_CODE,
        )
        os._exit(RESTART_EXIT_CODE)

    log.info("Restart requested (%s) — unsupervised: spawning detached replacement.", reason)
    try:
        spawn_detached_replacement()
    except Exception:
        log.exception("Failed to spawn replacement server — aborting restart")
        return
    # Give the child a brief moment to start Python before we release the port.
    time.sleep(0.5)
    log.info("Restart (%s): exiting current process to release the port", reason)
    os._exit(0)
