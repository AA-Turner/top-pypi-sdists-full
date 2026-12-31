"""HoldSource: one place a run keeps held-back files (its code snapshot, its output sweep): list them, tell which are
over since, and send one (twin: app/files/artifacts)."""

from __future__ import annotations

import hashlib
import os
import stat
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from probe.generated.api_paths import EXECUTION_RECORD
from probe.generated.units import BYTES_PER_MIB

from ......generated.code_state import SNAPSHOT_ID_KEY
from ......generated.held_outputs import find_skips, make_unswept_rows
from ..... import errors

#: The recorded reasons of a file a secret check held back.
HELD_REASONS = frozenset({"secret", "scan_budget", "uninspectable"})
#: `GET /v1/runs/{id}/artifacts` takes `kept=true` and says `kept_by`.
KEPT_FILES_FEATURE = "run_kept_files"


@dataclass(frozen=True)
class LocalFile:
    """The file to send, as it is on this machine now. ``rel``: POSIX, under ``root``."""

    root: str
    rel: str
    sha256: str
    size: int
    mode: str

    @classmethod
    def read(cls, root: str, rel: str) -> LocalFile:
        """A regular file, never through a symlink."""
        full = os.path.join(root, rel)
        try:
            info = os.lstat(full)
        except OSError:
            raise errors.BadArgument(f"{full} is not there to upload", argument="path") from None
        if not stat.S_ISREG(info.st_mode):
            raise errors.BadArgument(f"{full} is not a regular file (a link or a folder)", argument="path")
        digest, size = hashlib.sha256(), 0
        with open(full, "rb") as fh:
            for chunk in iter(lambda: fh.read(BYTES_PER_MIB), b""):
                digest.update(chunk)
                size += len(chunk)
        return cls(root, rel, digest.hexdigest(), size, "100755" if info.st_mode & stat.S_IXUSR else "100644")


@dataclass(frozen=True)
class RunHold:
    """One held file of a run, as the run recorded it."""

    source: HoldSource
    #: `HeldFile.to_record()`, or a snapshot's own `skipped` entry.
    record: dict[str, Any]
    #: The bytes the run held; None where it could not say (a file held by its name, a small code file).
    sha256: str | None = None
    size: int | None = None
    #: The machine that held it and the file's place there; None for a code snapshot.
    host: str | None = None
    local_path: str | None = None
    #: How it is over (`allow-file`, `keep-secrets`: it is on the run; `skip`: left out for good); None: as far as these
    #: rows say, still held.
    ended: str | None = None
    #: The code-snapshot row that lists it; None for an output, for a run an older Probe recorded, and before that row landed.
    snapshot: dict[str, Any] | None = None
    #: Its snapshot's row is not on Probe yet, so `allow-file` cannot tell which bytes were held.
    is_uploading: bool = False
    #: The row that ended it, with why and by whom; None for a code file.
    ended_by: Mapping[str, Any] | None = None

    @property
    def path(self) -> str:
        return str(self.record.get("path"))

    @property
    def is_alerted(self) -> bool:
        """Is it in the job's warning and the chat alert: a key in a code file, an unfinished scan, a tracked file's
        name? An output, a path or a policy hold is in the job's stderr and here, never an alert (D28)."""
        found_in = self.record.get("found_in")
        return self.source.has_alerts and (
            found_in in ("content", "scan_time") or (found_in in (None, "name") and bool(self.record.get("tracked")))
        )

    @property
    def is_expected(self) -> bool:
        """A key file nobody meant to record (an untracked `.env` beside the code): listed, not worth a warning."""
        return self.source.has_alerts and not self.is_alerted and self.record.get("found_in") not in ("path", "policy")


@dataclass(frozen=True)
class SentFile:
    """One held file on the run: its path there."""

    path: str
    #: Storage already held these bytes, so none were sent.
    is_already_stored: bool = False
    #: It went up in parts, and the server still reads it back: it opens once that is done.
    is_being_checked: bool = False
    #: The bytes as git stores them (it may change line endings), where that is what went up; None: as on disk.
    sha256: str | None = None
    size: int | None = None


class RunRecords:
    """What the sources read of one run (``run``: its row), each thing once. ``snapshot_rows``: its code-snapshot rows,
    for a reader that has them. Raises when a read failed."""

    def __init__(self, client: Any, run: dict, snapshot_rows: list[dict] | None = None) -> None:
        self._client, self._run = client, run
        self._held_rows: list[dict] | None = None
        self._code: dict | None = None
        self._snapshot_rows = snapshot_rows

    @property
    def run_id(self) -> str:
        return str(self._run["id"])

    @property
    def has_code_record(self) -> bool:
        return self._get_record_ref() is not None

    def load_held_rows(self) -> list[dict]:
        """The rows under `probe/held/`, oldest first, and last those no machine could write any more."""
        from .....capture.outputs import fetch_held_rows

        if self._held_rows is None:
            unswept = make_unswept_rows(self._run.get("unswept_hosts") or ())
            self._held_rows = [*fetch_held_rows(self._client, self.run_id), *unswept]
        return self._held_rows

    def find_skips(self) -> dict[str, dict]:
        """Each path left out for good, and its record."""
        return find_skips(self.load_held_rows())

    def fetch_kept_rows(self) -> list[dict]:
        """The files a check had held and somebody sent anyway, code diffs too. An older server cannot list them alone."""
        if not self._client.supports_feature(KEPT_FILES_FEATURE):
            return []
        return self._client.list_run_artifacts(self.run_id, is_kept=True) or []

    def load_code(self) -> dict:
        """The `code` section of the execution record; empty when the run has none."""
        if self._code is None:
            ref = self._get_record_ref()
            record = self._client.transport.get(EXECUTION_RECORD.format(content_hash=ref)) if ref is not None else None
            self._code = (record or {}).get("code") or {}
        return self._code

    def load_snapshot_rows(self) -> list[dict]:
        if self._snapshot_rows is None:
            self._snapshot_rows = self._client.list_run_artifacts(self.run_id, kind="code_snapshot") or []
        return self._snapshot_rows

    def find_snapshot_row(self) -> dict | None:
        """The code-snapshot row the run's record names, never the last to land: each waits for its own diffs. None before
        it landed. Where neither names a snapshot (an older Probe), the newest."""
        rows = self.load_snapshot_rows()
        if not rows:  # none landed, whatever the record names
            return None
        ids = [(row.get("meta") or {}).get(SNAPSHOT_ID_KEY) for row in rows]
        wanted = self.load_code().get(SNAPSHOT_ID_KEY) if any(ids) else None
        if wanted is None:
            return rows[0]
        named = [row for row, snapshot_id in zip(rows, ids) if snapshot_id == wanted]
        return named[-1] if named else None

    def _get_record_ref(self) -> str | None:
        if "env_ref" not in self._run:  # a reader that had only the id
            self._run = self._client.get_run(self.run_id)
        return self._run.get("env_ref") or (self._run.get("metadata") or {}).get("env_ref") or None


class HoldSource(ABC):
    """One kind of capture that holds files back."""

    #: Can the chat alert name its files?
    has_alerts = False
    #: Can a held file be sent from another path (a copy, a file moved since), known by its bytes?
    can_be_elsewhere = True

    @abstractmethod
    def fetch_holds(self, records: RunRecords, snapshot_meta: dict | None = None) -> list[RunHold]:
        """Every file it held on the run. ``snapshot_meta``: the code-snapshot row's meta, for a reader that has it and
        needs no digest."""

    @abstractmethod
    def find_ended(self, client: Any, run_id: str, holds: list[RunHold]) -> list[str | None]:
        """For each of its own ``holds``: how it ended since, None while it is still held."""

    def list_places(self, path: str, cwd: str) -> list[tuple[str, str]]:
        """Where a ``path`` typed in ``cwd`` may be, as (folder, path under it). Raises when it can be nowhere."""
        return [(cwd, to_tree_path(path, cwd))]

    @abstractmethod
    def is_path_of(self, hold: RunHold, root: str, rel: str) -> bool:
        """Is ``rel`` in ``root`` the very path that was held?"""

    def has_bytes_of(self, hold: RunHold, file: LocalFile) -> bool | None:
        """Are these the bytes the run held? None: it never recorded enough to say."""
        if hold.sha256:
            return hold.sha256 == file.sha256
        if hold.size is not None and hold.size != file.size:
            return False
        return None

    def make_misplaced_error(self, path: str, cwd: str, holds: list[RunHold]) -> errors.BadArgument | None:
        """``path`` names one of its ``holds``, but ``cwd`` is not the folder it is in: says so. None: it does not."""
        return None

    def describe(self, hold: RunHold) -> str:
        """Why it was held, in words."""
        from .....capture import code as _snapshot

        return _snapshot.describe_hold(hold.record)

    @abstractmethod
    def send(self, client: Any, run_id: str, file: LocalFile, hold: RunHold, why: str) -> SentFile:
        """Upload the exact bytes. Raises when they did not land."""

    @abstractmethod
    def save_allowance(
        self, file: LocalFile, hold: RunHold, sent: SentFile, *, is_this_run_only: bool
    ) -> tuple[str | None, str | None]:
        """Let later runs send it too: ``(the file written, None)``, else ``(None, why not)``."""


def to_tree_path(path: str, root: str) -> str:
    """``path`` as a capture spells it: POSIX, relative to ``root``. Refused when it leaves ``root``."""
    from .....capture import code as _snapshot

    full = os.path.normpath(os.path.join(root, os.path.expanduser(path)))
    try:
        rel = os.path.relpath(full, root).replace(os.sep, "/")
        real_root = os.path.realpath(root)
        # A linked folder on the way (`conf -> ~/.ssh`) leaves the folder too: never upload bytes from outside it.
        is_inside = _snapshot.is_inside_tree(rel) and os.path.commonpath([real_root, os.path.realpath(full)]) == real_root
    except ValueError:  # Windows: a path or a link on another drive (`D:\\`) shares no path with the root
        is_inside = False
    if not is_inside:
        raise errors.BadArgument(f"{path} is outside {root}: pass --cwd the folder the run captured", argument="path")
    return rel


def describe_skip(run: str, path: str) -> str:
    from .....held_files import make_skip_command

    return f"The held bytes are gone, or it is a real key? `{make_skip_command(run, path)}` leaves it out for good"


def make_changed_error(run: str, path: str, size: int, hold: RunHold) -> errors.BadArgument:
    """The run recorded the held file's size (and its sha256 where it may), and today's file at ``path`` differs (D14 c)."""
    if hold.size is not None and hold.size != size:
        said = f"{path} is {size} bytes now but {hold.size} when the run held it back"
    else:
        said = f"{path} has other bytes than when the run held it back"
    return errors.BadArgument(f"{said}: it changed since, so it is not the file the run used. {describe_skip(run, hold.path)}", argument="path")


def make_not_landed_error() -> errors.BadArgument:
    return errors.BadArgument(
        "this run's code snapshot has not landed yet (its outbox may still be sending it): try again once it does. If the "
        "machine it ran on is gone, it never will: `--skip` leaves the file out",
        argument="run",
    )
