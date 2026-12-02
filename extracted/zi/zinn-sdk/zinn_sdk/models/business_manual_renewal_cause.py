from enum import StrEnum


class BusinessManualRenewalCause(StrEnum):
    INSTRUMENT = "instrument"
    MARKET = "market"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
