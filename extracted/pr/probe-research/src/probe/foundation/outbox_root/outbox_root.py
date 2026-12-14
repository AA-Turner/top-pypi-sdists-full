"""Where the outbox lives: its root and the private $TMPDIR fallback. The SDK queues there, and the
service's hand-off puts its state root under it on a home nobody can write (`service_api.handoff`)."""

from __future__ import annotations

import os
from pathlib import Path


def get_outbox_root(environ=None) -> Path:
    """The machine's outbox root, without the per-rank component: every process of this user
    queues in it or in one of its ``rank-*`` children. ``environ``: another process's
    variables (the Probe service reads the login shell's) instead of this one's."""
    env = os.environ if environ is None else environ
    configured = env.get("PROBE_OUTBOX_DIR")
    try:
        if configured:
            return Path(configured).expanduser()
        base = env.get("XDG_STATE_HOME")
        root = Path(base) if base else Path.home() / ".local" / "state"
    except (RuntimeError, KeyError, OSError):
        # No HOME and no passwd entry (a container running an arbitrary uid):
        # `Path.home()` raises, and it used to crash `Client()` (plan 1.5).
        return ensure_private_fallback_root()
    return root / "probe" / "outbox"


def _get_uid() -> int | str:
    return os.getuid() if hasattr(os, "getuid") else "user"


def get_fallback_root() -> Path:
    """The NAME of the fallback outbox (plan 1.5): ``$TMPDIR/probe-outbox-<uid>``. NOT durable
    across a pod or machine restart, as the warning that selects it says. Anyone can create
    that name in a shared ``/tmp``: use `ensure_private_fallback_root`, which only returns a
    directory this user owns and nobody else can write to."""
    import tempfile

    return Path(tempfile.gettempdir()) / f"probe-outbox-{_get_uid()}"


def is_trusted_dir(path: str | Path) -> bool:
    """A queue directory this process may use and deliver from: a real directory (never a
    symlink), owned by this user, with no group or other permission bits. Anything else in a
    shared ``$TMPDIR`` may have been made by someone else to get their ops sent with this
    user's credential, or to read this user's queue (review of #2054, P1)."""
    import stat

    try:
        info = os.lstat(path)
    except OSError:
        return False
    return (
        stat.S_ISDIR(info.st_mode)
        and (not hasattr(os, "getuid") or info.st_uid == os.getuid())
        and not info.st_mode & 0o077
    )


_private_fallback: Path | None = None
#: Where the fallback goes when the temp dir takes nothing: a pod with a read-only root filesystem and
#: no emptyDir has a read-only /tmp and /var/tmp, but its runtime dir or /dev/shm is a tmpfs (T1).
SHM_DIR = "/dev/shm"


def get_fallback_bases(environ=None) -> list[Path]:
    """Where a fallback outbox root may be, in order: the temp dir (`get_fallback_root`'s), then
    $XDG_RUNTIME_DIR, then /dev/shm. ``environ``: another process's variables (its TMPDIR names its
    temp dir; this process's `tempfile` keeps its first answer)."""
    import tempfile

    env = os.environ if environ is None else environ
    bases = []
    if environ is not None and env.get("TMPDIR"):
        bases.append(Path(env["TMPDIR"]))
    else:
        try:
            bases.append(Path(tempfile.gettempdir()))
        except OSError:  # FileNotFoundError: no usable temporary directory at all
            pass
    runtime = env.get("XDG_RUNTIME_DIR")
    if runtime and os.path.isabs(runtime):
        bases.append(Path(runtime))
    return list(dict.fromkeys([*bases, Path(SHM_DIR)]))  # once each: a runtime dir may be the temp dir


def ensure_private_fallback_root() -> Path:
    """The fallback outbox root, guaranteed private and writable: ``probe-outbox-<uid>`` in the first
    of `get_fallback_bases` where it is (or can be created as) an `is_trusted_dir` one, else a fresh
    ``probe-outbox-<uid>-XXXX`` from `tempfile.mkdtemp` (0700, atomic) there. Chosen once per process.
    OSError when no base takes one."""
    global _private_fallback
    # Windows: `is_trusted_dir` never passes there (no permission bits), so this
    # is always this process's own `mkdtemp` -- kept, not re-minted per call.
    if _private_fallback is not None and (os.name == "nt" or is_trusted_dir(_private_fallback)):
        return _private_fallback
    import tempfile

    failed: OSError = OSError("no writable folder for the Probe outbox")
    for base in get_fallback_bases():
        root = base / f"probe-outbox-{_get_uid()}"
        try:
            os.mkdir(root, 0o700)
        except OSError:
            pass
        try:
            if not (is_trusted_dir(root) and os.access(root, os.W_OK)):
                root = Path(tempfile.mkdtemp(prefix=f"probe-outbox-{_get_uid()}-", dir=base))
        except OSError as exc:
            failed = exc
            continue
        _private_fallback = root
        return root
    raise failed
