"""Cluster: machines that take jobs from one queue or one provider."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, ClassVar
from uuid import UUID

from ..field_facts import FieldFacts, ValueType, Worked
from ..records import Record
from .vocabulary import ClusterKind, QueueAuthMode, SchedulerKind


class Cluster(Record):
    """A cluster."""

    table: ClassVar[str] = "clusters"

    id: Annotated[UUID, FieldFacts("ID", ValueType.TEXT)]
    customer_id: Annotated[str, FieldFacts("Team", ValueType.LINK)]
    cluster_key: Annotated[str, FieldFacts("ID at the provider", ValueType.TEXT)]
    name: Annotated[str | None, FieldFacts("Name at the provider", ValueType.NAME)] = None
    display_name: Annotated[str | None, FieldFacts("Name", ValueType.NAME)] = None
    kind: Annotated[ClusterKind, FieldFacts("Kind", ValueType.CHOICE)]
    provider: Annotated[str | None, FieldFacts("Provider", ValueType.CHOICE)] = None
    queue_scheduler: Annotated[SchedulerKind | None, FieldFacts("Queue", ValueType.CHOICE)] = None
    queue_endpoint: Annotated[str | None, FieldFacts("Queue address", ValueType.LINK)] = None
    queue_auth_mode: Annotated[
        QueueAuthMode | None, FieldFacts("Queue sign-in", ValueType.CHOICE)
    ] = None
    machine_count: Annotated[
        int | None,
        FieldFacts(
            "Machines", ValueType.COUNT, home=Worked("app.compute.reads.reads:list_clusters")
        ),
    ] = None
    first_seen_at: Annotated[datetime, FieldFacts("First seen", ValueType.TIME)]
    last_seen_at: Annotated[datetime, FieldFacts("Last heard", ValueType.TIME)]
