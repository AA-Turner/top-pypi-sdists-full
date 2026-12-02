from enum import StrEnum


class AdsBudgetDecisionKind(StrEnum):
    BUDGET = "budget"
    TEST = "test"

    def __str__(self) -> str:
        return str(self.value)
