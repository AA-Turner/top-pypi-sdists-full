from enum import StrEnum


class EscalateModeMode(StrEnum):
    ESCALATE = "escalate"

    def __str__(self) -> str:
        return str(self.value)
