"""Model instances whose serialization is pinned by the golden tests."""

import datetime
import decimal
import uuid
from typing import Any, Callable, Dict

from pycarlo.features.dbt.dbt_importer import DbtArtifacts
from pycarlo.features.ingestion.bi.models import (
    BiAsset,
    BiAssetRef,
    BiOwner,
    build_bi_metadata_payload,
)
from pycarlo.features.ingestion.etl.models import (
    EtlAsset,
    EtlError,
    EtlGroup,
    EtlMetadataEvent,
    EtlRunEvent,
    EtlTask,
    Owner,
    Schedule,
    build_etl_metadata_payload,
    build_etl_runs_payload,
)
from pycarlo.features.ingestion.models import (
    AssetField,
    AssetFreshness,
    AssetMetadata,
    AssetRef,
    AssetVolume,
    ColumnLineageField,
    ColumnLineageSourceField,
    LineageAssetRef,
    LineageEvent,
    QueryLogEntry,
    RelationalAsset,
    Tag,
    build_lineage_payload,
    build_metadata_payload,
    build_query_log_payload,
)
from pycarlo.features.metadata import (
    AssetAllowBlockList,
    AssetFiltersContainer,
    FilterEffectType,
    FilterType,
    MetadataAllowBlockList,
    MetadataFilter,
    MetadataFiltersContainer,
)
from pycarlo.features.metadata.base_allow_block_list import FilterRule, RuleCondition
from pycarlo.features.pii.pii_filterer import (
    PiiActiveFilter,
    PiiActiveFiltersConfig,
    PiiFilterMetrics,
)

_UTC = datetime.timezone.utc
_PLUS_2 = datetime.timezone(datetime.timedelta(hours=2))


# --- metadata filters ---------------------------------------------------------------------------


def _metadata_filter_full() -> MetadataFilter:
    return MetadataFilter(
        project="proj",
        dataset="ds",
        table_name="tbl_.*",
        table_type="view",
        type=FilterType.REGEXP,
        effect=FilterEffectType.ALLOW,
    )


def _metadata_allow_block_list() -> MetadataAllowBlockList:
    return MetadataAllowBlockList(
        filters=[
            _metadata_filter_full(),
            MetadataFilter(project="other", effect=FilterEffectType.BLOCK),
        ],
        default_effect=FilterEffectType.BLOCK,
    )


def _asset_allow_block_list() -> AssetAllowBlockList:
    return AssetAllowBlockList(
        asset_type="workbook",
        rules=[
            FilterRule(
                conditions=[
                    RuleCondition(
                        attribute_name="name", value="fin", comparison_type=FilterType.PREFIX
                    ),
                    RuleCondition(attribute_name="luid", value="abc"),
                ],
                effect=FilterEffectType.ALLOW,
            )
        ],
        default_effect=FilterEffectType.BLOCK,
    )


# --- ingestion ----------------------------------------------------------------------------------


def _asset_ref() -> AssetRef:
    return AssetRef(
        asset_type="TABLE", role="INPUT", mcon="MCON++a++b", fully_qualified_name="d.s.t"
    )


def _query_log_entry(tz: datetime.tzinfo) -> QueryLogEntry:
    return QueryLogEntry(
        start_time=datetime.datetime(2026, 1, 2, 3, 4, 5, 678000, tzinfo=tz),
        end_time=datetime.datetime(2026, 1, 2, 3, 5, 6, tzinfo=tz),
        query_text="select 1",
        query_id="q-1",
        user="alice",
        error_code=42,
        error_text="boom",
        returned_rows=7,
        extra={"warehouse": "wh", "nested": {"a": [1, 2]}},
    )


def _query_log_entry_extended_extra() -> QueryLogEntry:
    return QueryLogEntry(
        start_time=datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=_UTC),
        end_time=datetime.datetime(2026, 1, 2, 3, 5, 6, tzinfo=_UTC),
        query_text="select 2",
        extra={
            "ts": datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=_UTC),
            "id": uuid.UUID("12345678-1234-5678-1234-567812345678"),
            "amount": decimal.Decimal("1.50"),
            "kind": FilterEffectType.ALLOW,
        },
    )


def _relational_asset() -> RelationalAsset:
    return RelationalAsset(
        type="TABLE",
        metadata=AssetMetadata(
            name="t",
            database="d",
            schema="s",
            description="desc",
            view_query=None,
            created_on="2026-01-01T00:00:00Z",
        ),
        tags=[Tag(key="k", value="v"), Tag(key="flag")],
        fields=[
            AssetField(name="id", type="INT", description="pk"),
            AssetField(name="x", type="STRING"),
        ],
        volume=AssetVolume(row_count=10, byte_count=None),
        freshness=AssetFreshness(last_update_time="2026-01-01T00:00:00Z"),
    )


def _lineage_event() -> LineageEvent:
    return LineageEvent(
        destination=LineageAssetRef(
            type="TABLE",
            name="dst",
            database="d",
            schema="s",
            asset_id="a1",
            resource_uuid="11111111-1111-1111-1111-111111111111",
            resource_type="snowflake",
        ),
        sources=[
            LineageAssetRef(type="VIEW", name="src", database="d", schema="s", asset_id="a2"),
        ],
        fields=[
            ColumnLineageField(
                name="col",
                source_fields=[ColumnLineageSourceField(asset_id="a2", field_name="c")],
            )
        ],
    )


def _schedule() -> Schedule:
    return Schedule(
        kind="cron",
        cron_expression="0 * * * *",
        interval_seconds=None,
        timezone="UTC",
        paused=False,
        event_trigger={"type": "s3"},
        upstream_job_source_ids=["up-1"],
        raw={"x": 1},
    )


def _owner() -> Owner:
    return Owner(
        primary_email="a@example.com",
        primary_name="A",
        notification_emails=["b@example.com"],
        team="data",
        raw={"y": 2},
    )


def _etl_group() -> EtlGroup:
    return EtlGroup(source_id="g1", name="group", group_type="dag", schedule=_schedule())


def _etl_asset() -> EtlAsset:
    return EtlAsset(
        job_source_id="job-1",
        name="job",
        group=_etl_group(),
        description=None,
        folder="f",
        is_paused=False,
        job_url="https://example.com/job",
        schedule=_schedule(),
        owner=_owner(),
        properties=[Tag(key="env", value="prod")],
        attributes={"z": [1]},
        inputs=[_asset_ref()],
        outputs=[AssetRef(asset_type="TABLE", role="OUTPUT", fully_qualified_name="d.s.o")],
        tasks=[
            EtlTask(
                task_source_id="t1",
                name="task",
                task_type="sql",
                inputs=[_asset_ref()],
                upstream_task_source_ids=["t0"],
                attributes={"retries": 2},
            )
        ],
        triggered_job_source_ids=["job-2"],
    )


def _etl_error() -> EtlError:
    return EtlError(
        message="failed",
        code="E1",
        retryable=True,
        failure_type="infra",
        upstream_failed_task_source_ids=["t0"],
        structured_fields={"line": 3},
    )


def _etl_run_event() -> EtlRunEvent:
    return EtlRunEvent(
        job_source_id="job-1",
        run_source_id="run-1",
        status="fail",
        event_time="2026-01-01T00:00:00Z",
        job_run_id="jr-1",
        group=_etl_group(),
        start_time="2026-01-01T00:00:00Z",
        trigger="SCHEDULE",
        attempt_number=2,
        error=_etl_error(),
        task_runs=[
            EtlRunEvent(
                job_source_id="job-1",
                run_source_id="run-1-t1",
                status="error",
                event_time="2026-01-01T00:00:01Z",
                task_source_id="t1",
            )
        ],
        inputs=[_asset_ref()],
        properties=[Tag(key="k")],
        attributes={"a": None},
    )


def _bi_asset() -> BiAsset:
    return BiAsset(
        asset_source_id="wb-1",
        name="Workbook",
        asset_type="WORKBOOK",
        description="d",
        owner=BiOwner(email="o@example.com", name="O"),
        view_count=3,
        is_certified=True,
        is_archived=False,
        upstream_assets=[BiAssetRef(asset_source_id="ds-1", relationship_type="DERIVES_FROM")],
        downstream_assets=[BiAssetRef(asset_source_id="db-1")],
        inputs=[_asset_ref()],
        properties=[Tag(key="p", value="q")],
        attributes={"k": "v"},
    )


# Every case is serialized with to_dict(), to_dict(encode_json=True) and to_json(), and decoded
# back with from_dict()/from_json(). The factories return a fresh instance on every call.
MODEL_CASES: Dict[str, Callable[[], Any]] = {
    # metadata filters
    "rule_condition": lambda: RuleCondition(
        attribute_name="project", value="p", comparison_type=FilterType.SUFFIX
    ),
    "filter_rule": lambda: FilterRule(
        conditions=[RuleCondition(attribute_name="dataset", value="d")],
        effect=FilterEffectType.ALLOW,
    ),
    "filter_rule_default": lambda: FilterRule(),
    "metadata_filter_full": _metadata_filter_full,
    "metadata_filter_minimal": lambda: MetadataFilter(project="p"),
    "metadata_allow_block_list": _metadata_allow_block_list,
    "metadata_allow_block_list_default": lambda: MetadataAllowBlockList(),
    "metadata_filters_container": lambda: MetadataFiltersContainer(
        metadata_filters=_metadata_allow_block_list(),
        expensive_collection_filters=MetadataAllowBlockList(
            filters=[MetadataFilter(table_name="huge", effect=FilterEffectType.BLOCK)]
        ),
    ),
    "metadata_filters_container_default": lambda: MetadataFiltersContainer(),
    "asset_allow_block_list": _asset_allow_block_list,
    "asset_filters_container": lambda: AssetFiltersContainer(
        asset_filters=[_asset_allow_block_list()]
    ),
    "asset_filters_container_default": lambda: AssetFiltersContainer(),
    # ingestion
    "asset_ref": _asset_ref,
    "asset_ref_minimal": lambda: AssetRef(asset_type="TABLE", role="OUTPUT", mcon="m"),
    "tag": lambda: Tag(key="k", value="v"),
    "tag_minimal": lambda: Tag(key="k"),
    "asset_field": lambda: AssetField(name="n", type="INT", description="d"),
    "asset_metadata": lambda: AssetMetadata(name="t", database="d", schema="s"),
    "asset_volume": lambda: AssetVolume(row_count=1, byte_count=2),
    "asset_volume_empty": lambda: AssetVolume(),
    "asset_freshness": lambda: AssetFreshness(last_update_time="2026-01-01T00:00:00Z"),
    "query_log_entry_utc": lambda: _query_log_entry(_UTC),
    "query_log_entry_plus_2": lambda: _query_log_entry(_PLUS_2),
    "query_log_entry_extended_extra": _query_log_entry_extended_extra,
    "query_log_entry_minimal": lambda: QueryLogEntry(
        start_time=datetime.datetime(2026, 1, 2, tzinfo=_UTC),
        end_time=datetime.datetime(2026, 1, 3, tzinfo=_UTC),
        query_text="q",
        error_code="E42",
    ),
    "relational_asset": _relational_asset,
    "relational_asset_minimal": lambda: RelationalAsset(
        type="VIEW", metadata=AssetMetadata(name="v", database="d", schema="s")
    ),
    "lineage_asset_ref": lambda: LineageAssetRef(type="TABLE", name="n", database="d", schema="s"),
    "column_lineage_field": lambda: ColumnLineageField(
        name="c", source_fields=[ColumnLineageSourceField(asset_id="a", field_name="f")]
    ),
    "lineage_event": _lineage_event,
    "lineage_event_table_only": lambda: LineageEvent(
        destination=LineageAssetRef(type="TABLE", name="a", database="d", schema="s"),
        sources=[LineageAssetRef(type="TABLE", name="b", database="d", schema="s")],
    ),
    # ETL
    "schedule": _schedule,
    "schedule_minimal": lambda: Schedule(kind="manual"),
    "owner": _owner,
    "owner_empty": lambda: Owner(),
    "etl_error": _etl_error,
    "etl_group": _etl_group,
    "etl_task": lambda: EtlTask(task_source_id="t", name="n"),
    "etl_asset": _etl_asset,
    "etl_asset_minimal": lambda: EtlAsset(job_source_id="j", name="n"),
    "etl_metadata_event": lambda: EtlMetadataEvent(etl_asset=_etl_asset()),
    "etl_run_event": _etl_run_event,
    # BI
    "bi_owner": lambda: BiOwner(email="e@example.com", source_id="s"),
    "bi_asset_ref": lambda: BiAssetRef(asset_source_id="a", relationship_type="CONTAINED_IN"),
    "bi_asset": _bi_asset,
    "bi_asset_minimal": lambda: BiAsset(asset_source_id="a", name="n", asset_type="DASHBOARD"),
    # PII and dbt
    "pii_active_filters_config": lambda: PiiActiveFiltersConfig(
        active=[PiiActiveFilter(name="email", pattern=r"\S+@\S+")], fail_closed=False
    ),
    "pii_filter_metrics": lambda: PiiFilterMetrics(replacements=3, time_taken_ms=1.5),
    "dbt_artifacts": lambda: DbtArtifacts(manifest="m", run_results="r", logs=None),
    "dbt_artifacts_with_logs": lambda: DbtArtifacts(manifest="m", run_results="r", logs="l"),
}

# Payload builders produce the request bodies sent over the wire.
PAYLOAD_CASES: Dict[str, Callable[[], Any]] = {
    "payload_metadata": lambda: build_metadata_payload(
        resource_uuid="r", resource_type="snowflake", events=[_relational_asset()]
    ),
    "payload_lineage": lambda: build_lineage_payload(
        resource_uuid="r", resource_type="snowflake", events=[_lineage_event()]
    ),
    "payload_lineage_cross_warehouse": lambda: build_lineage_payload(
        events=[
            LineageEvent(
                destination=LineageAssetRef(
                    type="TABLE",
                    name="a",
                    database="d",
                    schema="s",
                    resource_uuid="u1",
                    resource_type="snowflake",
                ),
                sources=[
                    LineageAssetRef(
                        type="TABLE",
                        name="b",
                        database="d",
                        schema="s",
                        resource_uuid="u2",
                        resource_type="bigquery",
                    )
                ],
            )
        ]
    ),
    "payload_query_log": lambda: build_query_log_payload(
        resource_uuid="r", log_type="snowflake", events=[_query_log_entry(_PLUS_2)]
    ),
    "payload_etl_metadata": lambda: build_etl_metadata_payload(
        resource_uuid="r", resource_type="airflow", events=[_etl_asset()]
    ),
    "payload_etl_runs": lambda: build_etl_runs_payload(
        resource_uuid="r",
        resource_type="airflow",
        events=[_etl_run_event()],
        event_time="2026-01-01T00:00:00Z",
    ),
    "payload_bi_metadata": lambda: build_bi_metadata_payload(
        resource_uuid="r", resource_type="custom-bi-connector", events=[_bi_asset()]
    ),
}
