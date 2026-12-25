"""RowWait: an op queued before the rows logged ahead of it were in line. It names how far those rows go, waits for them,
and they are put in line in front of it."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.durable.durable import write_text_atomic
from probe.sdk.delivery.journal.contract import is_plain_name

#: On a queued op: {row file name: the end of the last row it must follow}.
AFTER_ROWS_KEY = "after_rows"
#: `wal/<op id>.after`: the same with the op's place in line, written before the op is, so whoever lands rows knows.
SUFFIX = ".after"
#: In `after_rows`, no file: the folder could not be listed when the op was made, so any row logged before it may be ahead.
UNLISTED = "unlisted.rows"
_QUEUE_FILENAME = re.compile(r"(\d{12})-\d{20}-[A-Za-z0-9_.-]+\.json\Z")


@dataclass(frozen=True)
class RowWait:
    path: Path
    queue: str
    queue_filename: str
    files: dict[str, int]
    #: The monotonic clock when the op was made, and that boot: another process's rows from before go ahead of it too.
    clock: int
    boot: str | None

    @classmethod
    def load(cls, path: Path) -> "RowWait | None":
        """The wait at ``path``, None for one that is gone or damaged."""
        try:
            data = json.loads(path.read_text())
            wait = cls(path, data["queue"], data["queue_filename"], dict(data["files"]), int(data["clock"]), data.get("boot"))
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return wait if _QUEUE_FILENAME.match(str(wait.queue_filename)) else None

    def save(self, *, sync: str) -> None:
        write_text_atomic(self.path, json.dumps({"queue": self.queue, "queue_filename": self.queue_filename,
                                                 "files": self.files, "clock": self.clock, "boot": self.boot}) + "\n",
                          mode=0o600, sync=sync)

    def make_name_ahead(self, op_id: str, count: int) -> str:
        """A queue file name for ``op_id`` just in front of the waiting op: its sequence, then ``count``, far below the
        nanoseconds in its own name; a later one sorts after an earlier."""
        return f"{self.queue_filename[:12]}-{count:020d}-{op_id}.json"


def get_awaited_rows(op: dict) -> dict[str, int]:
    """The rows ``op`` must follow, by file; {} for nearly every op."""
    files = op.get(AFTER_ROWS_KEY)
    if not isinstance(files, dict):
        return {}
    return {name: end for name, end in files.items() if is_plain_name(name) and isinstance(end, int)}
