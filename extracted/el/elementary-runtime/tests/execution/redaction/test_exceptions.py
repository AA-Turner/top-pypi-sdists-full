import json

from elementary_runtime.coordinator.errors import StreamRequestError
from elementary_runtime.execution.redaction.exceptions import build_exception_fields
from elementary_runtime.protocol.enums import (
    ErrorCode,
    ExceptionComponent,
    ExceptionOperation,
)
from elementary_runtime.protocol.limits import MAX_EXCEPTION_FRAMES

from .factory import Factory


def _raise_secret_error() -> None:
    secret = Factory.SECRET_MESSAGE
    raise ValueError(f"{secret} file={Factory.SECRET_PATH}")


def _raise_other_error() -> None:
    raise RuntimeError(Factory.SECRET_MESSAGE)


def _recurse(depth: int) -> None:
    if depth <= 0:
        raise RuntimeError("leaf")
    _recurse(depth - 1)


def test_omits_message_path_and_locals() -> None:
    try:
        _raise_secret_error()
    except ValueError as exc:
        fields = build_exception_fields(
            exc,
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.STREAM_TASKS,
        )
    encoded = json.dumps(fields.model_dump(mode="json"))
    assert Factory.SECRET_MESSAGE not in encoded
    assert Factory.SECRET_PATH not in encoded
    assert __file__ not in encoded
    assert fields.exception_type == "ValueError"
    assert fields.error_code == "unexpected_error"
    assert fields.retryable is False
    assert fields.frames[-1].function == "_raise_secret_error"
    assert fields.frames[-1].module.endswith("test_exceptions")


def test_fingerprint_is_stable_for_the_same_call_site() -> None:
    fingerprints: list[str] = []
    for _ in range(2):
        try:
            _raise_secret_error()
        except ValueError as exc:
            fields = build_exception_fields(
                exc,
                component=ExceptionComponent.COORDINATOR,
                operation=ExceptionOperation.STREAM_TASKS,
            )
            fingerprints.append(fields.fingerprint)
    assert fingerprints[0] == fingerprints[1]


def test_fingerprint_differs_across_call_sites() -> None:
    try:
        _raise_secret_error()
    except ValueError as exc:
        first = build_exception_fields(
            exc,
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.STREAM_TASKS,
        )
    try:
        _raise_other_error()
    except RuntimeError as exc:
        second = build_exception_fields(
            exc,
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.STREAM_TASKS,
        )
    assert first.fingerprint != second.fingerprint


def test_keeps_innermost_frames_when_bounded() -> None:
    try:
        _recurse(MAX_EXCEPTION_FRAMES + 10)
    except RuntimeError as exc:
        fields = build_exception_fields(
            exc,
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.EXECUTE,
        )
    assert len(fields.frames) == MAX_EXCEPTION_FRAMES
    assert fields.frames[-1].function == "_recurse"
    assert all(frame.function == "_recurse" for frame in fields.frames)


def test_derives_code_and_retryable_from_stream_request_error() -> None:
    try:
        raise StreamRequestError(
            "stream request failed with status 429",
            status_code=429,
            retry_after="30",
            code=ErrorCode.RATE_LIMITED,
            request_id=Factory.REQUEST_ID,
            retryable=True,
        )
    except StreamRequestError as exc:
        fields = build_exception_fields(
            exc,
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.STREAM_TASKS,
        )
        overridden = build_exception_fields(
            exc,
            component=ExceptionComponent.COORDINATOR,
            operation=ExceptionOperation.STREAM_TASKS,
            error_code="custom_code",
            retryable=False,
        )
    assert fields.error_code == "rate_limited"
    assert fields.retryable is True
    assert fields.exception_type == "StreamRequestError"
    assert Factory.REQUEST_ID not in fields.fingerprint
    assert overridden.error_code == "custom_code"
    assert overridden.retryable is False
