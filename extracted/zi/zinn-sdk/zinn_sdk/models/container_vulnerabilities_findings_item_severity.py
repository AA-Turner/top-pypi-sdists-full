from enum import StrEnum


class ContainerVulnerabilitiesFindingsItemSeverity(StrEnum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"

    def __str__(self) -> str:
        return str(self.value)
