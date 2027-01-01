"""s.schedule: the cron dialect shared with the backend scheduler, and job resolution."""

import json
from pathlib import Path

import dagster as dg
import ibis.expr.types as ir
import pytest

import segmentstream as s
from segmentstream.authoring._native_inspection import describe_definitions
from segmentstream.authoring._schedules import ScheduleDeclaration, cron_problem, valid_timezone

# Shared with backend-next, which evaluates the same dialect; see its docstring.
FIXTURE = json.loads(
    (Path(__file__).resolve().parents[3] / "tests/fixtures/cron-schedules.json").read_text()
)
DAILY = s.Partitioning.Daily(column="date", start_date="2026-01-01", timezone="Europe/London")


@s.model(tier=s.Tier.Silver, key="orders", partitioning=DAILY, schema={"date": "date"})
def orders() -> ir.Table:
    raise AssertionError("Schedules must not execute assets")


@s.model(
    tier=s.Tier.Silver,
    key="customers",
    partitioning=s.Partitioning.Unpartitioned,
    schema={"id": "string"},
)
def customers() -> ir.Table:
    raise AssertionError("Schedules must not execute assets")


DAILY_JOB = s.job("daily_orders", assets=[orders])
CUSTOMERS_JOB = s.job("customers", assets=[customers])


def project(*schedules: ScheduleDeclaration) -> dg.Definitions:
    return s.definitions(
        assets=[orders, customers], jobs=[DAILY_JOB, CUSTOMERS_JOB], schedules=list(schedules)
    )


def issues(error: pytest.ExceptionInfo[s.AuthoringError]) -> list[tuple[str, str | None]]:
    return [(issue.code, issue.parameter) for issue in error.value.issues]


@pytest.mark.parametrize("cron", FIXTURE["valid"])
def test_accepts_the_shared_dialect(cron: str) -> None:
    assert cron_problem(cron) is None
    assert s.schedule("valid", job=DAILY_JOB, cron=cron).cron == " ".join(cron.split())


@pytest.mark.parametrize("case", FIXTURE["invalid"], ids=lambda case: case["cron"] or "empty")
def test_rejects_what_the_scheduler_cannot_run(case: dict[str, str]) -> None:
    assert cron_problem(case["cron"]) == case["problem"]
    with pytest.raises(s.AuthoringError) as error:
        s.schedule("invalid", job=DAILY_JOB, cron=case["cron"])
    assert issues(error) == [("invalid_schedule", "schedules.invalid.cron")]


@pytest.mark.parametrize("timezone", FIXTURE["timezones"]["valid"])
def test_accepts_iana_timezones(timezone: str) -> None:
    assert valid_timezone(timezone)
    assert s.schedule("zoned", job=DAILY_JOB, cron="0 6 * * *", timezone=timezone).timezone == (
        timezone
    )


@pytest.mark.parametrize("timezone", FIXTURE["timezones"]["invalid"])
def test_rejects_other_timezone_names(timezone: str) -> None:
    assert not valid_timezone(timezone)
    with pytest.raises(s.AuthoringError) as error:
        s.schedule("zoned", job=DAILY_JOB, cron="0 6 * * *", timezone=timezone)
    assert issues(error) == [("invalid_schedule", "schedules.zoned.timezone")]


def test_publishes_schedules_with_their_job_in_manifest_v9() -> None:
    definitions = project(
        s.schedule(
            "orders_morning",
            job=DAILY_JOB,
            cron="0  6 * * MON-FRI",
            partitions=s.LatestPartitions(3),
            description="After overnight imports.",
        ),
        s.schedule("customers_hourly", job="customers", cron="15 * * * *"),
    )
    manifest = describe_definitions(definitions)

    assert manifest["version"] == 15
    assert manifest["schedules"] == [
        {
            "name": "customers_hourly",
            "jobName": "customers",
            "cronSchedule": "15 * * * *",
            "timezone": "UTC",
        },
        {
            "name": "orders_morning",
            "jobName": "daily_orders",
            "cronSchedule": "0 6 * * MON-FRI",
            # Daily jobs default to their partition calendar's timezone.
            "timezone": "Europe/London",
            "description": "After overnight imports.",
            "partitions": {"type": "latest", "count": 3},
        },
    ]
    assert s.describe(definitions)["schedules"] == manifest["schedules"]
    # SegmentStream's scheduler runs them; Dagster has no schedule of its own.
    assert not definitions.schedules


def test_daily_jobs_run_the_latest_partition_by_default() -> None:
    manifest = describe_definitions(
        project(s.schedule("orders", job=DAILY_JOB, cron="0 6 * * *", timezone="UTC"))
    )

    assert manifest["schedules"][0]["partitions"] == {"type": "latest", "count": 1}
    assert manifest["schedules"][0]["timezone"] == "UTC"


def test_resolves_schedules_against_declared_jobs() -> None:
    with pytest.raises(s.AuthoringError) as error:
        project(
            s.schedule("missing_job", job="daily", cron="0 6 * * *"),
            s.schedule(
                "unpartitioned_window",
                job=CUSTOMERS_JOB,
                cron="0 6 * * *",
                partitions=s.LatestPartitions(2),
            ),
            s.schedule("twice", job=DAILY_JOB, cron="0 6 * * *"),
            s.schedule("twice", job=DAILY_JOB, cron="0 7 * * *"),
        )

    assert sorted(issues(error)) == [
        ("duplicate_key", "schedules.twice"),
        ("invalid_schedule", "schedules.missing_job.job"),
        ("invalid_schedule", "schedules.unpartitioned_window.partitions"),
    ]
    missing = next(issue for issue in error.value.issues if issue.parameter.endswith(".job"))
    assert missing.candidates == ("customers", "daily_orders")


def test_limits_a_workspace_to_fifty_schedules() -> None:
    with pytest.raises(s.AuthoringError) as error:
        project(
            *(
                s.schedule(f"hourly_{index}", job=CUSTOMERS_JOB, cron="0 * * * *")
                for index in range(51)
            )
        )
    assert issues(error) == [("invalid_schedule", "schedules")]


@pytest.mark.parametrize(
    ("arguments", "parameter"),
    [
        ({"name": "orders-morning"}, "schedules.name"),
        ({"name": "x" * 129}, "schedules.name"),
        ({"cron": ["0 6 * * *"]}, "schedules.morning.cron"),
        ({"partitions": 3}, "schedules.morning.partitions"),
        ({"description": 1}, "schedules.morning.description"),
        ({"job": None}, "schedules.morning.job"),
    ],
)
def test_validates_declarations_eagerly(arguments: dict[str, object], parameter: str) -> None:
    values: dict[str, object] = {
        "name": "morning",
        "job": DAILY_JOB,
        "cron": "0 6 * * *",
        **arguments,
    }
    name = values.pop("name")
    with pytest.raises(s.AuthoringError) as error:
        s.schedule(name, **values)  # type: ignore[arg-type]
    assert issues(error) == [("invalid_schedule", parameter)]


@pytest.mark.parametrize("count", [0, 32, True, 1.0])
def test_bounds_the_partition_window(count: object) -> None:
    with pytest.raises(s.AuthoringError) as error:
        s.LatestPartitions(count)  # type: ignore[arg-type]
    assert issues(error) == [("invalid_schedule", "schedules.partitions")]


def test_rejects_native_dagster_schedules() -> None:
    definitions = dg.Definitions.merge(
        project(),
        dg.Definitions(
            schedules=[
                dg.ScheduleDefinition(
                    name="native", job_name="daily_orders", cron_schedule="0 6 * * *"
                )
            ]
        ),
    )

    with pytest.raises(ValueError, match="s.schedule"):
        describe_definitions(definitions)
