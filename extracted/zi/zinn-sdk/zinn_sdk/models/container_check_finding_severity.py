from enum import StrEnum


class ContainerCheckFindingSeverity(StrEnum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    LOW = "LOW"
    MODERATE = "MODERATE"
    UNKNOWN = "UNKNOWN"

    def __str__(self) -> str:
        return str(self.value)
