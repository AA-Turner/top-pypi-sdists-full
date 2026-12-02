from enum import StrEnum


class CreateAdsTiktokChangeBodyAction(StrEnum):
    BID = "bid"
    BUDGET = "budget"
    ENABLE = "enable"
    EXCLUDE_AUDIENCES = "exclude_audiences"
    NEGATIVE = "negative"
    PAUSE = "pause"

    def __str__(self) -> str:
        return str(self.value)
