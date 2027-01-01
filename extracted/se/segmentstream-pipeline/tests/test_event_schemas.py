"""Conformance contracts consumed independently by the SDK, backend and collector."""

import hashlib
import json
import os
from dataclasses import FrozenInstanceError
from pathlib import Path

import ibis
import ibis.expr.datatypes as dt
import pytest
from pydantic import ValidationError

from segmentstream.events import EventSchema, Stream, require_additive
from segmentstream.events._inspection import events_manifest
from segmentstream.events._schemas import (
    MAX_ARTIFACT_BYTES,
    MAX_DEPTH,
    MAX_FIELDS,
    MAX_SCHEMAS,
    MAX_VERSION,
    MINIMUM_SCHEMA_SDK_VERSION,
    VALIDATOR_VERSION,
    VIEW_COMPILER_VERSION,
    canonical_json,
)

FIXTURE = Path(__file__).parents[3] / "tests/fixtures/event-schema-contract.json"


def purchase(version: int = 1) -> EventSchema:
    fields = {
        "order_id": dt.String(),
        "amount": dt.Decimal(18, 2),
        "currency": dt.String(),
        "customer": dt.Struct({"id": dt.String()}),
        "items": dt.Array(dt.Struct({"sku": dt.String(), "quantity": dt.Int64()})),
        "purchased_at": dt.Timestamp("UTC", 6),
    }
    if version == 2:
        fields["coupon"] = dt.String()
    return EventSchema(event_type="purchase", version=version, schema=fields)


def test_shared_contract_fixture() -> None:
    schemas = [purchase().artifact(), purchase(2).artifact()]
    value = {
        "contractVersion": 1,
        "minimumSdkVersion": MINIMUM_SCHEMA_SDK_VERSION,
        "capabilities": {
            "validatorVersion": VALIDATOR_VERSION,
            "viewCompilerVersion": VIEW_COMPILER_VERSION,
            "envelopeVersion": 2,
        },
        "limits": {
            "maxSchemas": MAX_SCHEMAS,
            "maxFields": MAX_FIELDS,
            "maxDepth": MAX_DEPTH,
            "maxArtifactBytes": MAX_ARTIFACT_BYTES,
            "maxVersion": MAX_VERSION,
        },
        "hash": {
            "algorithm": "sha256",
            "encoding": "sorted-key-compact-ascii-json",
            "fields": ["fields", "validator"],
        },
        "schemas": schemas,
        "cases": [
            {
                "name": "nullable",
                "schemaVersion": 1,
                "payload": {"customer": {}, "items": [None]},
                "status": "valid",
            },
            {
                "name": "unknown",
                "schemaVersion": 1,
                "payload": {"coupon": "sale"},
                "status": "valid_with_unknown_fields",
            },
            {
                "name": "decimal_number",
                "schemaVersion": 1,
                "payload": {"amount": 49.9},
                "status": "schema_mismatch",
            },
            {
                "name": "decimal_scale",
                "schemaVersion": 1,
                "payload": {"amount": "49.901"},
                "status": "schema_mismatch",
            },
            {
                "name": "integer_spelling",
                "schemaVersion": 1,
                "payloadJson": '{"items":[{"quantity":1e0}]}',
                "status": "schema_mismatch",
            },
        ],
    }
    rendered = json.dumps(value, indent=2, sort_keys=True) + "\n"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered


def test_equivalent_declarations_snapshot_hash_and_artifact() -> None:
    mapping = {"name": "string", "value": "int8"}
    first = EventSchema(event_type="test", version=1, schema=mapping)
    second = EventSchema(event_type="test", version=1, schema=ibis.schema(mapping))
    third = EventSchema(
        event_type="test", version=1, schema={"name": dt.String(), "value": dt.Int8()}
    )
    mapping["name"] = "int32"
    assert first.artifact() == second.artifact() == third.artifact()
    artifact = first.artifact()
    artifact["validator"]["fields"].clear()
    assert len(first.artifact()["validator"]["fields"]) == 2
    actual = first.artifact()
    assert (
        actual["schemaHash"]
        == hashlib.sha256(
            canonical_json({"fields": actual["fields"], "validator": actual["validator"]}).encode()
        ).hexdigest()
    )
    with pytest.raises(FrozenInstanceError):
        first.version = 2


@pytest.mark.parametrize(
    "dtype",
    [
        dt.String(nullable=False),
        dt.Struct({"x": dt.Int64(nullable=False)}),
        dt.Array(dt.String(nullable=False)),
        dt.Map(dt.String(), dt.Int64()),
        dt.Float32(),
        dt.Timestamp(),
        dt.Timestamp("UTC", 9),
        dt.Decimal(),
        dt.Decimal(77, 38),
    ],
)
def test_unsupported_or_nonnullable_types(dtype: dt.DataType) -> None:
    with pytest.raises(ValueError):
        EventSchema(event_type="test", version=1, schema={"x": dtype})


@pytest.mark.parametrize(
    "schema",
    [
        {"_SS_id": "string"},
        {"Name": "string", "name": "string"},
        {"outer": dt.Struct({"Name": dt.String(), "name": dt.String()})},
        {"bad-name": "string"},
    ],
)
def test_field_identifiers(schema: dict) -> None:
    with pytest.raises(ValueError):
        EventSchema(event_type="test", version=1, schema=schema)


def test_recursive_additive_evolution() -> None:
    before = EventSchema(
        event_type="test", version=1, schema={"x": dt.Array(dt.Struct({"id": dt.Int8()}))}
    )
    after = EventSchema(
        event_type="test",
        version=2,
        schema={"x": dt.Array(dt.Struct({"id": dt.Int8(), "new": dt.String()}))},
    )
    require_additive(before, after)
    Stream(key="website", schemas=(after, before))
    for schema in (
        {"x": dt.Array(dt.Struct({"id": dt.Int64()}))},
        {"x": dt.Array(dt.Struct({"ID": dt.Int8()}))},
        {},
    ):
        with pytest.raises(ValueError):
            require_additive(before, EventSchema(event_type="test", version=2, schema=schema))
    with pytest.raises(ValidationError, match="unique"):
        Stream(key="website", schemas=(before, before))


def test_manifest_orders_schema_identities_and_preserves_legacy_shape() -> None:
    assert "schemas" not in events_manifest((Stream(key="website"),))["streams"][0]
    one, two = purchase(), purchase(2)
    assert events_manifest((Stream(key="website", schemas=(one, two)),)) == events_manifest(
        (Stream(key="website", schemas=(two, one)),)
    )


def test_limits() -> None:
    with pytest.raises(ValueError, match="256 fields"):
        EventSchema(event_type="test", version=1, schema={f"f{i}": "string" for i in range(257)})
    dtype = dt.String()
    for _ in range(16):
        dtype = dt.Array(dtype)
    with pytest.raises(ValueError, match="16 levels"):
        EventSchema(event_type="test", version=1, schema={"x": dtype})
    for version in (True, 0, 9007199254740992):
        with pytest.raises(ValueError, match="version"):
            EventSchema(event_type="test", version=version, schema={})
