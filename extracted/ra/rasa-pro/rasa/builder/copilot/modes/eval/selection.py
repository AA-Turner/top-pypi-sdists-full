"""Which scenarios an evaluation runs: all, the ones named, or the last failures.

The chat tool and the click both start evaluations through
``start_evaluation``, so the selection is checked here once, before any job
starts, and each refusal names what it refused.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Optional

from pydantic import BaseModel, ConfigDict

from rasa.builder.copilot.mcp_server.constants import (
    EXPERIMENT_TIMESTAMP_FORMAT,
    REMOTE_EVAL_MAX_SCENARIOS,
)
from rasa.builder.copilot.pydantic_ai.actions import ActionRefused
from rasa.builder.eval_batches import LastBatchFailures, last_batch_failures
from rasa.builder.eval_scenarios import list_eval_scenarios
from rasa.builder.models import EvalScenarioInfo

_SHOWN_PATH_LENGTH = 200


class ScenarioSelection(BaseModel):
    """The scenarios an evaluation runs, and a note for its started row."""

    model_config = ConfigDict(frozen=True)

    paths: list[str]
    note: Optional[str] = None


def select_scenarios(
    project_path: Path,
    scenario_paths: Optional[list[str]],
    failed_last_run: bool,
) -> Optional[ScenarioSelection]:
    """Return the checked selection, or ``None`` to run every scenario.

    An empty *scenario_paths* next to *failed_last_run* counts as not given,
    since models often fill in an empty list.

    Raises:
        ActionRefused: 409 when both arguments are given, the selection is
            empty or has more than the remote evaluation limit, a path is not
            a listed scenario or its file has errors, two files share a
            name, or a failed scenario of an older batch matches no single
            file.
    """
    if failed_last_run and scenario_paths == []:
        scenario_paths = None
    if scenario_paths is not None and failed_last_run:
        raise ActionRefused(
            "selection_conflict",
            "Pass either the scenario paths or the failed scenarios of the last "
            "evaluation, not both.",
        )
    if not failed_last_run and scenario_paths is None:
        return None
    listing = list_eval_scenarios(project_path).scenarios
    if scenario_paths is not None:
        paths = _checked_paths(listing, scenario_paths)
        return ScenarioSelection(paths=paths, note=_selected_note(len(paths)))
    failures = last_batch_failures(project_path)
    if failures is None:
        raise ActionRefused(
            "selection_empty",
            "No evaluation has finished on this branch yet, so no scenario failed "
            "last time.",
        )
    paths = _checked_paths(listing, _failed_paths(listing, failures))
    return ScenarioSelection(paths=paths, note=_failed_note(len(paths), failures))


def runnable_paths(
    project_path: Path, scenario_paths: Optional[list[str]]
) -> Optional[list[str]]:
    """Return the *scenario_paths* that still name a scenario without errors.

    ``None`` stands for every scenario.
    """
    if scenario_paths is None:
        return None
    runnable = {
        info.path
        for info in list_eval_scenarios(project_path).scenarios
        if info.error is None
    }
    return [path for path in scenario_paths if path in runnable]


def _failed_paths(
    listing: list[EvalScenarioInfo], failures: LastBatchFailures
) -> list[str]:
    """Return the failed scenarios' paths, matching older batches by file name."""
    if not failures.scenarios:
        raise ActionRefused(
            "selection_empty",
            "No scenario failed in the evaluation from "
            f"{_batch_label(failures.batch_id)}.",
        )
    paths: list[str] = []
    unmatched: list[str] = []
    for scenario in failures.scenarios:
        if scenario.path is not None:
            paths.append(scenario.path)
            continue
        matches = [info.path for info in listing if info.slug == scenario.slug]
        if len(matches) == 1:
            paths.append(matches[0])
        else:
            unmatched.append(scenario.slug)
    if unmatched:
        raise ActionRefused(
            "unknown_scenarios",
            "These scenarios failed in the evaluation from "
            f"{_batch_label(failures.batch_id)}, but no single scenario file "
            f"matches their name: {_shown(unmatched)}.",
        )
    return paths


def _checked_paths(listing: list[EvalScenarioInfo], paths: list[str]) -> list[str]:
    """Return *paths* without repeats, or refuse a selection that cannot run."""
    unique = list(dict.fromkeys(paths))
    if not unique:
        raise ActionRefused("selection_empty", "No scenario was selected.")
    if len(unique) > REMOTE_EVAL_MAX_SCENARIOS:
        raise ActionRefused(
            "too_many_scenarios",
            f"An evaluation runs at most {REMOTE_EVAL_MAX_SCENARIOS} scenarios, "
            f"and {len(unique)} were selected.",
        )
    by_path = {info.path: info for info in listing}
    unknown = [path for path in unique if path not in by_path]
    if unknown:
        raise ActionRefused(
            "unknown_scenarios", f"No scenario file at {_shown(unknown)}."
        )
    broken = [path for path in unique if by_path[path].error is not None]
    if broken:
        raise ActionRefused(
            "broken_scenarios",
            f"These scenario files have errors: {_shown(broken)}.",
        )
    # `evaluate_agent` keys results on the file name, case ignored, and
    # refuses two files that share one.
    by_name: defaultdict[str, list[str]] = defaultdict(list)
    for path in unique:
        by_name[PurePosixPath(path).stem.casefold()].append(path)
    shared = [" and ".join(group) for group in by_name.values() if len(group) > 1]
    if shared:
        raise ActionRefused(
            "duplicate_scenario_names",
            "These scenario files share a file name, so their results would "
            f"overwrite each other: {'; '.join(shared)}.",
        )
    return unique


def _shown(paths: list[str]) -> str:
    """Return *paths* joined for a refusal, each cut to `_SHOWN_PATH_LENGTH`."""
    return ", ".join(
        path if len(path) <= _SHOWN_PATH_LENGTH else f"{path[:_SHOWN_PATH_LENGTH]}…"
        for path in paths
    )


def _selected_note(count: int) -> str:
    scenarios = (
        "the selected scenario" if count == 1 else f"the {count} selected scenarios"
    )
    return f"It runs {scenarios}."


def _failed_note(count: int, failures: LastBatchFailures) -> str:
    scenarios = "the scenario" if count == 1 else f"the {count} scenarios"
    return (
        f"It runs {scenarios} that failed in the evaluation from "
        f"{_batch_label(failures.batch_id)}."
    )


def _batch_label(batch_id: str) -> str:
    """Return a batch's start time as "5 Dec, 14:02 UTC", or its id if not a date."""
    try:
        started = datetime.strptime(batch_id, EXPERIMENT_TIMESTAMP_FORMAT)
    except ValueError:
        return batch_id
    return f"{started.day} {started:%b}, {started:%H:%M} UTC"
