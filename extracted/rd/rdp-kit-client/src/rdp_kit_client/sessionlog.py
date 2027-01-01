"""Each session's log in a file too, so a problem can be read without the window.

The window's Log box goes away with the window, and asking the user to copy it is slow and
loses lines. Every line the window logs is also written, with its time, to a file per session
in logs_dir() (`<label>-<yyyymmdd-hhmmss>.log`; lines of no session to `client-<time>.log`):
Windows %LOCALAPPDATA%\rdp-kit-client\\logs, macOS ~/Library/Logs/rdp-kit-client, Linux
$XDG_STATE_HOME/rdp-kit-client/logs (~/.local/state). The newest KEEP files stay, each at most
MAX_BYTES; older ones are removed when a new one starts. The window logs the command line with
the password hidden, so no password reaches a file. A file that cannot be written (a full
disk, no rights) stops the files for this run, never the window.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import weakref
from pathlib import Path

from rdp_kit_client.names import APP

KEEP = 20
MAX_BYTES = 5 * 1024 * 1024  # per file: at most KEEP x 5 MiB in all


def logs_dir() -> Path:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / APP / "logs"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / APP
    return Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / APP / "logs"


def safe_name(label: str) -> str:
    """A file name part from a session's label: letters, digits, '.', '_' and '-' only."""
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", label).strip("._")
    return name[:60] or "session"


class SessionLogs:
    def __init__(self, folder: Path, keep: int = KEEP, clock=time.localtime,
                 max_bytes: int = MAX_BYTES):
        self.folder = folder
        self.keep = keep
        self.max_bytes = max_bytes
        self._full: set[Path] = set()
        self.clock = clock
        self.failed: str | None = None  # why the files stopped, once they did
        self._by_session: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()
        self._client: Path | None = None

    def _new_path(self, label: str) -> Path:
        self.folder.mkdir(parents=True, exist_ok=True)
        stem = f"{safe_name(label)}-{time.strftime('%Y%m%d-%H%M%S', self.clock())}"
        path = self.folder / f"{stem}.log"
        n = 2
        while path.exists():  # two sessions with one label in the same second
            path = self.folder / f"{stem}.{n}.log"
            n += 1
        path.touch()
        self.prune(keep_also=path)
        return path

    def path_for(self, session) -> Path:
        if session is None:
            if self._client is None:
                self._client = self._new_path("client")
            return self._client
        path = self._by_session.get(session)
        if path is None:
            path = self._new_path(getattr(session, "label", "") or "session")
            self._by_session[session] = path
        return path

    def write(self, session, text: str) -> None:
        if self.failed:
            return
        try:
            path = self.path_for(session)
            if path in self._full:
                return
            stamp = time.strftime("%H:%M:%S", self.clock())
            with path.open("a", encoding="utf-8", errors="replace", newline="\n") as f:
                if f.tell() >= self.max_bytes:
                    f.write(f"{stamp} (this file reached {self.max_bytes // (1024 * 1024)} MiB: "
                            "later lines are only in the window)\n")
                    self._full.add(path)
                    return
                for line in text.splitlines() or [""]:
                    f.write(f"{stamp} {line}\n")
        except OSError as e:
            self.failed = str(e)

    def prune(self, keep_also: Path | None = None) -> None:
        """Remove the oldest .log files past KEEP; never one this run still writes."""
        live = {p for p in self._by_session.values()} | {self._client, keep_also}
        try:
            files = sorted(self.folder.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
        except OSError:
            return
        for old in files[self.keep:]:
            if old not in live:
                try:
                    old.unlink()
                except OSError:
                    pass


def open_folder(folder: Path) -> None:
    """Show the folder in the system's file manager (it is made first)."""
    folder.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(folder)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
    else:
        subprocess.Popen(["xdg-open", str(folder)])
