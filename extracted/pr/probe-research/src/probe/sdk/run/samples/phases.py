"""Compute phases (rollout, train, weight sync, eval) per rank as `phase` timeline_events, one timeline_events POST per
step (RL plan §3.3c, T5)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from ....generated.timeline_event_kinds import TimelineEventType
from ....generated.timeline_event_status import TimelineEventStatus
from ...routes import WriteOp, path_for

#: Events per POST: the server's cap (`MAX_TIMELINE_EVENTS_PER_REQUEST`).
EVENTS_MAX = 10_000


@dataclass(frozen=True)
class Phase:
    """What one rank (or engine) did over one interval of a step."""

    name: str  # rollout | train | weight_sync | eval | ... (the framework's word)
    started_at: datetime | str
    ended_at: datetime | str
    role: str | None = None  # trainer | rollout | engine | ...
    rank: int | None = None
    machine: str | None = None
    gpus: tuple[int, ...] = ()
    attributes: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_value(cls, value: Phase | Mapping[str, Any]) -> Phase:
        if isinstance(value, Phase):
            return value
        known = {name: value[name] for name in cls.__dataclass_fields__ if name in value}
        if "gpus" in known:
            known["gpus"] = tuple(int(gpu) for gpu in known["gpus"] or ())
        return cls(**known)


def _to_iso(value: datetime | str) -> str:
    return value.isoformat() if isinstance(value, datetime) else str(value)


def build_phase_events(
    step: int, phases: Iterable[Phase | Mapping[str, Any]], *, epoch: int, make_id
) -> list[dict]:
    """The step's phases as event bodies. ``make_id(external_key)`` gives each a stable id, so a
    retried step addresses the same rows; the key carries the epoch, so a resume never collides."""
    timeline_events = []
    for index, raw in enumerate(phases):
        phase = Phase.from_value(raw)
        key = f"phase:{epoch}:{step}:{phase.role or ''}:{phase.rank if phase.rank is not None else ''}:{phase.name}:{index}"
        attributes = {
            **dict(phase.attributes),
            "phase": phase.name,
            "role": phase.role,
            "rank": phase.rank,
            "machine": phase.machine,
            "gpus": list(phase.gpus),
        }
        timeline_events.append(
            {
                "id": make_id(key),
                "event_type": TimelineEventType.PHASE,
                "name": phase.name,
                "step_index": step,
                "external_key": key,
                "status": TimelineEventStatus.COMPLETED,
                "started_at": _to_iso(phase.started_at),
                "ended_at": _to_iso(phase.ended_at),
                "attributes": {name: value for name, value in attributes.items() if value is not None},
                "summary_metrics": {},
                "coords": {},
            }
        )
    return timeline_events


def send_phase_events(run: Any, step: int, phases: list) -> None:
    """POST ``step``'s phases as `phase` timeline_events, `EVENTS_MAX` per request, without waiting."""
    from ..metrics.timeline import _timeline_event_id_for

    timeline_events = build_phase_events(
        step, phases, epoch=run.write_epoch or 1, make_id=lambda key: _timeline_event_id_for(run.id, "phase", key)
    )
    for start in range(0, len(timeline_events), EVENTS_MAX):
        body = run._stamp_writer({"timeline_events": timeline_events[start:start + EVENTS_MAX]})
        run._client.write("POST", path_for(WriteOp.TIMELINE_EVENTS, run.id), body, strict=False, blocking=False)
