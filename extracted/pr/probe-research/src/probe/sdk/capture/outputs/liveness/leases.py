"""What Probe's server knows of the processes that wrote a run: each beats while it lives (`GET /v1/runs/{id}/writers`)."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from probe.generated.api_paths import RUN_WRITERS

from .....foundation.compat.compat import fromisoformat

#: How soon the server is asked about a run again, and the most one look at all of them takes.
ASK_AGAIN_SECONDS = 5.0
LOOK_SECONDS = 3.0
_REQUEST_SECONDS = 2.0
_REQUESTS_AT_ONCE = 16


class LeaseState(str, Enum):
    """The states the server gives (`app/runs/lifecycle/writers`)."""

    BEATING = "beating"
    DRAINING = "draining"
    RELEASED = "released"
    GONE = "gone"
    EXPIRED = "expired"


#: Of a process that is at work, as far as the server can know.
AT_WORK = (LeaseState.BEATING, LeaseState.DRAINING)


@dataclass(frozen=True)
class Lease:
    """One process that wrote a run."""

    session_id: str
    host: str | None
    state: str
    last_beat_at: datetime

    def get_silent_seconds(self) -> float:
        return (datetime.now(timezone.utc) - self.last_beat_at).total_seconds()


@dataclass(frozen=True)
class Answer:
    """``leases`` None: none came. ``can_come_later``: for want of a network (``is_unreachable``), or of an answer."""

    leases: tuple[Lease, ...] | None = None
    is_unreachable: bool = False
    can_come_later: bool = False


class LeaseBook:
    """The answers for many runs, each with the key its own queue keeps."""

    def __init__(self) -> None:
        self._answers: dict[str, tuple[float, Answer]] = {}
        self._transports: dict[str, Any] = {}

    def get(self, run_id: str) -> Answer | None:
        """None: not asked yet."""
        return self._answers[run_id][1] if run_id in self._answers else None

    def ask(self, windows: Iterable[tuple[dict, dict | None]], now: float) -> None:
        """About the run of each (record, kept key) whose last answer is too old, as many as the time allows."""
        due = {str(record["run_id"]): (record, key) for record, key in windows
               if now - self._answers.get(str(record["run_id"]), (float("-inf"),))[0] >= ASK_AGAIN_SECONDS}  # fmt: skip
        if not due:
            return
        until = time.monotonic() + LOOK_SECONDS
        # The longest waiting first: a look that ran out of time goes on where it stopped.
        order = sorted(due, key=lambda run_id: self._answers.get(run_id, (float("-inf"),))[0])
        with ThreadPoolExecutor(_REQUESTS_AT_ONCE, thread_name_prefix="probe-leases") as pool:
            answers = pool.map(lambda run_id: self._ask_in_time(run_id, *due[run_id], until), order)
            self._answers.update({run_id: (now, answer) for run_id, answer in zip(order, answers) if answer is not None})

    def _ask_in_time(self, run_id: str, record: dict, key: dict | None, until: float) -> Answer | None:
        if time.monotonic() >= until:
            return None
        try:
            return self._fetch(run_id, record, key)
        except Exception as exc:  # noqa: BLE001 -- no key here, a refusal, an older server: nothing is known
            from ....delivery.ops.classify import classify

            return Answer(is_unreachable=_is_network_down(exc), can_come_later=classify(exc) == "transient")

    def _fetch(self, run_id: str, record: dict, key: dict | None) -> Answer:
        from ....delivery.transport.deadlines import deadline_scope

        transport = self._get_transport(record, key)
        with deadline_scope(time.monotonic() + _REQUEST_SECONDS):
            rows = transport.get(RUN_WRITERS.format(run_ref=run_id)) or []
        return Answer(tuple(
            Lease(str(row["session_id"]), row.get("host"), str(row["state"]), fromisoformat(row["last_beat_at"])) for row in rows
        ))  # fmt: skip

    def _get_transport(self, record: dict, key: dict | None) -> Any:
        """The connection for the run's own context: many runs of one key share it."""
        from ....delivery.outbox.kept_key import KEY_VARIABLES
        from ....delivery.transport.transport import Transport
        from ..recovery import _find_settings

        context = record.get("context") or {}
        name = json.dumps([context, sorted((key or {}).items())], sort_keys=True, default=str)
        if name not in self._transports:
            env = {**{name: value for name, value in os.environ.items() if name not in KEY_VARIABLES}, **key} if key else None
            self._transports[name] = Transport(_find_settings(context, env=env), max_retries=0)
        return self._transports[name]


def _is_network_down(exc: Exception) -> bool:
    from .... import errors

    return isinstance(exc, errors.TransportError) and getattr(exc, "status", None) is None and not exc.retired_here
