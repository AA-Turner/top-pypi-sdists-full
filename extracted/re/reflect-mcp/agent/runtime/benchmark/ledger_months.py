# <!-- @scry.entry
# id: code.benchmark-ledger-months~a9add365
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:event-log"
#   - "event-log"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
# summary: >
#   The benchmark ledgers are split by month (unit U6 of
#   design.event-log-in-scry). state/benchmark-ledger.jsonl holds the
#   current month; older months are state/benchmark-ledger/<YYYY-MM>.jsonl
#   beside it and are never removed. Readers fold the last three months.
#   roll() moves a finished month aside at the first write of the next one
#   and starts the new file with the rows still open. locked() is the
#   append lock that survives the file being replaced under it. Also:
#   monthly ledger, roll the ledger, rotate, archive month, three month
#   window, WINDOW_MONTHS, carry line, ledger-roll, half-done roll, inode.
# rationale: >
#   One file per track grew without bound: reflect-worker's would pass
#   the 100 MB GitHub accepts, and every reader folded all of it.
# applies: >
#   finding an old ledger line, changing how ledgers are split or which
#   months are read, appending to a ledger, debugging a record missing
#   after a month turned
# seeded_questions:
#   - "Where do old benchmark ledger lines go?"
#   - "When does a ledger roll to a new month?"
#   - "How many months of records do readers fold?"
#   - "benchmark-ledger monthly files roll window"
# implements:
#   - "design.event-log-in-scry~171ba0ab"
# @scry.entry.end -->
"""The monthly ledger files: where they are, which are read, the roll.

A track's ``state/benchmark-ledger.jsonl`` is the current month's file.
Finished months lie beside it in ``state/benchmark-ledger/``, one file a
month, named ``YYYY-MM.jsonl``. Lines are moved there, never removed.

This module imports nothing from record_ledger at load time, which
imports it.
"""
# @scry.bind ledger-months-impl~a9add365 design.event-log-in-scry~171ba0ab#6
from __future__ import annotations

import fcntl
import json
import os
import re
import stat
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any, Callable, Iterator

ARCHIVE_DIR = "benchmark-ledger"
# The current month and the two before it.
WINDOW_MONTHS = 3
MONTH_FILE = re.compile(r"(\d{4}-\d{2})\.jsonl\Z")
# Lines read at the head of a file while looking for its first month.
_HEAD_LINES = 20
# Month of the first dated line, by (path, inode): a file is only appended
# to, and a roll gives the path a new inode.
_first: dict[tuple[str, int], str] = {}


def this_month() -> str:
    return time.strftime("%Y-%m", time.gmtime())


def months_back(month: str, count: int) -> str:
    year, mon = int(month[:4]), int(month[5:7])
    total = year * 12 + (mon - 1) - count
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def line_month(obj: Any) -> str | None:
    """The month a ledger line was written in; None when it says none."""
    if not isinstance(obj, dict):
        return None
    at = str(obj.get("at") or obj.get("ended_at") or "")
    return at[:7] if re.match(r"\d{4}-\d{2}-", at) else None


# ------------------------------------------------------------------
# Which files
# ------------------------------------------------------------------


def archive_dir(current: Path) -> Path:
    return Path(current).parent / ARCHIVE_DIR


def archives(current: Path) -> list[Path]:
    """The finished months of one ledger, oldest first.

    A name that is still the same file as the current one (a roll that
    stopped half way) is left out, so no line is folded twice.
    """
    folder = archive_dir(current)
    try:
        names = sorted(n for n in os.listdir(folder) if MONTH_FILE.match(n))
    except (FileNotFoundError, NotADirectoryError):
        return []
    if not names:
        return []
    try:
        live = os.stat(current).st_ino
    except OSError:
        live = None
    out = []
    for name in names:
        path = folder / name
        try:
            if path.stat().st_ino != live:
                out.append(path)
        except OSError:
            continue
    return out


def split(current: Path, month: str | None = None) -> tuple[list[Path], list[Path]]:
    """(older, recent) finished months: recent ones are read by default."""
    start = months_back(month or this_month(), WINDOW_MONTHS - 1)
    older: list[Path] = []
    recent: list[Path] = []
    for path in archives(current):
        (recent if path.name[:7] >= start else older).append(path)
    return older, recent


def window_files(current: Path) -> list[Path]:
    """The files of one ledger that are read by default, oldest first."""
    recent = split(current)[1]
    return [*recent, Path(current)] if Path(current).is_file() else recent


def every_file(current: Path) -> list[Path]:
    """Every file of one ledger, oldest first."""
    found = archives(current)
    return [*found, Path(current)] if Path(current).is_file() else found


def history(current: Path, *, every: bool = False) -> list[dict[str, Any]]:
    """The lines of one ledger in order: three months, or all of them."""
    from agent.runtime.benchmark.record_ledger import read_lines  # noqa: PLC0415

    lines: list[dict[str, Any]] = []
    for path in (every_file if every else window_files)(current):
        lines += read_lines(path)[0]
    return lines


# ------------------------------------------------------------------
# Appending
# ------------------------------------------------------------------


@contextmanager
def locked(path: Path, mode: str, **kwargs: Any) -> Iterator[IO[Any]]:
    """``path`` open and locked for writing. A roll may give the path a new
    file while this waits for the lock; then the new file is opened."""
    while True:
        with open(path, mode, **kwargs) as fh:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            try:
                if names(path, fh):
                    yield fh
                    return
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def names(path: Path, fh: IO[Any]) -> bool:
    """True while ``path`` is still the file ``fh`` has open."""
    try:
        return os.stat(path).st_ino == os.fstat(fh.fileno()).st_ino
    except OSError:
        return False


# ------------------------------------------------------------------
# The roll
# ------------------------------------------------------------------


def due(current: Path, month: str | None = None) -> bool:
    """True when the current file holds a line of an earlier month."""
    try:
        ino = os.stat(current).st_ino
    except OSError:
        return False
    key = (str(current), ino)
    first = _first.get(key)
    if first is None:
        try:
            with open(current, "rb") as fh:
                for _ in range(_HEAD_LINES):
                    raw = fh.readline()
                    if not raw:
                        break
                    first = line_month(_parse(raw))
                    if first:
                        _first[key] = first
                        break
        except OSError:
            return False
    return bool(first) and first < (month or this_month())


def _parse(raw: bytes) -> Any:
    try:
        return json.loads(raw)
    except ValueError:
        return None


def _replace(path: Path, data: bytes, mode: int) -> None:
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".ledger-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def roll(
    current: Path, carried: Callable[[bytes], list[dict[str, Any]]],
    month: str | None = None,
) -> Path | None:
    """Move a ledger's finished month aside and start the new file.

    ``carried`` gets the old file's bytes and gives the lines that open the
    new one. Returns the month file written, or None when nothing was due.
    The old lines are in the month file before the current file is
    replaced, so a stop at any point loses none; the next roll finishes.
    """
    month = month or this_month()
    current = Path(current)
    with locked(current, "r+b") as fh:
        data = fh.read()
        older = [m for m in (line_month(_parse(raw)) for raw in data.split(b"\n"))
                 if m and m < month]
        if not older:
            return None
        if not data.endswith(b"\n"):
            data += b"\n"
        mode = stat.S_IMODE(os.fstat(fh.fileno()).st_mode)
        folder = archive_dir(current)
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / f"{max(older)}.jsonl"
        lines = "".join(json.dumps(line) + "\n" for line in carried(data))
        if not target.exists():
            os.link(current, target)
        elif target.stat().st_ino != os.fstat(fh.fileno()).st_ino:
            # A month file is there already: add to it, unless an earlier
            # roll got these lines in and stopped.
            have = target.read_bytes()
            if not have.endswith(data):
                if have and not have.endswith(b"\n"):
                    have += b"\n"
                _replace(target, have + data, mode)
        _replace(current, lines.encode("utf-8"), mode)
    return target
