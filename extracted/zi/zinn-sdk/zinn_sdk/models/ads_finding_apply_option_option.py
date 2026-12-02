from enum import StrEnum


class AdsFindingApplyOptionOption(StrEnum):
    INCREASE = "increase"
    MOVE = "move"

    def __str__(self) -> str:
        return str(self.value)
