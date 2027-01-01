import hashlib
from types import TracebackType

from elementary_runtime.protocol.enums import ExceptionComponent, ExceptionOperation
from elementary_runtime.protocol.limits import (
    MAX_EXCEPTION_FRAMES,
    MAX_NON_EMPTY_STR_LENGTH,
)
from elementary_runtime.protocol.telemetry import ExceptionFrame, RuntimeExceptionFields

_DEFAULT_ERROR_CODE = "unexpected_error"
_UNKNOWN = "<unknown>"
_FINGERPRINT_DIGEST_SIZE = 16


def build_exception_fields(
    exc: BaseException,
    *,
    component: ExceptionComponent,
    operation: ExceptionOperation,
    error_code: str | None = None,
    retryable: bool | None = None,
) -> RuntimeExceptionFields:
    exception_type = _truncate(type(exc).__name__)
    frames = _collect_frames(exc.__traceback__)
    return RuntimeExceptionFields(
        component=component,
        operation=operation,
        exception_type=exception_type,
        error_code=_truncate(_resolve_error_code(exc, error_code)),
        retryable=_resolve_retryable(exc, retryable),
        fingerprint=_build_fingerprint(component, operation, exception_type, frames),
        frames=frames,
    )


def _collect_frames(traceback: TracebackType | None) -> list[ExceptionFrame]:
    frames: list[ExceptionFrame] = []
    current = traceback
    while current is not None:
        frame = current.tb_frame
        module = frame.f_globals.get("__name__", _UNKNOWN)
        function = frame.f_code.co_name
        line_number = current.tb_lineno if current.tb_lineno >= 1 else None
        frames.append(
            ExceptionFrame(
                module=_truncate(str(module)),
                function=_truncate(str(function)),
                line_number=line_number,
            )
        )
        current = current.tb_next
    if len(frames) > MAX_EXCEPTION_FRAMES:
        return frames[-MAX_EXCEPTION_FRAMES:]
    return frames


def _build_fingerprint(
    component: ExceptionComponent,
    operation: ExceptionOperation,
    exception_type: str,
    frames: list[ExceptionFrame],
) -> str:
    hasher = hashlib.blake2b(digest_size=_FINGERPRINT_DIGEST_SIZE)
    hasher.update(component.value.encode("utf-8"))
    hasher.update(b"\0")
    hasher.update(operation.value.encode("utf-8"))
    hasher.update(b"\0")
    hasher.update(exception_type.encode("utf-8"))
    for frame in frames:
        hasher.update(b"\0")
        hasher.update(frame.module.encode("utf-8"))
        hasher.update(b":")
        hasher.update(frame.function.encode("utf-8"))
    return hasher.hexdigest()


def _resolve_error_code(exc: BaseException, error_code: str | None) -> str:
    if error_code is not None:
        return error_code
    code = getattr(exc, "code", None)
    if code is None:
        return _DEFAULT_ERROR_CODE
    return str(code)


def _resolve_retryable(exc: BaseException, retryable: bool | None) -> bool:
    if retryable is not None:
        return retryable
    value = getattr(exc, "retryable", False)
    return value if isinstance(value, bool) else False


def _truncate(value: str) -> str:
    if not value:
        return _UNKNOWN
    if len(value) > MAX_NON_EMPTY_STR_LENGTH:
        return value[:MAX_NON_EMPTY_STR_LENGTH]
    return value
