"""Every field the API returns has a field on the SDK response model that reads it.

Pydantic drops a field the model does not declare, silently: a run read through the SDK lost
``record_count`` and ``failed_record_count`` that way. This test reads the API's OpenAPI spec
(``dora/specs/openapi.json``, the spec the public ``mistralai`` client is generated from), takes the
response of each route the SDK reads, and walks it alongside the SDK model, nested models included.
"""

import json
import types
import typing
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from mistralai.evaluations import api_models

SPEC_PATH = Path(__file__).resolve().parents[2] / "specs" / "openapi.json"
PREFIX = "/v1/observability"

# The spec names a few fields by their input alias; the API sends them under the field name.
WIRE_NAMES = {"metadata_": "metadata"}

# (SDK model, route, method): the route's 2xx JSON response is what the model parses.
ROUTES: list[tuple[type[BaseModel], str, str]] = [
    (api_models.ListProjectsResponse, "/projects", "get"),
    (api_models.ProjectResponse, "/projects/{project_slug}", "get"),
    (api_models.ListEvaluationsResponse, "/projects/{project_slug}/evaluations_v2", "get"),
    (api_models.EvaluationResponse, "/evaluations_v2/{evaluation_slug}", "get"),
    (api_models.EvaluationRunResponse, "/evaluation-runs_v2/{run_id}", "get"),
    (api_models.ListEvaluationRunsResponse, "/evaluations_v2/{evaluation_slug}/runs/search", "post"),
    (api_models.ListEvaluationRunRecordsResponse, "/evaluation-runs_v2/{run_id}/records/search", "post"),
    (api_models.OptimizationResponse, "/optimizations/{optimization_id}", "get"),
]

# API fields an SDK model leaves out on purpose, by spec schema name. Keep it empty unless a field
# truly makes no sense to an SDK user, and say why.
IGNORED: dict[str, set[str]] = {
    # No goal operator reads it (goals are gte / lte / between gates); the SDK's GoalSpec is also what
    # users write, so it only carries what a goal can hold.
    "GoalSpec": {"values"},
    # Only echoed from goals saved before direction moved to the evaluator; the SDK reads the direction
    # from ``EvaluatorResponse.direction``.
    "GoalResultItem": {"direction"},
}


def _spec() -> dict[str, Any]:
    spec: dict[str, Any] = json.loads(SPEC_PATH.read_text())
    return spec


def _resolve(spec: dict[str, Any], schema: dict[str, Any]) -> tuple[str | None, dict[str, Any]]:
    name = None
    while "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        schema = spec["components"]["schemas"][name]
    return name, schema


def _object_schemas(spec: dict[str, Any], schema: dict[str, Any]) -> list[tuple[str | None, dict[str, Any]]]:
    """The object schemas behind ``schema``, through refs, unions, arrays and maps."""
    name, schema = _resolve(spec, schema)
    if "anyOf" in schema or "oneOf" in schema:
        options = schema.get("anyOf", schema.get("oneOf", []))
        return [found for option in options for found in _object_schemas(spec, option)]
    if schema.get("type") == "array":
        return _object_schemas(spec, schema.get("items", {}))
    if "properties" in schema:
        return [(name, schema)]
    additional = schema.get("additionalProperties")
    if isinstance(additional, dict):
        return _object_schemas(spec, additional)
    return []


def _models_in(annotation: Any) -> set[type[BaseModel]]:
    """The SDK models inside ``annotation`` (``X | None``, ``list[X]``, ``dict[str, X | Y]``, aliases...)."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return {annotation}
    if isinstance(annotation, typing.TypeAliasType):
        return _models_in(annotation.__value__)
    origin = typing.get_origin(annotation)
    if origin is typing.Annotated:
        return _models_in(typing.get_args(annotation)[0])
    if origin in (typing.Union, types.UnionType, list, dict, tuple):
        return {model for arg in typing.get_args(annotation) for model in _models_in(arg)}
    return set()


def _model_for(models: set[type[BaseModel]], name: str | None) -> type[BaseModel] | None:
    """The SDK model that reads the API schema ``name``: the only one, or the one of the same name in a union."""
    if len(models) == 1:
        return next(iter(models))
    return next((model for model in models if model.__name__ == name), None)


def _missing_fields(spec: dict[str, Any], model: type[BaseModel], schema: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    seen: set[tuple[type[BaseModel], str | None]] = set()

    def walk(models: set[type[BaseModel]], schema: dict[str, Any], where: str) -> None:
        for name, object_schema in _object_schemas(spec, schema):
            model = _model_for(models, name)
            if model is None:
                missing.append(f"{where} (no SDK model reads API schema {name})")
                continue
            if (model, name) in seen:
                continue
            seen.add((model, name))
            fields = model.model_fields
            for spec_prop, prop_schema in object_schema["properties"].items():
                prop = WIRE_NAMES.get(spec_prop, spec_prop)
                if prop in IGNORED.get(name or "", set()):
                    continue
                field = fields.get(prop)
                if field is None:
                    missing.append(f"{where}.{prop} (API schema {name})")
                    continue
                nested = _models_in(field.annotation)
                if nested:
                    walk(nested, prop_schema, f"{where}.{prop}")

    walk({model}, schema, model.__name__)
    return missing


def _response_schema(spec: dict[str, Any], route: str, method: str) -> dict[str, Any]:
    responses = spec["paths"][f"{PREFIX}{route}"][method]["responses"]
    status = next(code for code in responses if code.startswith("2"))
    schema: dict[str, Any] = responses[status]["content"]["application/json"]["schema"]
    return schema


@pytest.mark.parametrize(("model", "route", "method"), ROUTES, ids=[f"{m} {r}" for _, r, m in ROUTES])
def test_sdk_model_keeps_every_api_field(model: type[BaseModel], route: str, method: str) -> None:
    spec = _spec()
    missing = _missing_fields(spec, model, _response_schema(spec, route, method))
    assert not missing, (
        f"{model.__name__} drops fields the API returns on {method.upper()} {route}: {missing}. "
        "Add them to the SDK model in api_models.py (optional, so an older backend still parses)."
    )
