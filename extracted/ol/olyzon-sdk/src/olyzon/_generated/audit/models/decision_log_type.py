from enum import StrEnum


class DecisionLogType(StrEnum):
    DECISION = "decision"

    def __str__(self) -> str:
        return str(self.value)
