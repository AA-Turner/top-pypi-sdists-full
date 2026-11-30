"""Warn once per (run, key) per process when the server ignored logged points: their steps were already written with
other values, and the first write wins (`ignored_existing` on the `/metrics` answer, research-os 0558).

A training process does not send its own queued writes: a drain does, often in the Probe service's process. So the
drain records what an answer ignored in the journal (`ignored_points.json`, beside `dead_letters.json`) and the
training process's delivery poller warns from it (`warn_recorded_ignored`), as it says dead letters. A write the
training process sends itself (a sync client) warns at once (`warn_ignored_points`).
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

from ....foundation.durable.durable import SYNC_NONE, write_text_atomic
from ....foundation.safe_warn import safe_warn as _diagnostics
from ... import routes

#: The journal file a drain records ignored points in (run, kind, key -> count and step range).
IGNORED_POINTS_FILE = "ignored_points.json"

#: (run, kind, key) this process already warned about. Bounded: past it, nothing more is warned (one noisy job
#: must not grow memory without end, and a thousand distinct keys have been said enough). The journal file has the
#: same bound.
_WARNED: set[tuple[str, str, str]] = set()
_WARNED_MAX = 1000
_WARNED_LOCK = threading.Lock()
_RECORD_LOCK = threading.Lock()


def warn_ignored_points(method: str, path: str, answer: object) -> None:
    """One warning per (run, key) this answer names as ignored. Silent for any other write, an answer without the
    field (an older server) and a zero count. Never raises: a warning about a write never breaks the write."""
    try:
        for run, entry in _read_ignored(method, path, answer):
            _warn_once(run, entry)
    except Exception:  # noqa: BLE001 -- see the docstring
        return


def record_ignored(journal_dir: Path, method: str, path: str, response: object) -> None:
    """A drain's send: keep what its answer (a response or a parsed body) ignored in the journal, for the training
    process to warn about, and warn here too (a drain in the training process itself). Never raises."""
    try:
        answer = _to_answer(response)
        entries = _read_ignored(method, path, answer)
        if not entries:
            return
        with _RECORD_LOCK:
            file = Path(journal_dir) / IGNORED_POINTS_FILE
            recorded = _load_recorded(file)
            for run, entry in entries:
                name = _record_key(run, entry)
                known = recorded.get(name)
                if known is None and len(recorded) >= _WARNED_MAX:
                    continue
                count, first, last = int(entry.get("count", 0)), int(entry.get("first_step", 0)), int(entry.get("last_step", 0))
                if known is not None:
                    count += int(known.get("count", 0))
                    first, last = min(first, int(known.get("first_step", first))), max(last, int(known.get("last_step", last)))
                recorded[name] = {"run": run, "kind": entry.get("kind") or "model", "key": entry.get("key") or "",
                                  "count": count, "first_step": first, "last_step": last}  # fmt: skip
            write_text_atomic(file, json.dumps(recorded, separators=(",", ":")) + "\n", mode=0o600, sync=SYNC_NONE)
        warn_ignored_points(method, path, answer)
    except Exception:  # noqa: BLE001 -- see the docstring
        return


def warn_recorded_ignored(journal_dir: Path, runs: set[str]) -> None:
    """The training process's poll: one warning per (run, key) the journal records for one of ITS runs. Never
    raises."""
    try:
        if not runs:
            return
        for entry in _load_recorded(Path(journal_dir) / IGNORED_POINTS_FILE).values():
            if entry.get("run") in runs:
                _warn_once(str(entry["run"]), entry)
    except Exception:  # noqa: BLE001 -- see the docstring
        return


def _to_answer(response: object) -> object:
    """A parsed body from a response (`content` + `json()`), or the value itself when it is one already."""
    if isinstance(response, dict) or response is None:
        return response
    try:
        return response.json() if getattr(response, "content", None) else None
    except Exception:  # noqa: BLE001 -- a body that is not JSON says nothing
        return None


def _read_ignored(method: str, path: str, answer: object) -> list[tuple[str, dict]]:
    """(run, entry) for each key a metrics answer names as ignored; [] for anything else."""
    if not isinstance(answer, dict) or not answer.get("ignored_existing_steps"):
        return []
    if routes.classify(method, path).op is not routes.WriteOp.METRICS:
        return []
    run = routes.run_ref_of(path) or "RUN"
    return [(run, entry) for entry in answer.get("ignored_existing") or [] if isinstance(entry, dict)]


def _record_key(run: str, entry: dict) -> str:
    return f"{run}\t{entry.get('kind') or 'model'}\t{entry.get('key') or ''}"


def _load_recorded(file: Path) -> dict[str, dict]:
    try:
        recorded = json.loads(file.read_text())
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in recorded.items() if isinstance(v, dict)} if isinstance(recorded, dict) else {}


def _warn_once(run: str, entry: dict) -> None:
    kind, key = str(entry.get("kind") or "model"), str(entry.get("key") or "")
    with _WARNED_LOCK:
        if (run, kind, key) in _WARNED or len(_WARNED) >= _WARNED_MAX:
            return
        _WARNED.add((run, kind, key))
    first, last = int(entry.get("first_step", 0)), int(entry.get("last_step", 0))
    steps = f"step {first}" if first == last else f"steps {first}-{last}"
    _diagnostics.warn(
        f"probe: {int(entry.get('count', 0))} points of {key} at {steps} were ignored: those steps of run {run} "
        "were already written with other values (first write wins). To replace them, hide the old points "
        f"(`probe run edit {run} hide --key {key} --from-step {first} --to-step {last + 1} --reason ... --yes`) "
        "and log them again. Said once per key."
    )
