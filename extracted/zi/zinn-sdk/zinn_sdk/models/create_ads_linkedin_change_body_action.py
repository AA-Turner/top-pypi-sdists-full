from enum import StrEnum


class CreateAdsLinkedinChangeBodyAction(StrEnum):
    BID = "bid"
    BUDGET = "budget"
    ENABLE = "enable"
    PAUSE = "pause"

    def __str__(self) -> str:
        return str(self.value)
