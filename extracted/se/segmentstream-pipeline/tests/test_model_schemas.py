import json

import ibis
import ibis.expr.types as ir
import pytest

import segmentstream as s
from segmentstream.authoring._execution import compute_adapter


@pytest.mark.parametrize(
    "options",
    [
        {},
        {"schema": None},
        {"schema": {}},
        {"schema": []},
        {"schema": {"bad/name": "int64"}},
        {"schema": {"ID": "int64", "id": "int64"}},
        {"schema": {"id": "not-a-type"}},
        {"schema": {"id": "null"}},
        {"schema": {"id": "uint64"}},
        {"schema": {"value": "map<string, int64>"}},
    ],
)
def test_invalid_model_schema_has_source_and_asset_context(options):
    def report() -> ir.Table:
        raise AssertionError("Declaration must not run the model")

    with pytest.raises(s.AuthoringError) as failure:
        s.model(tier=s.Tier.Gold, partitioning=s.Partitioning.Unpartitioned, **options)(report)
    issue = failure.value.issues[0]
    assert issue.parameter == "schema"
    assert issue.asset_key == "gold/report"
    assert "test_model_schemas.py" in issue.source


@pytest.mark.parametrize("schema", [{"amount": "float64"}, {"day": "timestamp"}])
def test_daily_model_declares_a_date_column_before_execution(schema):
    with pytest.raises(s.AuthoringError, match="Daily model schema must contain DATE column 'day'"):
        s.model(
            tier=s.Tier.Gold,
            partitioning=s.Partitioning.Daily(column="day", start_date="2026-01-01"),
            schema=schema,
            key="report",
        )(lambda: None)


@pytest.mark.parametrize("as_ibis_schema", [False, True])
def test_model_contract_is_snapshotted_and_inspectable_without_execution(as_ibis_schema):
    schema = {"id": "!int64", "amount": "float64"}

    @s.model(
        tier=s.Tier.Gold,
        partitioning=s.Partitioning.Unpartitioned,
        schema=ibis.schema(schema) if as_ibis_schema else schema,
    )
    def report() -> ir.Table:
        raise AssertionError("Inspecting schemas must not execute the model")

    schema["new_column"] = "string"
    schema["amount"] = "string"
    defs = s.definitions(assets=[report])
    s.validate(defs)
    description = s.describe(defs)
    assert description["assets"][0]["schema"] == [
        {"name": "id", "type": "!int64", "nullable": False},
        {"name": "amount", "type": "float64", "nullable": True},
    ]
    assert json.loads(json.dumps(description)) == description


def test_model_schema_retains_sql_types_and_output_metadata():
    schema = {
        "small": "int16",
        "local_time": "timestamp",
        "labels": "array<string>",
        "details": "struct<name: string, amount: decimal(38, 9)>",
    }
    table = ibis.table(schema, name="warehouse_table")

    @s.model(tier=s.Tier.Gold, partitioning=s.Partitioning.Unpartitioned, schema=schema)
    def report() -> s.Output[ir.Table]:
        return s.Output(table, metadata={"purpose": "typed report"})

    output = compute_adapter(report)()
    assert output.value is table
    assert report.model_schema == ibis.schema(schema)
    assert output.metadata["purpose"].value == "typed report"
