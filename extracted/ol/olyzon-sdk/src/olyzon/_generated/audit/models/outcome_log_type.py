from enum import StrEnum


class OutcomeLogType(StrEnum):
    OUTCOME = "outcome"

    def __str__(self) -> str:
        return str(self.value)
