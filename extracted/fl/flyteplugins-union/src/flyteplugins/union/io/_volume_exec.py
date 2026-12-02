"""`union-volume-exec`: mount a Union Volume read-only, then run a wrapped command against it.

A generic composition primitive for serving (or otherwise reading) a committed Volume from a
process that takes a *local directory* -- e.g. an inference server pointed at a model dir. It
belongs here, in the plugin that owns Volumes, so consumers (a llama.cpp / vLLM / SGLang app, an
arbitrary server) stay ignorant of JuiceFS and depend only on their own concerns.

Usage::

    union-volume-exec --locator <ROVolume-locator> --mount-at <dir> [--cache-dir <dir>] -- <cmd...>

The `<locator>` is the object-store address returned by `RWVolume.commit().locator`. Everything
after `--` is the command to run once the volume is mounted at `<dir>`; the caller points that
command at `<dir>` itself (this shim performs no substitution).

Why this stays the parent (run + wait) rather than `execv`-ing the wrapped command: a JuiceFS
mount is backed by a **client subprocess that must stay alive for the mount's lifetime**, and the
`ROVolume` handle owns its teardown. So we hold the handle, launch the command as a child, forward
termination signals, and exit with its return code -- the mount lives exactly as long as the
wrapped process.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import signal
import subprocess
import sys

logger = logging.getLogger(__name__)


def _split_argv(argv: list[str]) -> tuple[list[str], list[str]]:
    """Split `[...flags..., "--", ...command...]` into (flags, command).

    When there is no `--`, everything is a flag and the command is empty -- so argparse still
    handles `--help`/errors, and `main` reports the missing command itself.
    """
    if "--" not in argv:
        return argv, []
    sep = argv.index("--")
    return argv[:sep], argv[sep + 1 :]


def _mount(locator: str, mount_at: str, cache_dir: str | None):
    """Mount the Volume read-only; return the live `ROVolume` handle (kept referenced by caller)."""
    from flyteplugins.union.io import ROVolume

    async def _go():
        # ROVolume is statically read-only, so mount() takes no `read_only` flag.
        vol = await ROVolume.from_locator(locator)
        if cache_dir:
            await vol.mount(mount_path=mount_at, cache_dir=cache_dir)
        else:
            await vol.mount(mount_path=mount_at)
        return vol

    return asyncio.run(_go())


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    flags, command = _split_argv(sys.argv[1:])
    parser = argparse.ArgumentParser(prog="union-volume-exec", add_help=True)
    parser.add_argument("--locator", required=True, help="ROVolume locator (from RWVolume.commit().locator)")
    parser.add_argument("--mount-at", required=True, help="local directory to mount the volume read-only at")
    parser.add_argument("--cache-dir", default=None, help="JuiceFS local cache dir (defaults per-volume)")
    args = parser.parse_args(flags)

    if not command:
        raise SystemExit("union-volume-exec: no command given after '--'")

    # Hold the handle for the process lifetime so the JuiceFS client subprocess is not reaped.
    vol = _mount(args.locator, args.mount_at, args.cache_dir)  # noqa: F841
    logger.info("Mounted Union Volume read-only at %s (locator=%s)", args.mount_at, args.locator)

    proc = subprocess.Popen(command)

    def _forward(signum, _frame):
        proc.send_signal(signum)

    signal.signal(signal.SIGTERM, _forward)
    signal.signal(signal.SIGINT, _forward)
    sys.exit(proc.wait())
