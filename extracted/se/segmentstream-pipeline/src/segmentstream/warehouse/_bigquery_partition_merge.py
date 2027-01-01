from collections.abc import Sequence
from datetime import date

from segmentstream.warehouse._partitions import normalize_partition_dates
from segmentstream.warehouse._relations import RelationAddress


def date_partition_merge_sql(
    *,
    target: RelationAddress,
    staging: RelationAddress,
    columns: Sequence[str],
    partition_column: str,
    partition_dates: Sequence[date],
) -> str:
    """Atomically replace only the assigned dates, including an empty source."""

    names = ", ".join(_quoted_identifier(column) for column in columns)
    values = ", ".join(f"source.{_quoted_identifier(column)}" for column in columns)
    target_filter = date_partition_predicate_sql(partition_column, partition_dates, alias="target")
    source_filter = date_partition_predicate_sql(partition_column, partition_dates, alias="source")
    # ON FALSE makes this a replacement, without a join or a primary-key requirement.
    # Static filters on both branches let BigQuery prune unrelated target partitions.
    return (
        f"MERGE `{target.qualified_name}` AS target\n"
        f"USING `{staging.qualified_name}` AS source\n"
        "ON FALSE\n"
        "WHEN NOT MATCHED BY SOURCE\n"
        f"  AND {target_filter} THEN DELETE\n"
        "WHEN NOT MATCHED\n"
        f"  AND {source_filter} THEN\n"
        f"  INSERT ({names})\n"
        f"  VALUES ({values});"
    )


def date_partition_predicate_sql(
    column: str, dates: Sequence[date], *, alias: str | None = None
) -> str:
    selected = normalize_partition_dates(dates)
    if not selected:
        return "FALSE"
    reference = _quoted_identifier(column)
    if alias is not None:
        reference = f"{alias}.{reference}"
    literals = ", ".join(f"DATE '{day.isoformat()}'" for day in selected)
    return f"{reference} IN ({literals})"


def _quoted_identifier(value: str) -> str:
    return f"`{value.replace('`', r'\`')}`"
