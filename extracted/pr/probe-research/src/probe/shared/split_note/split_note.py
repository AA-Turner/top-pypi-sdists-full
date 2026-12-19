"""An empty samples read that defaulted to train, on a run whose samples are all eval, says how to read eval.

`tasks`, `stats`, `export` and the MCP's `task_list` keep train (app/runs/samples/DESIGN.md); only `list` and
`task_samples` fall back to eval by themselves (EL N12). The CLI and the MCP each add the note in their own words."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from ...sdk import errors


def has_split_or_outcome(items: Iterable[str] | None) -> bool:
    """Whether `where` or `by` items name `split` or `outcome` as the route reads them (comma-separated; a `where`
    item's name is before its first `:` or `=`): such a read left the train default already."""
    names = {re.split(r"[:=]", part, maxsplit=1)[0].strip() for item in items or () for part in item.split(",")}
    return bool({"split", "outcome"} & names)


def has_eval_samples_only(client: Any, run: str) -> bool:
    """Whether the run's default (train) list is empty while it holds eval samples: one row read, since the default
    list answers `split=eval` exactly then (an older server never does). A failed read says no: a hint never fails
    the answer it rides on."""
    try:
        answer = client.list_samples(run, limit=1)
    except errors.RosError:
        return False
    return isinstance(answer, dict) and answer.get("split") == "eval" and bool(answer.get("samples"))


def make_split_note(how: str) -> str:
    """The note; `how` is the surface's words for asking eval (`add --split eval`)."""
    return f"this run's samples are all eval (no train samples): {how}"


def add_split_note(client: Any, run: str, answer: Any, *, rows: str, how: str) -> Any:
    """`answer` plus `split_note` when its `rows` list is there and empty on an eval-only run. Call it only for a first
    page read with no split (nor anything else that widens past train)."""
    if not isinstance(answer, dict) or answer.get(rows) != [] or not has_eval_samples_only(client, run):
        return answer
    return {**answer, "split_note": make_split_note(how)}
