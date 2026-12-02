from enum import StrEnum


class OpsDigestReportKind(StrEnum):
    DEPENDENCY = "dependency"
    HEALTH = "health"

    def __str__(self) -> str:
        return str(self.value)
