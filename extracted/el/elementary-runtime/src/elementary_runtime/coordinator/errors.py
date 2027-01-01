from elementary_runtime.coordinator.consumer.event_reader import StreamParseReason
from elementary_runtime.protocol.enums import ErrorCode, TaskType


class CoordinatorError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class ApiRequestError(CoordinatorError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        retry_after: str | None,
        code: ErrorCode | None,
        request_id: str | None,
        retryable: bool,
        task_ids: list[str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.retry_after = retry_after
        self.code = code
        self.request_id = request_id
        self.retryable = retryable
        self.task_ids = [] if task_ids is None else list(task_ids)
        super().__init__(message)


class StreamRequestError(ApiRequestError):
    pass


class TelemetryRequestError(ApiRequestError):
    pass


class TelemetryConfigError(CoordinatorError):
    pass


class ApiTransportError(ApiRequestError):
    def __init__(self) -> None:
        super().__init__(
            "request failed before a response was received",
            status_code=0,
            retry_after=None,
            code=None,
            request_id=None,
            retryable=True,
        )


class UnsupportedTaskError(CoordinatorError):
    def __init__(self, task_type: TaskType) -> None:
        self.code = ErrorCode.UNSUPPORTED_TASK_TYPE
        self.retryable = False
        super().__init__(task_type.value)


class StreamEventParseError(CoordinatorError):
    def __init__(self, reason: StreamParseReason) -> None:
        self.code = reason.value
        self.retryable = False
        super().__init__(reason.value)
