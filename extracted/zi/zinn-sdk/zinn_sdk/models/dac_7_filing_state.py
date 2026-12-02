from enum import StrEnum


class Dac7FilingState(StrEnum):
    DUE = "due"
    FILED = "filed"

    def __str__(self) -> str:
        return str(self.value)
