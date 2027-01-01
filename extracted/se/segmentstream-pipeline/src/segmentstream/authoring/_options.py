"""Immutable partition calendars and run sizing, independent of declarations."""

from dataclasses import dataclass
from datetime import date
from enum import Enum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import dagster as dg

from segmentstream.authoring._errors import invalid
from segmentstream.warehouse._configuration import require_warehouse_identifier


class Missing(Enum):
    VALUE = "missing"


MISSING = Missing.VALUE


class Tier(Enum):
    Bronze = "bronze"
    Silver = "silver"
    Gold = "gold"


class Engine(Enum):
    """Which orchestrator runs the pipeline's jobs. Pinned per deployment by its manifest.

    ``SegmentStream`` is the default and the recommended engine. ``Dagster`` is deprecated and
    works until 2026-12-29; the workspace's ``docs/pipeline-engine-migration.md`` moves a pipeline
    from it to the SegmentStream engine.
    """

    Dagster = "dagster"  # @legacy pipeline.dagster-engine
    SegmentStream = "segmentstream"


@dataclass(frozen=True)
class BatchBackfillPolicy:
    max_partitions_per_run: int = 7

    def __post_init__(self) -> None:
        if type(self.max_partitions_per_run) is not int or self.max_partitions_per_run < 1:
            raise invalid("max_partitions_per_run must be a positive integer.")


@dataclass(frozen=True)
class PerPartitionBackfillPolicy:
    pass


@dataclass(frozen=True)
class SingleRunBackfillPolicy:
    pass


type BackfillPolicy = BatchBackfillPolicy | PerPartitionBackfillPolicy | SingleRunBackfillPolicy


class _Unpartitioned(Enum):
    VALUE = "unpartitioned"


@dataclass(frozen=True, kw_only=True)
class _Daily:
    column: str
    start_date: str
    timezone: str = "UTC"
    end_date: str | None = None
    backfill_policy: BackfillPolicy | None = None

    def __post_init__(self) -> None:
        try:
            require_warehouse_identifier(self.column, description="partition column")
            start = _date(self.start_date)
            if self.end_date is not None and _date(self.end_date) <= start:
                raise ValueError("end_date must be after start_date (and is exclusive).")
            ZoneInfo(self.timezone)
        except (ValueError, TypeError, ZoneInfoNotFoundError) as error:
            raise invalid(
                f"Invalid daily partitioning: {error}", parameter="partitioning"
            ) from error
        if self.backfill_policy is not None and not isinstance(
            self.backfill_policy,
            (BatchBackfillPolicy, PerPartitionBackfillPolicy, SingleRunBackfillPolicy),
        ):
            raise invalid("backfill_policy must be a policy instance.")


def _date(value: str) -> date:
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Partition dates must use YYYY-MM-DD.")
    return parsed


class Partitioning:
    Unpartitioned = _Unpartitioned.VALUE
    Daily = _Daily


type PartitionChoice = _Unpartitioned | _Daily


def native_partitions(choice: PartitionChoice) -> dg.DailyPartitionsDefinition | None:
    if isinstance(choice, _Daily):
        return dg.DailyPartitionsDefinition(
            start_date=choice.start_date, end_date=choice.end_date, timezone=choice.timezone
        )
    return None


def native_policy(choice: PartitionChoice, concept: str) -> dg.BackfillPolicy | None:
    if not isinstance(choice, _Daily):
        return None
    policy = choice.backfill_policy
    if policy is None:
        policy = BatchBackfillPolicy() if concept == "model" else PerPartitionBackfillPolicy()
    if isinstance(policy, SingleRunBackfillPolicy):
        return dg.BackfillPolicy.single_run()
    if isinstance(policy, BatchBackfillPolicy) and policy.max_partitions_per_run > 1:
        return dg.BackfillPolicy.multi_run(policy.max_partitions_per_run)
    # Explicit multi_run(1) uses range tags; omission preserves single-date check attribution.
    return None
