from types import SimpleNamespace
from unittest.mock import Mock

import ibis
import pytest
from segmentstream_connections import BigQueryConnection
from segmentstream_connections._inspection import connections_manifest

import segmentstream as s
from segmentstream.connections._ga4_bigquery import Ga4BigQueryClient
from segmentstream.warehouse._bigquery_schema import declared_fields


def test_ga4_declaration_contains_no_account_or_credentials():
    manifest = connections_manifest((BigQueryConnection(key="ga4"),))
    assert manifest["connections"][0] == {
        "type": "bigquery",
        "provider": "bigquery",
        "authentication": "service_account_impersonation",
        "key": "ga4",
        "name": "BigQuery",
    }
    with pytest.raises(ValueError):
        BigQueryConnection(key="ga4", service_account_email="unapproved")


def test_model_schema_is_deployed_without_an_execution_connection():
    schema = ibis.schema({"event_date": "date", "value": "int64"})

    @s.model(
        tier=s.Tier.Bronze,
        key="events",
        connections=("ga4",),
        schema=schema,
        partitioning=s.Partitioning.Daily(
            column="event_date",
            start_date="2026-01-01",
            backfill_policy=s.SingleRunBackfillPolicy(),
        ),
    )
    def events(context: s.Context) -> s.Ga4QueryResult:
        raise NotImplementedError

    asset = s.describe(s.definitions(assets=[events]))["assets"][0]
    assert asset["runtimeRequirements"]["connections"] == ["ga4"]
    assert asset["backfillPolicy"]["type"] == "singleRun"
    assert [field["name"] for field in asset["modelSchema"]] == ["event_date", "value"]
    assert "executionConnection" not in asset
    assert declared_fields(schema)[0].field_type == "DATE"


def test_client_queries_all_selected_dates_once_and_returns_only_job_metadata():
    provider = Mock()
    provider.ga4_request.side_effect = [
        {"tableId": "events_20260923", "schema": [{"name": "event_date", "type": "STRING"}]},
        {
            "tableId": "events_intraday_20260924",
            "schema": [{"name": "event_date", "type": "STRING"}],
        },
        {
            "jobId": "whole-run",
            "complete": False,
            "bytesProcessed": "0",
            "bytesBilled": "0",
            "rowCount": "0",
        },
        {
            "jobId": "whole-run",
            "complete": True,
            "bytesProcessed": "10",
            "bytesBilled": "10",
            "rowCount": "1",
        },
    ]
    context = SimpleNamespace(
        asset_key=SimpleNamespace(to_user_string=lambda: "bronze/events"),
        partition_keys=["2026-09-23", "2026-09-24"],
    )
    client = Ga4BigQueryClient("ga4", context, provider)
    assert client.table_for_date("2026-09-23").schema()["event_date"].is_string()
    assert client.table_for_date("2026-09-24").get_name() == "events_intraday_20260924"
    client.query(
        "SELECT DATE '2026-09-23' AS event_date UNION ALL SELECT DATE '2026-09-24' AS event_date",
        wildcard_sql="SELECT DATE '2026-09-23' AS event_date FROM events_202609*",
    )
    result = client.result()
    assert result.partition_dates == ("2026-09-23", "2026-09-24")
    assert [job["jobId"] for job in result.jobs] == ["whole-run"]
    assert provider.ga4_request.call_args_list[2].args[2]["assetKey"] == "bronze/events"
    assert (
        provider.ga4_request.call_args_list[2]
        .args[2]["wildcardSql"]
        .endswith("FROM events_202609*")
    )
    assert "partitionDate" not in provider.ga4_request.call_args_list[2].args[2]
    with pytest.raises(ValueError, match="one GA4 query"):
        client.query("SELECT 1")
    with pytest.raises(ValueError, match="outside"):
        client.table_for_date("2026-09-25")
