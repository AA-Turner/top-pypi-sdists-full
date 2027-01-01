"""Project HTTP failures onto the public Tenant Admin error contract."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from email.utils import format_datetime, parsedate_to_datetime
from typing import Any

from httpx import Headers

from .config import ServiceName
from .errors import HTTPErrorMetadata

_METHODS = frozenset({"CONNECT", "DELETE", "GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT", "TRACE"})
_BOOKING_CODES = frozenset(
    {"BOOKING_PROCESSING", "BOOKING_OUTCOME_UNKNOWN", "IDEMPOTENCY_CONFLICT", "SLOT_UNAVAILABLE"}
)
_APPLY_CODES = frozenset(
    {
        "plan_hash_mismatch",
        "already_applied",
        "plan_not_applicable",
        "attachments_changed",
        "stale_baseline",
        "concurrent_edit",
        "creation_in_progress",
    }
)
# Services #2503 limits SDK rollback conflicts to these two codes.
# The producer also emits creation_rollback_requires_delete, which stays status-only here.
_ROLLBACK_CODES = frozenset({"rollback_not_eligible", "concurrent_edit"})
_PLAN_ROUTE = re.compile(r"/vibecoder/plans/[^/]+/(apply|rollback)")
_PLAN_FIELDS = {
    "apply": {"plan_hash", "expected_config_version", "confirm"},
    "rollback": {"expected_config_version", "confirm", "reason"},
}
_TOKEN = r"[!#$%&'*+.^_`|~0-9A-Za-z-]+"
_AUTH_PARAM = re.compile(rf'({_TOKEN})[ \t]*=[ \t]*(?:"((?:[^"\\]|\\.)*)"|({_TOKEN}))')
_AUTH_SCHEME = re.compile(rf"({_TOKEN})(?:[ \t]+(.+))?")
_TOKEN68 = re.compile(r"[0-9A-Za-z._~+/\-]+=*")
_INSTANCE = re.compile(r"urn:request:[0-9a-f]{32}")
_HTTP_DATE = re.compile(r"[A-Z][a-z]{2}, [0-9]{2} [A-Z][a-z]{2} [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} GMT")


def _read_object(media_type: str, content: bytes) -> dict[str, Any] | None:
    if not content or media_type not in (
        "application/json",
        "application/problem+json",
    ):
        return None
    try:
        body = json.loads(content)
    except (
        ValueError,
        RecursionError,  # Excessively nested JSON.
    ):
        return None
    return body if isinstance(body, dict) else None


def _challenge_parts(header: str) -> Iterator[str]:
    start = 0
    quoted = escaped = False
    for index, char in enumerate(header):
        if escaped:
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted and char == ",":
            yield header[start:index].strip()
            start = index + 1
    if not quoted:
        yield header[start:].strip()


def _bearer_challenge(header: str) -> str | None:
    bearer = False
    continuing_bearer = False
    for part in _challenge_parts(header):
        if not part:
            continue
        param = _AUTH_PARAM.fullmatch(part)
        if param is None:
            challenge = _AUTH_SCHEME.fullmatch(part)
            tail = challenge[2] if challenge else None
            param = _AUTH_PARAM.fullmatch(tail) if tail else None
            is_bearer = challenge is not None and challenge[1].lower() == "bearer"
            continuing_bearer = is_bearer and param is not None
            if is_bearer and (not tail or param or _TOKEN68.fullmatch(tail)):
                bearer = True
        if continuing_bearer and param and param[1].lower() == "error":
            value = re.sub(r"\\(.)", r"\1", param[2]) if param[2] is not None else param[3]
            if value == "invalid_token":
                return 'Bearer error="invalid_token"'
    return "Bearer" if bearer else None


def _retry_after(header: str) -> str | None:
    value = header.strip()
    if re.fullmatch(r"[0-9]+", value):
        seconds = value.lstrip("0") or "0"
        if len(seconds) <= 10 and int(seconds) <= 2**31 - 1:
            return seconds
    if _HTTP_DATE.fullmatch(value):
        try:
            date = parsedate_to_datetime(value)
            if format_datetime(date, usegmt=True) == value:
                return value
        except (
            ValueError,
            OverflowError,  # Date outside the supported range.
        ):
            return None
    return None


def _permitted_code(service: ServiceName, method: str, path: str, status: int, code: str) -> bool:
    if service == "appointments" and method == "POST" and path == "/appointments/book" and status == 409:
        return code in _BOOKING_CODES
    if (
        service == "patient"
        and method == "GET"
        and status == 404
        and re.fullmatch(r"/patients/(?:flags|booked-symptoms)/operations/[^/]+", path)
    ):
        return code == "RECEIPT_NOT_FOUND"
    if (
        service == "provider"
        and method == "POST"
        and status == 409
        and re.fullmatch(r"/patients/[^/]+/lab-orders", path)
    ):
        return code == "quest_rejected"
    if (
        status == 503
        and method == "POST"
        and (
            (service == "patient" and path == "/insurance/network")
            or (service == "provider" and re.fullmatch(r"/patients/[^/]+/insurance/network", path))
        )
    ):
        return code == "NETWORK_UNAVAILABLE"
    return status == 503 and service in {"analytics", "graph"} and code == "dependency_unavailable"


def _project_plan_failure(
    operation: str, status: int, body: dict[str, Any], response: dict[str, Any], *, legacy: bool
) -> None:
    detail = body.get("detail")
    legacy_detail = detail if legacy and isinstance(detail, dict) else {}
    if status == 409:
        allowed_codes = _APPLY_CODES if operation == "apply" else _ROLLBACK_CODES
        for code in (body.get("code"), legacy_detail.get("reason")):
            if isinstance(code, str) and code in allowed_codes:
                response["code"] = code
                break
    if status == 422 and isinstance(entries := body.get("errors"), list):
        fields = _PLAN_FIELDS[operation]
        approved: set[tuple[str, str]] = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            field, code = entry.get("field"), entry.get("code")
            if isinstance(field, str) and field in fields and code in ("required", "invalid"):
                approved.add((field, code))
        if approved:
            response["errors"] = [{"field": field, "code": code} for field, code in sorted(approved)]
    if status in {409, 422} and legacy:
        for entries in (legacy_detail.get("validation_errors"), body.get("validation_errors")):
            if isinstance(entries, list):
                response["validation_error_count"] = len(entries)
                break


def project_http_failure(
    status: int, headers: Headers, content: bytes, service: ServiceName, method: str, path: str
) -> tuple[dict[str, Any], HTTPErrorMetadata | None]:
    response: dict[str, Any] = {"status": status}
    metadata: HTTPErrorMetadata = {}
    media_type = headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
    body = _read_object(media_type, content)
    if body is not None and ("status" not in body or (type(body["status"]) is int and body["status"] == status)):
        instance = body.get("instance")
        if isinstance(instance, str) and _INSTANCE.fullmatch(instance):
            response["instance"] = metadata["instance"] = instance
        code = body.get("code")
        if (
            isinstance(code, str)
            and (code != "RECEIPT_NOT_FOUND" or media_type == "application/problem+json")
            and _permitted_code(service, method, path, status, code)
        ):
            response["code"] = code
            if code == "quest_rejected" and isinstance(body.get("partial"), bool):
                response["partial"] = body["partial"]
        if service == "ams" and method == "POST" and (plan := _PLAN_ROUTE.fullmatch(path)):
            _project_plan_failure(plan[1], status, body, response, legacy=media_type == "application/json")

    if status == 401 and (bearer := _bearer_challenge(headers.get("WWW-Authenticate", ""))):
        metadata["bearer"] = bearer
    if status == 405:
        allowed = {method.strip() for method in headers.get("Allow", "").split(",")} & _METHODS
        if allowed:
            metadata["allow"] = sorted(allowed)
    if status in (429, 503) and (retry_after := _retry_after(headers.get("Retry-After", ""))) is not None:
        metadata["retry_after"] = retry_after

    if response.get("code") == "BOOKING_PROCESSING" and headers.get("Retry-After", "").strip() == "2":
        metadata["retry_after"] = "2"
    return response, metadata or None
