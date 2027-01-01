"""Destinations send warehouse rows to one connection and store no table."""

from collections.abc import Iterator

import ibis.expr.types as ir
import pytest
from test_authoring_execution import local_warehouse, warehouse  # noqa: F401

import segmentstream as s
from segmentstream.authoring._native_inspection import describe_definitions

U = s.Partitioning.Unpartitioned
DAILY = s.Partitioning.Daily(column="graded_on", start_date="2026-10-01")


@s.ingestion(tier=s.Tier.Gold, partitioning=U, schema={"id": "string", "grade": "string"})
def lead_grades() -> Iterator[s.IngestionRow]:
    yield {"id": "l1", "grade": "A"}
    yield {"id": "l2", "grade": "B"}


def test_a_destination_reads_its_inputs_and_records_the_delivery(local_warehouse):  # noqa: F811
    @s.destination(connection="hubspot", partitioning=U)
    def hubspot_grades(lead_grades: ir.Table, warehouse: s.WarehouseResource) -> s.Delivery:
        return s.Delivery(sent=warehouse.execute(lead_grades.count()), rejected=1)

    defs = s.definitions(
        assets=[lead_grades, hubspot_grades],
        warehouse=warehouse(),
        jobs=[s.job("sync", assets=[hubspot_grades], include_upstream=True)],
        engine=s.Engine.Dagster,
    )
    result = defs.resolve_job_def("sync").execute_in_process()

    assert result.success
    [delivery] = result.asset_materializations_for_node("destinations__hubspot_grades")
    assert delivery.metadata["segmentstream/delivery"].value == {
        "connection": "hubspot",
        "sent": 2,
        "rejected": 1,
    }
    assert delivery.metadata["dagster/row_count"].value == 2
    assert delivery.metadata["segmentstream/rejected"].value == 1
    # Only the ingestion wrote a table.
    assert [name for name, _ in local_warehouse.writes] == ["gold__lead_grades"]


def test_a_destination_must_report_its_delivery(local_warehouse):  # noqa: F811
    @s.destination(connection="hubspot", partitioning=U)
    def hubspot_grades(lead_grades: ir.Table):
        return lead_grades

    defs = s.definitions(
        assets=[lead_grades, hubspot_grades],
        warehouse=warehouse(),
        jobs=[s.job("sync", assets=[hubspot_grades], include_upstream=True)],
        engine=s.Engine.Dagster,
    )
    result = defs.resolve_job_def("sync").execute_in_process(raise_on_error=False)

    assert not result.success
    error = result.failure_data_for_node("destinations__hubspot_grades").error
    assert "a destination must return s.Delivery" in error.to_string()


def test_the_manifest_names_each_kind_and_the_destination_connection():
    @s.destination(connection="hubspot", partitioning=DAILY, description="Grades to HubSpot.")
    def hubspot_grades(graded: ir.Table) -> s.Delivery:
        return s.Delivery(sent=0)

    @s.ingestion(tier=s.Tier.Gold, partitioning=DAILY, schema={"graded_on": "date", "id": "string"})
    def graded() -> Iterator[s.IngestionRow]:
        yield from ()

    defs = s.definitions(assets=[graded, hubspot_grades])
    assets = {asset["key"]: asset for asset in describe_definitions(defs)["assets"]}

    assert assets["destinations/hubspot_grades"]["kind"] == "destination"
    assert assets["destinations/hubspot_grades"]["destination"] == {"connection": "hubspot"}
    assert assets["destinations/hubspot_grades"]["group"] == "hubspot"
    assert assets["destinations/hubspot_grades"]["runtimeRequirements"]["connections"] == [
        "hubspot"
    ]
    # Each day of the inputs is sent on its own; no table carries the date column.
    assert assets["destinations/hubspot_grades"]["partitioning"] == {
        "type": "daily",
        "startDate": "2026-10-01",
        "timezone": "UTC",
        "endOffset": 0,
    }
    assert "tier" not in assets["destinations/hubspot_grades"]
    assert assets["gold/graded"]["kind"] == "ingestion"
    assert assets["gold/graded"]["tier"] == "gold"


def test_an_unannotated_ingestion_publishes_no_result_it_has_not_declared():
    @s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema={"id": "string"})
    def unannotated():
        return iter([{"id": "a"}])

    [asset] = describe_definitions(s.definitions(assets=[unannotated]))["assets"]

    assert "result" not in asset["ingestion"]
    assert asset["ingestion"]["schemaOrigin"] == "declared"


@pytest.mark.parametrize(
    ("declare", "message"),
    [
        (lambda: s.destination(connection="hubspot", partitioning=U)(_nothing), "table input"),
        (
            lambda: s.destination(connection="Not a key", partitioning=U)(_sender),
            "connection",
        ),
        (lambda: s.destination(connection="hubspot")(_sender), "partitioning is required"),
    ],
)
def test_destination_declarations_are_checked(declare, message):
    with pytest.raises(s.AuthoringError) as raised:
        declare()
    assert message in str(raised.value)
    assert raised.value.issues[0].asset_key.startswith("destinations/")


def _sender(lead_grades: ir.Table) -> s.Delivery:
    return s.Delivery(sent=0)


def _nothing() -> s.Delivery:
    return s.Delivery(sent=0)


def test_nothing_reads_from_or_checks_a_destination():
    sender = s.destination(connection="hubspot", partitioning=U)(_sender)

    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "string"})
    def downstream(_sender: ir.Table) -> ir.Table:
        return _sender

    with pytest.raises(s.AuthoringError) as raised:
        s.definitions(assets=[lead_grades, sender, downstream])
    assert "destinations/_sender is a destination" in str(raised.value)

    @s.asset_check(asset=sender)
    def sent(_sender: ir.Table) -> s.CheckResult:
        return s.CheckResult(passed=True)

    with pytest.raises(s.AuthoringError) as raised:
        s.definitions(assets=[lead_grades, sender], checks=[sent])
    assert "stores no table to check" in str(raised.value)


@pytest.mark.parametrize(("sent", "rejected"), [(-1, 0), (1, -2), (1.5, 0)])
def test_deliveries_count_rows(sent, rejected):
    with pytest.raises(ValueError, match="non-negative integer"):
        s.Delivery(sent=sent, rejected=rejected)


# @legacy pipeline.get-secret
# A destination without a connection calls its API with a workspace secret it declares; it is
# deprecated with reading workspace secrets by name.
def test_a_destination_without_a_connection_declares_the_secret_it_reads():
    sender = s.destination(partitioning=U, secrets=["acme-api-token"])(_sender)

    assert sender.key.to_user_string() == "destinations/_sender"
    assert sender.destination is None
    assert sender.options.connections == ()
    assert sender.options.secrets == ("acme-api-token",)
    assert sender.options.group == "destinations"
    grouped = s.destination(partitioning=U, secrets=["acme-api-token"], group="exports")(_sender)
    assert grouped.options.group == "exports"


# @legacy pipeline.get-secret
def test_a_destination_needs_a_connection_or_a_secret():
    with pytest.raises(s.AuthoringError) as raised:
        s.destination(partitioning=U)(_sender)

    [issue] = raised.value.issues
    assert issue.parameter == "connection"
    assert "connection is required" in issue.message
    assert issue.asset_key == "destinations/_sender"


def test_a_destination_with_a_connection_keeps_it_with_or_without_secrets():
    sender = s.destination(connection="hubspot", partitioning=U, secrets=["acme-api-token"])(
        _sender
    )

    assert sender.destination == "hubspot"
    assert sender.options.connections == ("hubspot",)
    assert sender.options.secrets == ("acme-api-token",)
    assert sender.options.group == "hubspot"


# @legacy pipeline.get-secret
def test_the_manifest_names_no_connection_for_a_destination_without_one():
    @s.destination(partitioning=DAILY, secrets=["acme-api-token"])
    def acme_grades(graded: ir.Table) -> s.Delivery:
        return s.Delivery(sent=0)

    @s.ingestion(tier=s.Tier.Gold, partitioning=DAILY, schema={"graded_on": "date", "id": "string"})
    def graded() -> Iterator[s.IngestionRow]:
        yield from ()

    defs = s.definitions(assets=[graded, acme_grades])
    asset = {item["key"]: item for item in describe_definitions(defs)["assets"]}[
        "destinations/acme_grades"
    ]

    assert asset["kind"] == "destination"
    assert "destination" not in asset
    assert "tier" not in asset
    assert asset["group"] == "destinations"
    assert asset["runtimeRequirements"] == {"connections": [], "secrets": ["acme-api-token"]}
    assert asset["partitioning"]["type"] == "daily"


class _Secrets:
    """The run's credentials: the workspace secrets granted to it, and no connection."""

    def __init__(self, values: dict[str, str]) -> None:
        self.values = values
        self.read: list[str] = []

    def get_secret(self, name: str) -> str:
        self.read.append(name)
        return self.values[name]

    def get_connection_configuration(self, key: str):
        raise AssertionError(f"no connection is granted: {key}")


# @legacy pipeline.get-secret
def test_a_destination_without_a_connection_reads_its_secret_in_a_run(
    local_warehouse,  # noqa: F811
    monkeypatch,
):
    from segmentstream import _runtime_context

    secrets = _Secrets({"acme-api-token": "token-value"})
    monkeypatch.setattr(_runtime_context, "_cached_provider", secrets)

    @s.destination(partitioning=U, secrets=["acme-api-token"])
    def acme_grades(lead_grades: ir.Table, warehouse: s.WarehouseResource) -> s.Delivery:
        assert s.get_secret("acme-api-token") == "token-value"
        return s.Delivery(sent=warehouse.execute(lead_grades.count()))

    defs = s.definitions(
        assets=[lead_grades, acme_grades],
        warehouse=warehouse(),
        jobs=[s.job("sync", assets=[acme_grades], include_upstream=True)],
        engine=s.Engine.Dagster,
    )
    result = defs.resolve_job_def("sync").execute_in_process()

    assert result.success
    assert secrets.read == ["acme-api-token"]
    [delivery] = result.asset_materializations_for_node("destinations__acme_grades")
    assert delivery.metadata["segmentstream/delivery"].value == {"sent": 2, "rejected": 0}
    assert [name for name, _ in local_warehouse.writes] == ["gold__lead_grades"]
