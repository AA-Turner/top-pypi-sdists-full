"""The read-only seat mark (team-seats D23), `read-only-seat.json` beside the config: one entry per login, by its
key's fingerprint, so another login or team never reads it. `sdk/marker/daemon/read_only_seat.py` and
`transcripts/capture_gate.py` read the same file and import nothing from here (`tests/foundation/test_read_only_seat.py`
holds the three equal). Who writes it, and what it stops: DESIGN.md in this folder."""

from __future__ import annotations

import contextlib
import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

from ..durable.durable import file_lock, write_json_atomic
from ..retired_mark import get_fingerprint

SEAT_FILENAME = "read-only-seat.json"
#: Logins kept: a replaced key's entry is never read again, so the oldest go.
MAX_SEATS = 16
LOCK_WAIT_S = 5.0
#: How long the server's answer is good for: a mark older than this that holds something back is asked about again.
ANSWER_LIFE_S = 300.0
#: How long one process's question keeps this computer's others from asking too, and a failed one from being repeated.
ASK_RETRY_S = 60.0


@dataclass(frozen=True)
class SeatMark:
    """What the server said of one login: its sentence ("Your seat on <team> is read-only. ..."), where, and when it
    last said so. ``asked_at``: when a process here last went to ask again (0: none did)."""

    message: str
    base_url: str
    at: float
    asked_at: float = 0.0

    def is_answer_old(self) -> bool:
        return _is_past(self.at, ANSWER_LIFE_S)


def get_seat_path(config: Path) -> Path:
    return config.with_name(SEAT_FILENAME)


def load_seat_mark(config: Path, token: str | None) -> SeatMark | None:
    """The mark of the login whose key is `token`, or None (none, or a file that cannot be read)."""
    return _to_mark(_read_seats(config).get(get_fingerprint(token))) if token else None


def save_seat_mark(config: Path, token: str, message: str, base_url: str) -> None:
    """Mark `token`'s login. A mark that says the same is left as it is until its answer is old: every refused write
    comes here. Never raises."""
    saved = load_seat_mark(config, token)
    if saved is not None and (saved.message, saved.base_url) == (message, base_url) and not saved.is_answer_old():
        return
    entry = asdict(SeatMark(message, base_url, time.time()))
    _change_seats(config, lambda seats: seats.update({get_fingerprint(token): entry}))


def clear_seat_mark(config: Path, token: str) -> None:
    """The server gives `token`'s person another role. Never raises."""
    if get_fingerprint(token) not in _read_seats(config):
        return
    _change_seats(config, lambda seats: seats.pop(get_fingerprint(token), None))


def claim_seat_question(config: Path, token: str) -> bool:
    """Is it this process's turn to ask the server about `token`'s mark? One at a time on this computer, and only when
    the last answer is old; the claim lapses after ASK_RETRY_S. False with no mark. Never raises."""
    claimed = []

    def is_due(mark: SeatMark | None) -> bool:
        return mark is not None and mark.is_answer_old() and _is_past(mark.asked_at, ASK_RETRY_S)

    def claim(seats: dict) -> None:
        entry = seats.get(get_fingerprint(token))
        if is_due(_to_mark(entry)):
            entry["asked_at"] = time.time()
            claimed.append(True)

    if is_due(load_seat_mark(config, token)):  # most looks are not: no lock, no rewrite
        _change_seats(config, claim)
    return bool(claimed)


def _to_mark(entry: object) -> SeatMark | None:
    """A saved entry, or None for one that lacks a field (a file someone edited)."""
    try:
        return SeatMark(str(entry["message"]), str(entry["base_url"]), float(entry["at"]),  # type: ignore[index]
                        float(entry.get("asked_at") or 0.0))  # type: ignore[attr-defined]
    except (AttributeError, KeyError, TypeError, ValueError):
        return None


def _is_past(at: float, seconds: float) -> bool:
    """Is `at` over `seconds` ago, or ahead of this clock (a shared home's other machine, a clock set back)?"""
    return not 0 <= time.time() - at < seconds


def _read_seats(config: Path) -> dict:
    try:
        seats = json.loads(get_seat_path(config).read_text(encoding="utf-8"))["seats"]
    except (OSError, ValueError, TypeError, KeyError):
        return {}
    return seats if isinstance(seats, dict) else {}


def _change_seats(config: Path, change: Callable[[dict], object]) -> None:
    """Change the entries under the file's lock, and save them whole; no file once none is left."""
    path = get_seat_path(config)
    with contextlib.suppress(OSError), file_lock(path.with_suffix(".lock"), timeout=LOCK_WAIT_S):
        seats = {key: entry for key, entry in _read_seats(config).items() if isinstance(entry, dict)}
        change(seats)
        newest = sorted(seats.items(), key=lambda item: str(item[1].get("at")), reverse=True)[:MAX_SEATS]
        if newest:
            write_json_atomic(path, {"seats": dict(newest)}, indent=None, mode=0o600)
        else:
            path.unlink(missing_ok=True)
