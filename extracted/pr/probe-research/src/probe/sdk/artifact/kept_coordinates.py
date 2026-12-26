"""Warn once per (run, file) when the server kept a file's first coordinate over the one a write sent
(`kept_coordinate` on an artifact write's answer, research-os 0612). The write is stored; only its coordinate is not.

As `delivery/ops/ignored_points.py`: a drain, often in another process, records what an answer kept in the journal
(`kept_coordinates.json`) and warns there; the training process's delivery poller warns from the file
(`warn_recorded_kept`). Labels never stop a run: every function here only warns, and never raises.
"""

from __future__ import annotations

import threading
from pathlib import Path

from ...foundation.safe_warn import safe_warn as _diagnostics
from .. import routes
from ..answer_records import load_records, to_answer, update_records

#: The journal file a drain records kept coordinates in ("run<TAB>name" -> run, name, coords, labels).
KEPT_COORDINATES_FILE = "kept_coordinates.json"

#: (run, name) this process already warned about. Bounded: past it, this process says nothing more.
_WARNED: set[tuple[str, str]] = set()
_WARNED_MAX = 1000
#: The journal file keeps the newest this many entries, the oldest going first: a queue folder outlives its runs,
#: so a full file must never keep a later run from warning.
_RECORDED_MAX = 1000
_WARNED_LOCK = threading.RLock()


def note_kept_coordinates(
    journal_dir: Path | None,
    body: object,
    answer: object,
    *,
    run: str | None = None,
    path: str | None = None,
) -> None:
    """Warn about each file an artifact write's answer (a response or a parsed body) says kept another coordinate,
    and record it in ``journal_dir`` (when given) for the training process. The run is ``run``, else the one
    ``path`` addresses. Silent for any other answer."""
    try:
        entries = _read_kept(body, to_answer(answer))
        if not entries:
            return
        named = run or (routes.run_ref_of(path) if path else None) or "RUN"
        entries = [{"run": str(named), **entry} for entry in entries]
        for entry in entries:  # first: a record that cannot take the lock must not silence this process's warning
            _warn_once(entry)
        if journal_dir is not None:
            _record(Path(journal_dir) / KEPT_COORDINATES_FILE, entries)
    except Exception:  # noqa: BLE001 -- see the module docstring
        return


def warn_recorded_kept(journal_dir: Path, runs: set[str]) -> None:
    """The training process's poll: one warning per (run, file) the journal records for one of ITS runs."""
    try:
        if not runs:
            return
        for entry in load_records(Path(journal_dir) / KEPT_COORDINATES_FILE).values():
            if entry.get("run") in runs:
                _warn_once(entry)
    except Exception:  # noqa: BLE001 -- see the module docstring
        return


def get_journal_dir(client: object) -> Path | None:
    """The folder a client's queue lives in, where a drain records for the training process; None without one."""
    return getattr(getattr(client, "journal", None), "dir", None)


def _read_kept(body: object, answer: object) -> list[dict]:
    """One entry per file the answer names a kept coordinate for: the pointer row, a presign, a multipart create
    (`kept_coordinate` on the answer) or each item of `uploads/many` (matched to the request's items in order)."""
    if not isinstance(answer, dict):
        return []
    pairs = [(body, answer)]
    if (
        isinstance(answer.get("items"), list)
        and isinstance(body, dict)
        and isinstance(body.get("items"), list)
    ):
        pairs = list(zip(body["items"], answer["items"]))
    entries = []
    for sent, said in pairs:
        kept = said.get("kept_coordinate") if isinstance(said, dict) else None
        if not isinstance(kept, dict):
            continue
        name = (
            said.get("name") or (sent.get("name") if isinstance(sent, dict) else None) or "a file"
        )
        entries.append({"name": str(name), "coords": kept.get("coords") or {},
                        "labels": kept.get("labels") or {}})  # fmt: skip
    return entries


def _record(file: Path, entries: list[dict]) -> None:
    def add(recorded: dict[str, dict]) -> None:
        for entry in entries:
            key = f"{entry['run']}\t{entry['name']}"
            recorded.pop(key, None)
            recorded[key] = entry  # newest last
        for key in list(recorded)[: max(0, len(recorded) - _RECORDED_MAX)]:
            del recorded[key]

    update_records(file, add)


def _warn_once(entry: dict) -> None:
    run, name = str(entry.get("run") or "RUN"), str(entry.get("name") or "a file")
    with _WARNED_LOCK:
        if (run, name) in _WARNED or len(_WARNED) >= _WARNED_MAX:
            return
        _WARNED.add((run, name))
    kept = ", ".join(
        f"{what} {' '.join(f'{k}={v}' for k, v in values.items())}"
        for what, values in (
            ("coords", entry.get("coords") or {}),
            ("labels", entry.get("labels") or {}),
        )
        if isinstance(values, dict) and values
    )
    _diagnostics.warn(
        f"probe: {name} in run {run} is kept under the coordinate it was first logged with ({kept or 'no coordinate'}), "
        "not this log's: a file has one coordinate. Log it under another name to keep both. Said once per file."
    )
