"""Conversion of error responses into `OvokError`s."""

from __future__ import annotations

import json
import re
from typing import Any

from ovok_sdk.clock import MS_PER_SECOND
from ovok_sdk.errors import FieldError, OvokError, OvokErrorDetails, error_for_status
from ovok_sdk.http.retry import retry_after_ms
from ovok_sdk.http.transport import OvokResponse
from ovok_sdk.values import finite_number

JsonObject = dict[str, Any]

PROBLEM_TYPE_PREFIX = "https://docs.ovok.com/errors/"
SIGNALS_CODE_PREFIX = "signals_"
WRITTEN_CODE = re.compile(r"[a-z][a-z0-9_]+")
MESSAGE_SEPARATOR = "; "
PATH_SEPARATOR = "."
ERROR_SEVERITY = "error"

# Core names these codes by the status alone; they name no condition, so `code` stays None.
STATUS_ONLY_CODES = frozenset(
    {
        "MALFORMED_REQUEST",
        "UNAUTHENTICATED",
        "FORBIDDEN",
        "NOT_FOUND",
        "METHOD_NOT_ALLOWED",
        "NOT_ACCEPTABLE",
        "REQUEST_TIMEOUT",
        "CONFLICT",
        "GONE",
        "PRECONDITION_FAILED",
        "CONTENT_TOO_LARGE",
        "UNSUPPORTED_MEDIA_TYPE",
        "VALIDATION_FAILED",
        "LOCKED",
        "FAILED_DEPENDENCY",
        "PRECONDITION_REQUIRED",
        "TOO_MANY_REQUESTS",
        "INTERNAL_ERROR",
        "NOT_IMPLEMENTED",
        "UPSTREAM_ERROR",
        "SERVICE_UNAVAILABLE",
        "UPSTREAM_TIMEOUT",
        "SERVER_ERROR",
        "CLIENT_ERROR",
    }
)


def error_from_response(response: OvokResponse) -> OvokError:
    """Reads Core's problem body, its legacy Nest body, or a FHIR OperationOutcome; headers win over the body.

    Args:
        response: A non-2xx response.

    Returns:
        The `OvokError` subclass for the status, carrying the parsed details.
    """
    payload = _payload_of(response.body)
    problem_type = _problem_type_of(payload.get("type"))
    return error_for_status(
        OvokErrorDetails(
            message=_message_of(payload) or f"Ovok API answered {response.status}",
            status=response.status,
            code=_code_of(payload, problem_type),
            type=problem_type,
            trace_id=response.header("x-trace-id") or _text(payload.get("traceId")),
            request_id=response.header("x-request-id") or _text(payload.get("requestId")),
            retry_after_ms=_header_or_body_retry_after_ms(response, payload),
            field_errors=tuple(read_field_errors(payload)),
        )
    )


def _header_or_body_retry_after_ms(response: OvokResponse, payload: JsonObject) -> int | None:
    from_header = retry_after_ms(response.header("retry-after"))
    return _body_retry_after_ms(payload) if from_header is None else from_header


def _payload_of(body: str) -> JsonObject:
    if body == "":
        return {}
    try:
        return _record(json.loads(body))
    except ValueError:
        return {"message": body}


def _message_of(payload: JsonObject) -> str | None:
    return (
        _text(payload.get("message"))
        or _text(_record(payload.get("error")).get("message"))
        or _joined_messages(payload.get("message"))
        or _text(payload.get("detail"))
        or _outcome_message(payload)
    )


def _joined_messages(value: Any) -> str | None:
    messages = [_text(_record(entry).get("message")) for entry in _list(value)]
    return MESSAGE_SEPARATOR.join(message for message in messages if message) or None


def _outcome_message(payload: JsonObject) -> str | None:
    texts = (_issue_text(_record(issue)) for issue in _list(payload.get("issue")))
    return next((text for text in texts if text), None)


def _code_of(payload: JsonObject, problem_type: str | None) -> str | None:
    written = _text(_record(payload.get("error")).get("code")) or _written_code(payload.get("error"))
    own = _own_code(payload.get("code"))
    condition = written if own and written and written.upper() == own.upper() else own
    return condition or written or _code_from_outcome(payload) or _code_from_problem_type(problem_type)


def _own_code(value: Any) -> str | None:
    code = _text(value)
    return None if code in STATUS_ONLY_CODES else code


def _written_code(value: Any) -> str | None:
    return value if isinstance(value, str) and WRITTEN_CODE.fullmatch(value) else None


def _code_from_outcome(payload: JsonObject) -> str | None:
    outcome = _record(payload.get("outcome")) or payload
    codes = (_issue_code(_record(issue)) for issue in _list(outcome.get("issue")))
    return next((code for code in codes if code), None)


def _issue_code(issue: JsonObject) -> str | None:
    codings = _list(_record(issue.get("details")).get("coding"))
    signals_codes = (_written_code(_record(coding).get("code")) for coding in codings)
    signals_code = next((code for code in signals_codes if code and code.startswith(SIGNALS_CODE_PREFIX)), None)
    diagnostic = _record(_parse_json(issue.get("diagnostics")))
    return signals_code or _written_code(diagnostic.get("error")) or _written_code(diagnostic.get("code"))


def _problem_type_of(value: Any) -> str | None:
    problem_type = _text(value)
    return problem_type if problem_type and problem_type.startswith(PROBLEM_TYPE_PREFIX) else None


def _code_from_problem_type(problem_type: str | None) -> str | None:
    slug = (problem_type or "")[len(PROBLEM_TYPE_PREFIX) :]
    return _own_code(slug.replace("-", "_").upper())


def _body_retry_after_ms(payload: JsonObject) -> int | None:
    in_ms = finite_number(payload.get("retryAfterMs"))
    in_seconds = finite_number(payload.get("retryAfterSec"))
    in_seconds_as_ms = None if in_seconds is None else in_seconds * MS_PER_SECOND
    known = _first_known(in_ms, in_seconds_as_ms)
    return None if known is None else round(known)


def read_field_errors(payload: JsonObject) -> list[FieldError]:
    """Collect the invalid fields an error body names, from any of its supported shapes."""
    return [*_envelope_errors(payload), *_nested_outcome_errors(payload), *_outcome_errors(payload)]


def _envelope_errors(payload: JsonObject) -> list[FieldError]:
    """A problem body lists `{field, code}` in `errors` and keeps the older worded `message` list beside it."""
    listed = _list(_record(payload.get("error")).get("errors")) or _list(payload.get("errors"))
    worded = _worded_errors(_list(payload.get("message")))
    return _problem_errors(listed, worded) or _worded_errors(listed) or worded


def _worded_errors(values: list[Any]) -> list[FieldError]:
    records = (_record(value) for value in values)
    return [
        FieldError(
            message=record["message"],
            path=tuple(str(segment) for segment in _list(record.get("path"))),
            code=_text(record.get("code")),
            validation=_text(record.get("validation")),
        )
        for record in records
        if isinstance(record.get("message"), str)
    ]


def _problem_errors(values: list[Any], worded: list[FieldError]) -> list[FieldError]:
    records = (_record(value) for value in values)
    return [_problem_error(record, worded) for record in records if _is_problem_error(record)]


def _is_problem_error(record: JsonObject) -> bool:
    return bool(_text(record.get("code"))) and "field" in record and not isinstance(record.get("message"), str)


def _problem_error(record: JsonObject, worded: list[FieldError]) -> FieldError:
    code = record["code"]
    path = _split_path(record.get("field"))
    message = next((entry.message for entry in worded if entry.path == path), code)
    return FieldError(message=message, path=path, code=code)


def _nested_outcome_errors(payload: JsonObject) -> list[FieldError]:
    nested = (_nested_body(_record(issue)) for issue in _list(payload.get("issue")))
    return [error for body in nested for error in read_field_errors(body)]


def _nested_body(issue: JsonObject) -> JsonObject:
    """An issue whose text or diagnostics is itself an Ovok error body."""
    texts = (_record(issue.get("details")).get("text"), issue.get("diagnostics"))
    bodies = (_record(_parse_json(text)) for text in texts)
    return next((body for body in bodies if body), {})


def _outcome_errors(payload: JsonObject) -> list[FieldError]:
    issues = (_record(issue) for issue in _list(payload.get("issue")))
    return [_outcome_error(issue) for issue in issues if issue.get("severity") == ERROR_SEVERITY and _issue_text(issue)]


def _outcome_error(issue: JsonObject) -> FieldError:
    expressions = _list(issue.get("expression")) or _list(issue.get("location"))
    path = tuple(segment for expression in expressions for segment in _split_path(expression))
    return FieldError(message=_issue_text(issue) or "", path=path, code=_text(issue.get("code")))


def _issue_text(issue: JsonObject) -> str | None:
    return _text(_record(issue.get("details")).get("text")) or _text(issue.get("diagnostics"))


def _split_path(value: Any) -> tuple[str, ...]:
    return tuple(segment for segment in value.split(PATH_SEPARATOR) if segment) if isinstance(value, str) else ()


def _first_known(*values: float | None) -> float | None:
    return next((value for value in values if value is not None), None)


def _record(value: Any) -> JsonObject:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None



def _parse_json(value: Any) -> Any:
    try:
        return json.loads(value) if isinstance(value, str) else None
    except ValueError:
        return None
