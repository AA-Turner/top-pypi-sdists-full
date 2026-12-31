"""The dashboard's word on each of a run's events that carries a status."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ....generated.run_silence import REOPENED_SILENCE_KEY, STALE_REASON, SilenceReason
from ....generated.run_status import FAILED_RUN_STATUSES
from .status_labels import STATUS_LABEL_FIELD, get_run_label


def has_failed_status(events: Any) -> bool:
    """Whether an event needs the run's own record to be told right."""
    return isinstance(events, list) and any(_get_status(event) in FAILED_RUN_STATUSES for event in events)


def add_event_labels(events: Any, run: Mapping[str, Any]) -> Any:
    """`events`, newest first, with `status_label` in each payload that carries a status. The newest reads as `run` does.
    An older ending reads by the reason its reopening kept; before servers kept one, a close for silence alone reads
    "No data", because the run came back from it. Anything but a list stays as it came."""
    if not isinstance(events, list):
        return events
    labelled: list[Any] = []
    known: Mapping[str, Any] | None = run  # what is known of the next status down the list
    for event in events:
        status = _get_status(event)
        if status is None:
            labelled.append(event)
            continue
        payload = event["payload"]
        if known is run and status != run.get("status"):
            known = None
        guess = {"silence_reason": SilenceReason.UNKNOWN if payload.get("reason") == STALE_REASON else None}
        word = get_run_label({**guess, **(known or {}), "status": status})  # an older server's run has no reason to give
        labelled.append({**event, "payload": {**payload, STATUS_LABEL_FIELD: word}})
        known = {"silence_reason": payload[REOPENED_SILENCE_KEY]} if REOPENED_SILENCE_KEY in payload else None
    return labelled


def _get_status(event: Any) -> str | None:
    payload = event.get("payload") if isinstance(event, Mapping) else None
    status = payload.get("status") if isinstance(payload, Mapping) else None
    return status if isinstance(status, str) and status else None
