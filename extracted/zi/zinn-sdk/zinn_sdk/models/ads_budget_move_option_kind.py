from enum import StrEnum


class AdsBudgetMoveOptionKind(StrEnum):
    INCREASE = "increase"
    MOVE = "move"

    def __str__(self) -> str:
        return str(self.value)
