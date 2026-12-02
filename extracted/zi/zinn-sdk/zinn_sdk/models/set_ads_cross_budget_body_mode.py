from enum import StrEnum


class SetAdsCrossBudgetBodyMode(StrEnum):
    AUTO = "auto"
    SUGGEST = "suggest"

    def __str__(self) -> str:
        return str(self.value)
