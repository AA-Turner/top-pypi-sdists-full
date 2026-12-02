from enum import StrEnum


class ReadinessDatabase(StrEnum):
    DEGRADED = "degraded"

    def __str__(self) -> str:
        return str(self.value)
