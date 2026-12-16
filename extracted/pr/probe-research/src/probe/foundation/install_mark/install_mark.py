"""Install marks: each Probe process marks the CLI version folder it runs from, so no update on any host
sharing the home deletes it (audit 12-13 F12, D7). Stdlib only; a no-op outside `probe-versions`. Why: DESIGN.md.
"""

from __future__ import annotations

import atexit
import contextlib
import os
import sys
import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pathlib only once this process is marked: `import probe` everywhere else pays nothing
    from pathlib import Path

#: Every mark's name starts so. A process mark is `.used-<machine key>.<process digest>`; an older release's
#: machine-wide mark is `.used-<machine key>` alone.
USED_PREFIX = ".used-"
#: A mark whose liveness this host cannot read (another host's, another PID namespace's) keeps its version
#: this long after its last touch: the rule older releases apply to every `.used-*` mark too.
USED_FRESH_S = 3 * 24 * 3600
#: How often a refresher touches this host's live marks (well inside USED_FRESH_S).
REFRESH_S = 6 * 3600
#: `<uv tool dir>/../probe-versions/<v>/probe-research` (`shared/updates/installs/layout.py`, a layer above).
VERSIONS_DIRNAME = "probe-versions"
DIST = "probe-research"
_BOOT_ID_FILE = "/proc/sys/kernel/random/boot_id"

_own_path: Path | None = None
_own_pid = 0
_is_wired = False
_refresher = None  # threading.Thread, imported only by a process that starts one


class InstallMark:
    """One `.used-*` file in a version folder: whose it is and when it was last touched. (A plain class:
    `dataclasses` would cost every `import probe` ~10 ms.)"""

    __slots__ = ("path", "machine_key", "touched_at", "record", "is_process_mark")

    def __init__(self, path: Path, machine_key: str, touched_at: float, record: dict | None,
                 is_process_mark: bool) -> None:
        self.path = path
        self.machine_key = machine_key
        self.touched_at = touched_at
        #: The process record (`ProcessIdentity.to_record` + `boot`); None for an older release's
        #: machine-wide mark, or a process mark read part-written.
        self.record = record
        self.is_process_mark = is_process_mark

    @classmethod
    def read(cls, path: Path) -> "InstallMark":
        key, dot, _digest = path.name[len(USED_PREFIX):].partition(".")
        try:
            touched_at = path.stat().st_mtime
        except FileNotFoundError:
            touched_at = 0.0  # retired meanwhile
        except OSError:
            touched_at = time.time()  # unreadable just now (an NFS hiccup): kept, never read as expired
        record = None
        if dot:
            import json

            with contextlib.suppress(OSError, ValueError):
                loaded = json.loads(path.read_text(encoding="utf-8"))
                record = loaded if isinstance(loaded, dict) else None
        return cls(path, key, touched_at, record, bool(dot))

    def get_liveness(self):
        """ALIVE / GONE only for a process of this machine key, host, boot and PID namespace; else UNKNOWN
        (`foundation/identity`).
        A mark of this host (name and machine key) from an earlier boot, untouched since this boot began, is GONE."""
        from probe.foundation.identity import Liveness, ProcessIdentity, get_host_name

        process = ProcessIdentity.from_record(self.record or {})
        if not self.is_process_mark or process is None or self.machine_key != _get_machine_key():
            return Liveness.UNKNOWN  # another machine's key: its pid means nothing here (two Macs named alike)
        boot = self.record.get("boot")
        if boot and _read_boot_id() and boot != _read_boot_id():
            is_this_host = process.host == get_host_name() and self.machine_key == _get_machine_key()
            started = _get_boot_started_at()
            return Liveness.GONE if is_this_host and started and self.touched_at < started else Liveness.UNKNOWN
        return process.get_liveness()

    def is_live(self, now: float) -> bool:
        """Does this mark keep its version? A process mark: its process is alive, or (unreadable here) it was
        touched within USED_FRESH_S. A machine-wide mark: another machine's, touched within USED_FRESH_S (this
        machine's own processes are read from its process table, `pruning._in_use`)."""
        from probe.foundation.identity import Liveness

        if not self.is_process_mark:
            return self.machine_key != _get_machine_key() and now - self.touched_at < USED_FRESH_S
        liveness = self.get_liveness()
        if liveness is Liveness.UNKNOWN:
            return now - self.touched_at < USED_FRESH_S
        return liveness is Liveness.ALIVE


# -- marking this process ---------------------------------------------------------------------


def get_version_folder() -> Path | None:
    """The `probe-versions/<v>` folder this interpreter's environment is, or None (a customer's venv, a checkout)."""
    if sys.platform == "win32":
        return None
    try:
        env = os.path.realpath(sys.prefix)
    except (OSError, ValueError):
        return None
    folder = os.path.dirname(env)
    if os.path.basename(env) != DIST or os.path.basename(os.path.dirname(folder)) != VERSIONS_DIRNAME:
        return None
    from pathlib import Path

    return Path(folder)


def mark_current_process() -> Path | None:
    """Mark the version folder this process runs from, once (`probe/__init__.py`); a forked child that needs its
    own (one that may outlive its parent) calls it again. The mark goes at a normal exit. Returns it. Never raises."""
    global _own_path, _own_pid, _is_wired
    try:
        folder = get_version_folder()
        if folder is None:
            return None
        if _own_path is not None and _own_pid == os.getpid():
            return _own_path
        path = _write_mark(folder)
        _own_path, _own_pid = path, os.getpid()
        if not _is_wired:
            _is_wired = True
            atexit.register(retire_current_process)
        return path
    except Exception:  # noqa: BLE001 -- a mark is a courtesy to other hosts' prunes; never a failure here
        return None


def start_refresher() -> None:
    """Touch this host's live marks every REFRESH_S from a daemon thread, for a long-lived process that does
    not fork (the `probe` shim, which outlives the command it runs; an MCP server). Never in the warm CLI
    host: it forks only while single-threaded."""
    import threading

    global _refresher
    folder = get_version_folder()
    if folder is None or (_refresher is not None and _refresher.is_alive()):
        return
    _refresher = threading.Thread(target=_keep_fresh, args=(folder.parent,), name="probe-install-marks", daemon=True)
    with contextlib.suppress(RuntimeError):
        _refresher.start()


def _keep_fresh(root: Path) -> None:
    while True:
        time.sleep(REFRESH_S)
        refresh_host_marks(root)


def _write_mark(folder: Path) -> Path:
    import hashlib
    import json

    from probe.foundation.identity import ProcessIdentity

    process = ProcessIdentity.get_current()
    record = {**process.to_record(), "boot": _read_boot_id() or None, "at": time.time()}
    key = _get_machine_key()
    digest = hashlib.sha256("\0".join(str(record[k]) for k in ("host", "pidns", "pid", "start", "boot"))
                            .encode("utf-8", "replace")).hexdigest()[:16]
    path = folder / f"{USED_PREFIX}{key}.{digest}"
    path.write_text(json.dumps(record), encoding="utf-8")
    return path


def retire_current_process() -> None:
    """Remove this process's own mark (at exit; or by a process about to end by `os._exit`). Never another's."""
    if _own_path is not None and _own_pid == os.getpid():
        with contextlib.suppress(OSError):
            _own_path.unlink()


# -- reading marks ----------------------------------------------------------------------------


def list_marks(folder: Path) -> list[InstallMark]:
    """Every `.used-*` mark in a version folder. Raises OSError when the folder cannot be listed."""
    return [InstallMark.read(entry) for entry in folder.iterdir() if entry.name.startswith(USED_PREFIX)]


def is_folder_marked(folder: Path, now: float | None = None) -> bool:
    """Does any mark keep this version folder (`InstallMark.is_live`)? This host's marks whose process is gone
    are retired on the way; another host's are never touched. Unreadable reads as yes."""
    from probe.foundation.identity import Liveness

    now = time.time() if now is None else now
    try:
        marks = list_marks(folder)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    is_marked = False
    for mark in marks:
        if mark.is_process_mark and mark.get_liveness() is Liveness.GONE:
            with contextlib.suppress(OSError):
                mark.path.unlink()
            continue
        is_marked = is_marked or mark.is_live(now)
    return is_marked


def refresh_host_marks(root: Path) -> int:
    """Under a versions root: touch every mark of this host whose process is alive (another host's prune then
    keeps its version) and retire this host's marks whose process is gone. Returns how many it touched."""
    from probe.foundation.identity import Liveness

    touched = 0
    try:
        folders = [folder for folder in root.iterdir() if folder.is_dir()]
    except OSError:
        return 0
    for folder in folders:
        try:
            marks = [mark for mark in list_marks(folder) if mark.is_process_mark]
        except OSError:
            continue
        for mark in marks:
            liveness = mark.get_liveness()
            with contextlib.suppress(OSError):
                if liveness is Liveness.ALIVE:
                    os.utime(mark.path)
                    touched += 1
                elif liveness is Liveness.GONE:
                    mark.path.unlink()
    return touched


# -- this host ---------------------------------------------------------------------------------


def _get_machine_key() -> str:
    try:
        from probe.foundation.service_api import paths

        return paths.machine_key()
    except Exception:  # noqa: BLE001
        return "unknown"


def _read_boot_id() -> str:
    try:
        with open(_BOOT_ID_FILE, encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def _get_boot_started_at() -> float | None:
    """When this boot began, by the wall clock (Linux `/proc/stat` btime); None elsewhere."""
    try:
        with open("/proc/stat", encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        for line in lines:
            if line.startswith("btime "):
                return float(line.split()[1])
    except (OSError, ValueError, IndexError):
        return None
    return None
