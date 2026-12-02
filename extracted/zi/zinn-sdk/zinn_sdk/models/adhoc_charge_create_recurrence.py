from enum import StrEnum


class AdhocChargeCreateRecurrence(StrEnum):
    ANNUAL = "annual"
    MONTHLY = "monthly"
    ONCE = "once"
    QUARTERLY = "quarterly"
    SEMIANNUAL = "semiannual"

    def __str__(self) -> str:
        return str(self.value)
