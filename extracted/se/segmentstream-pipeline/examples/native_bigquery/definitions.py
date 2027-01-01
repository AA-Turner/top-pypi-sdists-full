"""Managed-only example: point the connection at the tiny fixture dataset."""

from datetime import date

import ibis
import ibis.expr.types as ir

import segmentstream as s

SCHEMA = ibis.schema(
    {
        "event_date": "date",
        "event_name": "string",
        "event_params": (
            "array<struct<key: string, value: struct<string_value: string, int_value: int64>>>"
        ),
        "revenue": "decimal(38, 9)",
    }
)
DAILY = s.Partitioning.Daily(
    column="event_date",
    start_date="2026-01-01",
    end_date="2026-01-03",
    backfill_policy=s.SingleRunBackfillPolicy(),
)


@s.model(
    key="native_events",
    tier=s.Tier.Bronze,
    connections=("ga4",),
    schema=SCHEMA,
    partitioning=DAILY,
)
def native_events(context: s.Context) -> s.Ga4QueryResult:
    client = s.ga4_bigquery_client("ga4", context=context)
    expressions = []
    for day in context.partition_keys:
        source = client.table_for_date(day)
        requested = date.fromisoformat(day)
        expressions.append(source.filter(source.event_date == requested).cast(SCHEMA))
    combined = ibis.union(*expressions, distinct=False) if len(expressions) > 1 else expressions[0]
    client.query(str(ibis.to_sql(combined, dialect="bigquery")))
    return client.result()


@s.model(
    key="native_events",
    tier=s.Tier.Silver,
    partitioning=DAILY,
    inputs={"events": native_events},
    schema=SCHEMA,
)
def workspace_events(events: ir.Table) -> ir.Table:
    """An ordinary event-level model executed by workspace-runtime."""
    # BigQuery reports repeated-record elements as non-nullable on readback.
    return events.cast(SCHEMA)


# GA4 BigQuery queries run only in a managed Dagster run.
defs = s.definitions(
    assets=[native_events, workspace_events],
    jobs=[s.job("native_bigquery_example", assets=[workspace_events], include_upstream=True)],
    engine=s.Engine.Dagster,
)
