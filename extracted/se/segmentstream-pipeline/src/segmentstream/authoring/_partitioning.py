"""Same-day dependency policy, independent of asset names and run batch sizes."""

import dagster as dg


def daily_dependency_error(
    upstream: dg.PartitionsDefinition,
    downstream: dg.PartitionsDefinition | None,
) -> str | None:
    """Require aligned daily boundaries and upstream coverage of every downstream date."""
    if not isinstance(upstream, dg.DailyPartitionsDefinition) or not isinstance(
        downstream, dg.DailyPartitionsDefinition
    ):
        return "requires explicit daily partitioning on both assets"
    if _day_grid(upstream) != _day_grid(downstream):
        return "requires the same timezone, daily boundaries, date-key format, and availability"
    if upstream.start > downstream.start:
        return (
            f"upstream starts on {upstream.start.date()}, after downstream starts on "
            f"{downstream.start.date()}; upstream must cover every downstream date"
        )
    if upstream.end is not None and (downstream.end is None or upstream.end < downstream.end):
        return (
            f"upstream ends on {upstream.end.date()} (exclusive), before the downstream "
            "calendar ends; upstream must cover every downstream date"
        )
    return None


def _day_grid(partitions: dg.DailyPartitionsDefinition) -> tuple[object, ...]:
    return (
        partitions.timezone,
        partitions.cron_schedule,
        partitions.fmt,
        partitions.end_offset,
        tuple(partitions.exclusions or ()),
    )
