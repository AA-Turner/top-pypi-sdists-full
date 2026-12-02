from enum import StrEnum


class AdsAccountConnectionBudgetRaiseScope(StrEnum):
    ALL = "all"
    CAMPAIGNS = "campaigns"

    def __str__(self) -> str:
        return str(self.value)
