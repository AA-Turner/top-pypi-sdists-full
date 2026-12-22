from enum import StrEnum


class ContainerErrorFindingCode(StrEnum):
    BUILD_WARNING = "build_warning"
    CRASH_RESTART = "crash_restart"
    DEPRECATED_PACKAGE = "deprecated_package"
    EDGE_5XX = "edge_5xx"
    ERROR_LOG = "error_log"
    LINT_ERROR = "lint_error"
    LINT_WARNING = "lint_warning"
    TYPE_ERROR = "type_error"
    UNCAUGHT_EXCEPTION = "uncaught_exception"

    def __str__(self) -> str:
        return str(self.value)
