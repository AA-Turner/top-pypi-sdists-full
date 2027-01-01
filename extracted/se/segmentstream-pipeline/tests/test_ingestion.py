from __future__ import annotations

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import ibis
import pytest

from segmentstream import (
    IngestionDataError,
    IngestionDefinitionError,
    IngestionResource,
    SchemaEvolution,
    resource,
)
from segmentstream._ingestion._spool import schema_fingerprint, spool_resource


def test_spool_typed_arrays(tmp_path: Path) -> None:
    @resource(
        schema={
            "urls": "array<string>",
            "ids": "array<int32>",
            "dates": "array<date>",
            "amounts": "array<decimal(18, 6)>",
            "times": "array<timestamp>",
            "flags": "array<boolean>",
        }
    )
    def rows():
        yield {
            "urls": ["a", "a", "b"],
            "ids": (9007199254740993,),
            "dates": [date(2026, 9, 17)],
            "amounts": [Decimal("1.234567")],
            "times": [datetime(2026, 9, 17, tzinfo=UTC)],
            "flags": [False, True],
        }
        yield {"urls": None}
        yield {"urls": []}

    stream = rows()
    assert str(stream.schema["ids"].value_type) == "!int64"
    package = spool_resource(stream, directory=tmp_path / "arrays", file_max_bytes=400)
    loaded = [
        json.loads(line) for file in package.files for line in file.path.read_text().splitlines()
    ]
    assert loaded[0] == {
        "urls": ["a", "a", "b"],
        "ids": [9007199254740993],
        "dates": ["2026-09-17"],
        "amounts": ["1.234567"],
        "times": ["2026-09-17T00:00:00Z"],
        "flags": [False, True],
    }
    assert loaded[1] == loaded[2] == {key: [] for key in stream.schema.names}


@pytest.mark.parametrize("value", [[None], [True], [1.5], [2**63], "123", {"x": 1}])
def test_spool_rejects_invalid_array_elements(tmp_path: Path, value: object) -> None:
    @resource(schema={"ids": "array<int64>"})
    def rows():
        yield {"ids": value}

    with pytest.raises(IngestionDataError, match="ids"):
        spool_resource(rows(), directory=tmp_path / "invalid")


@pytest.mark.parametrize("row", [{}, {"ids": None}])
def test_required_arrays_reject_missing_or_null(tmp_path: Path, row: dict) -> None:
    @resource(schema={"ids": "!array<int64>"})
    def rows():
        yield row

    with pytest.raises(IngestionDataError):
        spool_resource(rows(), directory=tmp_path / "invalid")


def test_array_primary_key_is_rejected() -> None:
    with pytest.raises(IngestionDefinitionError, match="array type"):
        resource(schema={"ids": "array<int64>"}, primary_key=("ids",))


def test_array_spooling_rotates_without_collecting_the_stream(tmp_path: Path) -> None:
    @resource(schema={"urls": "array<string>"})
    def rows():
        for _ in range(10):
            yield {"urls": ["https://example.com"]}

    package = spool_resource(rows(), directory=tmp_path / "arrays", file_max_bytes=80)
    assert package.row_count == 10
    assert len(package.files) > 1
    assert all(file.size <= 80 for file in package.files)


def test_resource_is_lazy_and_preserves_factory_arguments() -> None:
    calls: list[str] = []

    @resource(
        schema={"id": "!int32", "payload": "json"},
        primary_key=("id",),
    )
    def events(prefix: str):
        calls.append(prefix)
        yield {"id": 1, "payload": {"prefix": prefix}}

    stream = events("event")

    assert isinstance(stream, IngestionResource)
    assert stream.name == "events"
    assert stream.schema == ibis.schema({"id": "!int64", "payload": "json"})
    assert stream.primary_key == ("id",)
    assert stream.schema_evolution is SchemaEvolution.ADDITIVE
    assert calls == []
    assert list(stream) == [{"id": 1, "payload": {"prefix": "event"}}]
    assert calls == ["event"]
    with pytest.raises(IngestionDataError, match="more than once"):
        list(stream)


@pytest.mark.parametrize(
    ("schema", "message"),
    [
        ({}, "cannot be empty"),
        ({"bad-name": "string"}, "valid warehouse identifier"),
        ({"nested": "struct<x: int64>"}, "unsupported type"),
        ({"values": "array<array<int64>>"}, "nested arrays"),
    ],
)
def test_resource_rejects_invalid_schemas(
    schema: dict[str, str],
    message: str,
) -> None:
    with pytest.raises(IngestionDefinitionError, match=message):

        @resource(schema=schema)
        def invalid():
            yield {}


def test_resource_rejects_invalid_primary_keys_and_names() -> None:
    with pytest.raises(IngestionDefinitionError, match="missing from the schema"):

        @resource(schema={"id": "int64"}, primary_key=("missing",))
        def missing_key():
            yield {"id": 1}

    with pytest.raises(IngestionDefinitionError, match="name must start"):

        @resource(name="bad-name", schema={"id": "int64"})
        def invalid_name():
            yield {"id": 1}

    with pytest.raises(IngestionDefinitionError, match="name must start"):

        @resource(name="", schema={"id": "int64"})
        def empty_name():
            yield {"id": 1}

    with pytest.raises(IngestionDefinitionError, match="not one string"):

        @resource(schema={"id": "int64"}, primary_key="id")
        def string_key():
            yield {"id": 1}

    with pytest.raises(IngestionDefinitionError, match="cannot use JSON"):

        @resource(schema={"payload": "json"}, primary_key=("payload",))
        def json_key():
            yield {"payload": {"id": 1}}


def test_resource_rejects_case_insensitive_column_collisions() -> None:
    with pytest.raises(IngestionDefinitionError, match="without regard to letter case"):

        @resource(schema={"campaign_id": "string", "Campaign_ID": "string"})
        def collisions():
            yield {}


def test_resource_requires_the_schema_evolution_enum() -> None:
    with pytest.raises(IngestionDefinitionError, match="SchemaEvolution"):

        @resource(schema={"id": "int64"}, schema_evolution="additive")  # type: ignore[arg-type]
        def invalid_evolution():
            yield {"id": 1}


def test_spool_encodes_supported_values_and_nullable_columns(tmp_path: Path) -> None:
    @resource(
        schema={
            "id": "!int64",
            "active": "!boolean",
            "score": "!float64",
            "amount": "!decimal(18, 6)",
            "metric_date": "!date",
            "observed_at": "!timestamp",
            "label": "string",
            "payload": "!json",
        }
    )
    def events():
        yield {
            "id": 42,
            "active": True,
            "score": 1.5,
            "amount": Decimal("12.345678"),
            "metric_date": date(2026, 9, 1),
            "observed_at": datetime(2026, 9, 1, 12, 30, tzinfo=UTC),
            "payload": {"nested": [1, "two", None]},
        }

    package = spool_resource(events(), directory=tmp_path / "spool")

    assert package.row_count == 1
    assert package.byte_count == package.files[0].size
    row = json.loads(package.files[0].path.read_text())
    assert row == {
        "id": 42,
        "active": True,
        "score": 1.5,
        "amount": "12.345678",
        "metric_date": "2026-09-01",
        "observed_at": "2026-09-01T12:30:00Z",
        "label": None,
        "payload": {"nested": [1, "two", None]},
    }


def test_spool_rotates_files_without_collecting_the_stream(tmp_path: Path) -> None:
    visited: list[int] = []

    @resource(schema={"id": "!int64", "value": "!string"})
    def rows():
        for item in range(4):
            visited.append(item)
            yield {"id": item, "value": "x" * 12}

    package = spool_resource(
        rows(),
        directory=tmp_path / "spool",
        file_max_bytes=45,
    )

    assert visited == [0, 1, 2, 3]
    assert package.row_count == 4
    assert len(package.files) == 4
    assert all(item.size <= 45 for item in package.files)


def test_empty_resource_creates_an_empty_package(tmp_path: Path) -> None:
    @resource(schema={"id": "!int64"})
    def rows():
        return iter(())

    package = spool_resource(rows(), directory=tmp_path / "spool")

    assert package.row_count == 0
    assert package.byte_count == 0
    assert package.files == ()


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ({"id": 1, "extra": True}, "undeclared columns"),
        ({}, "missing required column"),
        ({"id": True}, "invalid value"),
    ],
)
def test_spool_rejects_rows_that_violate_the_schema(
    tmp_path: Path,
    row: dict[str, object],
    message: str,
) -> None:
    @resource(schema={"id": "!int64"})
    def rows():
        yield row

    with pytest.raises(IngestionDataError, match=message):
        spool_resource(rows(), directory=tmp_path / "spool")


@pytest.mark.parametrize(
    ("value", "message"),
    [
        (float("nan"), "invalid value"),
        (float("inf"), "invalid value"),
        ({"bad": Decimal("1")}, "invalid value"),
        ("\ud800", "invalid JSON value"),
    ],
)
def test_spool_rejects_non_json_values(
    tmp_path: Path,
    value: object,
    message: str,
) -> None:
    @resource(schema={"payload": "!json"})
    def rows():
        yield {"payload": value}

    with pytest.raises(IngestionDataError, match=message):
        spool_resource(rows(), directory=tmp_path / "spool")


def test_schema_fingerprint_is_deterministic_and_order_sensitive() -> None:
    first = ibis.schema({"id": "!int64", "payload": "json"})
    same = ibis.schema({"id": "!int64", "payload": "json"})
    reordered = ibis.schema({"payload": "json", "id": "!int64"})

    assert schema_fingerprint(first) == schema_fingerprint(same)
    assert schema_fingerprint(first) != schema_fingerprint(reordered)
