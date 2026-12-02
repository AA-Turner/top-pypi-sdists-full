from enum import StrEnum


class AdsConnectionSettingsUpdateBudgetRaiseScope(StrEnum):
    ALL = "all"
    CAMPAIGNS = "campaigns"

    def __str__(self) -> str:
        return str(self.value)
