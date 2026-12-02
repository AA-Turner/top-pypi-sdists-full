from enum import StrEnum


class AdsImportedPlanState(StrEnum):
    NOCONVERSIONS = "noConversions"
    NOTENOUGHHISTORY = "notEnoughHistory"
    OK = "ok"
    PAUSED = "paused"

    def __str__(self) -> str:
        return str(self.value)
