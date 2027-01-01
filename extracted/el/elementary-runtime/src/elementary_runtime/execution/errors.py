class ExecutionError(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)


class SqlValidationError(ExecutionError):
    pass


class TaskRetryableError(ExecutionError):
    pass
