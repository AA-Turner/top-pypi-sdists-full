"""Immutable Ibis event contracts shared by inspection, publication and validation."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any

import ibis

from segmentstream._ingestion import ResourceSchema
from segmentstream.warehouse._configuration import require_warehouse_identifier

MINIMUM_SCHEMA_SDK_VERSION = "0.1.0a60"
VALIDATOR_VERSION = 1
VIEW_COMPILER_VERSION = 1
MAX_VERSION = 9007199254740991
MAX_SCHEMAS = 64
MAX_FIELDS = 256
MAX_DEPTH = 16
MAX_ARTIFACT_BYTES = 262144


def canonical_json(value: object) -> str:
    """Cross-language canonical JSON: sorted keys, ordered lists and compact ASCII JSON."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


@dataclass(frozen=True, slots=True, init=False)
class EventSchema:
    """A versioned, optional and nullable payload schema, snapshotted on declaration."""

    event_type: str
    version: int
    schema: ibis.Schema
    _artifact: str = field(repr=False)

    def __init__(self, *, event_type: str, version: int, schema: ResourceSchema) -> None:
        if (
            not isinstance(event_type, str)
            or re.fullmatch(r"[a-z][a-z0-9_]{0,62}", event_type) is None
        ):
            raise ValueError("event_type must be a lowercase warehouse event identifier")
        if type(version) is not int or not 1 <= version <= MAX_VERSION:
            raise ValueError("event schema version must be a positive safe JSON integer")
        normalized = ibis.schema(dict(schema.items()))
        count = [0]
        nodes = _fields(normalized, depth=1, count=count, root=True)
        fields = [
            {"name": name, "type": str(dtype), "nullable": dtype.nullable}
            for name, dtype in normalized.items()
        ]
        validator = {"version": VALIDATOR_VERSION, "unknownFields": "preserve", "fields": nodes}
        digest = hashlib.sha256(canonical_json({"fields": fields, "validator": validator}).encode())
        artifact = canonical_json(
            {
                "eventType": event_type,
                "version": version,
                "schemaHash": digest.hexdigest(),
                "fields": fields,
                "validator": validator,
                "view": {
                    "compilerVersion": VIEW_COMPILER_VERSION,
                    "arrays": "json",
                    "fields": nodes,
                },
            }
        )
        if len(artifact.encode()) > MAX_ARTIFACT_BYTES:
            raise ValueError("event schema artifact exceeds 256 KiB")
        object.__setattr__(self, "event_type", event_type)
        object.__setattr__(self, "version", version)
        object.__setattr__(self, "schema", normalized)
        object.__setattr__(self, "_artifact", artifact)

    def artifact(self) -> dict[str, Any]:
        """Return an independent declarative artifact; never include executable SQL."""
        return dict(json.loads(self._artifact))


def _fields(
    schema: ibis.Schema, *, depth: int, count: list[int], root: bool = False
) -> list[dict[str, Any]]:
    names: set[str] = set()
    result = []
    for name, dtype in schema.items():
        require_warehouse_identifier(name, description="event field")
        if name.casefold() in names:
            raise ValueError("event fields must be unique without regard to case")
        if root and name.casefold().startswith("_ss_"):
            raise ValueError("root event fields reserve the _ss_ prefix")
        names.add(name.casefold())
        count[0] += 1
        if count[0] > MAX_FIELDS:
            raise ValueError("event schema exceeds 256 fields")
        result.append({"name": name, "node": _node(dtype, depth=depth, count=count)})
    return result


def _node(dtype: Any, *, depth: int, count: list[int]) -> dict[str, Any]:
    if depth > MAX_DEPTH:
        raise ValueError("event schema exceeds 16 levels")
    if not dtype.nullable:
        raise ValueError("every event schema node must be nullable")
    result: dict[str, Any] = {"nullable": True}
    scalar = str(dtype)
    if scalar in {"string", "boolean", "int8", "int16", "int32", "int64", "float64", "date"}:
        result["kind"] = scalar
    elif dtype.is_struct():
        result.update(
            kind="struct", fields=_fields(ibis.schema(dtype.fields), depth=depth + 1, count=count)
        )
    elif dtype.is_array():
        result.update(kind="array", element=_node(dtype.value_type, depth=depth + 1, count=count))
    elif dtype.is_decimal():
        result.update(_decimal(dtype))
    elif dtype.is_timestamp() and dtype.timezone == "UTC" and dtype.scale == 6:
        result.update(kind="timestamp", timezone="UTC", scale=6)
    else:
        raise ValueError(f"unsupported event schema type: {dtype}")
    return result


def _decimal(dtype: Any) -> dict[str, Any]:
    precision, scale = dtype.precision, dtype.scale
    if precision is None or scale is None:
        raise ValueError("event decimals require explicit precision and scale")
    if not (
        0 <= scale <= 9
        and max(1, scale) <= precision <= scale + 29
        or 0 <= scale <= 38
        and max(1, scale) <= precision <= scale + 38
    ):
        raise ValueError(f"unsupported BigQuery event decimal: {dtype}")
    return {"kind": "decimal", "precision": precision, "scale": scale}


def require_additive(previous: EventSchema, candidate: EventSchema) -> None:
    """Reject removals, reordered fields and retyping, including array records."""
    if previous.event_type != candidate.event_type:
        raise ValueError("additive comparison requires the same event type")
    _additive_fields(
        previous.artifact()["validator"]["fields"], candidate.artifact()["validator"]["fields"]
    )


def _additive_fields(old: list[dict[str, Any]], new: list[dict[str, Any]]) -> None:
    if len(new) < len(old):
        raise ValueError("event schema evolution must append fields")
    for before, after in zip(old, new, strict=False):
        if before["name"] != after["name"]:
            raise ValueError("event schema evolution must preserve field names, case and order")
        _additive_node(before["node"], after["node"])


def _additive_node(old: dict[str, Any], new: dict[str, Any]) -> None:
    if old["kind"] != new["kind"]:
        raise ValueError("event schema evolution cannot change field types")
    if old["kind"] == "struct":
        _additive_fields(old["fields"], new["fields"])
    elif old["kind"] == "array":
        _additive_node(old["element"], new["element"])
    elif old != new:
        raise ValueError("event schema evolution cannot change field types")
