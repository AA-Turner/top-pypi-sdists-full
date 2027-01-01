"""List an agent project's eval batches and return one batch's run files.

A batch is one folder under `eval/results/`, named after the time it started,
as `evaluate_agent` writes it. Files are returned as they are on disk; Studio
parses them and joins runs to the summary on `scenario_slug`. Runs that have
started but have no result file yet are returned separately, from their
`run_<N>.started.json` markers. The newest finished batch also says which
scenarios failed, so an evaluation can run those again.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import structlog
from pydantic import BaseModel, ValidationError

from rasa.builder.copilot.mcp_server.tools.artifact_writer import (
    BatchStartFile,
    ScenarioSummaryEntry,
    parse_summary_entries,
    run_started_marker_path,
    write_file_atomically,
)
from rasa.builder.exceptions import EvalBatchNotFoundError
from rasa.builder.models import (
    EvalBatch,
    EvalBatchListResponse,
    EvalBatchResponse,
    EvalBatchStartedRun,
)
from rasa.builder.project_generator.project_utils import is_restricted_path
from rasa.e2e_test.constants import EVAL_BATCH_ID_PATTERN, EVAL_CONFTEST_DIR

structlogger = structlog.get_logger()

EVAL_RESULTS_DIR = f"{EVAL_CONFTEST_DIR}/results"
_SUMMARY_FILENAME = "summary.json"
_START_FILENAME = "start.json"
_RUN_FILE_PATTERN = re.compile(r"run_([1-9][0-9]*)\.json")


def list_eval_batches(project_folder: Path) -> EvalBatchListResponse:
    """List every batch under `eval/results/` with its `start.json` and `summary.json`.

    Args:
        project_folder: The agent project folder (parent of `eval/`).

    Returns:
        One entry per batch folder, newest first.
    """
    batches: List[EvalBatch] = []
    # Batch folders are named `%Y-%m-%d_%H-%M-%S`, so the names sort
    # chronologically.
    for batch_dir in sorted(_batch_dirs(project_folder), reverse=True):
        updated_at = _updated_at(project_folder, batch_dir)
        if updated_at is None:
            continue
        batches.append(
            EvalBatch(
                id=batch_dir.name,
                summary=_read_batch_file(project_folder, batch_dir / _SUMMARY_FILENAME),
                start=_read_batch_file(project_folder, batch_dir / _START_FILENAME),
                updated_at=updated_at,
            )
        )
    return EvalBatchListResponse(batches)


def get_eval_batch(project_folder: Path, batch_id: str) -> EvalBatchResponse:
    """Return one batch's run files and the runs that are still in progress.

    With a `start.json`, each run it plans is read by its exact path: the
    `run_<N>.started.json` marker first, then `run_<N>.json`. The run file is
    written before the marker is removed, so a finished run always shows one
    of the two, which a folder listing cannot promise. A batch without a
    readable `start.json` falls back to listing its run files and has no
    in-progress runs.

    Args:
        project_folder: The agent project folder (parent of `eval/`).
        batch_id: Name of the batch folder.

    Returns:
        The batch's run files and its in-progress runs, each sorted by
        scenario slug and run index.

    Raises:
        EvalBatchNotFoundError: If the agent has no batch named `batch_id`.
    """
    # Matching against the listed folders, rather than joining `batch_id` onto
    # a path, keeps a crafted id from reaching outside `eval/results/`.
    batch_dir = next(
        (folder for folder in _batch_dirs(project_folder) if folder.name == batch_id),
        None,
    )
    if batch_dir is None:
        raise EvalBatchNotFoundError(f"No eval batch named '{batch_id}'.")

    start = _read_start_file(project_folder, batch_dir)
    if start is None:
        runs = [
            run
            for _, file in sorted(_run_files(project_folder, batch_dir))
            if (run := _read_json(file)) is not None
        ]
        return EvalBatchResponse(runs=runs, started=[])
    runs, started = _read_planned_runs(project_folder, batch_dir.name, start)
    return EvalBatchResponse(runs=runs, started=started)


class FailedScenario(BaseModel):
    """A scenario that failed in a batch, and its path if `start.json` has it."""

    slug: str
    path: Optional[str]


class LastBatchFailures(BaseModel):
    """The scenarios that failed in the newest batch with a summary."""

    batch_id: str
    scenarios: List[FailedScenario]


def last_batch_failures(project_folder: Path) -> Optional[LastBatchFailures]:
    """Return the scenarios that failed in the newest batch with a summary.

    A batch that is running or crashed has no summary, so it is skipped. A
    scenario failed when fewer runs passed than ran; errored runs count as
    failed. Batches written before `start.json` recorded paths, or without
    one, give no path. A batch split across several `evaluate_agent` calls
    has a summary after its first call, so it looks finished early; the
    evaluator always runs a batch in one call.

    Returns:
        The batch and its failed scenarios, `None` when no batch has a
        readable summary.
    """
    for batch_dir in sorted(_batch_dirs(project_folder), reverse=True):
        entries = _read_summary_entries(project_folder, batch_dir)
        if entries is None:
            continue
        start = _read_start_file(project_folder, batch_dir)
        paths = (
            {}
            if start is None
            else {
                scenario.scenario_slug: scenario.scenario_path
                for scenario in start.scenarios
            }
        )
        return LastBatchFailures(
            batch_id=batch_dir.name,
            scenarios=[
                FailedScenario(
                    slug=entry.scenario_slug, path=paths.get(entry.scenario_slug)
                )
                for entry in entries
                if entry.runs_passed < entry.runs_total
            ],
        )
    return None


def batch_scenario_paths(project_folder: Path, batch_id: str) -> Dict[str, str]:
    """Return the path of each scenario a batch ran, by slug, from `start.json`.

    Scenarios without a recorded path are left out, and the result is empty
    when the batch or its `start.json` is missing or unreadable.
    """
    batch_dir = next(
        (folder for folder in _batch_dirs(project_folder) if folder.name == batch_id),
        None,
    )
    start = None if batch_dir is None else _read_start_file(project_folder, batch_dir)
    if start is None:
        return {}
    return {
        scenario.scenario_slug: scenario.scenario_path
        for scenario in start.scenarios
        if scenario.scenario_path is not None
    }


def repoint_batch_scenarios(
    project_folder: Path, batch_id: str, moved: Dict[str, str]
) -> None:
    """Point a batch's `start.json` entries at the paths their files moved to.

    Runs and results stay keyed by slug, so only the paths change. Nothing is
    written when the batch or its `start.json` is missing or unreadable, or
    when no entry names a moved file.

    Raises:
        OSError: When `start.json` cannot be written.
    """
    batch_dir = next(
        (folder for folder in _batch_dirs(project_folder) if folder.name == batch_id),
        None,
    )
    start = None if batch_dir is None else _read_start_file(project_folder, batch_dir)
    if batch_dir is None or start is None:
        return
    scenarios = [
        scenario.model_copy(update={"scenario_path": moved[scenario.scenario_path]})
        if scenario.scenario_path in moved
        else scenario
        for scenario in start.scenarios
    ]
    if scenarios == start.scenarios:
        return
    write_file_atomically(
        batch_dir / _START_FILENAME,
        json.dumps(
            start.model_copy(update={"scenarios": scenarios}).model_dump(), indent=2
        ),
    )


def _read_summary_entries(
    project_folder: Path, batch_dir: Path
) -> Optional[List[ScenarioSummaryEntry]]:
    """Return the batch's `summary.json` entries, `None` if missing or malformed."""
    content = _read_batch_file(project_folder, batch_dir / _SUMMARY_FILENAME)
    if content is None:
        return None
    try:
        return parse_summary_entries(content)
    except Exception:
        structlogger.warning(
            "eval_batches.malformed_summary_file", batch=batch_dir.name
        )
        return None


def _read_start_file(project_folder: Path, batch_dir: Path) -> Optional[BatchStartFile]:
    """Return the batch's parsed `start.json`, `None` if missing or malformed."""
    content = _read_batch_file(project_folder, batch_dir / _START_FILENAME)
    if content is None:
        return None
    try:
        return BatchStartFile.model_validate(content)
    except ValidationError:
        structlogger.warning("eval_batches.malformed_start_file", batch=batch_dir.name)
        return None


def _read_planned_runs(
    project_folder: Path, batch_id: str, start: BatchStartFile
) -> Tuple[List[Any], List[EvalBatchStartedRun]]:
    """Read the runs `start.json` plans by exact path, marker before run file.

    Args:
        project_folder: The agent project folder (parent of `eval/`).
        batch_id: Name of the batch folder.
        start: The batch's parsed `start.json`.

    Returns:
        The run files that exist, and the runs that have a marker but no run
        file, each sorted by scenario slug and run index. A run with neither
        has not started and is in neither list.
    """
    runs: List[Any] = []
    started: List[EvalBatchStartedRun] = []
    for slug in sorted({scenario.scenario_slug for scenario in start.scenarios}):
        scenario_dir = _planned_scenario_dir(project_folder, batch_id, slug)
        if scenario_dir is None:
            continue
        for run_index in range(1, start.run_count + 1):
            marker = _read_batch_file(
                project_folder, scenario_dir / f"run_{run_index}.started.json"
            )
            run = _read_batch_file(
                project_folder, scenario_dir / f"run_{run_index}.json"
            )
            if run is not None:
                runs.append(run)
            elif isinstance(marker, dict) and isinstance(marker.get("started_at"), str):
                started.append(
                    EvalBatchStartedRun(
                        scenario_slug=slug,
                        run_index=run_index,
                        started_at=marker["started_at"],
                    )
                )
    return runs, started


def _planned_scenario_dir(
    project_folder: Path, batch_id: str, slug: str
) -> Optional[Path]:
    """Return a scenario's folder in a batch, `None` if it must not be read.

    The slug comes from `start.json`, so it is skipped when it is not a safe
    path component, or when its folder is a symlink or restricted, the same
    as for the folders `_run_files` lists.
    """
    try:
        scenario_dir = run_started_marker_path(project_folder, batch_id, slug, 1).parent
    except ValueError:
        structlogger.warning("eval_batches.unsafe_scenario_slug", batch=batch_id)
        return None
    if not _is_real_dir(scenario_dir) or is_restricted_path(
        project_folder, scenario_dir
    ):
        return None
    return scenario_dir


def _batch_dirs(project_folder: Path) -> Iterator[Path]:
    results_root = project_folder / EVAL_RESULTS_DIR
    if not results_root.is_dir() or not _is_inside_project(project_folder):
        return
    for folder in results_root.iterdir():
        if (
            EVAL_BATCH_ID_PATTERN.fullmatch(folder.name)
            and _is_real_dir(folder)
            and not is_restricted_path(project_folder, folder)
        ):
            yield folder


def _is_inside_project(project_folder: Path) -> bool:
    """Return whether `eval/results/` is reached without following a symlink."""
    try:
        return (project_folder / EVAL_RESULTS_DIR).resolve() == (
            project_folder.resolve() / EVAL_RESULTS_DIR
        )
    except (OSError, RuntimeError):
        return False


def _run_files(
    project_folder: Path, batch_dir: Path
) -> Iterator[Tuple[Tuple[str, int], Path]]:
    """Yield each run file of a batch keyed by (scenario slug, run index)."""
    for scenario_dir in batch_dir.iterdir():
        if not _is_real_dir(scenario_dir) or is_restricted_path(
            project_folder, scenario_dir
        ):
            continue
        for file in scenario_dir.iterdir():
            match = _RUN_FILE_PATTERN.fullmatch(file.name)
            if match and _is_real_file(file):
                yield (scenario_dir.name, int(match.group(1))), file


# `is_dir()` and `is_file()` follow symlinks, so a link under `eval/results/`
# could otherwise expose files from outside the project.
def _is_real_dir(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink()


def _is_real_file(path: Path) -> bool:
    return path.is_file() and not path.is_symlink()


def _read_batch_file(project_folder: Path, file: Path) -> Optional[Any]:
    """Return the parsed contents of a batch-level file, `None` if not readable."""
    if not _is_real_file(file) or is_restricted_path(project_folder, file):
        return None
    return _read_json(file)


def _read_json(file: Path) -> Optional[Any]:
    """Return the parsed contents of `file`, or `None` if missing or invalid."""
    try:
        return json.loads(file.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        # Result files are written atomically, but files from older versions
        # were not, and a file can be edited by hand, so skip what does not parse.
        structlogger.warning("eval_batches.unreadable_json_file", file=file.name)
        return None


def _updated_at(project_folder: Path, batch_dir: Path) -> Optional[str]:
    """Return when a visible file of the batch last changed, in ISO 8601 UTC.

    Files and batches can be removed while they are listed, so a file that is
    gone is skipped, and `None` is returned if the batch folder itself is gone.
    """
    try:
        latest = batch_dir.stat().st_mtime
    except OSError:
        return None
    for file in batch_dir.rglob("*"):
        if not _is_real_file(file) or is_restricted_path(project_folder, file):
            continue
        try:
            latest = max(latest, file.stat().st_mtime)
        except OSError:
            continue
    return datetime.fromtimestamp(latest, tz=timezone.utc).isoformat()
