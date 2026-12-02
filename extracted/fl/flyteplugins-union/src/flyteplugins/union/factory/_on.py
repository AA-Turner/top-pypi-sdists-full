"""``factory.on(event, *targets)``: materialize when a source gets a new version, or on a schedule."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Dict, List, Mapping, Optional, Set, Tuple, Union

import flyte

from flyteplugins.union.factory._granularity import TimeRange
from flyteplugins.union.factory._internal.graph import TriggerDef
from flyteplugins.union.factory._internal.handle import DNS_LABEL_RE, ArtifactHandle

if TYPE_CHECKING:
    from flyteplugins.union.factory._internal.graph import Build

#: What fires a trigger: a new version of a ``factory.source``, or a schedule.
Event = Union[ArtifactHandle, flyte.Cron, flyte.FixedRate]


class On:
    """A trigger on a factory: an event and the artifacts or endpoints it materializes.

    Built by ``factory.on``; give it to ``Factory(..., triggers=[...])``. Deploy compiles each
    target into one ``flyte.Trigger`` on the factory task.
    """

    def __init__(
        self,
        event: Event,
        targets: Tuple[ArtifactHandle, ...],
        *,
        lag: Optional[TimeRange],
        name: Optional[str],
        filter: Mapping[str, str],
    ) -> None:
        from flyteplugins.union.factory._granularity import _Granularity

        if isinstance(event, ArtifactHandle):
            if event.endpoint:
                raise TypeError(f"on({event.name}): {event.name} is an endpoint; a trigger fires on a factory.source")
            if not event.source:
                # Work that follows a built artifact is a step of the factory, not a trigger:
                # materializing what reads it already builds it first.
                raise TypeError(
                    f"on({event.name}): {event.name} is not a factory.source; to act on each new version of "
                    f"it, add a build that reads it"
                )
            if lag is not None:
                raise ValueError(f"on({event.name}): lag= applies to schedules; a source event carries its partition")
            for d in filter:
                if event.registry:
                    continue  # dimensions come from the registry at deploy; checked there
                if d not in event.partitions:
                    raise ValueError(f"on({event.name}): {event.name} has no partition dimension {d!r}")
                if isinstance(event.partitions[d], _Granularity):
                    raise ValueError(f"on({event.name}): {d} is a time dimension; filters match string partitions")
        elif isinstance(event, (flyte.Cron, flyte.FixedRate)):
            if filter:
                raise ValueError("on(schedule): partition filters apply to source events")
        else:
            raise TypeError(
                f"on() takes a factory.source handle, flyte.Cron or flyte.FixedRate; got {type(event).__name__}"
            )
        for t in targets:
            if not isinstance(t, ArtifactHandle):
                hint = "; a task is run by factory.build" if hasattr(t, "native_interface") else ""
                raise TypeError(f"on() targets are artifact or endpoint handles; got {type(t).__name__}{hint}")
            if t.source:
                raise ValueError(f"on(): {t.name} is a source; a trigger materializes what the factory builds")
        if name is not None and not DNS_LABEL_RE.match(name):
            raise ValueError(f"on(name={name!r}): a trigger name is lowercase letters, digits and '-'")
        #: A ``factory.source`` whose new versions fire the trigger, or a schedule.
        self.event: Event = event
        self.targets = tuple(targets)
        self.lag = lag
        self.filter = {k: str(v) for k, v in filter.items()}
        self.name = name or self._default_name()

    def _default_name(self) -> str:
        e = self.event
        if isinstance(e, ArtifactHandle):
            base = f"on-{e.name}"
        elif isinstance(e, flyte.Cron):
            base = f"cron-{e.expression}"
        else:
            base = f"every-{e.interval_minutes}m"
        return re.sub(r"[^a-z0-9]+", "-", base.lower()).strip("-")[:48]

    def compile(self, produces: List[ArtifactHandle], builds: List["Build"]) -> TriggerDef:
        """The trigger as the graph records it, with its targets resolved."""
        targets = [t.name for t in self.targets] or self._default_targets(produces, builds)
        e = self.event
        if isinstance(e, ArtifactHandle):
            return TriggerDef(name=self.name, kind="source", targets=targets, source=e.name, filter=self.filter)
        if isinstance(e, flyte.Cron):
            return TriggerDef(
                name=self.name,
                kind="cron",
                targets=targets,
                cron=e.expression,
                timezone=e.timezone or "UTC",
                lag=self.lag,
            )
        return TriggerDef(
            name=self.name, kind="fixed_rate", targets=targets, interval_minutes=int(e.interval_minutes), lag=self.lag
        )

    def _default_targets(self, produces: List[ArtifactHandle], builds: List["Build"]) -> List[str]:
        """Everything produced, or for a source event, everything produced downstream of the source."""
        if not isinstance(self.event, ArtifactHandle):
            return [h.name for h in produces]
        consumers: Dict[str, List[str]] = {}
        for b in builds:
            for q in b.artifact_inputs.values():
                consumers.setdefault(q.handle.name, []).extend(b.artifacts)
        reach: Set[str] = set()
        stack = [self.event.name]
        while stack:
            for c in consumers.get(stack.pop(), []):
                if c not in reach:
                    reach.add(c)
                    stack.append(c)
        return [h.name for h in produces if h.name in reach]


def on(
    event: Event,
    *targets: ArtifactHandle,
    lag: Optional[TimeRange] = None,
    name: Optional[str] = None,
    **filter: str,
) -> On:
    """Materialize when a source gets a new version, or on a schedule.

    ``event`` is a ``factory.source`` handle or a ``flyte.Cron`` / ``flyte.FixedRate``. ``targets``
    are the artifacts or endpoints to materialize; by default, everything the factory produces
    downstream of the source (for a source event) or everything it produces (for a schedule).
    Acting on each new version of something the factory builds needs no trigger: add a build
    that reads it::

        beans = factory.Factory("beans", api, predictions, triggers=[
            factory.on(images),                                    # score each new day of images
            factory.on(flyte.Cron("0 3 * * *"), api),              # nightly: retrain if anything changed
            factory.on(flyte.Cron("0 2 * * *"), report, lag=factory.TimeRange(days=1)),  # yesterday
        ])

    A source event materializes the partition the new version belongs to; dimensions the event
    does not carry are materialized for every value the registry knows. A schedule materializes
    the fire time in the schedule's timezone, moved back by ``lag`` and rounded down to each target's
    time granularity. Keyword arguments filter a source event by a string partition, e.g.
    ``factory.on(raw, region="us")``; ``lag`` and ``name`` are this function's own, so a dimension
    with either name cannot be filtered on.

    When nothing changed, a triggered materialization is all cache hits and finishes in seconds.
    """
    return On(event, tuple(targets), lag=lag, name=name, filter=filter)
