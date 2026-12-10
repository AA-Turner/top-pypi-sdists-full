"""Which dataset a queued op registers a version of, or reads as of when it was made (`awaited.stamp_read_after`)."""

from __future__ import annotations

import re
from typing import Any

from .ops import REGISTRATIONS_PATH

#: A run's uses: one waits for the registrations of a moving dataset it names (`awaited.stamp_read_after`).
_USES = re.compile(r"^/v1/runs/[^/]+/uses$")
#: A moving `dataset:` ref by id, not name: any queued registration may make its next version.
ANY_DATASET = "*"
_UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def get_registered_dataset(op: dict) -> str | None:
    """The dataset a queued registration (`POST REGISTRATIONS_PATH`) makes a version of, else None."""
    body = op.get("body")
    if op.get("method") != "POST" or op.get("path") != REGISTRATIONS_PATH or not isinstance(body, dict):
        return None
    name = body.get("name")
    return name if isinstance(name, str) and name else None


def get_read_datasets(op: dict) -> set[str]:
    """The datasets a queued write reads as of when it was made (its `event_at`): the name of each moving `dataset:`
    ref (no version, or `@latest`) in a use's target or mixture, or a registration's `composition` (R23-3);
    `ANY_DATASET` for one named by id. A pinned ref (`@N`) reads nothing as of a time."""
    body = op.get("body")
    if op.get("method") != "POST" or not isinstance(body, dict) or not body.get("event_at"):
        return set()
    if _USES.match(str(op.get("path") or "")):
        mixture = body.get("mixture") if isinstance(body.get("mixture"), list) else []
        targets = [body.get("target"), *(part.get("target") for part in mixture if isinstance(part, dict))]
    elif get_registered_dataset(op) is not None:
        composition = body.get("composition") if isinstance(body.get("composition"), list) else []
        targets = [part.get("target") for part in composition if isinstance(part, dict)]
    else:
        return set()
    return {name for target in targets if (name := _get_moving_dataset(target)) is not None}


def _get_moving_dataset(ref: Any) -> str | None:
    """The dataset a moving `dataset:` ref names (`ANY_DATASET` by id), or None for any other ref."""
    if not isinstance(ref, str):
        return None
    kind, sep, rest = ref.strip().partition(":")
    if kind.strip().lower() != "dataset" or not sep:
        return None
    key, at, selector = rest.partition("@")
    if at and selector.strip().lower() != "latest":
        return None
    key = key.strip()
    return ANY_DATASET if _UUID.fullmatch(key) else key
