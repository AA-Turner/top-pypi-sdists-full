from enum import StrEnum


class AdsCrossBudgetProposalBlocked(StrEnum):
    NORETURNYET = "noReturnYet"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
