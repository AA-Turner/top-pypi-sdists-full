from enum import StrEnum


class ContainerCheckStatus(StrEnum):
    FAIL = "fail"
    OK = "ok"
    UNKNOWN = "unknown"
    WARN = "warn"

    def __str__(self) -> str:
        return str(self.value)
