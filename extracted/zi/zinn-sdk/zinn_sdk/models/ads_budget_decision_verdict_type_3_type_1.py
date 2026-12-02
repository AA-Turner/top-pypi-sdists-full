from enum import StrEnum


class AdsBudgetDecisionVerdictType3Type1(StrEnum):
    KEEP = "keep"
    REVERT = "revert"

    def __str__(self) -> str:
        return str(self.value)
