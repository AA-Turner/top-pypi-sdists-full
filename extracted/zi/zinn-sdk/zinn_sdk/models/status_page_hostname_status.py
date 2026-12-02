from enum import StrEnum


class StatusPageHostnameStatus(StrEnum):
    ACTIVE = "active"
    FAILED = "failed"
    PENDING = "pending"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
