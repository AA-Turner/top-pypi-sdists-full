"""Factories: a declared graph of partitioned artifacts the platform can materialize on demand.

A factory is written in its own module, optionally in its own project, and wires
together tasks owned by other teams without those tasks changing. Deploying it produces
an ordinary task of type ``factory``; running that task for a target and a partition
selector is a *materialization*. Backfill is a materialization over a range.

Typical use::

    from flyte.remote import Task
    from flyteplugins.union import factory

    clean = Task.get("ingest.clean", auto_version="latest")
    report = Task.get("analytics.report", auto_version="latest")

    raw = factory.source("raw_events")  # type and partitions come from the registry
    events = factory.build("events").using(clean, raw=raw, min_quality=30)
    daily_report = factory.build("daily_report").using(report, events=events.all("region"))

    analytics = factory.Factory("analytics", daily_report)
    analytics.deploy()
    run = analytics.materialize(daily_report, date="2026-08-01..2026-08-31")

A factory can end in a running app. ``serve`` names the app and binds its parameters to
artifacts; a materialization deploys it with the versions it resolved::

    endpoint = factory.serve("qwen3-chat").using(chat_app, model_path=approved)

``source``, ``build`` and ``serve`` declare; nothing runs until ``materialize``. A build's names line up
with its task's return tuple, and ``"_"`` skips an output that is not an artifact::

    model, metrics = factory.build("_", "model", "metrics").using(train, data=features)

Partitions are identity in the artifact registry: a version is published with its typed
partition values (one time partition with a granularity, any number of string partitions)
and looked up by them. A source needs no ``type=`` or ``partitions=`` when the registry
already knows the artifact; deploy reads them from it::

    raw = factory.source("raw_events")
"""

from flyteplugins.union.factory._build import build
from flyteplugins.union.factory._factory import Factory
from flyteplugins.union.factory._granularity import Daily, Hourly, Monthly, TimeRange, Weekly
from flyteplugins.union.factory._materialize import materialize
from flyteplugins.union.factory._on import on
from flyteplugins.union.factory._partition import partition
from flyteplugins.union.factory._serve import serve
from flyteplugins.union.factory._source import source

__all__ = [
    "Daily",
    "Factory",
    "Hourly",
    "Monthly",
    "TimeRange",
    "Weekly",
    "build",
    "materialize",
    "on",
    "partition",
    "serve",
    "source",
]
