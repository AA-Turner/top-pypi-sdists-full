"""Stable JSON serialization for backend system models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Union

from .domain import SystemModel, freeze_mapping, thaw_mapping
from .results import ComponentResult, SolveResult, SolveStatus


RESULT_SCHEMA = "energysystemmodels.solve_result"
RESULT_SCHEMA_VERSION = "1.0"


def dumps_model(model: SystemModel, indent: int = 2) -> str:
    return json.dumps(model.to_dict(), ensure_ascii=False, indent=indent)


def loads_model(payload: Union[str, bytes, Mapping[str, Any]]) -> SystemModel:
    if isinstance(payload, Mapping):
        data = payload
    else:
        data = json.loads(payload)
    return SystemModel.from_dict(data)


def save_model(model: SystemModel, path: Union[str, Path]) -> None:
    Path(path).write_text(dumps_model(model) + "\n", encoding="utf-8")


def load_model(path: Union[str, Path]) -> SystemModel:
    return loads_model(Path(path).read_text(encoding="utf-8"))


def result_to_dict(result: SolveResult) -> dict:
    return {
        "schema": RESULT_SCHEMA,
        "schema_version": RESULT_SCHEMA_VERSION,
        "generation": result.generation,
        "status": result.status.value,
        "component_results": [
            {
                "component_id": item.component_id,
                "values": item.value_dict(),
                "valid": item.valid,
                "message": item.message,
            }
            for item in result.component_results
        ],
        "iterations": result.iterations,
        "residual_norm": result.residual_norm,
        "message": result.message,
        "state": thaw_mapping(result.state),
    }


def dumps_result(result: SolveResult, indent: int = 2) -> str:
    return json.dumps(result_to_dict(result), ensure_ascii=False, indent=indent)


def loads_result(
    payload: Union[str, bytes, Mapping[str, Any]]
) -> SolveResult:
    data = payload if isinstance(payload, Mapping) else json.loads(payload)
    if data.get("schema") != RESULT_SCHEMA:
        raise ValueError("Unsupported solve-result schema %r" % data.get("schema"))
    if str(data.get("schema_version")) != RESULT_SCHEMA_VERSION:
        raise ValueError(
            "Unsupported solve-result schema version %r"
            % data.get("schema_version")
        )
    return SolveResult(
        generation=int(data.get("generation", 0)),
        status=SolveStatus(str(data["status"])),
        component_results=tuple(
            ComponentResult.create(
                component_id=item["component_id"],
                values=item.get("values") or {},
                valid=item.get("valid", True),
                message=item.get("message", ""),
            )
            for item in data.get("component_results", ())
        ),
        iterations=int(data.get("iterations", 0)),
        residual_norm=data.get("residual_norm"),
        message=str(data.get("message") or ""),
        state=freeze_mapping(data.get("state") or {}),
    )


def save_result(result: SolveResult, path: Union[str, Path]) -> None:
    Path(path).write_text(dumps_result(result) + "\n", encoding="utf-8")


def load_result(path: Union[str, Path]) -> SolveResult:
    return loads_result(Path(path).read_text(encoding="utf-8"))
