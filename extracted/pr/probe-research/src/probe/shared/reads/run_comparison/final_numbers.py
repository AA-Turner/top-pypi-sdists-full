"""Final numbers side by side: each logged metric's last value, and the results a run saved at its end."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from typing import Any

from ....generated.records import RunStatus
from ....sdk import errors
from ....sdk.run.summary import FINISH_KEY
from .compared import ComparedRow, ComparedRun, is_all_same
from .settings import quote_key, render_path

NOT_LOGGED = "not logged"
NOT_SAVED = "not saved"
NOT_A_NUMBER = "not a number"
#: The read could not say: never "not logged", which would be a guess.
NOT_READ = "could not be read"
SAVED_RESULT = "result saved at the end"
#: The machine's readings (GPU use, memory), not the run's results.
_HARDWARE_KIND = "hardware"
_DEFAULT_KIND = "model"
_PLAIN_KEY = re.compile(r"[\w/.-]+")
_NOT_ENDED = frozenset({RunStatus.CREATED, RunStatus.PENDING, RunStatus.LIVE, RunStatus.PAUSED})
#: The server keeps a metric's last finite value: said whenever one is shown, so a run that ended in NaN never reads as fine.
FINITE_ONLY = "A logged number is the last finite one: a NaN or infinity logged after it is not shown."
#: One run has too many metrics to list. This and a server failure are about the numbers; any other refusal is about a run.
_TOO_MANY = 422
#: What tells two numbers apart: a series' kind, key and dimensions, or a saved result's path. Names can collide.
_Identity = tuple[Any, ...]


@dataclass(frozen=True)
class _Number:
    """One run's answer for one number: its value, or the words for why there is none."""

    name: str
    detail: str | None = None
    value: float | None = None
    words: str | None = None

    @property
    def answer(self) -> list[Any]:
        return [self.value, self.words]


def compare_numbers(client: Any, runs: list[ComparedRun]) -> tuple[list[ComparedRow], list[str]]:
    """One row per number, by name, and what could not be read, in words."""
    logged, unread, notes = _read_logged(client, runs)
    saved = {run.id: _list_saved(run) for run in runs}
    series = _build_rows(runs, logged, unread, NOT_LOGGED)
    rows = list(series.values())
    for path, row in _build_rows(runs, saved, set(), NOT_SAVED).items():
        logged_row = series.get((_DEFAULT_KIND, path[0], "{}")) if len(path) == 1 else None
        if not _is_repeat(row, logged_row):
            rows.append(row)
    if any(logged.values()):
        notes.append(FINITE_ONLY)
    for run in runs:
        if not logged[run.id] and not saved[run.id] and run.id not in unread:
            notes.append(f"{run.label} has no numbers recorded.")
        if run.status in _NOT_ENDED:
            notes.append(f"{run.label} has not ended ({run.status_label}): its numbers are the latest so far.")
    return sorted(rows, key=lambda row: (row.name, row.detail or "")), notes


def _read_logged(client: Any, runs: list[ComparedRun]) -> tuple[dict[str, dict], set[str], list[str]]:
    """Each run's logged numbers in one request; the runs whose list may be short; and why, in words. A run with too
    many metrics is refused by name: the others are read again without it, one more request for each such run."""
    found: dict[str, dict[_Identity, _Number]] = {run.id: {} for run in runs}
    labels = {run.id: run.label for run in runs}
    unread, notes, answer = set(), [], {}
    while asked := [run.id for run in runs if run.id not in unread]:
        try:
            answer = client.latest_scalars(asked) or {}
            break
        except errors.RosError as error:
            if error.status is None or not (error.status == _TOO_MANY or error.status >= 500):
                raise
            wide = error.series_limit_run if isinstance(error, errors.ValidationError) else None
            if wide not in asked:
                return found, set(found), [*notes, f"Logged numbers could not be read: {error}"]
            unread.add(wide)
            notes.append(f"{labels[wide]} has too many metrics to list: its logged numbers were not read.")
    for problem in answer.get("errors") or []:
        unread.add(str(problem.get("run_id")))
        notes.append(f"{labels.get(str(problem.get('run_id')), 'A run')}'s logged numbers could not all be read: "
                     f"{problem.get('message') or problem.get('code') or 'no reason given'}")
    for row in answer.get("scalars") or []:
        run_id = str(row.get("run_id"))
        if run_id not in found or row.get("kind") == _HARDWARE_KIND:
            continue
        if (row.get("read_provenance") or {}).get("coverage") == "partial" and run_id not in unread:
            unread.add(run_id)
            notes.append(f"{labels[run_id]}'s list of logged numbers is not complete.")
        kind = row.get("kind") or _DEFAULT_KIND
        value = row.get("last_value")
        words = None if value is not None else NOT_A_NUMBER if row.get("point_count") else NOT_READ
        identity = (kind, str(row.get("key")), json.dumps(row.get("dimensions") or {}, sort_keys=True))
        detail = None if kind == _DEFAULT_KIND else f"{kind} metric"
        found[run_id][identity] = _Number(_get_series_name(row), detail, value, words)
    return found, unread, notes


def _get_series_name(row: dict[str, Any]) -> str:
    """`loss`, or `loss{rank=0}` for one variant of it (a text value in quotes, so 0 is not "0")."""
    dimensions, key = row.get("dimensions") or {}, str(row.get("key"))
    key = quote_key(key) if "{" in key or '"' in key else key
    parts = ", ".join(f"{name if _PLAIN_KEY.fullmatch(name) else quote_key(name)}="
                      f"{json.dumps(dimensions[name], sort_keys=True, ensure_ascii=False)}" for name in sorted(dimensions))
    return f"{key}{{{parts}}}" if parts else key


def _list_saved(run: ComparedRun) -> dict[_Identity, _Number]:
    """The numbers of the run's saved results; its text results and Probe's own closing facts are not numbers."""
    summary = run.fields.get("summary_metrics") or run.fields.get("summary") or {}
    found: dict[_Identity, _Number] = {}
    waiting: list[tuple[_Identity, Any]] = [((str(key),), value) for key, value in summary.items() if key != FINISH_KEY]
    while waiting:
        path, value = waiting.pop()
        name = render_path(path)
        if isinstance(value, dict):
            waiting += [((*path, str(key)), item) for key, item in value.items()]
        elif isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
            found[path] = _Number(name, SAVED_RESULT, value)
        elif isinstance(value, float) or str(value).lower() in ("nan", "inf", "-inf", "infinity", "-infinity"):
            found[path] = _Number(name, SAVED_RESULT, words=NOT_A_NUMBER)
    return found


def _build_rows(runs: list[ComparedRun], found: dict[str, dict[_Identity, _Number]], unread: set[str],
                absent: str) -> dict[_Identity, ComparedRow]:
    rows = {}
    for identity, known in {key: number for numbers in found.values() for key, number in numbers.items()}.items():
        cells = [found[run.id].get(identity) or _Number(known.name, words=NOT_READ if run.id in unread else absent)
                 for run in runs]
        missing = {run.label: cell.words for run, cell in zip(runs, cells) if cell.words}
        rows[identity] = ComparedRow(known.name, [cell.value for cell in cells], missing, _find_same(cells), known.detail)
    return rows


def _find_same(cells: list[_Number]) -> bool | None:
    known = [cell for cell in cells if cell.words != NOT_READ]
    if not is_all_same([cell.answer for cell in known]):
        return False
    return True if len(known) == len(cells) else None


def _is_repeat(saved: ComparedRow, logged: ComparedRow | None) -> bool:
    """Whether every saved result is the metric's own last value, so a second row would say nothing new."""
    return logged is not None and all(
        mine is None or mine == theirs for mine, theirs in zip(saved.values, logged.values)
    ) and NOT_A_NUMBER not in saved.missing.values()
