from enum import StrEnum


class SettleAdsBudgetDecisionBodyAnswer(StrEnum):
    KEEP = "keep"
    REVERT = "revert"

    def __str__(self) -> str:
        return str(self.value)
