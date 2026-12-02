from enum import StrEnum


class ReadinessReason(StrEnum):
    DATABASE = "database"
    WARMING = "warming"

    def __str__(self) -> str:
        return str(self.value)
