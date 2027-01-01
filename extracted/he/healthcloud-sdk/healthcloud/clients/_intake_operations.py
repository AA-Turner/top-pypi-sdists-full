"""Validate keyed intake evidence before generated converters can discard fields."""

import json
import math
import re
from uuid import UUID

from ..models.openapi_generated.patient.models.intake_operation_response import IntakeOperationResponse
from ..models.openapi_generated.patient.models.submit_intake_operation_request import SubmitIntakeOperationRequest

_SECTIONS = {
    "allergies",
    "cancer_cases",
    "family_history",
    "gyn_history",
    "perinatal_history",
    "medications",
    "problems",
    "social_history",
    "surgical_history",
    "vaccines",
}


def operation_key(value: str) -> str:
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise ValueError("A canonical UUID operation key is required")
    return value


def request_snapshot(request: SubmitIntakeOperationRequest) -> dict:
    if not isinstance(request, SubmitIntakeOperationRequest):
        raise ValueError("A typed intake operation request is required")
    key = operation_key(request.idempotency_key)
    section = request.section
    # Do not use model_dump(exclude_none=True): explicit nested nulls are terms.
    summary = request.summary.actual_instance
    invalid = ValueError("Valid bounded raw intake terms are required")
    if section not in _SECTIONS:
        raise invalid
    if isinstance(summary, str):
        if not summary.strip():
            raise invalid
    elif not isinstance(summary, dict) or set(summary) != {section}:
        raise invalid
    stack, visited = [(summary, 0)], 0
    while stack:
        item, depth = stack.pop()
        visited += 1
        if depth > 16 or visited > 65_536:
            raise invalid
        if type(item) is dict:
            if any(type(name) is not str for name in item):
                raise invalid
            stack.extend((child, depth + 1) for child in item.values())
        elif type(item) is list:
            stack.extend((child, depth + 1) for child in item)
        elif item is not None and type(item) not in {str, bool, int, float}:
            raise invalid
        elif type(item) is float and not math.isfinite(item):
            raise invalid
    try:
        encoded = json.dumps(summary, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        if len(encoded.encode("utf-8")) > 65_536:
            raise invalid
        snapshot = json.loads(encoded)
    except ValueError, TypeError, OverflowError, RecursionError, UnicodeError:
        raise invalid from None
    return {"idempotency_key": key, "section": section, "summary": snapshot}


def operation_response(value: object, key: str) -> IntakeOperationResponse:
    invalid = ValueError("Invalid or mismatched intake operation response; reconcile the original key")
    required = {"idempotency_key", "patient_id", "request_hash", "status"}
    if (
        not isinstance(value, dict)
        or not required <= set(value)
        or set(value) - required - {"response_code", "response_body"}
    ):
        raise invalid
    if (
        value["idempotency_key"] != key
        or not isinstance(value["patient_id"], str)
        or re.fullmatch(r"[A-Za-z0-9.\-]{1,64}", value["patient_id"]) is None
        or not isinstance(value["request_hash"], str)
        or re.fullmatch(r"[0-9a-f]{64}", value["request_hash"]) is None
        or value["status"] not in ("reserved", "dispatching", "unknown", "recorded")
    ):
        raise invalid
    code, body = value.get("response_code"), value.get("response_body")
    if value["status"] == "recorded":
        if (
            type(code) is not int
            or not 100 <= code <= 599
            or not isinstance(body, dict)
            or set(body) != {"error_messages"}
        ):
            raise invalid
        errors = body["error_messages"]
        if (
            not isinstance(errors, list)
            or len(errors) > 100
            or any(type(x) is not str or len(x) > 4000 for x in errors)
        ):
            raise invalid
    elif code is not None or body is not None:
        raise invalid
    return IntakeOperationResponse.from_dict(value)
