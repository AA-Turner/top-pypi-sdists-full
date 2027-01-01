"""Guards and transforms over the OpenAPI document an app serves.

The generated TypeScript client is only as typed as the spec: a route annotated ``-> Any`` (or with
no response model) emits an empty ``{}`` schema and its response silently becomes ``unknown`` in the
client. :func:`untyped_json_responses` lists every such response so an app's route tests can fail on
it.

The same document, as served, is what a Studio HTTP connector imports to turn each operation into an
MCP tool named after its operationId. :func:`operation_id` names operations so that import accepts
them; :func:`operation_id_problems` and :func:`undescribed_operations` list what would make the import
fail or a tool unusable. Pure functions over the spec dictionary, so they import no web framework.
"""

import hashlib
import re
from collections import Counter
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol

# Every operation key an OpenAPI path item can hold; the rest (`parameters`, `summary`...) is metadata.
HTTP_METHODS = frozenset({"get", "put", "post", "delete", "options", "head", "patch", "trace"})

# JSON Schema leaf types that generate a concrete TypeScript type (`string`, `number`, `boolean`).
# `null` alone is not one: a route returning only `None` has no body worth typing. `object` and
# `array` are containers and count only when what they contain is typed.
_PRIMITIVE_TYPES = frozenset({"string", "integer", "number", "boolean"})


def schema_is_typed(schema: Mapping[str, Any]) -> bool:
    """Whether a response schema resolves to a concrete type the client generator can name.

    A ``$ref`` to a model, a primitive leaf (``str``, ``int``, ``float``, ``bool``, an enum or a
    ``Literal``), an array of typed items, an object with declared properties or typed
    ``additionalProperties`` (``dict[str, Model]``), or a union with at least one typed member.
    ``{}`` (``Any``), a bare ``dict`` / ``list`` and ``None`` are not.
    """
    if not schema:
        return False
    if "$ref" in schema or "enum" in schema or "const" in schema:
        return True
    declared = schema.get("type")
    types = set(declared) if isinstance(declared, list) else {declared}
    if types & _PRIMITIVE_TYPES:
        return True
    if "array" in types or "items" in schema or "prefixItems" in schema:
        items = [schema["items"]] if isinstance(schema.get("items"), Mapping) else []
        items += [item for item in schema.get("prefixItems", []) if isinstance(item, Mapping)]
        return any(schema_is_typed(item) for item in items)
    if "object" in types:
        additional = schema.get("additionalProperties")
        return bool(schema.get("properties")) or (isinstance(additional, Mapping) and schema_is_typed(additional))
    return any(schema_is_typed(member) for key in ("allOf", "anyOf", "oneOf") for member in schema.get(key, []))


def untyped_json_responses(spec: Mapping[str, Any]) -> list[str]:
    """Every 2xx JSON response in ``spec`` whose schema is not typed, as ``"METHOD /path (code)"``.

    Non-JSON responses (the plain-text root, an SSE stream) have no ``application/json`` schema and
    are not codegen inputs, so they are skipped.
    """
    offenders: list[str] = []
    for path, item in spec.get("paths", {}).items():
        for method, operation in item.items():
            if method not in HTTP_METHODS:
                continue
            for code, response in operation.get("responses", {}).items():
                if not code.startswith("2"):
                    continue
                schema = response.get("content", {}).get("application/json", {}).get("schema")
                if schema is not None and not schema_is_typed(schema):
                    offenders.append(f"{method.upper()} {path} ({code})")
    return offenders


OPERATION_ID_MAX_LENGTH = 64
_OPERATION_ID = re.compile(r"^[A-Za-z0-9_-]+$")
_INVALID_RUN = re.compile(r"[^A-Za-z0-9_-]+")


class _NamedRoute(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def tags(self) -> Sequence[Any]: ...

    @property
    def path_format(self) -> str: ...

    @property
    def methods(self) -> Collection[str] | None: ...


_HASH_LENGTH = 8


def _sanitized(*parts: str) -> str:
    return "_".join(cleaned for part in parts if (cleaned := _INVALID_RUN.sub("_", part).strip("_")))


def operation_id(route: _NamedRoute) -> str:
    """``{first tag}_{route name}``, or ``{method}_{path}`` when untagged, connector-safe.

    Pass as FastAPI's ``generate_unique_id_function``: it only names routes that set no explicit
    ``operation_id``. Untagged routes are named after their method and path so a router factory
    mounted twice stays unique. Characters outside ``[A-Za-z0-9_-]`` collapse to ``_``; an id over
    :data:`OPERATION_ID_MAX_LENGTH` is cut and suffixed with a hash of the full id, so ids stay
    deterministic and two long ids sharing a prefix stay distinct.
    """
    if route.tags:
        full = _sanitized(str(route.tags[0]), route.name)
    else:
        full = _sanitized(*sorted(method.lower() for method in route.methods or ()), route.path_format)
    full = full or "operation"
    if len(full) <= OPERATION_ID_MAX_LENGTH:
        return full
    digest = hashlib.sha256(full.encode()).hexdigest()[:_HASH_LENGTH]
    return f"{full[: OPERATION_ID_MAX_LENGTH - _HASH_LENGTH - 1].rstrip('_')}_{digest}"


class OperationIdIssue(StrEnum):
    MISSING = "missing"
    DUPLICATE = "duplicate"
    TOO_LONG = "too_long"
    INVALID_CHARACTERS = "invalid_characters"


@dataclass(frozen=True)
class OperationIdProblem:
    """One operation a connector import would reject, as ``"METHOD /path"`` with its id."""

    operation: str
    operation_id: str | None
    issue: OperationIdIssue

    def __str__(self) -> str:
        return f"{self.operation} ({self.operation_id!r}: {self.issue})"


def _operations(spec: Mapping[str, Any]) -> Iterator[tuple[str, str, Mapping[str, Any]]]:
    for path, item in spec.get("paths", {}).items():
        for method, operation in item.items():
            if method in HTTP_METHODS:
                yield path, method, operation


def operation_id_problems(spec: Mapping[str, Any]) -> list[OperationIdProblem]:
    """Every operation whose operationId is missing, shared, over 64 characters or not ``[A-Za-z0-9_-]``."""
    counts = Counter(op.get("operationId") for _, _, op in _operations(spec) if op.get("operationId"))
    problems: list[OperationIdProblem] = []
    for path, method, operation in _operations(spec):
        label = f"{method.upper()} {path}"
        op_id = operation.get("operationId")
        if not op_id:
            problems.append(OperationIdProblem(label, None, OperationIdIssue.MISSING))
            continue
        if counts[op_id] > 1:
            problems.append(OperationIdProblem(label, op_id, OperationIdIssue.DUPLICATE))
        if len(op_id) > OPERATION_ID_MAX_LENGTH:
            problems.append(OperationIdProblem(label, op_id, OperationIdIssue.TOO_LONG))
        if not _OPERATION_ID.match(op_id):
            problems.append(OperationIdProblem(label, op_id, OperationIdIssue.INVALID_CHARACTERS))
    return problems


def undescribed_operations(spec: Mapping[str, Any]) -> list[str]:
    """Every operation with no ``description``, as ``"METHOD /path"``.

    FastAPI always fills ``summary`` from the function name, so only a docstring or an explicit
    ``description`` tells a connector's model what the tool does.
    """
    return [
        f"{method.upper()} {path}"
        for path, method, operation in _operations(spec)
        if not str(operation.get("description", "")).strip()
    ]
