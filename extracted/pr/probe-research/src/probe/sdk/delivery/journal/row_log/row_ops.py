"""What a landed op says of the rows in it, and taking it apart when Probe refuses it because of one of them."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from probe.foundation.durable.durable import SYNC_FULL, write_text_atomic

#: On a landed op: {"points": [[points of a row, how many rows in a row hold that many], ...], "files": {row file:
#: [start, end]}}. A drain that does not know it sends the op as any other.
ROWS_KEY = "rows"
#: On an op taken off another one: that one's op id, and which piece this is.
SPLIT_FROM_KEY = "split_from"
SPLIT_NUMBER_KEY = "split_number"
#: Whose write a piece is, for the home copy. Not `producer_id`: that number is the first op's, counted once.
SPLIT_PRODUCER_KEY = "split_producer"
#: On the error of an op whose later rows wait as an op of their own: its run's line stops for the pass.
HAS_ROWS_BEHIND = "has_rows_behind"
#: Requests spent on finding refused rows in one op before the rest waits for the next pass.
MAX_REQUESTS = 64


def pack_row_points(counts: list[int]) -> list[list[int]]:
    packed: list[list[int]] = []
    for count in counts:
        if packed and packed[-1][0] == count:
            packed[-1][1] += 1
        else:
            packed.append([count, 1])
    return packed


def get_row_points(op: dict) -> list[int]:
    """How many points each row of ``op`` holds; [] for an op of no rows, or one whose points say otherwise."""
    try:
        counts = [int(points) for points, repeat in op[ROWS_KEY]["points"] for _ in range(int(repeat))]
        return counts if sum(counts) == len(op["body"]["points"]) else []
    except (KeyError, TypeError, ValueError):
        return []


def get_row_files(op: dict) -> dict[str, list[int]]:
    """{row file: [start, end]} of the rows in ``op``."""
    rows = op.get(ROWS_KEY)
    files = rows.get("files") if isinstance(rows, dict) else None
    return files if isinstance(files, dict) else {}


def get_origin(op: dict) -> str | None:
    """The op ``op`` was split from, itself for one that never was: every piece of an op names the same one."""
    return op.get(SPLIT_FROM_KEY) or op.get("op_id")


def get_row_ends(ops: Iterable[dict]) -> dict[str, int]:
    """Row file -> how far into it the rows of ``ops`` reach, the furthest of them."""
    ends: dict[str, int] = {}
    for op in ops:
        for name, (_start, end) in get_row_files(op).items():
            ends[name] = max(end, ends.get(name, 0))
    return ends


def holds_rows_before(op: dict, ends: dict[str, int]) -> bool:
    """Whether ``op`` holds a row that starts before its file's position in ``ends``."""
    return any(start < ends.get(name, 0) for name, (start, _end) in get_row_files(op).items())


def deliver_op(execute: Callable, journal: Any, client: Any, path: Path, op: dict, run_ids: dict) -> Any:
    """``execute(journal, client, path, op, run_ids)``; an op of several rows refused for what one of them could cause
    is sent row by row where it must (`send_rows_apart`)."""
    from probe.sdk.delivery.ops.classify import classify
    from probe.sdk.delivery.outbox.drain.coalesce import _merged_failure

    def is_one_rows_fault(exc: Exception) -> bool:
        return _merged_failure(exc) == "split"

    try:
        return execute(journal, client, path, op, run_ids)
    except Exception as exc:  # noqa: BLE001 -- raised again unless one row may be the cause
        if len(get_row_points(op)) < 2 or not is_one_rows_fault(exc):
            raise
        return send_rows_apart(
            path, op, send=lambda some: execute(journal, client, path, some, run_ids),
            is_one_rows_fault=is_one_rows_fault, is_final=lambda one: classify(one) in ("permanent", "idempotent"),
        )


def send_rows_apart(
    path: Path, op: dict, *, send: Callable[[dict], Any],
    is_one_rows_fault: Callable[[Exception], bool], is_final: Callable[[Exception], bool],
) -> Any:
    """Send the refused ``op`` in halves, down to the rows that are refused alone. All sent: the last answer. Else it
    raises a refused row's error with ``op`` (and its file) holding only the refused rows, so only they fail; rows not
    tried yet wait behind it as an op of their own (`HAS_ROWS_BEHIND`). ``is_final``: whether that error is for good; a
    row failing otherwise ends the sending there, as it would alone."""
    rows = _cut_rows(op)
    refused: list[list] = []
    first_refusal: Exception | None = None
    failure: Exception | None = None
    is_row_alone = False
    requests = 0
    answer = None
    # Ranges still to send, first last. The whole op was just refused.
    middle = len(rows) // 2
    todo = [(middle, len(rows)), (0, middle)]
    while todo:
        if first_refusal is not None and requests >= MAX_REQUESTS:
            break
        start, end = todo[-1]
        requests += 1
        try:
            answer = send(_take_rows(op, rows[start:end]))
        except Exception as exc:  # noqa: BLE001 -- the caller settles what is raised at the end
            if not is_one_rows_fault(exc):
                failure = exc
                break
            todo.pop()
            if end - start > 1:
                middle = (start + end) // 2
                todo += [(middle, end), (start, middle)]
            elif is_final(exc):
                refused.append(rows[start])
                first_refusal = first_refusal or exc
            else:
                failure, is_row_alone = exc, True
                todo.append((start, end))
                break
        else:
            todo.pop()
    if not todo and first_refusal is None:
        return answer
    rest = [row for start, end in reversed(todo) for row in rows[start:end]]
    if first_refusal is not None:
        kept, behind, error = refused, rest, first_refusal
    else:
        kept, behind, error = (rest[:1], rest[1:], failure) if is_row_alone else (rest, [], failure)
    assert error is not None
    if behind:
        _save_behind(path, op, behind)
        setattr(error, HAS_ROWS_BEHIND, True)
    op.update(_take_rows(op, kept))
    _save_op(path, op)
    raise error  # never `from`: its own cause says whether Probe may have it (`outcome_unknown`)


def _cut_rows(op: dict) -> list[list]:
    points, start, rows = op["body"]["points"], 0, []
    for count in get_row_points(op):
        rows.append(points[start: start + count])
        start += count
    return [row for row in rows if row]


def _take_rows(op: dict, rows: list[list]) -> dict:
    return {**op, "body": {**op["body"], "points": [point for row in rows for point in row]},
            ROWS_KEY: {**op[ROWS_KEY], "points": pack_row_points([len(row) for row in rows])}}


def _save_behind(path: Path, op: dict, rows: list[list]) -> None:
    """``rows`` as an op right behind ``op``: written first, so a crash in between sends them twice, never not at all.
    Never over an earlier piece still here."""
    origin, number = get_origin(op), int(op.get(SPLIT_NUMBER_KEY) or 0)
    line = path.name[: -len(".json") - len(op["op_id"])]
    while True:
        number += 1
        op_id = f"{origin}_{number:04d}"
        name = f"{line}{op_id}.json"
        if not any((path.parent.parent / folder / name).exists() for folder in ("ops", "failed", "held")):
            break
    behind = {**_take_rows(op, rows), "op_id": op_id, SPLIT_FROM_KEY: origin, SPLIT_NUMBER_KEY: number,
              "queue_filename": name, "attempts": 0, "last_error": None}
    if op.get("producer_id"):
        behind[SPLIT_PRODUCER_KEY] = op["producer_id"]
    for own in ("producer_id", "producer_sequence", "first_sent_at"):
        behind.pop(own, None)
    _save_op(path.with_name(name), behind)


def _save_op(path: Path, op: dict) -> None:
    write_text_atomic(path, json.dumps(op, separators=(",", ":")) + "\n", mode=0o600, sync=SYNC_FULL)
