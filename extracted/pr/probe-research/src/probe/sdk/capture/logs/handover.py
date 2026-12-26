"""What the log helper does with the record of a run whose process is gone: list its files, report the death, start the
recovery (`outputs/recovery.py`). STDLIB ONLY, as `logs.py`: the helper runs without the package."""

from __future__ import annotations

import contextlib
import glob
import json
import os
import select
import subprocess
import sys
import threading
import time

if __package__:
    from . import last_files
else:  # beside `logs.py`, which is run from its file
    import last_files

#: How often the helper looks whether a close that gave it back is over: at first, and once it takes long.
CLOSING_POLL_SECONDS = 0.1
CLOSING_POLL_MAX_SECONDS = 1.0
#: The death is reported this long after it was seen, at the latest: a folder can be slow to list, or never answer.
REPORT_WAIT_SECONDS = 2.0
#: `ENTRY.ended`: nobody holds the dead run's streams any more.
ENDED_SUFFIX = ".ended"
#: The recovery's: the folder's open descriptor. It is still that folder when it, or one above it, has a new name.
FOLDER_FD_ENV = "PROBE_RECOVERY_FOLDER_FD"

#: Popen keywords for a child that outlives this process and its Ctrl-C: a new
#: session on POSIX; Windows ignores that one, so a detached new process group
#: there. Inline rather than `probe.foundation.os_backend.os_backend.DETACHED`: this module also
#: runs as a `-I -S` script that cannot import probe.
_DETACHED: dict = (
    {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
    if os.name == "nt"
    else {"start_new_session": True}
)


def _spawn_sdk(action: str, record: str, folder_fd: int | None = None) -> None:
    """``python -m probe.sdk.outputs <action> <record>`` in a normal interpreter (this helper runs `-I -S` and cannot
    import probe), detached, with the run's own environment and credentials. It starts in the record's own private
    directory, never the run's folder: `python -m` puts the working directory first on sys.path, and a `probe/` folder
    there would be imported instead of the SDK. Never raises."""
    folder = {} if folder_fd is None else {"pass_fds": (folder_fd,), "env": {**os.environ, FOLDER_FD_ENV: str(folder_fd)}}
    try:
        subprocess.Popen(
            [sys.executable, "-m", "probe.sdk.outputs", action, record],
            cwd=os.path.dirname(os.path.abspath(record)),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            **_DETACHED,
            **folder,
            close_fds=True,
        )
    except Exception:  # noqa: BLE001 -- the next capture start retries a recovery; the reaper ends the run
        pass


def _spawn_recovery(entry: str, folder_fd: int | None = None) -> None:
    _spawn_sdk("--recover", entry, folder_fd)


def spawn_late_log(request: str) -> None:
    """The log a close sent unfinished is complete now: send the whole of it (`recovery.send_late_log`)."""
    _spawn_sdk("--late-log", request)


def _spawn_writer_gone(entry: str) -> None:
    """The run's own process is gone: report it NOW (2.2). Once per record (``ENTRY.gone``)."""
    _spawn_sdk("--writer-gone", entry)


class Parent:
    """The process this helper serves. A child is given to another parent the moment its own exits, before anyone reaps
    that, and while a zombie still answers ``kill(pid, 0)``."""

    def __init__(self) -> None:
        self._pid = os.getppid()
        #: Readable once it is gone. None: this system does not tell (macOS), and the callers' own looks are all.
        self.exit_fd: int | None = None
        with contextlib.suppress(AttributeError, OSError):
            self.exit_fd = os.pidfd_open(self._pid)

    def is_gone(self) -> bool:
        return os.getppid() != self._pid

    def wait(self, seconds: float) -> bool:
        """Until it is gone, at most this long. True: it is."""
        if self.exit_fd is None:
            time.sleep(seconds)
        else:
            select.select([self.exit_fd], [], [], seconds)
        return self.is_gone()


class Handover:
    """One dead run's record. Its files are listed first, before anything slow: whoever writes in the folder from now on
    is not the run, unless a process it started still holds its streams (`note_end`). On threads of its own, as neither
    the folder nor the home may hold the program's output."""

    def __init__(self, entry: str, *, should_report: bool) -> None:
        self._seen_at_ns = time.time_ns()
        self._entry = entry
        self._folder_fd: int | None = None
        self._has_listed = False
        self._is_listed = threading.Event()
        self._last_list: threading.Thread | None = None
        threading.Thread(target=self._list, name="probe-last-files", daemon=True).start()
        self._reporter = threading.Thread(target=self._report, name="probe-report", daemon=True) if should_report else None
        if self._reporter is not None:
            self._reporter.start()

    def note_end(self) -> None:
        """Nobody holds the run's streams any more. If somebody did after its death, a worker it started or the process
        that went on with it, what they wrote is the run's: list again."""
        if self._last_list is None:
            self._last_list = threading.Thread(target=self._list_again, args=(time.time_ns(),), name="probe-last-list", daemon=True)
            self._last_list.start()

    def finish(self) -> None:
        """Start the recovery, once the files are listed."""
        self.note_end()
        self._last_list.join(last_files.LIST_SECONDS_MAX)
        if self._reporter is not None:
            self._reporter.join()
        _spawn_recovery(self._entry, self._folder_fd)

    def _list(self) -> None:
        if not self._is_carried_on():
            self._save_plan(self._seen_at_ns)
        self._is_listed.set()

    def _list_again(self, ended_at_ns: int) -> None:
        with contextlib.suppress(OSError), open(self._entry + ENDED_SUFFIX, "w", encoding="ascii"):
            pass  # for the reporter
        self._is_listed.wait()
        is_held = ended_at_ns - self._seen_at_ns > last_files.CLOCK_GRAIN_NS
        if (is_held and self._has_listed) or self._is_carried_on():
            self._save_plan(ended_at_ns)

    def _report(self) -> None:
        self._is_listed.wait(REPORT_WAIT_SECONDS)
        _spawn_writer_gone(self._entry)

    def _save_plan(self, ended_at_ns: int) -> None:
        """Without one the recovery sends the log alone, and the run says why."""
        with contextlib.suppress(Exception):
            record = self._read_record()
            with contextlib.suppress(OSError):
                self._folder_fd = self._folder_fd or os.open(record["root"], os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            self._has_listed = last_files.save_plan(record, ended_at_ns, should_replace=self._has_listed)

    def _is_carried_on(self) -> bool:
        """Did the process that is gone only start the one that writes the run: `probe exec`, or a script that forked
        and left (`recovery.mark_forked_writer`)?"""
        with contextlib.suppress(OSError, ValueError):
            return bool(self._read_record().get("launcher") or glob.glob(glob.escape(self._entry) + ".writer-*"))
        return False

    def _read_record(self) -> dict:
        with open(self._entry, encoding="utf-8") as fh:
            return json.load(fh)


def _is_left_to_outbox(entry: str) -> bool:
    """Is the close over, and the rest the outbox's (`outputs/liveness/left_windows.py`)? Then an end is no death."""
    with contextlib.suppress(OSError, ValueError), open(entry, encoding="utf-8") as fh:
        record = json.load(fh)
        return bool(record.get("is_swept") and record.get("is_close_over"))
    return False


class ClosingRecords:
    """The records of runs that gave this helper back and still send their outputs. A record's file goes once that is
    over; when the run's process dies first, the record is handed over as if the job had died while it trained. Read on
    a thread of its own: the file is in the home, and one that stops answering must never hold the program's output."""

    def __init__(self, parent: Parent) -> None:
        self._parent = parent
        self._should_report: dict[str, bool] = {}
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._should_look = threading.Event()

    def add(self, entry: str | None, should_report: bool) -> None:
        if not entry:
            return
        with self._lock:
            self._should_report[entry] = should_report
            if self._thread is None:
                self._thread = threading.Thread(target=self._watch, name="probe-closing", daemon=True)
                self._thread.start()

    def look(self) -> None:
        """Now, not at the end of a pause."""
        self._should_look.set()

    def wait(self) -> None:
        """Until each is over. The helper has nothing else left to do."""
        self.look()
        if (thread := self._thread) is None:
            return
        while not self._parent.wait(CLOSING_POLL_SECONDS) and thread.is_alive():
            pass
        self.look()
        thread.join()

    def _watch(self) -> None:
        pause = CLOSING_POLL_SECONDS
        while self._has_open():
            self._should_look.wait(pause)
            self._should_look.clear()
            pause = min(pause * 1.5, CLOSING_POLL_MAX_SECONDS)

    def _has_open(self) -> bool:
        is_orphaned = self._parent.is_gone()  # read first: a process that ended well has removed its file by then
        for entry, should_report in list(self._should_report.items()):
            if os.path.exists(entry) and not _is_left_to_outbox(entry):
                if not is_orphaned:
                    continue
                Handover(entry, should_report=should_report).finish()
            del self._should_report[entry]
        with self._lock:
            if not self._should_report:
                self._thread = None
            return self._thread is not None
