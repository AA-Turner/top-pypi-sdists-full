"""`status_label` beside `status`: the dashboard's word for a run's or an experiment's stored status, from the
contract's own lists. `status` stays as stored: scripts filter on it."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ....generated.experiment_status import get_experiment_status_word
from ....generated.run_status import RUN_STATUS_GROUP_WORDS, RunStatusGroup, count_run_groups, get_run_status_word
from ..search_contract import EntityType

#: The server's own name for the word, on plans and decisions.
STATUS_LABEL_FIELD = "status_label"
_STATUS_FIELD = "status"
_WAITING_FIELD = "waiting_again_since"
_SILENCE_FIELD = "silence_reason"
#: An experiment's runs that went quiet, per reason.
_QUIET_COUNTS_FIELD = "quiet_counts"
#: A listing's runs per stored status, and per `status_label`'s word.
_STATUS_COUNTS_FIELD = "by_status"
_LABEL_COUNTS_FIELD = "by_status_label"
#: The run fields its label is made from.
LABEL_SOURCE_FIELDS = frozenset({_STATUS_FIELD, _WAITING_FIELD, _SILENCE_FIELD})
#: Where an answer holds runs and experiments. No other key is looked into: a config may hold a `status` of its own.
_KINDS_BY_KEY = {
    "run": EntityType.RUN,
    "runs": EntityType.RUN,
    "children": EntityType.RUN,
    "ancestors": EntityType.RUN,
    "descendants": EntityType.RUN,
    "writer": EntityType.RUN,
    "experiment": EntityType.EXPERIMENT,
    "experiments": EntityType.EXPERIMENT,
}
_ROWS_KEY = "items"


def get_run_label(run: Mapping[str, Any]) -> str:
    """The word for one run, as the dashboard says it: "Waiting again" while a release's job of it waits, and never
    "Failed" for one that went quiet."""
    return get_run_status_word(
        str(run.get(_STATUS_FIELD) or ""), is_waiting_again=bool(run.get(_WAITING_FIELD)), silence_reason=run.get(_SILENCE_FIELD))


def add_status_labels(answer: Any, kind: str | None = None) -> Any:
    """`answer` with `status_label` after each run's and experiment's `status`; `kind` says what `answer` itself, or
    each of its rows, is. A label the server sent stays; a row without a status gets none."""
    if isinstance(answer, list):
        return [add_status_labels(row, kind) for row in answer]
    if not isinstance(answer, dict):
        return answer
    labelled: dict[str, Any] = {}
    for key, value in answer.items():
        labelled[key] = value
        held = kind if key == _ROWS_KEY else _KINDS_BY_KEY.get(key)
        if held and isinstance(value, (dict, list)):
            labelled[key] = add_status_labels(value, held)
        elif key == _STATUS_FIELD and value and STATUS_LABEL_FIELD not in answer:
            if kind == EntityType.RUN:
                labelled[STATUS_LABEL_FIELD] = get_run_label(answer)
            elif kind == EntityType.EXPERIMENT:
                labelled[STATUS_LABEL_FIELD] = get_experiment_status_word(str(value), answer.get(_QUIET_COUNTS_FIELD))
    return labelled


def add_total_labels(totals: Mapping[str, Any]) -> dict[str, Any]:
    """A listing's totals. When some of its runs went quiet, also how many read each word, so nobody counts them as failed
    by `by_status`; a preempted run is under "Stopped", as in the dashboard's filter."""
    quiet = totals.get(_QUIET_COUNTS_FIELD)
    if not quiet:
        return {key: value for key, value in totals.items() if key != _QUIET_COUNTS_FIELD}
    groups = count_run_groups(totals.get(_STATUS_COUNTS_FIELD) or {}, quiet)
    return {**totals, _LABEL_COUNTS_FIELD: {_get_group_word(group): count for group, count in groups.items()}}


def _get_group_word(group: str) -> str:
    """A newer server's status is a group of its own, and reads as stored."""
    return RUN_STATUS_GROUP_WORDS[RunStatusGroup(group)] if group in set(RunStatusGroup) else group


def add_provenance_labels(answer: Mapping[str, Any]) -> dict[str, Any]:
    """A provenance walk with its runs labelled: the graph's `nodes` of type run, and the run of each of its `steps`."""
    labelled = dict(answer)
    if answer.get("nodes"):
        labelled["nodes"] = [add_status_labels(node, node.get("type")) for node in answer["nodes"]]
    if answer.get("steps"):
        labelled["steps"] = [add_status_labels(step) for step in answer["steps"]]
    return labelled


def add_queue_labels(queue: dict[str, Any]) -> dict[str, Any]:
    """The job queue's answer with each job's run labelled. "Waiting again" is said on the job there, not on its run."""
    jobs = [{**job, "run": {**job["run"], STATUS_LABEL_FIELD: get_run_label({_WAITING_FIELD: job.get(_WAITING_FIELD), **job["run"]})}}
            if isinstance(job.get("run"), dict) and job["run"].get(_STATUS_FIELD) else job for job in queue.get("jobs") or []]
    return {**queue, "jobs": jobs} if jobs else queue
