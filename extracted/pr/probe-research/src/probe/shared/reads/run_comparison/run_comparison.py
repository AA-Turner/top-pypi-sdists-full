"""compare_runs(): what differs between two or more runs. One read per run (its reproduce record) and one for all their
numbers, so 10 runs cost 11 requests; each run with too many metrics to list costs one more."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import quote

from ....sdk import errors
from .compared import ComparedRow, ComparedRun, RunsNotComparable
from .data_versions import compare_data
from .final_numbers import compare_numbers
from .run_code import CodeComparison, compare_code
from .settings import SettingsComparison, compare_settings

MAX_RUNS = 10


@dataclass(frozen=True)
class RunComparison:
    """Every row's `values` are in the order of `runs`."""

    runs: list[ComparedRun]
    settings: SettingsComparison
    numbers: list[ComparedRow]
    data: list[ComparedRow]
    code: CodeComparison
    #: What was missing or could not be read, one plain sentence each.
    notes: list[str]

    def to_dict(self) -> dict[str, Any]:
        runs = [{"id": run.id, "slug": run.fields.get("slug"), "name": run.name, "status": run.status,
                 "status_label": run.status_label, "silence_reason": run.fields.get("silence_reason")} for run in self.runs]
        return {"runs": runs, "settings": asdict(self.settings), "numbers": [asdict(row) for row in self.numbers],
                "data": [asdict(row) for row in self.data], "code": asdict(self.code), "notes": self.notes}


def compare_runs(client: Any, refs: list[str]) -> RunComparison:
    """Compare the runs `refs` name (each a petname or id, as `GET /v1/runs/{ref}` takes it). A run the caller cannot
    read raises what reading it alone does, with its name in front."""
    if not 2 <= len(refs) <= MAX_RUNS:
        raise RunsNotComparable(f"name 2 to {MAX_RUNS} runs to compare, not {len(refs)}")
    runs = [_read_run(client, ref) for ref in refs]
    ids = [run.id for run in runs]
    twice = [run.label for run in runs if ids.count(run.id) > 1]
    if twice:
        raise RunsNotComparable(f"{twice[0]} is named twice")
    settings, settings_notes = compare_settings(runs)
    numbers, number_notes = compare_numbers(client, runs)
    data, data_notes = compare_data(runs)
    code, code_notes = compare_code(runs)
    return RunComparison(runs, settings, numbers, data, code, [*settings_notes, *number_notes, *data_notes, *code_notes])


def _read_run(client: Any, ref: str) -> ComparedRun:
    try:
        return ComparedRun.from_record(client.run_reproduce(quote(ref, safe="")))
    except errors.RosError as error:
        error.args = (f"{ref}: {error}",)  # several runs were named: say which one
        raise
