"""Where the outbox lives: its root, picked once per process from where its Probe service is (audit 12-13 Q1,
D11, D12), and the private $TMPDIR fallback. The SDK queues there, and the service's hand-off puts its state
root under it on a home nobody can write (`service_api.handoff`). Why: DESIGN.md."""

from __future__ import annotations

import enum
import os
from pathlib import Path
from typing import NamedTuple


class Placement(str, enum.Enum):
    """Why the outbox root is where it is (`get_outbox_place`); its warnings are made from it (D5)."""

    CONFIGURED = "configured"  # PROBE_OUTBOX_DIR
    HOME = "home"  # ~/.local/state/probe/outbox, on this machine's own disk
    LOCAL = "local"  # the home is network storage: this machine's disk, beside its service (D11)
    JOB = "job"  # a process on a Probe service of its own: that service's folder (Q1)
    NO_HOME = "no_home"  # no home at all: the private fallback


class OutboxPlace(NamedTuple):
    root: Path
    placement: Placement


#: A job's outbox inside the folder of its own Probe service (`set_job_outbox_root`).
JOB_OUTBOX_NAME = "outbox"
#: This process's root once its first writer picked it (`fix_outbox_root`, D12), and the root a switch to a
#: service of its own offered before that (`set_job_outbox_root`).
_fixed: list = []
_job_root: list = []


def get_home_outbox_root(environ=None) -> Path | None:
    """The outbox root in the home (``$XDG_STATE_HOME`` or ``~/.local/state``, then ``probe/outbox``): every
    host sharing the home finds it, and releases before 12-14 queued there on any home. None with no home."""
    env = os.environ if environ is None else environ
    try:
        base = env.get("XDG_STATE_HOME")
        root = Path(base) if base else Path.home() / ".local" / "state"
    except (RuntimeError, KeyError, OSError):  # no HOME and no passwd entry: an arbitrary uid in a container
        return None
    return root / "probe" / "outbox"


def get_outbox_place(environ=None) -> OutboxPlace:
    """Where this process queues, and why. ``environ``: another process's variables (the Probe service reads
    the login shell's) instead of this one's, which never reads this process's fixed or job root."""
    env = os.environ if environ is None else environ
    configured = env.get("PROBE_OUTBOX_DIR")
    if configured:  # a person's own choice: read live, as before D12, never fixed
        return OutboxPlace(Path(configured).expanduser(), Placement.CONFIGURED)
    if environ is None and _fixed:
        return _fixed[0]
    if environ is None and _job_root:
        return OutboxPlace(_job_root[0], Placement.JOB)
    home = get_home_outbox_root(env)
    if home is None:
        # `Path.home()` raising used to crash `Client()` (plan 1.5).
        return OutboxPlace(ensure_private_fallback_root(), Placement.NO_HOME)
    from probe.foundation.os_backend.filesystems import get_multi_host_fstype

    if get_multi_host_fstype(home):  # every `log()` would lock over the network (F1)
        local = _get_local_root(environ)
        if local is not None:
            return OutboxPlace(local, Placement.LOCAL)
    return OutboxPlace(home, Placement.HOME)


def get_shared_outbox_root(environ=None) -> Path:
    """The outbox root every host sharing this home finds: ``PROBE_OUTBOX_DIR``, else the home's, else (no home)
    this process's. Offline runs queue there: `probe sync` often runs on another node (a login node with network)."""
    place = get_outbox_place(environ)
    if place.placement in (Placement.CONFIGURED, Placement.HOME):
        return place.root
    return get_home_outbox_root(environ) or place.root


def get_outbox_root(environ=None) -> Path:
    """The outbox root, without the per-rank component: every process of this user queues in it or in one of
    its ``rank-*`` children (`get_outbox_place`)."""
    return get_outbox_place(environ).root


def fix_outbox_root() -> OutboxPlace:
    """This process's outbox root, picked at its first writer and kept for its whole life (D12): a process that
    later moves to a service of its own never splits one run's writes across two roots (R3). ``PROBE_OUTBOX_DIR``
    is not fixed: set or changed in the process, it is where the next write goes, as it always was."""
    if _fixed:
        return _fixed[0]
    place = get_outbox_place()
    if place.placement is not Placement.CONFIGURED:
        _fixed.append(place)
    return place


def set_job_outbox_root(service_root: str | os.PathLike) -> bool:
    """A process moving to a Probe service of its own queues in that service's folder (Q1), unless a writer
    already picked its root (`fix_outbox_root`). True when it took."""
    if _fixed:
        return False
    _job_root[:] = [Path(service_root) / JOB_OUTBOX_NAME]
    return True


#: str(folder in the home) -> where `get_local_state_dir` put it, once per process.
_local_state_dirs: dict = {}


def get_local_state_dir(home_dir: Path, name: str) -> Path:
    """Where a job's files that would sit at ``home_dir`` and that it writes while it runs go (its console logs):
    ``<local root>/<name>`` when ``home_dir`` is on network storage and this machine has a local root, by the outbox's
    rule (D11), else ``home_dir``. A home that stops answering then never holds the job writing them (cluster smoke
    S6). Decided once per folder per process: a run's files never move mid-run, and a later call never looks at the
    home."""
    key = str(home_dir)
    found = _local_state_dirs.get(key)
    if found is None:
        from probe.foundation.os_backend.filesystems import get_multi_host_fstype

        local = _get_local_root() if get_multi_host_fstype(home_dir) else None
        found = _local_state_dirs.setdefault(key, home_dir if local is None else local / name)
    return found


def _get_local_root(environ=None) -> Path | None:
    """The private fallback root on this machine's own disk (never a temp dir on network storage: a `nolock`
    share every host mounts would put two hosts on one queue), or None when no base is local."""
    from probe.foundation.os_backend.filesystems import get_multi_host_fstype

    if environ is not None:  # another process's: its name, made by that process; never one someone else made first
        names = [base / f"probe-outbox-{_get_uid()}" for base in get_fallback_bases(environ)
                 if not get_multi_host_fstype(base)]
        return next((name for name in names if not os.path.lexists(name) or is_trusted_dir(name)), None)
    try:
        root = ensure_private_fallback_root()
    except OSError:
        return None
    return None if get_multi_host_fstype(root) else root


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
    ``probe-outbox-<uid>-XXXX`` from `tempfile.mkdtemp` (0700, atomic) there; bases on this machine's own disk
    first (T5: a `$TMPDIR` on a share every host mounts is no machine's own). Chosen once per process.
    OSError when no base takes one."""
    global _private_fallback
    # Windows: `is_trusted_dir` never passes there (no permission bits), so this
    # is always this process's own `mkdtemp` -- kept, not re-minted per call.
    if _private_fallback is not None and (os.name == "nt" or is_trusted_dir(_private_fallback)):
        return _private_fallback
    import tempfile

    failed: OSError = OSError("no writable folder for the Probe outbox")
    for base in _get_bases_local_first():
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


def _get_bases_local_first() -> list[Path]:
    """`get_fallback_bases`, those on this machine's own disk first, each group in its order."""
    from probe.foundation.os_backend.filesystems import get_multi_host_fstype

    bases = get_fallback_bases()
    return sorted(bases, key=lambda base: bool(get_multi_host_fstype(base)))
