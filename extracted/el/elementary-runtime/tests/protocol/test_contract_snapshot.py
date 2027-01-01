import json
import os
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter
from pydantic.json_schema import JsonSchemaMode

from elementary_runtime.protocol import (
    ErrorResponse,
    HeartbeatTasksRequest,
    HeartbeatTasksResponse,
    RegisterInstanceRequest,
    StreamEvent,
    StreamTasksQuery,
    SubmitResultsRequest,
    SubmitResultsResponse,
    TelemetryRequest,
    TelemetryResponse,
)

SNAPSHOT_PATH = Path(__file__).with_name("contract_v1.json")

_CONTRACT_MODELS: list[tuple[Any, JsonSchemaMode]] = [
    (RegisterInstanceRequest, "validation"),
    (StreamTasksQuery, "validation"),
    (StreamEvent, "validation"),
    (HeartbeatTasksRequest, "validation"),
    (HeartbeatTasksResponse, "validation"),
    (SubmitResultsRequest, "validation"),
    (SubmitResultsResponse, "validation"),
    (TelemetryRequest, "validation"),
    (TelemetryResponse, "validation"),
    (ErrorResponse, "validation"),
]


def build_contract_schema() -> dict[str, Any]:
    _, schema = TypeAdapter.json_schemas(
        [(model, mode, TypeAdapter(model)) for model, mode in _CONTRACT_MODELS]
    )
    return schema


def test_contract_snapshot() -> None:
    rendered = json.dumps(build_contract_schema(), indent=2, sort_keys=True) + "\n"
    if os.environ.get("UPDATE_PROTOCOL_SNAPSHOT") == "1":
        SNAPSHOT_PATH.write_text(rendered)
        return
    assert rendered == SNAPSHOT_PATH.read_text()
